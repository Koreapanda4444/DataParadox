"""Bounded per-run aggregate reuse. Cache limits are not whole-process RSS guarantees."""

from collections import OrderedDict
import sys
from .aggregate import aggregate
from .identity import fingerprint


def _size(value,seen=None):
    seen=seen or set()
    if id(value) in seen:return 0
    seen.add(id(value));total=sys.getsizeof(value)
    if isinstance(value,dict):total+=sum(_size(k,seen)+_size(v,seen) for k,v in value.items())
    elif isinstance(value,(list,tuple)):total+=sum(_size(v,seen) for v in value)
    elif hasattr(value,'__dict__'):total+=_size(value.__dict__,seen)
    return total


class AggregateExecutor:
    def __init__(self,max_bytes=32*1024*1024,cancelled=None):
        self.max_bytes=max_bytes;self.cancelled=cancelled;self.cache=OrderedDict();self.bytes=0
        self.hits=0;self.misses=0;self.evictions=0

    def summarize(self,frame,metric,split=None):
        key=fingerprint({'version':'1.7','input':frame.input_fingerprint,'population':frame.population_fingerprint,
                         'metric':metric,'split':split,'aggregation':'exact_metric_totals'})
        if key in self.cache:
            self.hits+=1;self.cache.move_to_end(key);return self.cache[key][0]
        self.misses+=1
        result=aggregate(frame.frame,metric,split,cancelled=self.cancelled)
        size=_size(result)
        if size<=self.max_bytes and self.max_bytes:
            while self.cache and self.bytes+size>self.max_bytes:
                _,(_,removed)=self.cache.popitem(last=False);self.bytes-=removed;self.evictions+=1
            self.cache[key]=(result,size);self.bytes+=size
        return result

    def statistics(self):
        return {'hits':self.hits,'misses':self.misses,'evictions':self.evictions,'estimated_cache_bytes':self.bytes,
                'cache_budget_bytes':self.max_bytes,'scope':'python_cache_estimate_not_process_memory_guarantee'}
