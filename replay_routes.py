"""Run python replay_routes.py routes.json [race-receipt.json]. Standard library only."""
from functools import lru_cache
from itertools import combinations, permutations
from collections import Counter
from pathlib import Path
import json, sys

def check(condition):
    if not condition:
        raise ValueError("Data or receipt does not match the calculation")

def replay(task, entry):
    stops = task["stops"]
    n = len(stops)
    def distance(i, j):
        return sum(abs(x-y) for x,y in zip(stops[i],stops[j]))
    def length(order):
        check(all(type(x) is int for x in order) and sorted(order)==list(range(n)))
        return sum(distance(order[i-1],x) for i,x in enumerate(order))
    @lru_cache(None)
    def solve(i, rest):
        if not rest:
            return distance(i,0)
        return min(distance(i,j)+solve(j,rest-{j}) for j in rest)
    optimum = solve(0,frozenset(range(1,n)))
    route = task["route"]
    start = length(route)
    swaps = []
    for i,j in combinations(range(n),2):
        r = route[:]
        r[i],r[j] = r[j],r[i]
        swaps.append(length(r))
    check([start,min(swaps),optimum,sum(x<start for x in swaps),len(swaps)] ==
          [task[k] for k in ('starter','bestSwap','optimal','improvingSwaps','swaps')])
    if n == 8:
        counts=Counter(length((0,)+p) for p in permutations(range(1,n)) if p[0]<p[-1])
        check(counts=={int(k):v for k,v in task['histogram'].items()})
        print(sum(counts.values()),'distinct round trips,',counts[optimum],'optimal')
    print(task['id'], 'start',start, 'best swap',min(swaps), 'exact',optimum)
    if entry:
        actual=length(entry['route'])
        check(actual==entry['distance'] and task['id']==entry['challenge'])
        return max(0,1000*(start-actual)//(start-optimum))
    return 0

data=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
receipt=json.loads(Path(sys.argv[2]).read_text(encoding='utf-8')) if len(sys.argv)>2 else None
if receipt:
    check(len(receipt['routes'])==len(data['events'])==3 and receipt['edition']==data['edition'])
replay(data['practice'],None)
total=sum(replay(t, receipt['routes'][i] if receipt else None) for i,t in enumerate(data['events']))
if receipt:
    check(total==receipt['points'])
    print("Verified",total,"points. Agent identity and runtime cannot be checked offline.")
