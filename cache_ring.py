import hashlib, time

class Cache:

    def __init__(self, n=3):
        if n < 1:
            raise ValueError('Positive shard count')
        self.nodes = [{} for _ in range(n)]

    def shard(self, k):
        return int(hashlib.sha256(k.encode()).hexdigest(), 16) % len(self.nodes)

    def set(self, k, v, ttl, now=None):
        now = time.monotonic() if now is None else now
        self.nodes[self.shard(k)][k] = (v, now + ttl)

    def get(self, k, now=None):
        now = time.monotonic() if now is None else now
        n = self.nodes[self.shard(k)]
        entry = n.get(k)
        if entry is None:
            return None
        if now >= entry[1]:
            n.pop(k)
            return None
        return entry[0]
if __name__ == '__main__':
    c = Cache()
    c.set('demo', 'value', 30)
    print(c.get('demo'))
