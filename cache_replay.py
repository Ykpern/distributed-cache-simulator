"""Replay sharded cache requests, track per-operation hit/miss and expiration outcomes, and report distribution across cache nodes."""
from cache_ring import Cache

def base_run(data):
    cache = Cache(data.get('nodes', 3))
    trace = []
    hits = misses = 0
    for e in sorted(data['operations'], key=lambda r: r['time']):
        if e['op'] == 'set':
            if e['ttl'] <= 0:
                raise ValueError('TTL must be positive')
            cache.set(e['key'], e['value'], e['ttl'], e['time'])
            value = e['value']
        elif e['op'] == 'get':
            value = cache.get(e['key'], e['time'])
            hits += value is not None
            misses += value is None
        else:
            raise ValueError('Unknown cache operation')
        trace.append({'operation': e['op'], 'key': e['key'], 'time': e['time'], 'shard': cache.shard(e['key']), 'value': value})
    return {'trace': trace, 'hits': hits, 'misses': misses, 'hit_rate': hits / max(1, hits + misses), 'shard_sizes': [len(n) for n in cache.nodes]}


from consistent_hashing import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
