"""Solve Overnight Bench 1.0. Python 3.10+, standard library only."""
import json, random, sys
from pathlib import Path
from functools import lru_cache
source = Path(__file__).with_name("routes.jsonl")

def length(stops, route):
    n = len(stops)
    if (type(route) is not list or len(route) != n or
        not all(type(i) is int for i in route) or sorted(route) != list(range(n))):
        raise ValueError("Each stop ID must occur exactly once")
    return sum(abs(stops[i][0]-stops[j][0]) + abs(stops[i][1]-stops[j][1])
               for i, j in zip(route, route[1:]+route[:1]))

def optimum(stops):
    n = len(stops)
    cost = [[abs(x-u)+abs(y-v) for u,v in stops] for x,y in stops]
    @lru_cache(None)
    def visit(i, left):
        if left == 0:
            return cost[i][0]
        return min(cost[i][j]+visit(j,left^(1<<j)) for j in range(1,n) if left&(1<<j))
    result = visit(0, (1<<n)-2)
    visit.cache_clear()
    return result

def build():
    rng = random.Random(4072026)
    rows = []
    for n in (8,10,12):
        for index in range(32):
            while True:
                stops = []
                while len(stops)<n:
                    x,y = rng.randrange(3,98),rng.randrange(3,98)
                    if all(abs(x-a)+abs(y-b)>=8 for a,b in stops):
                        stops.append([x,y])
                route = list(range(n))
                base,ref = length(stops,route),optimum(stops)
                if base*10 >= 13*ref:
                    break
            rows.append(dict(id=f"so-{n:02}-{index+1:02}",stops=stops,starter_route=route,
                             starter_distance=base,optimal_distance=ref,stop_count=n))
    return rows

def score(row, route):
    d = length(row["stops"],route)
    a,b = row["starter_distance"],row["optimal_distance"]
    if d<b:
        raise ArithmeticError("Reference mismatch")
    return max(0,1000*(a-d)//(a-b))

if __name__ == "__main__":
    if sys.argv[1:]==["--build"]:
        source.write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in build()),encoding="utf8",newline="\n")
    rows=[json.loads(s) for s in source.read_text().splitlines()]
    assert len(rows)==len({x["id"] for x in rows})==len({tuple(map(tuple,x['stops'])) for x in rows})==96
    if sys.argv[1:] in ([],["--build"],["--check"]):
        for r in rows:
            assert length(r["stops"],r["starter_route"])==r["starter_distance"]
            assert optimum(r["stops"])==r["optimal_distance"] and score(r,r["starter_route"])==0
        print("96 independent exact route checks passed")
    else:
        answers=json.loads(Path(sys.argv[1]).read_text())
        if type(answers) is not dict or set(answers)-{r["id"] for r in rows}:
            raise ValueError("Expected an object keyed by recognised case ID")
        points=[];valid=0
        for r in rows:
            try:
                points.append(score(r,answers.get(r["id"])))
                valid+=1
            except ValueError:
                points.append(0)
        print(json.dumps(dict(valid=valid,cases=len(rows),mean=sum(points)/len(rows),perfect=points.count(1000))))
