"""Persistent usage history. Checksums detect accidents, not a malicious whole-ledger replacement."""

from contextlib import contextmanager
from datetime import datetime,timezone
import json
import os
from pathlib import Path
from uuid import uuid4

from .configuration import atomic_write
from .identity import fingerprint,claim_fingerprint
from .contracts import Contract,MetricSpec,ClaimSpec
from .data import load_dataset
from .aggregate import metric_population
from .population import baseline_frame
from .validation import comparison_uncertainty


class LedgerError(ValueError):pass


def now():return datetime.now(timezone.utc).isoformat()


@contextmanager
def _lock(path):
    lock=Path(str(path)+'.lock')
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except OSError as exc:raise LedgerError('ledger_lock_unavailable') from exc
    try:
        os.close(fd);yield
    finally:lock.unlink(missing_ok=True)


def initialize_ledger(path):
    path=Path(path)
    data={'ledger_schema_version':'1.7','ledger_id':str(uuid4()),'created_at':now(),'records':[]}
    atomic_write(path,json.dumps(data,indent=2)+'\n')
    return data['ledger_id']


class HoldoutUsageLedger:
    def __init__(self,path,expected_ledger_id):
        self.path=Path(path);self.expected_ledger_id=expected_ledger_id

    def read(self):
        try:data=json.loads(self.path.read_text())
        except (OSError,ValueError) as exc:raise LedgerError('ledger_missing_or_unreadable') from exc
        if data.get('ledger_schema_version')!='1.7' or not self.expected_ledger_id or data.get('ledger_id')!=self.expected_ledger_id:
            raise LedgerError('ledger_identity_unverified')
        previous=fingerprint({k:v for k,v in data.items() if k!='records'})
        for sequence,record in enumerate(data['records'],1):
            body={k:v for k,v in record.items() if k!='record_checksum'}
            if record['record_sequence']!=sequence or record['previous_record_checksum']!=previous or record['record_checksum']!=fingerprint(body):
                raise LedgerError('ledger_checksum_or_sequence_invalid')
            previous=record['record_checksum']
        return data,previous

    def _append_unlocked(self,data,previous,event):
        record=event|{'record_sequence':len(data['records'])+1,'previous_record_checksum':previous,'usage_time':now()}
        record['record_checksum']=fingerprint(record)
        data['records'].append(record)
        atomic_write(self.path,json.dumps(data,ensure_ascii=False,indent=2)+'\n',overwrite=True)
        self.read()
        return record

    def append(self,event):
        required={'event_type','holdout_fingerprint','dataset_lineage_id','partition_design_fingerprint','claim_fingerprint',
                  'claim_registration_id','validation_protocol_fingerprint','used_for_selection','viewed_result','linked_run_ids'}
        if not required.issubset(event):raise LedgerError('incomplete_usage_event')
        with _lock(self.path):
            data,previous=self.read()
            return self._append_unlocked(data,previous,event)


class HoldoutProtocol(Contract):
    dataset_lineage_id:str
    partition_design_fingerprint:str
    validation_protocol_fingerprint:str
    claim_fingerprint:str
    claim_registration_id:str
    training_input_fingerprint:str
    holdout_input_fingerprint:str
    registered_at:str
    lineage_independence_verified:bool=False
    confidence_level:float=.95
    method:str='independent_binomial_newcombe_baseline'


