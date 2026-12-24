"""Command line display and configuration entry point."""

import typer
from . import __version__

app = typer.Typer(no_args_is_help=True, help="Local statistical conclusion audit.")


@app.command()
def version():
    """Show the engine version."""
    typer.echo(__version__)



@app.command()
def profile(data: str):
    """Describe structural types, missingness and quality without guessing semantics."""
    import json
    from .data import load_dataset, profile_dataset
    typer.echo(json.dumps(profile_dataset(load_dataset(data)), ensure_ascii=False, indent=2))


@app.command()
def setup(data: str, out: str = typer.Option(...), metric: str | None = None,
          confirm_semantics: bool = False, interactive: bool = False):
    """Propose roles, or explicitly confirm a complete metric configuration."""
    import json
    import sys
    from .configuration import load_config, save_config
    from .data import load_dataset
    from .setup import confirm_metric, propose_metrics
    dataset = load_dataset(data)
    definition = load_config(metric) if metric else None
    if interactive:
        if not sys.stdin.isatty():
            raise typer.BadParameter("interactive setup requires a TTY; supply --metric and --confirm-semantics")
        if definition is None:
            grain = typer.prompt("grain (individual/event/aggregated/longitudinal)")
            kind = typer.prompt("kind (binomial_rate/arithmetic_mean/count_rate)")
            definition = {"metric_id":typer.prompt("metric ID"), "grain":grain, "kind":kind,
                          "comparison_column":typer.prompt("comparison column"),
                          "comparison_levels":[typer.prompt("level A"),typer.prompt("level B")],
                          "unit":typer.prompt("unit")}
            fields = {("binomial_rate", True):["numerator","denominator"],
                      ("binomial_rate", False):["target","positive_label"],
                      ("arithmetic_mean", True):["value_sum","observation_count"],
                      ("arithmetic_mean", False):["value_column"],
                      ("count_rate", True):["event_count","exposure_sum","exposure_unit","observation_period"],
                      ("count_rate", False):["count_column","exposure","exposure_unit","observation_period"]}.get((kind,grain=="aggregated"))
            if fields is None: raise typer.BadParameter("unsupported kind")
            for field in fields:
                definition[field] = typer.prompt(field)
        confirm_semantics = typer.confirm("Confirm grain, labels, units, missingness and weight meanings?", default=False)
    result = confirm_metric(dataset, definition, confirmed=confirm_semantics) if definition else propose_metrics(dataset)
    save_config(out, result)
    typer.echo(json.dumps({"status": "confirmed" if hasattr(result,"metric_id") else "needs_confirmation", "output":out}))


@app.command(name="audit")
def audit_command(data: str, metric: str = typer.Option(...), claim: str = typer.Option(...),
                  output: str = typer.Option(...), policy: str | None = None):
    """Audit a confirmed claim using only its authorized transformations."""
    import json
    from .configuration import load_config
    from .contracts import ScanPolicy
    from .engine import audit
    from .report import export_artifact,summary_view
    result=audit(data,load_config(metric),load_config(claim),ScanPolicy.model_validate(load_config(policy)) if policy else None)
    export_artifact(result,output)
    typer.echo(json.dumps(summary_view(result),ensure_ascii=False))


@app.command(name="reproduce")
def reproduce_command(artifact: str, data: str | None = None):
    """Validate and actually recalculate a saved canonical artifact."""
    import json
    from pathlib import Path
    from .reproduction import reproduce
    payload=json.loads(Path(artifact).read_text())
    if payload.get('artifact_profile'):
        from .api import reproduce_profile
        result=reproduce_profile(payload,data)
    else:result=reproduce(payload,data,base_dir=Path(artifact).parent)
    typer.echo(json.dumps(result,ensure_ascii=False))
    if result['reproduction_status']!='matched':raise typer.Exit(code=2)


@app.command(name="bundle")
def bundle_command(artifact:str,output:str=typer.Option(...),external_index:bool=False):
    """Package a private local canonical artifact, excluding raw data."""
    import json
    from pathlib import Path
    from .bundle import export_bundle
    typer.echo(json.dumps(export_bundle(json.loads(Path(artifact).read_text()),output,external_index=external_index)))


@app.command(name="bundle-reproduce")
def bundle_reproduce_command(bundle:str,data:str|None=None):
    """Verify bundle integrity and recalculate using original data."""
    import json
    from .bundle import reproduce_bundle
    result=reproduce_bundle(bundle,data)
    typer.echo(json.dumps(result))
    if result['reproduction_status']!='matched':raise typer.Exit(code=2)


