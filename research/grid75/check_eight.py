"""Reproduce a local lower bound for Solve Overnight's 75 x 75 grid, offline.
Run with Python 3.10+ using python check_eight.py. No packages required.

Source: https://solveovernight.org/api/v1/mission, 21 Dec 2026.
The 148 cells are the translated 74 x 74 construction from
https://wwwhomes.uni-bielefeld.de/achim/no3in/download/configurations/n74_rot4.few
(first layout, shifted up and right one cell). The two campaign additions
(34, 0) and (0, 41) can be kept or moved freely in this argument.

Any 150-point solution has precisely two cells in every row and column,
because three would already be a conflict. In particular, it selects two
in row zero and two in column zero, with consistent use of the origin.
For each of those boundary cells, list every pair of original points
collinear with it. At least one point of each pair must be absent from the
solution. Eight disjoint pairs therefore force eight distinct omissions.

The certificate is regenerated from the coordinates. A greedy matching
is sufficient. Its size is a lower bound, with no claim of tightness.
This does not prove that the full 75 x 75 problem is impossible.
"""
from itertools import combinations

CELLS = [
    101, 121, 195, 205, 248, 266, 316, 370, 379, 394, 481, 501, 562, 572,
    641, 651, 695, 731, 762, 804, 863, 870, 933, 965, 997, 1001, 1065, 1078,
    1177, 1186, 1243, 1271, 1292, 1333, 1390, 1404, 1434, 1495, 1502, 1566, 1585, 1593,
    1696, 1712, 1740, 1797, 1806, 1808, 1902, 1906, 2012, 2024, 2060, 2075, 2107, 2161,
    2176, 2197, 2252, 2261, 2375, 2394, 2416, 2439, 2511, 2538, 2553, 2558, 2643, 2673,
    2732, 2742, 2786, 2843, 2857, 2914, 2958, 2968, 3027, 3057, 3142, 3147, 3162, 3189,
    3261, 3284, 3306, 3325, 3439, 3448, 3503, 3524, 3539, 3593, 3625, 3640, 3676, 3688,
    3794, 3798, 3892, 3894, 3903, 3960, 3988, 4004, 4107, 4115, 4134, 4198, 4205, 4266,
    4296, 4310, 4367, 4408, 4429, 4457, 4514, 4523, 4622, 4635, 4699, 4703, 4735, 4767,
    4830, 4837, 4896, 4938, 4969, 5005, 5049, 5059, 5128, 5138, 5199, 5219, 5306, 5321,
    5330, 5384, 5434, 5452, 5495, 5505, 5579, 5599,
]
core = [(i % 75, i // 75) for i in CELLS]
def require(ok):
    if not ok:
        raise ValueError("Certificate failed")
require(len(set(core)) == len(core) == 148)
require(all(1 <= a <= 74 and 1 <= b <= 74 for a,b in core))

def collinear(p,q,z):
    a,b = p
    c,d = q
    x,y = z
    return (a-x)*(d-y) == (b-y)*(c-x)
require(not any(collinear(p,q,z) for p,q,z in combinations(core,3)))

def obligations(z):
    return [(i,j) for i,j in combinations(range(148),2) if collinear(core[i],core[j],z)]

def matching(edges):
    used=set()
    for i,j in edges:
        if i not in used and j not in used:
            used.update((i,j))
    return len(used)//2

def bound(a,b):
    # Each order produces a valid matching, even if some edges occur twice.
    return max(matching(a+b), matching(b+a), matching(a[::-1]+b[::-1]), matching(b[::-1]+a[::-1]))

def boundary(horizontal):
    constraints = [obligations((x,0) if horizontal else (0,x)) for x in range(75)]
    groups={False:[],True:[]}
    for i,j in combinations(range(75),2):
        a,b=constraints[i],constraints[j]
        groups[i==0].append((bound(a,b),a+b))
    return groups

row,col=boundary(True),boundary(False)
total=direct=0
for corner in (False,True):
    for nr,r in row[corner]:
        for nc,c in col[corner]:
            total+=1
            # A matching on just one boundary also certifies every joint
            # choice containing it, so we can skip the other boundary.
            if nr >= 8 or nc >= 8:
                continue
            direct+=1
            require(bound(r,c)>=8)
require(total == (74*73//2)**2 + 74**2)
print(f"Checked {total:,} compatible boundary choices, including {direct:,} joint checks.")
print("Any perfect 150-point grid must omit at least 8 of these 148 original cells.")
