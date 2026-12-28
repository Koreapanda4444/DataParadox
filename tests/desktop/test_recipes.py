from pathlib import Path
import pytest
from dataparadox.desktop.inputs import inspect_input
from dataparadox.desktop.projects import ProjectStore
from dataparadox.desktop.protocol import JobRequest
from dataparadox.desktop.services import DesktopService
from dataparadox.desktop.preparation import PreparationError


def fixture(tmp_path):
    source=tmp_path/'source.csv';source.write_text('name,value,extra\n A ,1,x\nNA,broken,x\n B ,3,x\n B ,3,x\n')
    metadata=inspect_input(source,{'null_values':[]});store=ProjectStore.create(tmp_path/'p.dpx','Prep')
    store.attach_source(source,metadata['input_fingerprint'],metadata['schema_fingerprint'],metadata['parse_options'])
    return store,{'source':{k:metadata[k] for k in ('source_path','input_fingerprint','parse_options')},'input_version_id':store.input_version()['id'],'expected_active_version':store.input_version()['id']}


def test_order_disable_and_undo_affect_only_new_versions(tmp_path):
    store,payload=fixture(tmp_path)
    with store:
        original=Path(store.source()['source_path']).read_bytes();parent=store.input_version()['id']
        recipe=[{'operation':'trim','columns':['name']},{'operation':'nulls','columns':['name'],'values':['NA']},
            {'operation':'cast','columns':['value'],'target_type':'integer','errors':'null'},{'operation':'drop','columns':['extra']},
            {'operation':'filter','condition':{'op':'ne','column':'name','value':'A'}}]
        preview=DesktopService().execute(JobRequest(action='prep_preview',payload=payload|{'recipe':recipe})).payload
        assert preview['before_rows']==4 and preview['after_rows']==2 and preview['rows']==[['B',3],['B',3]]
        assert preview['steps'][2]['conversion_failures']==1 and preview['steps'][4]['removed_rows']==2
        assert Path(store.source()['source_path']).read_bytes()==original
        job=JobRequest(action='prep_commit',project_path=str(store.path),payload=payload|{'recipe':recipe,'approved':True,'preview_fingerprint':preview['preview_fingerprint']})
        result=DesktopService().execute(job).payload
        version=store.input_version();assert version['parent_id']==parent and result['input_committed']
        assert store.input_version(parent)['input_fingerprint']==payload['source']['input_fingerprint']
        assert Path(store.input_version(parent)['source_path']).read_bytes()==original
        disabled=recipe.copy();disabled[0]=disabled[0]|{'enabled':False}
        changed=DesktopService().execute(JobRequest(action='prep_preview',payload=payload|{'recipe':disabled})).payload
        assert changed['rows']!=preview['rows']
        # Undo before commit is simply a different ordered recipe; originals are never edited.
        undone=DesktopService().execute(JobRequest(action='prep_preview',payload=payload|{'recipe':[]})).payload
        assert undone['after_rows']==4 and undone['after_columns']==['name','value','extra']


def test_abort_conversion_requires_explicit_null_policy_and_preview_approval(tmp_path):
    store,payload=fixture(tmp_path)
    with store:
        recipe=[{'operation':'cast','columns':['value'],'target_type':'integer'}]
        preview=DesktopService().execute(JobRequest(action='prep_preview',payload=payload|{'recipe':recipe})).payload
        assert not preview['apply_allowed'] and preview['steps'][0]['conversion_failures']==1
        with pytest.raises(PreparationError,match='conversion_failed'):
            DesktopService().execute(JobRequest(action='prep_commit',project_path=str(store.path),payload=payload|{'recipe':recipe,'approved':True,'preview_fingerprint':preview['preview_fingerprint']}))
        with pytest.raises(PreparationError,match='approval'):
            DesktopService().execute(JobRequest(action='prep_commit',project_path=str(store.path),payload=payload|{'recipe':[],'approved':True,'preview_fingerprint':preview['preview_fingerprint']}))
        assert store.input_version()['id']==payload['input_version_id']


def test_reordering_steps_and_cancellation_are_effective(tmp_path):
    store,payload=fixture(tmp_path)
    with store:
        recipe=[{'operation':'filter','condition':{'op':'eq','column':'name','value':'A'}},{'operation':'trim','columns':['name']}]
        service=DesktopService()
        a=service.execute(JobRequest(action='prep_preview',payload=payload|{'recipe':recipe})).payload
        b=service.execute(JobRequest(action='prep_preview',payload=payload|{'recipe':recipe[::-1]})).payload
        assert a['after_rows']==0 and b['after_rows']==1
        with pytest.raises(PreparationError,match='cancelled'):service.execute(JobRequest(action='prep_preview',payload=payload|{'recipe':recipe}),cancelled=lambda:True)


def test_prep_does_not_drop_user_len_column(tmp_path):
    store,payload=fixture(tmp_path)
    with store:
        with pytest.raises(PreparationError,match='invalid'):
            DesktopService().execute(JobRequest(action='prep_preview',payload=payload|{'recipe':[{'operation':'drop','columns':['name','value','extra']}]}))
