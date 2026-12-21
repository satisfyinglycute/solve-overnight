"""Check the explicit four-conflict witness and its relation to the search cores."""
from itertools import combinations
from pathlib import Path
import json
root=Path(__file__).resolve().parent
core=set(map(int,(root/"core0.txt").read_text().split()))
cells=core|{34,3075}
assert len(cells)==150 and min(cells)>=0 and max(cells)<75**2
triples=[]
for a,b,c in combinations(sorted(cells),3):
    if (a%75-b%75)*(c//75-b//75)==(c%75-b%75)*(a//75-b//75):
        triples.append((a,b,c))
assert triples==[(34,1078,3688),(34,5059,5434),(3075,3142,3147),(3075,3539,4699)]
pairs=[sorted(set(t)&core) for t in triples]
assert all(len(p)==2 for p in pairs) and len(set(sum(pairs,[])))==8
print(json.dumps(dict(cells=sorted(cells),conflicts=len(triples),triples=triples,blockingPairs=pairs)))
