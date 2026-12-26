"""Virtual-node consistent hashing and scale-out key movement analysis."""

import bisect
import hashlib

def hash_key(key): return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8],"big")
class Ring:
    def __init__(self,count,virtual_nodes=64):
        if count<1: raise ValueError("Empty ring")
        self.entries=sorted((hash_key(f"{node}:{replica}"),node) for node in range(count) for replica in range(virtual_nodes))
        self.points=[p for p,node in self.entries]
    def owner(self,key):
        index=bisect.bisect_left(self.points,hash_key(key))%len(self.entries)
        return self.entries[index][1]

def analyze(data):
    old=Ring(data["nodes"]); new=Ring(data["nodes"]+1)
    keys=sorted({op["key"] for op in data["operations"]})
    assignments=[{"key":key,"previous":old.owner(key),"new":new.owner(key)} for key in keys]
    # Stable keys sample distribution without touching actual cache data.
    counts={str(i):0 for i in range(data["nodes"]+1)}
    for i in range(1000): counts[str(new.owner(f"sample-{i}"))]+=1
    return {"assignments":assignments,"moved":sum(x["previous"]!=x["new"] for x in assignments),"synthetic_distribution":counts}
