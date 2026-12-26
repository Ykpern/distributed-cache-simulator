from cache_ring import Cache
c = Cache()
c.set('k', 'v', 10, 0)
assert c.get('k', 9) == 'v' and c.get('k', 10) is None
assert c.shard('k') == c.shard('k')
print('Cache tests passed')
