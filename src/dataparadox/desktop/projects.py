"""Versioned SQLite metadata plus private, atomic canonical run files; never raw source rows."""

from datetime import datetime,timezone
import json
from pathlib import Path
import sqlite3
from uuid import uuid4,UUID

from dataparadox.configuration import atomic_write
from dataparadox.identity import byte_fingerprint

SCHEMA_VERSION=2
MAX_METADATA_BYTES=64*1024*1024


class ProjectError(ValueError):pass


def utc_now():return datetime.now(timezone.utc).isoformat()


def _json(value):return json.dumps(value,ensure_ascii=False,allow_nan=False)


class ProjectStore:
    def __init__(self,path,*,migrate=True,check_integrity=True):
        self.path=Path(path).absolute()
        if not self.path.is_file() or self.path.is_symlink():raise ProjectError('project_missing_or_symlink')
        if self.path.stat().st_size>MAX_METADATA_BYTES:raise ProjectError('project_metadata_size_limit')
        self.data_dir=Path(str(self.path)+'.data')
        self.connection=sqlite3.connect(self.path,timeout=.25)
        self.connection.row_factory=sqlite3.Row
        self.connection.execute('PRAGMA foreign_keys=ON')
        version=self.connection.execute('PRAGMA user_version').fetchone()[0]
        if version>SCHEMA_VERSION:self.close();raise ProjectError('project_schema_newer_than_application')
        if version<SCHEMA_VERSION:
            if not migrate:self.close();raise ProjectError('project_migration_required')
            self._migrate(version)
        if check_integrity and self.connection.execute('PRAGMA quick_check').fetchone()[0]!='ok':self.close();raise ProjectError('project_integrity_error')
        if not self.get('project_id'):self.close();raise ProjectError('not_a_dataparadox_project')

    @classmethod
    def create(cls,path,name):
        path=Path(path).absolute()
        if not name.strip():raise ProjectError('project_name_required')
        if path.exists() or path.is_symlink():raise ProjectError('project_already_exists')
        path.parent.mkdir(parents=True,exist_ok=True)
        # Exclusive creation avoids replacing an existing user file.
        with path.open('xb'):pass
        conn=sqlite3.connect(path)
        try:
            conn.execute('CREATE TABLE project_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            conn.executemany('INSERT INTO project_meta VALUES(?,?)',[(k,_json(v)) for k,v in {
                'project_id':str(uuid4()),'name':name.strip(),'created_at':utc_now(),'updated_at':utc_now()}.items()])
            conn.commit()
        finally:conn.close()
        project=cls(path);project.data_dir.mkdir(exist_ok=True)
        return project

    def _migrate(self,version):
        if version==1:
            return self._migrate_v2()
        if version!=0 or not self.connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='project_meta'").fetchone():
            self.close();raise ProjectError('unsupported_project_migration')
        backup=Path(str(self.path)+'.v0.'+str(uuid4())+'.backup')
        with sqlite3.connect(backup) as copy:self.connection.backup(copy)
        statements=[
            'CREATE TABLE datasets(id TEXT PRIMARY KEY,source_path TEXT NOT NULL,input_fingerprint TEXT NOT NULL,schema_fingerprint TEXT,parse_options TEXT NOT NULL,copied INTEGER NOT NULL DEFAULT 0,verified_at TEXT NOT NULL)',
            'CREATE TABLE configurations(kind TEXT PRIMARY KEY,value TEXT NOT NULL,confirmed INTEGER NOT NULL DEFAULT 0)',
            'CREATE TABLE runs(id TEXT PRIMARY KEY,mode TEXT NOT NULL,status TEXT NOT NULL,started_at TEXT NOT NULL,finished_at TEXT,input_fingerprint TEXT,config_fingerprint TEXT,artifact_path TEXT,artifact_fingerprint TEXT,reproduction_status TEXT NOT NULL DEFAULT \'not_run\',reproduction_result TEXT)',
            "CREATE UNIQUE INDEX one_active_run ON runs((1)) WHERE status IN ('running','cancel_requested')",
            'CREATE TABLE exports(id TEXT PRIMARY KEY,run_id TEXT,format TEXT NOT NULL,profile TEXT NOT NULL,path TEXT NOT NULL,created_at TEXT NOT NULL,FOREIGN KEY(run_id) REFERENCES runs(id))']
        try:
            self.connection.execute('BEGIN IMMEDIATE')
            for statement in statements:self.connection.execute(statement)
            self.connection.execute('PRAGMA user_version=1');self.connection.commit()
        except Exception:self.connection.rollback();raise
        self._migrate_v2()

    @staticmethod
    def _v2_statements():
        return (
            'CREATE TABLE input_versions(id TEXT PRIMARY KEY,dataset_id TEXT NOT NULL,parent_id TEXT,source_path TEXT NOT NULL,source_fingerprint TEXT NOT NULL,input_fingerprint TEXT NOT NULL,parse_options TEXT NOT NULL,original_options TEXT NOT NULL,recipe_version INTEGER NOT NULL,recipe TEXT NOT NULL,snapshot_relative TEXT,parser_version TEXT,created_at TEXT NOT NULL,FOREIGN KEY(dataset_id) REFERENCES datasets(id),FOREIGN KEY(parent_id) REFERENCES input_versions(id))',
            'ALTER TABLE runs ADD COLUMN input_version_id TEXT REFERENCES input_versions(id)',
            "ALTER TABLE runs ADD COLUMN name TEXT NOT NULL DEFAULT ''",
            'CREATE TABLE presets(id TEXT PRIMARY KEY,name TEXT NOT NULL,description TEXT NOT NULL,version INTEGER NOT NULL,definition TEXT NOT NULL,updated_at TEXT NOT NULL)',
            'CREATE TABLE comparison_exports(export_id TEXT PRIMARY KEY,left_run_id TEXT NOT NULL,right_run_id TEXT NOT NULL,FOREIGN KEY(export_id) REFERENCES exports(id),FOREIGN KEY(left_run_id) REFERENCES runs(id),FOREIGN KEY(right_run_id) REFERENCES runs(id))')

    def _migrate_v2(self):
        backup=Path(str(self.path)+'.v1.'+str(uuid4())+'.backup')
        with sqlite3.connect(backup) as copy:self.connection.backup(copy)
        try:
            self.connection.execute('BEGIN IMMEDIATE')
            for statement in self._v2_statements():self.connection.execute(statement)
            active=self.get('active_dataset_id')
            for row in self.connection.execute('SELECT * FROM datasets').fetchall():
                identifier=str(uuid4())
                self.connection.execute('INSERT INTO input_versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (identifier,row['id'],None,row['source_path'],row['input_fingerprint'],row['input_fingerprint'],row['parse_options'],'{}',1,'[]',None,None,row['verified_at']))
                if row['id']==active:self.connection.execute('INSERT OR REPLACE INTO project_meta VALUES(?,?)',('active_input_version_id',_json(identifier)))
            # Historical runs deliberately retain unknown input-version links.
            self.connection.execute('PRAGMA user_version=2');self.connection.commit()
        except Exception:
            self.connection.rollback();self.close();raise

    def input_version(self,identifier=None):
        row=self.connection.execute('SELECT * FROM input_versions WHERE id=?',(identifier or self.get('active_input_version_id'),)).fetchone()
        if not row:return None
        value=dict(row)
        for key in ('parse_options','original_options','recipe'):value[key]=json.loads(value[key])
        return value

    def add_input_version(self,dataset_id,*,source_path,source_fingerprint,input_fingerprint,parse_options,
            parent_id=None,original_options=None,recipe=(),snapshot_relative=None,parser_version=None,activate=True):
        if snapshot_relative:self.internal_path(snapshot_relative)
        if parent_id and not self.input_version(parent_id):raise ProjectError('input_parent_not_found')
        identifier=str(uuid4())
        with self.connection:
            self.connection.execute('INSERT INTO input_versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (identifier,dataset_id,parent_id,str(source_path),source_fingerprint,input_fingerprint,_json(parse_options),_json(original_options or {}),1,_json(list(recipe)),snapshot_relative,parser_version,utc_now()))
            if activate:
                for key,value in (('active_dataset_id',dataset_id),('active_input_version_id',identifier)):
                    self.connection.execute('INSERT OR REPLACE INTO project_meta VALUES(?,?)',(key,_json(value)))
        return identifier

    def commit_prepared_input(self,identifier,metadata,*,source_path,source_fingerprint,original_options,
            parser_version,expected_active_version,parent_id=None,recipe=()):
        UUID(identifier);dataset_id=str(uuid4());relative='inputs/'+identifier+'/data.parquet'
        if Path(metadata['source_path']).resolve()!=self.internal_path(relative).resolve():raise ProjectError('prepared_input_path_mismatch')
        try:
            self.connection.execute('BEGIN IMMEDIATE')
            if self.get('active_input_version_id')!=expected_active_version:raise ProjectError('input_version_conflict')
            self.connection.execute('INSERT INTO datasets VALUES(?,?,?,?,?,?,?)',
                (dataset_id,metadata['source_path'],metadata['input_fingerprint'],metadata['schema_fingerprint'],_json(metadata['parse_options']),1,utc_now()))
            self.connection.execute('INSERT INTO input_versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (identifier,dataset_id,parent_id,str(source_path),source_fingerprint,metadata['input_fingerprint'],_json(metadata['parse_options']),_json(original_options),1,_json(list(recipe)),relative,parser_version,utc_now()))
            def unconfirm(value):
                if isinstance(value,list):return [unconfirm(item) for item in value]
                if not isinstance(value,dict):return value
                return {key:('proposed' if key=='semantics_status' else False if key in ('independence_confirmed','semantics_confirmed','predeclared') else 'exploratory_only' if key=='holdout_validation' else unconfirm(item)) for key,item in value.items()}
            for row in self.connection.execute('SELECT kind,value FROM configurations').fetchall():
                self.connection.execute('UPDATE configurations SET value=?,confirmed=0 WHERE kind=?',(_json(unconfirm(json.loads(row['value']))),row['kind']))
            for key,value in (('active_dataset_id',dataset_id),('active_input_version_id',identifier),('last_confirmed_source',metadata['input_fingerprint']),('updated_at',utc_now())):
                self.connection.execute('INSERT OR REPLACE INTO project_meta VALUES(?,?)',(key,_json(value)))
            self.connection.commit()
        except Exception:self.connection.rollback();raise
        return identifier

    def activate_input_version(self,identifier):
        value=self.input_version(identifier)
        if not value:raise ProjectError('input_version_not_found')
        if value['snapshot_relative']:self.internal_path(value['snapshot_relative'])
        with self.connection:
            for key,data in (('active_dataset_id',value['dataset_id']),('active_input_version_id',identifier)):
                self.connection.execute('INSERT OR REPLACE INTO project_meta VALUES(?,?)',(key,_json(data)))

    def close(self):
        if getattr(self,'connection',None):self.connection.close();self.connection=None

    def __enter__(self):return self
    def __exit__(self,*_):self.close()

    def get(self,key,default=None):
        row=self.connection.execute('SELECT value FROM project_meta WHERE key=?',(key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self,key,value):
        with self.connection:
            self.connection.execute('INSERT OR REPLACE INTO project_meta VALUES(?,?)',(key,_json(value)))
            self.connection.execute('INSERT OR REPLACE INTO project_meta VALUES(?,?)',('updated_at',_json(utc_now())))

    def metadata(self):return {'project_id':self.get('project_id'),'name':self.get('name'),'updated_at':self.get('updated_at'),'path':str(self.path)}

    def attach_source(self,path,input_fingerprint,schema_fingerprint,parse_options,*,copied=False):
        source=Path(path).resolve(strict=True)
        if not source.is_file():raise ProjectError('source_not_file')
        identifier=str(uuid4())
        with self.connection:
            self.connection.execute('INSERT INTO datasets VALUES(?,?,?,?,?,?,?)',(identifier,str(source),input_fingerprint,schema_fingerprint,_json(parse_options),int(copied),utc_now()))
        self.add_input_version(identifier,source_path=str(source),source_fingerprint=input_fingerprint,input_fingerprint=input_fingerprint,parse_options=parse_options)
        return identifier

    def source(self):
        identifier=self.get('active_dataset_id')
        row=self.connection.execute('SELECT * FROM datasets WHERE id=?',(identifier,)).fetchone()
        if not row:return None
        result=dict(row);result['parse_options']=json.loads(result['parse_options'])
        version=self.input_version()
        if version and version['snapshot_relative']:
            if version['dataset_id']!=identifier:raise ProjectError('active_input_version_mismatch')
            result.update(source_path=str(self.internal_path(version['snapshot_relative'])),input_version_id=version['id'],origin_path=version['source_path'],origin_fingerprint=version['source_fingerprint'])
        return result

    def save_configuration(self,kind,value,*,confirmed=False):
        if kind not in ('metric','claim','policy','advanced','mode'):raise ProjectError('unknown_configuration_kind')
        with self.connection:self.connection.execute('INSERT OR REPLACE INTO configurations VALUES(?,?,?)',(kind,_json(value),int(confirmed)))

    def configuration(self,kind):
        row=self.connection.execute('SELECT value,confirmed FROM configurations WHERE kind=?',(kind,)).fetchone()
        return (json.loads(row[0]),bool(row[1])) if row else (None,False)

    def begin_run(self,mode,input_fingerprint=None,config_fingerprint=None):
        identifier=str(uuid4())
        try:
            with self.connection:self.connection.execute('INSERT INTO runs(id,mode,status,started_at,input_fingerprint,config_fingerprint) VALUES(?,?,?,?,?,?)',
                (identifier,mode,'running',utc_now(),input_fingerprint,config_fingerprint))
        except sqlite3.IntegrityError as exc:raise ProjectError('project_has_active_run') from exc
        version=self.input_version()
        if version and version['input_fingerprint']==input_fingerprint:
            with self.connection:self.connection.execute('UPDATE runs SET input_version_id=? WHERE id=?',(version['id'],identifier))
        return identifier

    def finish_run(self,identifier,status,artifact=None,*,validate=None):
        UUID(identifier)
        if status not in ('completed','partial','failed','cancelled','interrupted'):raise ProjectError('invalid_final_run_status')
        relative=digest=None
        if artifact is not None:
            if status not in ('completed','partial') or validate is None:raise ProjectError('artifact_requires_successful_validation')
            validate(artifact)
            raw=(_json(artifact)+'\n').encode();relative=f'runs/{identifier}/artifact.json'
            target=self.internal_path(relative);atomic_write(target,raw);digest=byte_fingerprint(raw)
        with self.connection:self.connection.execute('UPDATE runs SET status=?,finished_at=?,artifact_path=?,artifact_fingerprint=? WHERE id=?',
            (status,utc_now(),relative,digest,identifier))

    def internal_path(self,relative):
        from dataparadox.artifact import safe_relative_path
        if self.data_dir.is_symlink():raise ProjectError('project_data_symlink_forbidden')
        self.data_dir.mkdir(exist_ok=True)
        return safe_relative_path(self.data_dir,relative)

    def history(self,limit=200):
        return [dict(r) for r in self.connection.execute('SELECT * FROM runs ORDER BY started_at DESC LIMIT ?',(min(max(limit,1),1000),))]

    def run(self,identifier):
        row=self.connection.execute('SELECT * FROM runs WHERE id=?',(identifier,)).fetchone()
        if not row:raise ProjectError('run_not_found')
        return dict(row)

    def read_artifact(self,identifier):
        run=self.run(identifier)
        if not run['artifact_path']:raise ProjectError('run_has_no_artifact')
        path=self.internal_path(run['artifact_path']);raw=path.read_bytes()
        if byte_fingerprint(raw)!=run['artifact_fingerprint']:raise ProjectError('stored_artifact_fingerprint_mismatch')
        return json.loads(raw)

    def record_reproduction(self,identifier,result):
        status=result.get('reproduction_status','blocked')
        if status not in ('not_run','blocked','matched','differed'):raise ProjectError('invalid_reproduction_status')
        with self.connection:self.connection.execute('UPDATE runs SET reproduction_status=?,reproduction_result=? WHERE id=?',(status,_json(result),identifier))

    def record_export(self,run_id,format,profile,path):
        with self.connection:self.connection.execute('INSERT INTO exports VALUES(?,?,?,?,?,?)',(str(uuid4()),run_id,format,profile,str(Path(path).absolute()),utc_now()))

    def exports(self,run_id):
        return [dict(r) for r in self.connection.execute('SELECT * FROM exports WHERE run_id=? ORDER BY created_at DESC',(run_id,))]

    def recover_interrupted(self):
        with self.connection:
            result=self.connection.execute("UPDATE runs SET status='interrupted',finished_at=? WHERE status IN ('running','cancel_requested')",(utc_now(),))
        return result.rowcount
