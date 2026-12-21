"""Count the disjoint neighbourhoods in runs.json, independently of solver node counts."""
from pathlib import Path
from math import comb
from itertools import combinations
import json

root=Path(__file__).resolve().parent
def orbit(core):
    for mirror in (False,True):
        for k in range(4):
            points=set()
            for z in core:
                x,y=z%75,z//75
                if mirror:x=74-x
                for _ in range(k):x,y=y,74-x
                points.add(75*y+x)
            yield frozenset(points)
def count():
    runs=json.loads((root/'runs.json').read_text())['exclusions']
    assert len(runs)==4
    grids=set()
    for i,d in enumerate(runs):
        assert d['input']=='core%d.txt'%i
        assert [r[0] for r in d['sieve']]==list(range(12))
        core=list(map(int,(root/d['input']).read_text().split()))
        assert len(set(core))==len(core)==148 and min(core)>=0 and max(core)<5625
        grids.update(orbit(core))
    maximum=max(len(a&b) for a,b in combinations(grids,2))
    # A grid retaining 137 cells from each of two cores needs >=124 shared cells.
    assert maximum<2*(148-11)-150
    per_core=sum(comb(148,k)*comb(5625-148,k+2) for k in range(12))
    return dict(cores=len(grids),largestIntersection=maximum,retained=137,
                perCore=str(per_core),layouts=str(len(grids)*per_core),
                allLayouts=str(comb(5625,150)),searchNodes=sum(r[1] for d in runs for r in d['sieve']))
if __name__=='__main__':print(json.dumps(count(),indent=2))
