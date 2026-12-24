"""Atomic local reproduction bundles with exactly one candidate index storage mode."""

from contextlib import contextmanager
import copy
import io
import json
from pathlib import Path
import stat
import tempfile
import zipfile

from .artifact import validate_artifact,safe_relative_path,ArtifactError
from .configuration import atomic_write
from .identity import byte_fingerprint,canonical
from .reproduction import reproduce


def _json(value):return json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n'


def export_bundle(artifact,path,*,external_index=False):
    validate_artifact(artifact)
    if Path(path).suffix.lower()!='.zip':raise ValueError('bundle_output_requires_zip')
    with tempfile.TemporaryDirectory(prefix='dataparadox-bundle-') as folder:
        root=Path(folder);result=copy.deepcopy(artifact)
        if external_index:
            index=root/'indexes/candidates.jsonl';index.parent.mkdir()
            raw=(''.join(canonical(c)+'\n' for c in result.pop('candidates'))).encode()
            index.write_bytes(raw)
            result['candidate_index'].update(storage='external',uri='indexes/candidates.jsonl',sha256=byte_fingerprint(raw))
        components={'run_artifact.json':result,'metric_spec.json':result['metric_spec'],'claim_spec.json':result['claim_spec'],
                    'resolved_config.json':result['resolved_config'],'environment.json':result['run']['execution_environment']}
        for name,content in components.items():(root/name).write_text(_json(content),encoding='utf-8')
        (root/'replay.md').write_text('# Private local replay\n\nRaw data is not included. Keep this bundle private.\n\n'
                                    'Run `dataparadox bundle-reproduce BUNDLE.zip --data ORIGINAL`. Input bytes, contracts, environment, values and search coverage are checked.\n')
        checks=validate_artifact(result,base_dir=root)
        checksums={p.relative_to(root).as_posix():byte_fingerprint(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
        (root/'checksums.json').write_text(_json({'bundle_schema_version':'1.7','files':checksums,'validation':checks}),encoding='utf-8')
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(root.rglob('*')):
                if file.is_file():archive.write(file,file.relative_to(root).as_posix())
        atomic_write(path,data.getvalue())
    return {'bundle_integrity_status':'valid','reproduction_status':'not_run','included_raw_data':False,
            'candidate_storage':'external' if external_index else 'embedded'}


@contextmanager
def materialize_bundle(path,*,max_uncompressed_bytes=128*1024*1024):
    with tempfile.TemporaryDirectory(prefix='dataparadox-replay-') as folder:
        root=Path(folder)
        with zipfile.ZipFile(path) as archive:
            entries=archive.infolist()
            if len(entries)>10000 or sum(e.file_size for e in entries)>max_uncompressed_bytes:raise ArtifactError('bundle_resource_limit')
            if len({e.filename for e in entries})!=len(entries):raise ArtifactError('duplicate_bundle_member')
            for entry in entries:
                if entry.is_dir():continue
                if stat.S_ISLNK(entry.external_attr>>16):raise ArtifactError('bundle_symlink_forbidden')
                destination=safe_relative_path(root,entry.filename)
                destination.parent.mkdir(parents=True,exist_ok=True)
                destination.write_bytes(archive.read(entry))
        yield root


def validate_bundle_directory(root):
    root=Path(root)
    try:
        checksum=json.loads((root/'checksums.json').read_text())
        if checksum['bundle_schema_version']!='1.7':raise ArtifactError('unsupported_bundle_version')
        actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p.name!='checksums.json'}
        if actual!=set(checksum['files']):raise ArtifactError('missing_or_extra_bundle_components')
        for uri,digest in checksum['files'].items():
            p=safe_relative_path(root,uri)
            if byte_fingerprint(p.read_bytes())!=digest:raise ArtifactError('bundle_checksum_mismatch')
        artifact=json.loads((root/'run_artifact.json').read_text())
        validate_artifact(artifact,base_dir=root)
        if artifact['candidate_index']['storage']=='embedded' and any(p.startswith('indexes/') for p in actual):
            raise ArtifactError('embedded_and_external_indexes_coexist')
        duplicates={'metric_spec.json':artifact['metric_spec'],'claim_spec.json':artifact['claim_spec'],
                    'resolved_config.json':artifact['resolved_config'],'environment.json':artifact['run']['execution_environment']}
        for name,value in duplicates.items():
            if json.loads((root/name).read_text())!=value:raise ArtifactError('conflicting_bundle_component:'+name)
        if 'replay.md' not in actual:raise ArtifactError('missing_replay_instructions')
        return artifact
    except (OSError,ValueError,KeyError) as exc:
        if isinstance(exc,ArtifactError):raise
        raise ArtifactError('invalid_bundle:'+str(exc)) from exc


def inspect_bundle(path):
    try:
        with materialize_bundle(path) as root:validate_bundle_directory(root)
        return {'bundle_integrity_status':'valid','reproduction_status':'not_run'}
    except (ValueError,OSError,zipfile.BadZipFile) as exc:
        return {'bundle_integrity_status':'invalid','reproduction_status':'blocked','reason_code':str(exc)}


def reproduce_bundle(path,data=None):
    try:
        with materialize_bundle(path) as root:
            artifact=validate_bundle_directory(root)
            return {'bundle_integrity_status':'valid',**reproduce(artifact,data,base_dir=root)}
    except (ValueError,OSError,zipfile.BadZipFile) as exc:
        return {'bundle_integrity_status':'invalid','reproduction_status':'blocked','reason_code':str(exc)}