@app.command(name="share")
def share_command(artifact:str,output:str=typer.Option(...),policy:str=typer.Option(...)):
    """Export a separate redacted summary after an explicit disclosure policy check."""
    import json
    from pathlib import Path
    from .configuration import load_config
    from .sharing import export_shared
    result=export_shared(json.loads(Path(artifact).read_text()),output,load_config(policy))
    typer.echo(json.dumps(result))
    if not result['output_created']:raise typer.Exit(code=2)


@app.command(name="time-compare")
def time_compare_command(data:str,metric:str=typer.Option(...),time_spec:str=typer.Option(...),output:str=typer.Option(...)):
    """Compare explicitly declared time windows with period and dependency warnings."""
    import json
    from .configuration import load_config,atomic_write
    from .temporal import compare_time_windows
    result=compare_time_windows(data,load_config(metric),load_config(time_spec))
    atomic_write(output,json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    typer.echo('Declared time-window comparison saved.')


@app.command(name="grain-compare")
def grain_compare_command(data:str,metric:str=typer.Option(...),time_spec:str=typer.Option(...),output:str=typer.Option(...),frequencies:str="day,week,month"):
    """Compare declared time aggregation grains while preserving pooled support."""
    import json
    from .configuration import load_config,atomic_write
    from .temporal import compare_aggregation_grains
    result=compare_aggregation_grains(data,load_config(metric),load_config(time_spec),frequencies.split(','))
    atomic_write(output,json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    typer.echo('Aggregation-grain comparison saved.')


@app.command(name="scan")
def scan_command(data:str,output:str=typer.Option(...),metric:str|None=None,split:str|None=None,
                 target:str|None=None,compare:str|None=None,numerator:str|None=None,denominator:str|None=None):
    """Explore confirmed metrics or neutral 0/1 proportions without registering claims."""
    from .api import scan,ScanConfig
    from .contracts import MetricSpec
    from .configuration import load_config
    from .data import load_dataset
    metrics=[MetricSpec.model_validate(load_config(metric))] if metric else []
    if target or numerator or denominator:
        if not compare:raise typer.BadParameter('--compare is required for focused scan')
        d=load_dataset(data);levels=sorted(str(v) for v in d.frame[compare].drop_nulls().unique().to_list())
        metrics=[MetricSpec(metric_id='focused_metric',grain='individual' if target else 'aggregated',kind='binomial_rate',
                            target=target,positive_label='1' if target else None,negative_label='0' if target else None,
                            numerator=numerator,denominator=denominator,comparison_column=compare,comparison_levels=levels,unit='proportion')]
    result=scan(data,ScanConfig(metrics=metrics,split_columns=split.split(',') if split else None))
    if output.endswith('.html'):result.export_html(output)
    else:result.export_json(output)
    typer.echo(result['status'])


@app.command(name="trend")
def trend_command(data:str,spec:str=typer.Option(...),output:str=typer.Option(...)):
    """Compare correlations before and after an explicitly declared linear detrending."""
    import json
    from .configuration import load_config,atomic_write
    from .diagnostics import trend_correlation
    atomic_write(output,json.dumps(trend_correlation(data,load_config(spec)),ensure_ascii=False,indent=2)+'\n')


@app.command(name="missingness")
def missingness_command(data:str,metric:str=typer.Option(...),spec:str=typer.Option(...),output:str=typer.Option(...)):
    """Compare explicitly supplied complete-case and selection scenarios."""
    import json
    from .configuration import load_config,atomic_write
    from .diagnostics import missingness_sensitivity
    atomic_write(output,json.dumps(missingness_sensitivity(data,load_config(metric),load_config(spec)),ensure_ascii=False,indent=2)+'\n')


@app.command(name="small-sample")
def small_sample_command(data:str,metric:str=typer.Option(...),split:str=typer.Option(...),output:str=typer.Option(...),warning_below:int=30):
    """Describe small binomial cells and intervals when independence is confirmed."""
    import json
    from .configuration import load_config,atomic_write
    from .diagnostics import small_sample_diagnostics
    atomic_write(output,json.dumps(small_sample_diagnostics(data,load_config(metric),split,warning_below=warning_below),ensure_ascii=False,indent=2)+'\n')


@app.command(name="conditional")
def conditional_command(data:str,spec:str=typer.Option(...),output:str=typer.Option(...)):
    """Explain observed base rates and explicitly defined conditional events."""
    import json
    from .configuration import load_config,atomic_write
    from .diagnostics import conditional_probabilities
    atomic_write(output,json.dumps(conditional_probabilities(data,load_config(spec)),ensure_ascii=False,indent=2)+'\n')


@app.command(name="capabilities")
def capabilities_command():
    """Show detector roles and separate calculation/inference requirements."""
    import json
    from .interpretation import detector_capabilities
    from .eligibility import capability_matrix
    typer.echo(json.dumps({'detectors':detector_capabilities(),'metric_matrix':capability_matrix()},ensure_ascii=False,indent=2))


if __name__ == "__main__":
    app()
