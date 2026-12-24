"""D13/D14 are interpretation warnings, never automatic bias or causality proofs."""


def interpretation_risks(metric=None):
    aggregated=metric is not None and metric.grain=='aggregated'
    return [{'detector_id':'D13','status':'not_confirmable_without_external_population',
             'reason_code':'unobserved_selection_and_survivors_unknown',
             'message':'Observed rows alone cannot establish or exclude survivor/selection bias. External population and selection information are required.'},
            {'detector_id':'D14','status':'interpretation_warning','reason_code':'aggregate_to_individual_inference_risk' if aggregated else 'causal_structure_not_established',
             'message':'Aggregate relationships cannot establish individual effects. Statistical associations and conditional contrasts do not establish causality.',
             'causal_status':'not_established'}]


def detector_capabilities():
    names=['Simpson reversal','Subgroup heterogeneity','Denominator and standardization sensitivity','Outlier and unit influence',
           'Declared time-window sensitivity','Aggregation grain sensitivity','Conclusion and rank stability','Search and validation accounting',
           'Declared trend-correlation sensitivity','Declared missingness and selection sensitivity','Small binomial cell diagnostics',
           'Confirmed-event conditional probabilities','Survivor and selection interpretation','Ecological and causal interpretation']
    conditional={5,6,9,10,11,12}
    return [{'detector_id':f'D{i:02}','name':name,
             'role':'common_layer' if i==8 else 'interpretation_warning' if i>=13 else 'conditional_diagnostic' if i in conditional else 'descriptive_detector',
             'inference_scope':'descriptive_only_by_default','causal_status':'not_established'} for i,name in enumerate(names,1)]
