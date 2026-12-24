"""Private input inspection reuses the engine loader and profiler."""

from pathlib import Path
from uuid import uuid4
from dataparadox.data import load_dataset,profile_dataset,ParseOptions,ROW_ID
from dataparadox.identity import byte_fingerprint
from dataparadox.configuration import atomic_write


class InputError(ValueError):pass


def verify_reference(path,expected_fingerprint):
    import hashlib
    try:
        source=Path(path)
        if not source.is_file():return {'status':'missing','reason_code':'source_missing'}
        with source.open('rb') as stream:digest='sha256:'+hashlib.file_digest(stream,'sha256').hexdigest()
        return {'status':'connected' if digest==expected_fingerprint else 'stale','input_fingerprint':digest}
    except OSError:return {'status':'missing','reason_code':'source_access_failed'}


def inspect_input(path,parse_options=None,*,expected_fingerprint=None,copy_directory=None):
    options=parse_options if isinstance(parse_options,ParseOptions) else ParseOptions.model_validate(parse_options or {})
    dataset=load_dataset(path,options)
    if expected_fingerprint and dataset.input_fingerprint!=expected_fingerprint:raise InputError('source_fingerprint_changed')
    profile=profile_dataset(dataset)
    choices={};distributions={}
    for column in dataset.frame.columns:
        if column!=ROW_ID:
            series=dataset.frame[column].drop_nulls();choices[column]=sorted(str(v) for v in series.unique().head(64).to_list())
            sample=series.head(1000);counts=sample.cast(__import__('polars').String).alias('preview_value').value_counts(sort=True,name='preview_count').head(20)
            distributions[column]={'sampled':len(series)>len(sample),'sample_size':len(sample),'kind':'category_counts',
                                   'items':[{'label':str(label),'count':int(n)} for label,n in counts.iter_rows()]}
    from dataparadox.eligibility import capability_matrix
    from dataparadox.interpretation import detector_capabilities
    source=dataset.source_path;copied=False
    if copy_directory:
        raw=source.read_bytes()
        if byte_fingerprint(raw)!=dataset.input_fingerprint:raise InputError('source_changed_before_copy')
        target=Path(copy_directory)/(str(uuid4())+source.suffix.lower());atomic_write(target,raw)
        source=target;copied=True
    dataset.verify_source()
    return {'source_path':str(source),'input_fingerprint':dataset.input_fingerprint,'schema_fingerprint':dataset.schema_fingerprint,
            'source_size_bytes':dataset.source_size_bytes,'source_format':dataset.source_format,'parse_options':options.model_dump(),
            'profile':profile,'distributions':distributions,'metric_capabilities':capability_matrix(),'detector_capabilities':detector_capabilities(),'columns':list(choices),'column_choices':choices,'copied':copied,'source_status':'connected'}
