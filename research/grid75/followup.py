"""Check the first three network receipts offline, then test joint feasibility.
No HTTP, external packages or accelerator. Python 3.10+.
"""
from pathlib import Path
from math import gcd
from itertools import product
from hashlib import sha256
from functools import lru_cache
import json

def blockers(cells,z):
    lines={}
    edges=[]
    for i,c in enumerate(cells):
        x,y=c%75-z%75,c//75-z//75
        g=gcd(x,y)
        if x<0 or (not x and y<0):g=-g
        d=x//g,y//g
        if d in lines:edges.append((lines[d],i))
        else:lines[d]=i
    return tuple(sorted(edges))

@lru_cache(None)
def catalogue(core):
    cells=list(map(int,Path(__file__).with_name("core%d.txt"%core).read_text().split()))
    empty=set(range(5625))-set(cells)
    out=[]
    for z in empty:
        pairs=blockers(cells,z)
        if len(pairs)<=12:out.append((len(pairs),z,pairs))
    return sorted(out)

def joint(later,remaining,needed):
    # All earlier decisions have already been applied to these pairs.
    # Only a necessary test, even on success. No individual solution claims.
    if needed<=0:return True
    if len(later)<needed:return False
    if remaining==0:return sum(not edges for edges in later)>=needed
    for i in range(len(later)-needed+1):
        pairs=later[i]
        # At least one member of each pair must go. For a lower-cost
        # rejection, first pretend both endpoints disappear for that price.
        left=remaining-len(pairs)
        union=set(v for pair in pairs for v in pair)
        optimistic=[es for es in later[i+1:] if sum(a not in union and b not in union for a,b in es)<=left]
        if len(optimistic)<needed-1:continue
        for choice in product(*pairs):
            removed=set(choice)
            possible=[]
            for es in optimistic:
                active=[(a,b) for a,b in es if a not in removed and b not in removed]
                if len(active)<=left:possible.append(active)
            if joint(possible,left,needed-1):return True
    return False

def analyse(r):
    root=r["core"]-1
    all_cells=catalogue(root)
    i=next(k for k,(_,z,_) in enumerate(all_cells) if z==r["pivot"])
    degree,z,pairs=all_cells[i]
    assert r["checked"]==1<<degree
    counts=[]
    remaining=12-degree
    survivors=[]
    # Bit sets index the choices on the first cell, one bit per mask.
    full=(1<<(1<<degree))-1
    masks=[0]*148
    for j,(a,b) in enumerate(pairs):
        masks[a]=full//((1<<(1<<j))+1)
        masks[b]=full^masks[a]
    later=[[] for _ in range(1<<degree)]
    for n,cell,es in all_cells[i+1:]:
        # Directly test all choices only for plausible later points.
        relevant=[masks[a]|masks[b] for a,b in es if masks[a] or masks[b]]
        if n-len(relevant)>remaining:continue
        for mask in range(1<<degree):
            if n-sum((v>>mask)&1 for v in relevant)<=remaining:later[mask].append(es)
    for mask,options in enumerate(later):
        counts.append(len(options))
        if len(options)<10:continue
        cut={p[(mask>>j)&1] for j,p in enumerate(pairs)}
        reduced=[[(a,b) for a,b in es if a not in cut and b not in cut] for es in options]
        assert max(map(len,reduced))<=remaining
        if joint(reduced,remaining,10):survivors.append(mask)
    payload=",".join(map(str,["grid75-k12-v1",r["packet"],z,*counts]))
    assert sha256(payload.encode()).hexdigest()==r["proof"]
    assert r["peak"]==max(counts) and r["witness"]==counts.index(max(counts))
    assert r["open"]==sum(c>=10 for c in counts)
    print("Packet",r["packet"],"first pass",r["open"],"joint survivors",len(survivors),survivors[:10],flush=True)
    return survivors
if __name__=="__main__":
    for row in json.loads(Path(__file__).with_name("receipts.json").read_text()):analyse(row)