def confirm_baseline_on_holdout(artifact,data,ledger,protocol):
    """Confirm only the registered baseline claim, never post-hoc discovered transformations."""
    blocked=lambda reason:{'validation_status':'not_validated','ledger_integrity_status':'unverified','reason_code':reason,'causal_status':'not_established'}
    try:
        protocol=protocol if isinstance(protocol,HoldoutProtocol) else HoldoutProtocol.model_validate(protocol)
        metric=MetricSpec.model_validate(artifact['metric_spec']);claim=ClaimSpec.model_validate(artifact['claim_spec'])
        if not protocol.lineage_independence_verified:return blocked('independent_lineage_not_verified')
        if protocol.method!='independent_binomial_newcombe_baseline' or metric.kind!='binomial_rate' or not metric.independence_confirmed:
            return blocked('validation_protocol_not_supported')
        if protocol.claim_fingerprint!=claim_fingerprint(claim,metric) or protocol.claim_registration_id!=artifact['run']['claim_registration_id']:
            return blocked('registered_claim_protocol_mismatch')
        if protocol.training_input_fingerprint!=artifact['run']['input_fingerprint'] or protocol.holdout_input_fingerprint==protocol.training_input_fingerprint:
            return blocked('holdout_training_identity_not_separated')
        registered=datetime.fromisoformat(protocol.registered_at)
        if registered.tzinfo is None or registered>datetime.now(timezone.utc):return blocked('invalid_protocol_registration_time')
        dataset=load_dataset(data)
        if dataset.input_fingerprint!=protocol.holdout_input_fingerprint:return blocked('holdout_input_fingerprint_mismatch')
        frame,_=metric_population(dataset,baseline_frame(dataset,claim.baseline_population_filters),metric)
        with _lock(ledger.path):
            stored,previous=ledger.read()
            registrations=[r for r in stored['records'] if r['event_type']=='protocol_registration'
                           and r['validation_protocol_fingerprint']==protocol.validation_protocol_fingerprint
                           and r['claim_fingerprint']==protocol.claim_fingerprint
                           and r.get('protocol_fingerprint')==fingerprint(protocol)]
            if not registrations:return blocked('protocol_was_not_registered_before_access')
            for record in stored['records']:
                same_partition=(record['dataset_lineage_id']==protocol.dataset_lineage_id and record['partition_design_fingerprint']==protocol.partition_design_fingerprint)
                if (same_partition or record['holdout_fingerprint']==dataset.input_fingerprint) and (record['used_for_selection'] or record['viewed_result'] or record['event_type']=='validation'):
                    return blocked('holdout_reused_or_viewed')
            uncertainty=comparison_uncertainty(frame.frame,metric,confidence=protocol.confidence_level)
            if uncertainty.get('inference_scope')!='sampling_inference':return blocked(uncertainty['reason_code'])
            lo,hi=uncertainty['difference_interval'];threshold=float(claim.minimum_effect)
            supported=lo>threshold if claim.relation=='A_gt_B' else hi < -threshold
            event={'event_type':'validation','holdout_fingerprint':dataset.input_fingerprint,'dataset_lineage_id':protocol.dataset_lineage_id,
                   'partition_design_fingerprint':protocol.partition_design_fingerprint,'claim_fingerprint':protocol.claim_fingerprint,
                   'claim_registration_id':protocol.claim_registration_id,'validation_protocol_fingerprint':protocol.validation_protocol_fingerprint,
                   'used_for_selection':False,'viewed_result':True,'linked_run_ids':[artifact['run']['run_id']],
                   'validation_attempt_index':1,'supported':supported}
            ledger._append_unlocked(stored,previous,event)
        return {'validation_status':'confirmed_on_holdout' if supported else 'not_validated','ledger_integrity_status':'verified_local_chain',
                'scope':'registered_baseline_claim_only','uncertainty':uncertainty,'causal_status':'not_established',
                'integrity_limit':'Local checksums cannot authenticate externally replaced histories.'}
    except (ValueError,OSError,KeyError) as exc:return blocked(str(exc))


def register_holdout_protocol(ledger,protocol,run_id):
    protocol=protocol if isinstance(protocol,HoldoutProtocol) else HoldoutProtocol.model_validate(protocol)
    return ledger.append({'event_type':'protocol_registration','holdout_fingerprint':protocol.holdout_input_fingerprint,
                          'dataset_lineage_id':protocol.dataset_lineage_id,'partition_design_fingerprint':protocol.partition_design_fingerprint,
                          'claim_fingerprint':protocol.claim_fingerprint,'claim_registration_id':protocol.claim_registration_id,
                          'validation_protocol_fingerprint':protocol.validation_protocol_fingerprint,'protocol_fingerprint':fingerprint(protocol),
                          'used_for_selection':False,'viewed_result':False,'linked_run_ids':[run_id]})
