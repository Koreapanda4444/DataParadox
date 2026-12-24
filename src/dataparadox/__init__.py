"""DataParadox: descriptive conclusion audit, with explicit search limits."""

__version__ = "0.1.0.dev0"
ARTIFACT_VERSION = "1.7"


def audit(data,metric,claim,policy=None,**kwargs):
    from .engine import audit as execute
    from .api import AnalysisResult
    return AnalysisResult(artifact=execute(data,metric,claim,policy,**kwargs))


def scan(data,config=None):
    from .api import scan as execute
    return execute(data,config)


def __getattr__(name):
    if name=='ScanConfig':
        from .api import ScanConfig
        return ScanConfig
    if name in ('MetricSpec','ClaimSpec','ScanPolicy'):
        from . import contracts
        return getattr(contracts,name)
    raise AttributeError(name)
