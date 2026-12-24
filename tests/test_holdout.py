import json
from datetime import datetime,timezone
import pytest
from dataparadox.engine import audit
from dataparadox.holdout import HoldoutUsageLedger,HoldoutProtocol,initialize_ledger,register_holdout_protocol,confirm_baseline_on_holdout,LedgerError
from dataparadox.data import load_dataset
from test_contracts import metric,claim
from test_d01 import simpson


def prepare(simpson,tmp_path):
    d,_=simpson;r=audit(d,metric(independence_confirmed=True),claim())
    p=tmp_path/'holdout.csv';p.write_text('group,s,x,n\nA,e,95,100\nB,e,20,100\n')
    path=tmp_path/'ledger.json';identity=initialize_ledger(path);ledger=HoldoutUsageLedger(path,identity)
    protocol=HoldoutProtocol(dataset_lineage_id='verified-synthetic-split',partition_design_fingerprint='split-1',validation_protocol_fingerprint='protocol-1',
                             claim_fingerprint=r['run']['claim_fingerprint'],claim_registration_id=r['run']['claim_registration_id'],
                             training_input_fingerprint=d.input_fingerprint,holdout_input_fingerprint=load_dataset(p).input_fingerprint,
                             registered_at=datetime.now(timezone.utc).isoformat(),lineage_independence_verified=True)
    return r,p,ledger,protocol


def test_actual_holdout_confirmation_is_consumed_and_registration_does_not_reset(simpson,tmp_path):
    r,p,ledger,protocol=prepare(simpson,tmp_path)
    assert confirm_baseline_on_holdout(r,p,ledger,protocol)['validation_status']=='not_validated'
    register_holdout_protocol(ledger,protocol,r['run']['run_id'])
    assert confirm_baseline_on_holdout(r,p,ledger,protocol)['validation_status']=='confirmed_on_holdout'
    assert confirm_baseline_on_holdout(r,p,ledger,protocol)['reason_code']=='holdout_reused_or_viewed'
    register_holdout_protocol(ledger,protocol,r['run']['run_id'])
    assert confirm_baseline_on_holdout(r,p,ledger,protocol)['validation_status']!='confirmed_on_holdout'


def test_loss_corruption_concurrency_and_lineage_fail_closed(simpson,tmp_path):
    r,p,ledger,protocol=prepare(simpson,tmp_path)
    register_holdout_protocol(ledger,protocol,r['run']['run_id'])
    assert confirm_baseline_on_holdout(r,p,ledger,protocol.model_copy(update={'lineage_independence_verified':False}))['validation_status']!='confirmed_on_holdout'
    lock=tmp_path/'ledger.json.lock';lock.write_text('occupied')
    assert confirm_baseline_on_holdout(r,p,ledger,protocol)['reason_code']=='ledger_lock_unavailable'
    lock.unlink()
    data=json.loads(ledger.path.read_text());data['records'][0]['viewed_result']=True;ledger.path.write_text(json.dumps(data))
    assert confirm_baseline_on_holdout(r,p,ledger,protocol)['validation_status']!='confirmed_on_holdout'
    ledger.path.unlink()
    assert confirm_baseline_on_holdout(r,p,ledger,protocol)['validation_status']!='confirmed_on_holdout'
