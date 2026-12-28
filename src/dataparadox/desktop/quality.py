"""Descriptive quality accounting; metric row validity comes from the engine kernel."""
from collections import Counter
from fractions import Fraction
import polars as pl
from dataparadox.data import load_dataset,ParseOptions,ROW_ID
from dataparadox.aggregate import _pair
from dataparadox.eligibility import metric_gate,required_columns
from dataparadox.numeric import NumericError,exact
from .preparation_protocol import QualityPayload
from .preparation import PreparationError


def diagnose(payload,*,cancelled=None,progress=None):
    request=QualityPayload.model_validate(payload);source=request.source
    dataset=load_dataset(source.source_path,ParseOptions.model_validate(source.parse_options))
    if dataset.input_fingerprint!=source.input_fingerprint:raise PreparationError('input_lineage_blocked')
    def check():
        if cancelled and cancelled():raise PreparationError('preparation_cancelled')
    check();frame=dataset.frame.drop(ROW_ID);total=frame.height
    sampled=request.sample_limit is not None and total>request.sample_limit
    if request.sample_limit is not None:frame=frame.head(request.sample_limit)
    checked=frame.height;columns=[]
    for name in frame.columns:
        check();series=frame[name];values=series.cast(pl.String);nonnull=series.drop_nulls();unique=nonnull.n_unique()
        # Loss is never repaired automatically; these are counts in this scope.
        blank=int((values=='').fill_null(False).sum());whitespace=int((values.str.strip_chars()!=values).fill_null(False).sum())
        numeric=values.cast(pl.Float64,strict=False)
        numeric_count=int(numeric.is_not_null().sum())
        columns.append({'column':name,'physical_type':str(series.dtype),'missing':series.null_count(),'missing_ratio':series.null_count()/checked if checked else None,
            'empty_strings':blank,'outer_whitespace':whitespace,'unique_nonnull':unique,'constant':unique<=1,
            'high_cardinality':unique>50 or len(nonnull)>=10 and unique/len(nonnull)>=.98,
            'numeric_conversion_failures':len(nonnull)-numeric_count,'mixed_numeric_text':0<numeric_count<len(nonnull),
            'zero_numeric':int((numeric==0).fill_null(False).sum()),'negative_numeric':int((numeric<0).fill_null(False).sum())})
    check();count_name='__quality_count__'
    while count_name in frame.columns:count_name+='_'
    groups=frame.group_by(frame.columns).agg(pl.len().alias(count_name)) if frame.width else pl.DataFrame({count_name:[]})
    duplicates=groups.filter(pl.col(count_name)>1)
    metric=None
    if request.metric:
        spec=request.metric;gate=metric_gate(dataset,spec);errors=Counter();excluded=Counter();valid=Counter();support=Counter()
        if not set(required_columns(spec))-set(frame.columns):
            for index,row in enumerate(frame.iter_rows(named=True)):
                if index%4096==0:
                    check()
                    if progress:progress('quality',processed_count=index,total_count=checked)
                group=str(row.get(spec.comparison_column))
                if row.get(spec.comparison_column) is None or group not in spec.comparison_levels:excluded['missing_or_unselected_comparison_level']+=1;continue
                try:
                    pair,reason=_pair(row,spec)
                    if reason:excluded[reason]+=1
                    else:valid[group]+=1;support[group]+=Fraction(pair[1])
                except NumericError as exc:errors[str(exc)]+=1
        positive=[valid.get(group,0) for group in spec.comparison_levels]
        metric={'gate':gate.model_dump(),'invalid_rows_by_reason':dict(errors),'excluded_rows_by_reason':dict(excluded),
            'valid_rows_by_group':dict(valid),'support_by_group_exact':{k:exact(v) for k,v in support.items()},
            'calculation_status':'blocked' if errors or gate.calculation_support=='blocked' or gate.status=='ineligible' else 'needs_confirmation' if gate.status=='deferred' else 'eligible_with_exclusions',
            'small_group_warning':any(n<5 for n in positive),'imbalanced_group_warning':min(positive,default=0)==0 or max(positive,default=0)>10*min(positive,default=0),
            'warning_rules':{'small_group_valid_rows_lt':5,'imbalance_valid_rows_ratio_gt':10},'inference_status':gate.inference_support}
    check();dataset.verify_source()
    return {'input_fingerprint':source.input_fingerprint,'scope':'first_rows_sample' if sampled else 'full','checked_rows':checked,'total_rows':total,
        'columns':columns,'duplicate_group_count':duplicates.height,'duplicate_row_count':int(duplicates[count_name].sum() or 0),
        'duplicate_excess_rows':int((duplicates[count_name]-1).sum() or 0),'metric':metric,'automatic_changes':False}
