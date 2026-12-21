"""Recompute Solve Overnight results. Python 3.10+, standard library, no network."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import comb, gcd, isqrt
import json
import re
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path


def verify(data):
    submission = data.get("submission", data)
    if submission.get("challenge") != "circles":
        raise ValueError("Expected a circles submission")
    src = submission["candidate"]
    if type(src) is not list or len(src) != 26 or any(type(row) is not list or len(row) != 3 for row in src):
        raise ValueError("Expected exactly 26 [x, y, radius] rows")
    kind = type(src[0][0])
    if kind not in (int, str) or any(type(v) is not kind for row in src for v in row):
        raise ValueError("Mixed or invalid coordinate types")
    if kind is str and any(not re.fullmatch(r"0(?:\.[0-9]{1,60})?|1(?:\.0{1,60})?", v)
                           for row in src for v in row):
        raise ValueError("Expected unit decimals with up to 60 fractional places")
    scale = 1 if kind is str else 1_000_000
    points = [(Fraction(x)/scale, Fraction(y)/scale, Fraction(r)/scale) for x,y,r in src]
    for i, (x, y, r) in enumerate(points):
        if not 0 < r <= min(x, 1-x, y, 1-y):
            raise ValueError(f"Circle {i+1} falls outside the square or has invalid radius")
    for (i,(x,y,r)), (j,(u,v,s)) in combinations(enumerate(points), 2):
        if (x-u)**2 + (y-v)**2 < (r+s)**2:
            raise ValueError(f"Circles {i+1} and {j+1} overlap")
    total = sum(r for x,y,r in points)
    for field in ("unitScore","score"):
        if field in data:
            value = data[field]
            if type(value) not in (int,str) or not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,60})?",str(value)):
                raise ValueError("Malformed score")
    if "unitScore" in data and Fraction(data["unitScore"]) != total:
        raise ValueError("Reported score differs from the exact sum")
    if "score" in data and Fraction(data["score"]) != total*1_000_000:
        raise ValueError("Reported score differs from scaled radius sum")
    digits = str(int(total*10**60)).zfill(61)
    return (digits[:-60]+"."+digits[-60:]).rstrip("0").rstrip(".")


def require(ok, reason="The recorded value differs from the calculation"):
    if not ok:
        raise ValueError(reason)


def same(claim, actual):
    require(type(claim) is type(actual) and claim == actual)


def integers(row, n, size, distinct=False):
    require(type(row) is list and len(row) == n and
            all(type(i) is int and 0 <= i < size for i in row) and
            (not distinct or len(set(row)) == n), "Invalid length, index or repetition")


def fingerprint(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def circle_audit(rows, i):
    if type(rows[i][0]) is int:
        x, y, _ = rows[i]
        def clearance(u, v):
            walls = min(u, v, 1000000-u, 1000000-v)
            return min(walls, min(isqrt((u-a)**2+(v-b)**2)-c
                                  for j, (a,b,c) in enumerate(rows) if j != i))
        return max(clearance(x+1000*u, y+1000*v)
                   for u in range(-10,11) for v in range(-10,11))
    points = [tuple(map(Fraction, row)) for row in rows]
    x, y, r = points[i]
    threshold = r + Fraction(1, 10**12)
    return (sum(w <= threshold for w in [x, y, 1-x, 1-y]) +
            sum((x-a)**2 + (y-b)**2 <= (threshold+c)**2
                for j,(a,b,c) in enumerate(points) if j != i))


def covering(name, rows, i):
    if name == 'trios':
        v,k,t,limit = 19,6,3,120
    else:
        v,k,t = map(int, name.split('-')[1:])
        require(2 <= t <= 3 and t <= k <= v <= 100, "Invalid covering parameters")
        limit = comb(v,t)
    require(0 < len(rows) <= limit, "Unexpected number of blocks")
    seen, hits = set(), Counter()
    for row in rows:
        integers(row,k,v+1,True)
        key = tuple(sorted(row))
        require(0 not in key and key not in seen, "Invalid or repeated block")
        seen.add(key)
        hits.update(combinations(key,t))
    require(len(hits) == comb(v,t), "Incomplete cover")
    if i is not None:
        return sum(hits[x] == 1 for x in combinations(sorted(rows[i]),t))
    return len(rows)


def aligned(a,b,c):
    return all((b[i]-a[i])*(c[j]-a[j]) == (b[j]-a[j])*(c[i]-a[i])
               for i,j in combinations(range(len(a)),2))


def cube(rows,i):
    require(1 <= len(rows) <= 162)
    for row in rows:
        integers(row,3,9)
    require(len(set(map(tuple,rows))) == len(rows), "Repeated light")
    require(not any(aligned(*triple) for triple in combinations(rows,3)), "Three lights line up")
    if i is not None:
        point = [i//81, (i//9)%9, i%9]
        require(point not in rows, "Occupied site")
        return sum(aligned(point,b,c) for b,c in combinations(rows,2))
    return len(rows)


def distance(a,b):
    return sum(abs(x-y) for x,y in zip(a,b))


def squared(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def evaluate(f, v, d):
    """Each family has fixed numerical inputs. No executable expressions in the data."""
    if f == 'loop':
        return sum(distance(d['stops'][v[j-1]],d['stops'][x]) for j,x in enumerate(v))
    if f in ('latency','freight'):
        cost = elapsed = 0
        stop = d['depot']
        weight = 10 + sum(d.get('mass',[]))
        for j in v:
            leg = distance(stop,d['stops'][j])
            stop = d['stops'][j]
            elapsed += leg
            if f == 'freight':
                cost += weight*leg
                weight -= d['mass'][j]
            else:
                cost += elapsed*d['priority'][j]
        return cost + (10*distance(stop,d['depot']) if f == 'freight' else 0)
    if f == 'ferry':
        return max(squared(d['islands'][x],d['islands'][y]) for x,y in zip(v,v[1:]))
    if f == 'press':
        elapsed = cost = 0
        for x in v:
            elapsed += d['duration'][x]
            cost += d['weight'][x]*max(0,elapsed-d['due'][x])
        return cost
    if f == 'line':
        ready = [0]*3
        for x in v:
            elapsed = 0
            for j,t in enumerate(d['minutes'][x]):
                elapsed = ready[j] = max(ready[j],elapsed)+t
        return ready[-1]
    if f in ('balance','workers','districts'):
        n = d.get('teams') or d.get('zones') or len(d['runtime'][0])
        load = [0]*n
        for j,x in enumerate(v):
            load[x] += d['runtime'][j][x] if f == 'workers' else d['minutes' if f == 'balance' else 'demand'][j]
        if f == 'districts':
            return 10*(max(load)-min(load)) + sum(w for x,y,w in d['links'] if v[x] != v[y])
        return max(load)
    if f == 'paint':
        colours = [0]+[d['colours'][x] for x in v]
        return sum(d['flush'][a][b] for a,b in zip(colours,colours[1:]))
    if f in ('bandwidth','crossing','cache','memory'):
        pos = {x:j for j,x in enumerate(v)}
        if f == 'bandwidth':
            return max(abs(pos[a]-pos[b]) for a,b in d['links'])
        if f == 'crossing':
            return sum((a-c)*(pos[b]-pos[e]) < 0 for (a,b),(c,e) in combinations(d['wires'],2))
        if f == 'cache':
            return sum(len({pos[x]//d['pageSize'] for x in query}) for query in d['queries'])
        return max(sum(w for a,b,w in d['buffers'] if (pos[a]<=j) != (pos[b]<=j)) for j in range(len(v)))
    if f == 'cut':
        return sum(w for a,b,w in d['edges'] if v[a] != v[b])
    if f == 'exchange':
        return sum(w*distance(d['sites'][v[a]],d['sites'][v[b]]) for a,b,w in d['traffic'])
    if f == 'charge':
        supply = cost = 0
        for j,need in enumerate(d['demand']):
            fill = min(6,d['capacity']-supply) if j in v else 0
            cost += d['price'][j]*max(fill,need-supply)
            supply = max(0,supply+fill-need)
        return cost
    if f == 'peak':
        load = d['base'].copy()
        for j,x in enumerate(v):
            for h in range(d['duration'][j]):
                load[d['start'][j]+x+h] += d['draw'][j]
        return max(load)
    if f == 'solar':
        return sum(max(0,x-sum(d['output'][j][h] for j in v)) for h,x in enumerate(d['demand']))
    if f == 'wind':
        return sum(d['output'][j] for j in v) - sum(w for a,b,w in d['loss'] if a in v and b in v)
    if f == 'refuge':
        tally = Counter(x for j in v for x in d['species'][j])
        return sum((3 if n == 1 else 4)*d['weight'][x] for x,n in tally.items())
    if f == 'corridor':
        w = d['width']
        return sum(d['quality'][j]+d['bonus']*((j-w in v)+int(j%w>0 and j-1 in v)) for j in v)
    if f == 'wetland':
        water,delta = 16,0
        for j,x in enumerate(d['target']):
            water = min(32,max(0,water+d['rain'][j]-d['drain'][j]+9*(j in v)))
            delta += abs(water-x)
        return delta
    if f == 'shade':
        lit = set()
        for j in v:
            a,b = d['shadows'][j]
            lit.update(range(a,b+1))
        return sum(d['footfall'][j] for j in lit)
    if f in ('libraries','depots'):
        sites = d['sites' if f == 'libraries' else 'villages']
        ds = [min(distance(p,sites[j]) for j in v) for p in sites]
        return max(ds) if f == 'depots' else sum(a*b for a,b in zip(ds,d['residents']))
    if f == 'council':
        return min(map(sum,zip(*(d['benefit'][i] for i in v))))
    if f == 'colours':
        return min(squared(d['rgb'][a],d['rgb'][b]) for a,b in combinations(v,2))
    if f == 'mosaic':
        w = d['width']
        tiles = [d['tiles'][x] for x in v]
        return sum((abs(tile[3]-tiles[j-1][1]) if j%w else 0) +
                   (abs(tile[0]-tiles[j-w][2]) if j>=w else 0) for j,tile in enumerate(tiles))
    if f == 'frequencies':
        return sum(w*{0:3,1:1}.get(abs(v[a]-v[b]),0) for a,b,w in d['links'])
    if f == 'shelves':
        cost = height = used = 0
        for x in v:
            w,h = d['books'][x]
            if used+w > d['width']:
                cost,used,height = cost+height,0,0
            used += w
            height = max(height,h)
        return cost+height
    if f == 'queens':
        return sum(d['costs'][j][x] for j,x in enumerate(v)) + 1000*sum(
            abs(v[i]-v[j]) == j-i for i,j in combinations(range(len(v)),2))
    if f in ('planes','linefree'):
        return sum(aligned(*triple) for triple in combinations([divmod(x,d['side']) for x in v],3))
    if f == 'corners':
        rows = [set() for _ in range(d['side'])]
        for z in v:
            r,c = divmod(z,d['side'])
            rows[r].add(c)
        return sum(comb(len(a & b),2) for a,b in combinations(rows,2))
    if f == 'rhythm':
        return len({abs(x-y) for x,y in combinations(v,2)})
    if f == 'strings':
        words = [d['fragments'][i] for i in v]
        return 7*len(v)-sum(max(j for j in range(8) if a.endswith(b[:j])) for a,b in zip(words,words[1:]))
    if f == 'peace':
        n = d['side']
        counts = [0,0]
        for y in range(n):
            for x in range(n):
                if v[y] == v[n+x] == v[2*n+x+y] == v[5*n-2+x-y]:
                    counts[v[y]] += 1
        return min(counts)
    if f == 'triangle':
        pts = list(zip(v[::2],v[1::2]))
        return min(area(*t) for t in combinations(pts,3))
    raise ValueError("Unknown problem family")


def area(a,b,c):
    return abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))


def benchmark(doc, name, rows, index):
    data = doc["data"]
    count,size,kind,goal,digest = CASES[name]
    require(fingerprint(data)==digest, "Benchmark inputs differ from the reference dataset")
    require(len(rows) == 1)
    v = rows[0]
    integers(v,count,size,kind!='assign')
    f = name.rsplit('-',1)[0]
    if index is None:
        return evaluate(f,v,data)
    require(index < (count//2 if f=='triangle' else count), "Unknown audit position")
    if f == 'linefree':
        pts = [divmod(z,data['side']) for z in v]
        p = pts.pop(index)
        return sum(aligned(p,x,y) for x,y in combinations(pts,2))
    base = evaluate(f,v,data)
    if f == 'triangle':
        pts = list(zip(v[::2],v[1::2]))
        p = pts.pop(index)
        return sum(area(p,x,y)==base for x,y in combinations(pts,2))
    better = 0
    for j in range(size):
        w = v.copy()
        if kind == 'order':
            w[j],w[index] = w[index],w[j]
        elif kind == 'set' and j in v:
            continue
        else:
            w[index] = j
        trial = evaluate(f,w,data)
        better += trial > base if goal == 'max' else trial < base
    return better


def maths(doc):
    sub = doc['submission']
    name,rows = sub['challenge'],sub['candidate']
    require(type(rows) is list and doc.get('challenge',name)==name, "Challenge mismatch")
    audit = doc.get('kind') == 'audit' or str(doc.get('id','')).startswith('audit-')
    require(audit == ('answer' in doc) and audit == ('index' in doc), "Incomplete audit")
    i = doc['index'] if audit else None
    if audit:
        require(type(i) is int and 0<=i<(729 if name=='sightlines' else 10000 if name in CASES else len(rows)), "Invalid audit index")
    if name == 'circles':
        total = verify(doc)
        if not audit:
            require('unitScore' in doc or 'score' in doc, "Missing sum")
            return '26 circles, 325 pairs, all boundary checks passed\nExact sum of radii = '+total
        value = circle_audit(rows,i)
    elif name == 'sightlines':
        value = cube(rows,i)
    elif name == 'trios' or re.fullmatch(r'cover-\d+-\d+-[23]',name):
        value = covering(name,rows,i)
    else:
        require(name in CASES, "Unsupported challenge")
        value = benchmark(doc,name,rows,i)
    same(doc['answer' if audit else 'score'],value)
    return name + (' · Audit answer = ' if audit else ' · Score = ') + str(value)


def route_bound(matrix, league):
    n = len(matrix)
    if not league:
        @lru_cache(None)
        def tour(origin, todo):
            if not todo:
                return matrix[origin][0]
            return min(matrix[origin][x]+tour(x,todo-{x}) for x in todo)
        return tour(0,frozenset(range(1,n)))
    # Kruskal spanning tree plus the two cheapest edges incident to the removed vertex.
    edges = sorted((matrix[a][b],a,b) for a,b in combinations(range(n),2))
    def one_tree(skip):
        groups = list(range(n))
        def root(j):
            while j != groups[j]:
                j = groups[j]
            return j
        cost = sum(sorted(matrix[skip][j] for j in range(n) if j!=skip)[:2])
        for w,a,b in edges:
            if skip in (a,b):
                continue
            x,y = root(a),root(b)
            if x != y:
                groups[x] = y
                cost += w
        return cost
    return max(map(one_tree,range(n)))


def race(doc,track):
    league = track == 'league'
    olympics = track == 'olympics'
    maps,entries = doc['maps'],doc['routes']
    require(len(maps)==len(entries)==3, "Three maps required")
    if not olympics:
        require(len(doc['distances'])==3)
    points = 0
    for j,m in enumerate(maps):
        stops = m['stops']
        n = len(stops)
        require(3 <= n <= (80 if league else 14), "Unexpected route size")
        for p in stops:
            integers(p,2,100)
        require(len(set(map(tuple,stops))) == n)
        def metric(a,b):
            return 1+isqrt(squared(a,b)-1) if league and a!=b else distance(a,b)
        matrix = [[metric(a,b) for b in stops] for a in stops]
        def length(order):
            integers(order,n,n,True)
            return sum(matrix[order[i-1]][x] for i,x in enumerate(order))
        entry = entries[j]
        if olympics:
            same(entry['challenge'],m['id'])
        length_done = length(entry['route'] if olympics else entry)
        same(entry['distance'] if olympics else doc['distances'][j],length_done)
        start = length(m['route'])
        same(m['starter'],start)
        bound = route_bound(matrix,league)
        same(m['lower' if league else 'optimal'],bound)
        require(start>bound and length_done>=bound)
        points += max(0,1000*(start-length_done)//(start-bound))
    same(doc['points'],points)
    return f"Three routes checked · {points} / 3000 points"


VERSION = "grid75-k12-v1"

CORES = [(4979, '5552f26d0771c2ee17950547ff157e8c9f26e0341550c236dc84791b4abe705a'), (4957, '7e545fa608f17ae28ce1b4817a454668b9e6c6720a3909756585dbb974630e7b'), (5122, 'c654a6c874e7a1ca0dbcea7d5f9d0e2d5ce103ffa5066603f07c246541f537c1'), (5035, '9f2924ab4f05f5f0947b10c43952ce9977e4e121150697125b7fbd5e75a73ddb')]

def certificate(task):
    cells = task["core"]
    if (task["version"]!=VERSION or task["limit"]!=12 or task["goal"]!=3 or
        len(cells)!=148 or len(set(cells))!=148 or any(type(z)!=int or z<0 or z>=5625 for z in cells)):
        raise ValueError("Unknown packet")
    # Build the set of old pairs blocking each unoccupied position.
    blocked = [[] for _ in range(5625)]
    occupied=set(cells)
    for i,j in combinations(range(148),2):
        x,y=cells[i]%75,cells[i]//75
        dx,dy=cells[j]%75-x,cells[j]//75-y
        g=gcd(dx,dy)
        for sign in (1,-1):
            u,v=sign*dx//g,sign*dy//g
            a,b=x+u,y+v
            while 0<=a<75 and 0<=b<75:
                z=75*b+a
                if z not in occupied:
                    blocked[z].append((i,j))
                a+=u;b+=v
    order=sorted((len(e),z) for z,e in enumerate(blocked) if z not in occupied and len(e)<=12)
    index=task["index"]
    n,cell=order[index]
    pivot=blocked[cell]
    if cell!=task["pivot"] or (1<<n)!=task["branches"] or len(set(sum(pivot,())))!=2*n:
        raise ValueError("Geometry mismatch")
    # A mask chooses one original endpoint to discard for each pivot blocker.
    # Integers as bitsets let us evaluate all masks simultaneously.
    size=1<<n
    allbits=(1<<size)-1
    lose=[0]*148
    for bit,(x,y) in enumerate(pivot):
        step=1<<bit
        zero=allbits//((1<<step)+1)
        lose[x]=zero;lose[y]=allbits^zero
    planes=[]
    for j,(degree,z) in enumerate(order[index+1:]):
        need=degree-(12-n)
        if need<=0:
            flags=allbits
        else:
            hit=[lose[x]|lose[y] for x,y in blocked[z] if lose[x] or lose[y]]
            if len(hit)<need:continue
            at_least=[allbits]+[0]*need
            for bits in hit:
                for k in range(need,0,-1):
                    at_least[k]|=at_least[k-1]&bits
            flags=at_least[-1]
        # Add one to the count for every mask that could admit this later cell.
        bit=0
        while flags:
            if len(planes)<=bit:planes.append(0)
            carry=planes[bit]&flags
            planes[bit]^=flags
            flags=carry;bit+=1
    count=[sum(((v>>k)&1)<<i for i,v in enumerate(planes)) for k in range(size)]
    payload=",".join(map(str,[VERSION,task["id"],cell,*count]))
    return dict(proof=sha256(payload.encode("ascii")).hexdigest(),pending=sum(v>=10 for v in count),
                peak=max(count),witness=count.index(max(count)))


def network(doc):
    packet = doc['input']
    number = packet['id']
    total = sum(n for n,_ in CORES)
    require(type(number) is int and 1<=number<=total)
    index = ((number-1)*7919 + 1150) % total
    for root,(n,digest) in enumerate(CORES):
        if index < n:
            break
        index -= n
    require(fingerprint(packet['core'])==digest, "Grid core mismatch")
    same(packet['root'],root)
    same(packet['index'],index)
    result = certificate(packet)
    for field,value in dict(packet=number,core=root+1,pivot=packet['pivot'],checked=packet['branches'],
            open=result['pending'],eliminated=packet['branches']-result['pending'],
            proof=result['proof'],peak=result['peak'],witness=result['witness']).items():
        same(doc[field],value)
    return f"Packet {number} · {doc['eliminated']} of {doc['checked']} excluded on first pass\nSHA-256 = {result['proof']}"


def replay(doc):
    require(type(doc) is dict)
    track = doc.get('track','math')
    if 'format' in doc:
        require('track' in doc)
        if track == 'math':
            require(doc['kind'] in ('audit','solution') and doc['challenge']==doc['submission']['challenge'])
            if doc['kind']=='solution' and doc['challenge']=='circles':
                require('score' in doc and 'unitScore' in doc, 'Missing circle score')
        same(doc['format'],'solve-overnight/1')
        require(re.fullmatch(r'(?:audit-)?[0-9a-f]{32}',doc['id']), "Invalid receipt ID")
        same(doc['id'].startswith('audit-'),doc.get('kind')=='audit')
    if track == 'math':
        return maths(doc)
    if track in ('olympics','world-cup','league'):
        return race(doc,track)
    if track == 'network':
        return network(doc)
    raise ValueError("Unsupported receipt format")


def unique(pairs):
    result = dict(pairs)
    require(len(pairs)==len(result), "Duplicate JSON field")
    return result


def main():
    if len(sys.argv)>2:
        raise SystemExit("Usage: python verify.py receipt.json")
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'examples'/'circles.json'
    try:
        require(path.stat().st_size<=8_000_000, 'Input exceeds 8 MB')
        doc = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)
        result = replay(doc)
    except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError, RecursionError, AttributeError) as err:
        raise SystemExit("Check failed. "+ascii(str(err))[:180]) from None
    if hasattr(sys.stdout,'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')
    print("PASS ·",result)
    print("Checks the submitted maths only. Identity, timing and record claims are outside this check.")


# Public input catalogue. Each record pins the dimensions, scoring direction and SHA-256
# of compact JSON with sorted keys. It contains no submitted answers or executable code.
CASES = {
    'balance-01': (8, 3, 'assign', 'min', '92b6545a03f4c29247a75aef94605b92eb9b22df7b292dabc1613e23cf8b975c'),
    'balance-02': (10, 3, 'assign', 'min', '05e3fbb5ed20dfbbbc985454110bb8ac5d02fd4b5fe904e610af6e91e8965052'),
    'balance-03': (12, 3, 'assign', 'min', 'e7d24e4d388387db81af1fbd3296063f5d349e86b5eebbd589a5f9e7a215e4f3'),
    'balance-04': (14, 3, 'assign', 'min', 'c1f072bf8d29835e3a50523cd8982e7c858fee853aee137fef97871d1f5ed999'),
    'balance-05': (16, 4, 'assign', 'min', '64eb0ec86fb0da5245e0401f9ee7a3b82cdb8ede5fe497c7d557e9463984d18d'),
    'balance-06': (18, 4, 'assign', 'min', '1cc2e87727c2ee351bc1bfefef4eeeae96b4472319bd374e5ae06f70daed5f13'),
    'balance-07': (20, 4, 'assign', 'min', 'e4bff33cf9557da430655cb1f3e3d84ef133555d8aa5e894108fc2ea238f451a'),
    'balance-08': (22, 4, 'assign', 'min', 'd2a8efca9bf61d70ec9c183b5d0195be6c05d9b33b0071b03e58b2377fae227d'),
    'balance-09': (24, 5, 'assign', 'min', '00cf3c2752dd553ef0af11d19d7175d963792c1c77c8bda045c4d83510dc2aa2'),
    'balance-10': (26, 5, 'assign', 'min', '9bcd3b5453473618538b6f8bbeca806d3757686955a9d46b205eafbee10c1e7b'),
    'balance-11': (28, 5, 'assign', 'min', '8443ed7b203cd3c9ba84ec2cb50c0bbca7b4ef469a6735d74df58e679c45dd28'),
    'balance-12': (30, 5, 'assign', 'min', 'e34fd8c1f11c60e193c0c0c9ff0033adde66bdac1319129664989b6393df52eb'),
    'balance-13': (32, 6, 'assign', 'min', 'a89bf2853359161e42096fbf308abad303139af24adc94e125b5ce3792d3819b'),
    'balance-14': (34, 6, 'assign', 'min', '4b857758749a452045ceb3e55c8f6d64ad2caace1255c88e4ccc1d6ae4cb42cf'),
    'balance-15': (36, 6, 'assign', 'min', 'cacaf4ccf8ae5c156caa1affc66acadaafc0f60ccf0209622f83b7b5c1e27073'),
    'balance-16': (38, 6, 'assign', 'min', '5b49153b241218a57d296255f1c9ba751dadd4023e2825dfe31d3fc2d7d0607c'),
    'bandwidth-01': (8, 8, 'order', 'min', 'fad101633aa011b443e32d6d777d71934d9fbae5b124e0e352873c4dc135e3a2'),
    'bandwidth-02': (10, 10, 'order', 'min', 'ba3af32f882f76a40606854dbd4a6763667c898b56f4cbd9fa17634007eeb308'),
    'bandwidth-03': (12, 12, 'order', 'min', '8335736374091b47db5454fc8d6639c21ffdbbf82a885e10770c30984e6d54ea'),
    'bandwidth-04': (14, 14, 'order', 'min', '2fbb0d59aaea338ee17a1c6b4f678656786371c16857a867d7d53b5a1d5272a2'),
    'bandwidth-05': (16, 16, 'order', 'min', '728f3fbb920a1ccad662dd7cf0e6a6d9af95f84b315e93b83abc7fec7489c83e'),
    'bandwidth-06': (18, 18, 'order', 'min', '5016dc978a984ade462240ab82051ef7c28ded998a3a29675ad9fc7ce1d9b150'),
    'bandwidth-07': (20, 20, 'order', 'min', 'a92795760e590824ba6579370b251a2ecf9586388a0231805d15a22fb514d890'),
    'bandwidth-08': (22, 22, 'order', 'min', 'c94b5e88b13621392d8067f61d7ecc1e89c1a42022ad2db8358260de72682e36'),
    'bandwidth-09': (24, 24, 'order', 'min', 'ef2a2ad649862e7751ffa9da7cd59421fce3c2045d8c152cdcfd780f875696aa'),
    'bandwidth-10': (26, 26, 'order', 'min', 'b35c4e5c7e86daa039cd680ecec8cee2ebf0cf1aa15a6748ea8bb382bf532618'),
    'bandwidth-11': (28, 28, 'order', 'min', '467dc1b2c872978e0448d95af0aeac55ce46bc0144626439e5c56af084d41ebd'),
    'bandwidth-12': (30, 30, 'order', 'min', '63a3e85ae82edf1240e3c2bc578c93e0f81dd7c655a759befbebd2177068e869'),
    'bandwidth-13': (32, 32, 'order', 'min', '46f7c31b9ffa241bf996bf068f4529b7b03a8b612fdb5b4f62539f98dbf5c2ab'),
    'bandwidth-14': (34, 34, 'order', 'min', 'fa65d5c9de1c00262ca6137b3e6c3dd6c4592d1c2ce5ba878b7c2154efec44b4'),
    'bandwidth-15': (36, 36, 'order', 'min', 'ea776c6815fd24f98202579d69702df50c3cc7f3a1f7cd8da31dc84214eb57b0'),
    'bandwidth-16': (38, 38, 'order', 'min', 'bd5b6cc7c6c2d7ac3d16045eb4bb6b1e20536ab29aa0c49f36d16adad3fd43d1'),
    'cache-01': (8, 8, 'order', 'min', 'd39946cbad3fe14d7b4bca8387a073a2cde4922de986b78733dfe8870a8a34ac'),
    'cache-02': (10, 10, 'order', 'min', 'cc02485c93452701e376ea793e78025417f099caa5b9085fd9794fb6a2467206'),
    'cache-03': (12, 12, 'order', 'min', '23c3a565c7e55d1f89479188143f0b7047dcf49aa168bf710307df60d7aa49dc'),
    'cache-04': (14, 14, 'order', 'min', 'e53681bd73ef64ed2a9e53e4a9c1e575dc58a34a380059ad71687cf1b58521b4'),
    'cache-05': (16, 16, 'order', 'min', '905bdb095d1488bf84a127b780008b10ddc26ba0bbf4470850a4e4c694ca5adb'),
    'cache-06': (18, 18, 'order', 'min', 'a3720ea18e5ee11562dbe21d1bfdccf1f16ed6297d82ff0e306992531730c140'),
    'cache-07': (20, 20, 'order', 'min', '8148af0c4f4a48334fe9cbeb116df5c67e80c3cfb2bb3418c8ddc96702c91ca4'),
    'cache-08': (22, 22, 'order', 'min', 'ec792a72e95dd133a7baa25fedd5b7d263af27fac384f811868a60849eee5ef3'),
    'cache-09': (24, 24, 'order', 'min', 'cf4e47501678334a24889a64eec53ac16204c78a067dc089fbd9bc1e1935c5be'),
    'cache-10': (26, 26, 'order', 'min', '1ce425355cb900b9986e0f828be44e86e17a046a7f890aa9625c628703b3a2f8'),
    'cache-11': (28, 28, 'order', 'min', '056db59c1e88bb8eef793add2021ce97ecc12b9d2ef20490ec60a27292c3f869'),
    'cache-12': (30, 30, 'order', 'min', '5578da5e1321b14431c4ad7edd8e2d5d9379c8aca60e593bdb4729a73a1e3061'),
    'cache-13': (32, 32, 'order', 'min', 'dbba0442005ef4c3a149698fdd5cc17e99793b71f67a02bf50ccfe383ecc2983'),
    'cache-14': (34, 34, 'order', 'min', '49bf415cf3bbf2306850d64228a39097246e6ed7e835e5c038fab67d6ee5f80f'),
    'cache-15': (36, 36, 'order', 'min', 'db47fe0e2a9abd7d41f47c57bb3de669be322c3e2658798a782a975193229850'),
    'cache-16': (38, 38, 'order', 'min', '95fbf7bbda6bfad9c1e08880147be26bd44cc81e9de6bd7547f9d864afcc23a6'),
    'charge-01': (3, 8, 'set', 'min', 'd1fa57dd5bc9507ca329a3bc3936926f3bc58a3c623bc115a96d8517acb12dc0'),
    'charge-02': (3, 10, 'set', 'min', '740c1287675106323199b402399eb31e0b27fb922da6504801dc7b84cc3f23d2'),
    'charge-03': (3, 12, 'set', 'min', '9fdbdcc831a39ccf7391a4328137c3c7e03dcb2af2466a10c30f4791b55e105f'),
    'charge-04': (4, 14, 'set', 'min', '996f6342206c81174aca2f0cf1c5819387eb934bb787dbc46e3324617c5ff43f'),
    'charge-05': (4, 16, 'set', 'min', 'df0a0cc9fcaa927536fc706ce56b7df364b328098a5628ab0638961d14154cc3'),
    'charge-06': (4, 18, 'set', 'min', '795c9dc513cfa7211981a54cd1be47e9069a7e432085aa8fe5422a7ae63611f7'),
    'charge-07': (5, 20, 'set', 'min', '2b37bcb938e8db30b329289e73f0e8d53f8964392a971fb63be5477d8c6b1f8d'),
    'charge-08': (5, 22, 'set', 'min', '03197fb50ecbc7aa971c75c8b699f7dfa4c518f2e1f4823657c12bcb6708ef20'),
    'charge-09': (5, 24, 'set', 'min', '1b25efd9fd992a06017b09f2982e7d69a27f86f2220406871dcd4fd5e9ebc3ec'),
    'charge-10': (6, 26, 'set', 'min', 'a68df6d79c6a974d7739f43e80a0ad6050cad96d9f89f59f7b8cd00e7b03725c'),
    'charge-11': (6, 28, 'set', 'min', '3df794db2894ab8409d8719c8dd0d523fc4548c224e5911647c9242403f82f3c'),
    'charge-12': (6, 30, 'set', 'min', '97e3f86b8391e791414c40466c74eb50213569005d00cefcf2c1033ff0cc536e'),
    'charge-13': (7, 32, 'set', 'min', '6b2d7e022ec355b3ce78e7c02ff9527062bfc4641a9760364ab78ea4a2c6fb60'),
    'charge-14': (7, 34, 'set', 'min', 'a9b86f87889a79bc193c2094f2700307f95fbcae3e5537c293f19118770d443f'),
    'charge-15': (7, 36, 'set', 'min', 'a0a63e7c8c7bcfaa5b742f3950b2f44832a8da2fba5198f82dd590ddf8630c20'),
    'charge-16': (8, 38, 'set', 'min', '72b9f408175d53f0d86a89d156531d2d4c998cc1c32eb8dd5df97c8fbb22369c'),
    'colours-01': (3, 14, 'set', 'max', '21dda7d23a583aada8be1e157212b5160267c6d6287eb73cf70342e48bda15e2'),
    'colours-02': (3, 16, 'set', 'max', 'c0fe491d1f7d848f5fc883574151bf91b7f1c43d3df90092c08930531fcfe70d'),
    'colours-03': (3, 18, 'set', 'max', '324d94e8a351de538801d1eef3917a463607ec72ed752e57e4d970742541341f'),
    'colours-04': (4, 20, 'set', 'max', '13103d899edfa69927cf36535bc7ab7cbbb00ad955a7e8933356081f13d63349'),
    'colours-05': (4, 22, 'set', 'max', '38c95917725f8de8744fc95afb29cb53ec4293490b7500f99ceb319324b38a8c'),
    'colours-06': (4, 24, 'set', 'max', '77456cea0039e725ef4050431298c0f368b9b6bb142e7aef48aa9eb58f5bda74'),
    'colours-07': (5, 26, 'set', 'max', '1cf6904c8bc70757835df9db37bb4cb9234de15b4692079a42258ca53a7e6265'),
    'colours-08': (5, 28, 'set', 'max', '895ac0387c9c88b4e183391200564963ba54496dc9f3d6550ab5e33d01c9fd07'),
    'colours-09': (5, 30, 'set', 'max', 'a855e117c2c28d3e99b02ab501d67684f1db522ab0e754f7325149d797522326'),
    'colours-10': (6, 32, 'set', 'max', '83cf5fe225df1dad2978195023abb5c1ebe57b49f33b55828c9f539e3d9cb14a'),
    'colours-11': (6, 34, 'set', 'max', 'fd98d26f21d84e1f07013c2ea9e7effbb88e0e859b06abe848fd132ba22b3f1d'),
    'colours-12': (6, 36, 'set', 'max', 'b30bde52952a2fa2537b4ecbbf993056ba74207672f47b7894134df47914b289'),
    'colours-13': (7, 38, 'set', 'max', '263255467df081b19eb01102165df1da1db13295a57cacc5792998c576eb957e'),
    'colours-14': (7, 40, 'set', 'max', 'abf4e48aeec1afdd0f2b85c741a12ba448b2d823bdce59a4070a316ad1b8a8a7'),
    'colours-15': (7, 42, 'set', 'max', 'adfce277f2db91b16a8af8ac16cde04dd0d8ccef7c5db1102a5ae14bb5cf342f'),
    'colours-16': (8, 44, 'set', 'max', '7cc2f0420a47920122382b05bd1590e4395fad38e8141732646b21dcd1d12f16'),
    'corners-01': (17, 36, 'set', 'min', 'c66337fac3df6a38feb9ed537af472c21a4fd57aa9ae0d249f3b1002ab09aac7'),
    'corners-02': (22, 49, 'set', 'min', 'effc9adfa30e901b8a8d0eba89fabfb22f3dd1a3f727be5485d063a6069aabbb'),
    'corners-03': (27, 64, 'set', 'min', '9699b2fc7b72bc205a97f1177568ab8c5c7ffb8b2f39da8edb2c5c87b68967a6'),
    'corners-04': (32, 81, 'set', 'min', '3b9300704bd2695c255e2c7f15465422c0e06ce3c86d22f07c482af59b390fbb'),
    'corners-05': (37, 100, 'set', 'min', '606ec1f4b032f9c8d9e84e0587be72bb5010f3c8d4edbe69ec8bbc7c4051be98'),
    'corners-06': (42, 121, 'set', 'min', '02aea77fd3d6d389fdcaad573f00e0b2d5648e92130d47cf2d490f2638d4bd43'),
    'corners-07': (48, 144, 'set', 'min', '8fa4ed6964f3ef2fec1686b4f8a9b2a224f4cfd4d8333f538c50f45bb5367e9c'),
    'corners-08': (54, 169, 'set', 'min', '7fb0f3e1ff59ff8fca0036b8a498c6871a1b3d15414afb6ff909642694bbd4bd'),
    'corners-09': (61, 196, 'set', 'min', '10ba4e2e26f7e7151d9fd046245c3d7de6218cee18e6f99f5877526a986e44cf'),
    'corners-10': (67, 225, 'set', 'min', '7b75da670282af41b17415caddf5409f42e59f33424baad531f9e5d6cd6b3d5d'),
    'corners-11': (74, 256, 'set', 'min', '4a43f45bb8afb7f87e52dc7636453c52505a6db97f2512fdbb8538b8b7191581'),
    'corners-12': (81, 289, 'set', 'min', '7c503fb3f179365aa63a5d2105da4263c66a3bbdfd95fbae39a511f7aacb54cd'),
    'corners-13': (88, 324, 'set', 'min', '46d1d795bf7bd8a77af50f7a2dda834505310fe76cfd938de3fe554f437264d4'),
    'corners-14': (96, 361, 'set', 'min', '82b56a8a8491c006f09d232b78ea9936fc7512a5f5856c5a6a7c5d8080313533'),
    'corners-15': (103, 400, 'set', 'min', '88de22eb88b6c26d7c02170892d29009363057a93bd8c4a2d6c76c7e6b505d54'),
    'corners-16': (111, 441, 'set', 'min', '8cf42d5b2e5a5d64c862b72fcd9f530be5d0dd8eaeee685520cb7481fcde140e'),
    'corridor-01': (6, 20, 'set', 'max', 'ff6b360ab382bd7d50111f97dabbfbc3540f16a2f29f42311925974b80cbfb95'),
    'corridor-02': (6, 24, 'set', 'max', '7cd7ae9aef4d92f88df9295b5a368319a8f8a093d65c6efaed6852e36ef019ae'),
    'corridor-03': (6, 28, 'set', 'max', '20d7ae2eb87d1d8cc44a8cb5645b4da14ab05c2c96c8a50c18e51be44324e4c3'),
    'corridor-04': (7, 32, 'set', 'max', '6879f125aba3ca8c3b4347985f829496a4141c620e0ab1a9a158002a6f3fee33'),
    'corridor-05': (7, 25, 'set', 'max', 'ba7054ac4da11aecc87cc7eefad0c9d5f0600a0bc5b7e90975ca7225d0b6d428'),
    'corridor-06': (7, 30, 'set', 'max', '009f81fc3cd2c120a8e023527015675ed4e15cd1b12d0be2fde82d81c8236852'),
    'corridor-07': (8, 35, 'set', 'max', '03888285e48843a3fe6fbb67e10124f0a77fd9bd131e68aa9306c123006bde57'),
    'corridor-08': (8, 40, 'set', 'max', '4dd956a40ecb70a4b1c5a2113e9245cd0a50d27e2cc59036ca66678d9a31d8e7'),
    'corridor-09': (8, 30, 'set', 'max', '09c4bf831e9de6bdcd99245758ec71581f0003a18a03a7f84cf01831b9919de5'),
    'corridor-10': (9, 36, 'set', 'max', 'b6cc9e75ee4989821a8803302dcf68023c15dd44b1dfdae6ef951f79e28b1f66'),
    'corridor-11': (9, 42, 'set', 'max', 'dd33c20fa7bddaa497bbec3469076bd5a7ff8144d36bd5fc95ac79d6a23dc344'),
    'corridor-12': (9, 48, 'set', 'max', '4eec2d88bc3eeeacf5609a44679f4a40e73941d867f524d1bd0ff15ddf21636b'),
    'corridor-13': (10, 35, 'set', 'max', '4ebfcca187c4a24caf842b1681fc0a242b67c5db3dd115879c49421e24b5c7b4'),
    'corridor-14': (10, 42, 'set', 'max', '8ded3764884982360dd4558688d58e9018630d45a4d0857791c2479a6653fc68'),
    'corridor-15': (10, 49, 'set', 'max', '99eba4f3728fbfd20c6e2ddf6f727bd2965e4becff62f6dbd07dcc6e7f4991d0'),
    'corridor-16': (11, 56, 'set', 'max', 'fa8de3cce0b3bc74645fac1b2799058ddfbbe030f84087c72c138faff468e3e3'),
    'council-01': (3, 8, 'set', 'max', 'a9ca6c330d9f3bacd36d6c46e1b357ebd6fe4d84a103af36fd4065410f7d35ee'),
    'council-02': (3, 10, 'set', 'max', '620053b2a1d4040f03ebc092eb15abd4c666d88141284723bcee201eaad6c84a'),
    'council-03': (3, 12, 'set', 'max', '9e560a0b7a112c9c7c5e9b15c5537ae91f9dad93e7ebbd33f555274385ea5053'),
    'council-04': (4, 14, 'set', 'max', '6bbcd925afeb2870af2aaa5e8a8dead5e9e8b2689cde52023800a1a88d401dd7'),
    'council-05': (4, 16, 'set', 'max', 'd451ef30bb533aa9d9821221c68cd181fd0027cdf5dd4ddf914c4620b6b1add5'),
    'council-06': (4, 18, 'set', 'max', 'abf65f1a0e8fed78481a394af6d27e195a02a576fae68be2fec58c019535bee0'),
    'council-07': (5, 20, 'set', 'max', '43f7783d946725bb2646d02e2f06b19eb2f4d0f1a001c70ab93f669059e6d22d'),
    'council-08': (5, 22, 'set', 'max', 'c53dc84b6931f26a7419a3055423b9d90fb21297468af35548bda0fb1b3f958b'),
    'council-09': (5, 24, 'set', 'max', '923e74eba182ff523ad7cda41985410fcdc022f3c390359647c83b51766e486a'),
    'council-10': (6, 26, 'set', 'max', 'd2b4c2672059ad290662dd0b46dc5260c9a78c1c8b0a0efef058d179996bde36'),
    'council-11': (6, 28, 'set', 'max', 'c54ebc7ed59038eb3eea2f481ba9380425607f677624808bbeb8d1ac52583984'),
    'council-12': (6, 30, 'set', 'max', 'ffd60773fd54c701bb6f7f989ff663d4a9e621e11f5c13188bba20dcff5050cb'),
    'council-13': (7, 32, 'set', 'max', 'b9d6ee534d09e475c5687903043240974f4f8bc2da5f6bc456c2bcc95b773879'),
    'council-14': (7, 34, 'set', 'max', '41662a444707b6c424ed13925ae4a90e1014fe6da38b2847836bdab0a2f56c13'),
    'council-15': (7, 36, 'set', 'max', 'f5e888fcc706efe0ce003e4c2734b2043aa1c38cd16cafd1e163cfc83c582228'),
    'council-16': (8, 38, 'set', 'max', 'f97d88d259fc639ac5143a1dc3c7eb88fb10f0fbf980da2d1bceaf85a1fb2203'),
    'crossing-01': (8, 8, 'order', 'min', '317442f97d1bb7d6fd6aa1e83643ce48bf1db8076b1eaad2843dfd737ea66ea4'),
    'crossing-02': (10, 10, 'order', 'min', 'c6d616999c43f62d9f2e0380c647073ebbc670866044b3e1561484efa9c37bb0'),
    'crossing-03': (12, 12, 'order', 'min', '3a58c9e85e0614c245399c870cc79d88d0211394be32d72733734e4727c8704d'),
    'crossing-04': (14, 14, 'order', 'min', 'fa94330478cd5bcdafd92464bea611c8b9534c419508482f685dc00cfa6460ed'),
    'crossing-05': (16, 16, 'order', 'min', '2aed7d90037d12d904d79023f00dbf34666c7b9e7dd56439d024c993caff3173'),
    'crossing-06': (18, 18, 'order', 'min', '5b5d1665dd733120376ebcd586936428c73ba17845c814a299de4e8cabae1af3'),
    'crossing-07': (20, 20, 'order', 'min', '30189c1b8c2899ad096cccfb772f4ada54764b604ae782b701d73c8b7e5c6770'),
    'crossing-08': (22, 22, 'order', 'min', '0d1bb79d8c4707d279097387f3e0f1abd63bd05eb8b7e26df8140de5e661f471'),
    'crossing-09': (24, 24, 'order', 'min', 'eb86c786e0d22375b88027c58d158fc41c4f6d835ea40546db47a6e98997b423'),
    'crossing-10': (26, 26, 'order', 'min', 'b818fedffcefe28fed24ed7c70234d57c4b13bf64afdde03407ad3abbc2ffc00'),
    'crossing-11': (28, 28, 'order', 'min', 'd87db23360b3eeb91e98cf35c396f1d0e89ce3591929f6df26c2e712ea30fb72'),
    'crossing-12': (30, 30, 'order', 'min', 'd193e4b857aea1dd1ecbd25dfd580029e68601d851344f9658b0b3022b6c5122'),
    'crossing-13': (32, 32, 'order', 'min', '19489ccbe989503f3913945d9e8a5f2c2e7138cc6efac35d5d7622c07af4f05e'),
    'crossing-14': (34, 34, 'order', 'min', '0190a37e14285315d185b32c6956206352863a163d70b6c02666a889075b3273'),
    'crossing-15': (36, 36, 'order', 'min', '86676e06e4c9ab23cfc53bb322f1285180f9050f757d78e3d7ac275260eac805'),
    'crossing-16': (38, 38, 'order', 'min', 'c6c709af9ef837f29c015656a13474275488af37f3a6070924ae06b030875e3f'),
    'cut-01': (8, 2, 'assign', 'max', 'a6e8c8968f6c4c70d213b8c402b7aab0c838c695c1f9a5f2e3049dfb3d731b78'),
    'cut-02': (10, 2, 'assign', 'max', 'ee461cebbeb5f08432670b27782ff067615610c14c96b06eb487040de3486d42'),
    'cut-03': (12, 2, 'assign', 'max', 'dcda120afb3cab4704ea901d0699251db2991e55010dc701bbdb87d0568d675c'),
    'cut-04': (14, 2, 'assign', 'max', '91d0d66155674a88d32407f8e4b467b4d354e6a7db15304a4d77bde44a326341'),
    'cut-05': (16, 2, 'assign', 'max', '6b8d79d3a11bb00926465d7bec3b1dae70d12e7b6fa56a5b7ab71459e62d94b4'),
    'cut-06': (18, 2, 'assign', 'max', 'd7fcf19f26b71a114388e220d5573d2932219f7938393a90b3c65d251e1fb9ce'),
    'cut-07': (20, 2, 'assign', 'max', 'ea3ff26d0a29022e2b1f4f81d2a0faef42a849a6dc633a0a24bd474a003c7b28'),
    'cut-08': (22, 2, 'assign', 'max', 'd9f9d5730c7fb92f5811d2634fa1dc7e51650235c8b6635bb47690e35a2024ee'),
    'cut-09': (24, 2, 'assign', 'max', '30f4b5f31b3257225d825b071632daa44e92d4fab45bacab83471d8f2a27a9ad'),
    'cut-10': (26, 2, 'assign', 'max', '1495aee507b34beb9fb27372ef77a45f595c197b3b12dab35f4dd73cd150b8f3'),
    'cut-11': (28, 2, 'assign', 'max', 'f78398dfa24ad84f495f6b33e69042e77f55ebd6d5dbffa145f8cd57d7ef076e'),
    'cut-12': (30, 2, 'assign', 'max', '06d04b0c0bd8e8526e7b3ab4dadbd2e6a0ca66756d8c9603dfdae69031478ace'),
    'cut-13': (32, 2, 'assign', 'max', '08440b04e3eca99d459127658403da71ded064af9e4ce8529eecd95bfa1690f6'),
    'cut-14': (34, 2, 'assign', 'max', 'cbc26bc021b525508597b314e1ae9f19037bc8283162a1f7806e1f81ead94455'),
    'cut-15': (36, 2, 'assign', 'max', '8fc87a47f0b36ea0cdae61319cf85d4b4d9cbdb1df56865ed9d1f2f8e5a2f6a9'),
    'cut-16': (38, 2, 'assign', 'max', 'a82e545436a6eaadfff0cc2f05efb832c3fa0b2ccc95fd7fd5f10dd655e0b15a'),
    'depots-01': (3, 8, 'set', 'min', 'a5a70e68c99e77151fbafacb263fb121ce5d137ff38d67884f45a4d6d1f711ac'),
    'depots-02': (3, 10, 'set', 'min', 'ef4c37b552969083499347da16b72962828efa8fe6510b2b14e75de033828e37'),
    'depots-03': (3, 12, 'set', 'min', '8f866af77d7cd46996db086ce54324253cf31508eaa444030c895e051ae037d5'),
    'depots-04': (4, 14, 'set', 'min', '6e97346b61a58a88f6577b933fbaf84aaf2469c40d36a7661f6b92d15d3086a3'),
    'depots-05': (4, 16, 'set', 'min', 'b2511f498155761f81280e8def691c2e86ab169f732124fa4f59dcbb2c290607'),
    'depots-06': (4, 18, 'set', 'min', '3035d357e5551c17067bfe589cde0ad0d1623c00152c6f1080c490115ccb9d5c'),
    'depots-07': (5, 20, 'set', 'min', 'b79b5b7d6e9a8d972fc0ae5bb8ca257f921948956fb85185bd945326a1582d50'),
    'depots-08': (5, 22, 'set', 'min', '241e2468f2bcddbf16fb23db53ce7f249cab4b4543f9fd746107df976ab3c76a'),
    'depots-09': (5, 24, 'set', 'min', 'fbece816e9643b5058d9b1e1da7c62409f3bcd06a2906afe7ca66cf6bf8bfe0d'),
    'depots-10': (6, 26, 'set', 'min', '104106c43f51ced13cf66d4f3b41ec4433e84af9a7fbbe95123b3b1e82dc0b6a'),
    'depots-11': (6, 28, 'set', 'min', 'be2dd5a5fbd37e9e6ddf78f0efbffa230a576ded51855177f34f94f527428c64'),
    'depots-12': (6, 30, 'set', 'min', 'de3899b5c8ba7501882c31a220a688c906684b5e8c8e6be980896a583108050d'),
    'depots-13': (7, 32, 'set', 'min', '2dff4bc0a62a25ab35cb5f8727326e439a5455c77687208eddec86c4855461ce'),
    'depots-14': (7, 34, 'set', 'min', '8e99f2930e137fe964988a22a4aa99a390e136f6ef4f4abeff4fe283c209bdef'),
    'depots-15': (7, 36, 'set', 'min', '6129132e478e0225d43debef573bf2df6f782ff7181e783da33ad22bd05c6b44'),
    'depots-16': (8, 38, 'set', 'min', '2e3d1b5f1c09cab1ffd5a31582e0116d8f7b9ac7ad9feca8ad6aebe0aab7a7f1'),
    'districts-01': (8, 3, 'assign', 'min', '79d4a79f56ee0683318bb89d9b22b90e5f1bc16a139c14719df69a4e1abffa25'),
    'districts-02': (10, 3, 'assign', 'min', '8f31999a830114fcf2fecd7c7c272e28d79626f3efadca494af06d3a5bd94636'),
    'districts-03': (12, 3, 'assign', 'min', '8bba855e28cb3c9a4dbc54eb8679c9e5a26213a9a1a721160ddc94ea303fb78d'),
    'districts-04': (14, 3, 'assign', 'min', '927156876f83cbe4f3d64c75a6051961e231c9b59eaaf037f81b784104c98e86'),
    'districts-05': (16, 4, 'assign', 'min', 'b5426751f87df221616deca3d309d7f2cd59eb4137293f3e6b7b86b388c74f09'),
    'districts-06': (18, 4, 'assign', 'min', 'bfe0f23c29f83720d9f3cbc8e43a27633e16acef8d575169c957062526d6b840'),
    'districts-07': (20, 4, 'assign', 'min', 'f1461eeb2f96fc9c8c34e5bf652488987b42297fe2a4caf2843368ce5a2d88f9'),
    'districts-08': (22, 4, 'assign', 'min', 'ca1b16db96683cd385dbfeaa3aec7711ea59c1929ce9162c0c4eeca3c843bc97'),
    'districts-09': (24, 5, 'assign', 'min', '5aa52065b143087545031cede31fb09aef5db5b8265cdf25cd4a0843e084a04b'),
    'districts-10': (26, 5, 'assign', 'min', '095dd422b52c711406bea7102579759d3c5f8bddfa2f13e80ed682c2e9894e37'),
    'districts-11': (28, 5, 'assign', 'min', 'ec3badcf6b01dff1629df7601b5823afcfb49b6303ed87159a40e5201a2d4de6'),
    'districts-12': (30, 5, 'assign', 'min', '0bf52aa95106c5a308bc20a50f63b98fafa4009c84cb1f6b900acfadd1bc0a6d'),
    'districts-13': (32, 6, 'assign', 'min', 'ff74c4851c057512c981bc31431696d968d319e611d9012796e1a46fd34867eb'),
    'districts-14': (34, 6, 'assign', 'min', '38a65851e479e384231e409b1e0ce9b0bbcb12bb0ee7bceba8d35b160a64192e'),
    'districts-15': (36, 6, 'assign', 'min', '5ae56e02b4641521e40e4327b86a2fa08c542112659aa3ab3f3be91dcab5f406'),
    'districts-16': (38, 6, 'assign', 'min', '6d9ebe7ac9577429b3fbecf9ec5ce4911604f29f1acf15b8576209825999117f'),
    'exchange-01': (8, 8, 'order', 'min', 'c22edbd7e660544ce2de4b1e3200c76e44fb7515f886a55f3b9c2750b5e261fc'),
    'exchange-02': (10, 10, 'order', 'min', '02fe0d6f877b7a59ed2b9ad97d019f35c96058751be4d032f226e7fe0906774c'),
    'exchange-03': (12, 12, 'order', 'min', '128017e522bed630229bc8d7233a48798b75540b60fc30d6258b697896ccd85e'),
    'exchange-04': (14, 14, 'order', 'min', '44c6d24292868f0f6a70fc111b43b64a943f64bf4fa317a134109b3be95e6684'),
    'exchange-05': (16, 16, 'order', 'min', 'ad0bf24941fd821b7ea22f54120e1027eea50fa794130e2955f50fd6227de6e4'),
    'exchange-06': (18, 18, 'order', 'min', 'f6cc957d67e231aa3a5754f49e61f1149f77ab8d70176eb22c5e33fe85d2a70b'),
    'exchange-07': (20, 20, 'order', 'min', '1876113b22aa0cf5b7d0aa4e5e9672f9f12f0e85eb66f65885f9d35dd0f70ddb'),
    'exchange-08': (22, 22, 'order', 'min', '50f0797238852942e00cf1767d2ec199202be7964bf61a42b0de973792e86d38'),
    'exchange-09': (24, 24, 'order', 'min', '166a2d7230f5caccce592bff2e71beeefcc807feacaa8de84b1c58a2b736e7c0'),
    'exchange-10': (26, 26, 'order', 'min', 'dccd1f5609e8e499137e753ec64283208d63758809f24f1df66086c5ba5fb23f'),
    'exchange-11': (28, 28, 'order', 'min', '3ff1503573d190e3cc17118678dd1aaa2b8ae0d505691b8a158b53ea6fdfed0b'),
    'exchange-12': (30, 30, 'order', 'min', '97e8612bd112c6a41dad65938292389dc298a12a8736f03c32fbb38a86fc7c5f'),
    'exchange-13': (32, 32, 'order', 'min', 'fafd78d063c5879fae26be8980fc7e4c52958743bad5b04d2212a34c53f66842'),
    'exchange-14': (34, 34, 'order', 'min', 'ca1bd85040ee471487aa392337e82c5ed92b7f700aca61848032efeca2010641'),
    'exchange-15': (36, 36, 'order', 'min', '3b0ae5afb80fcca51f66e9ac7853d3effa880c5355ae41d3f31271f164b22aad'),
    'exchange-16': (38, 38, 'order', 'min', '8d66aafca075673bb579d6dc7f400d60d9ac87473a74da15635a08598ab8798e'),
    'ferry-01': (8, 8, 'order', 'min', '3e3027671cf121c5f7d25e921168b2dea093286f18cc6151d6d2c3184e67bade'),
    'ferry-02': (10, 10, 'order', 'min', '789307359d8499b6343d9bf9afb4910688103c21bed0fd811e7392bc6a898ab8'),
    'ferry-03': (12, 12, 'order', 'min', 'c731ab8c5486b2b9d4431e7f203d24a2c27e5d89dd0fa9ac4bdc4ea4fc5e9a44'),
    'ferry-04': (14, 14, 'order', 'min', 'd0a52fe1d4253929515cf578c48201cafc91a2f66fa7683e89d06caadcadd086'),
    'ferry-05': (16, 16, 'order', 'min', '72142f18523fdc8264fbdd2ed31a775ddf40bfe9d6b2079653e66438c6498b10'),
    'ferry-06': (18, 18, 'order', 'min', '3cce959c39daba015c685d45885394a8030d0db4aa5a14b42012f411d52c6d05'),
    'ferry-07': (20, 20, 'order', 'min', '3d2130319994337aba390898df82ee086f6745e572f7de02ba272a483dcf6188'),
    'ferry-08': (22, 22, 'order', 'min', '94576453a91f1274d9fb6aea6a93b44f93f6c77189c437ba7666e438d42680db'),
    'ferry-09': (24, 24, 'order', 'min', '294c0186a77fce6369dc2289e6fb766fdac07b6f629c4b980980c3303616508a'),
    'ferry-10': (26, 26, 'order', 'min', 'b3d268db7f38f07a0ce2c5818c4a03378de43f63d02c81d92290e4777a7cfa47'),
    'ferry-11': (28, 28, 'order', 'min', 'c47f99a6a2e5325661b709b96f5948fef4e0071a9aa5f548443977161181f63a'),
    'ferry-12': (30, 30, 'order', 'min', '7f9651c658503c6c5525091093a252b6c8a02c1747666e3ad2c0d56c5ad201bf'),
    'ferry-13': (32, 32, 'order', 'min', '35adbad573d003ac782f10d66933d5983665a818390735a69f5e9e1f754c1bfe'),
    'ferry-14': (34, 34, 'order', 'min', 'f330f7884126c19c862129fc3e32cebd781a56e95d8ea5c5c4512e93892611b8'),
    'ferry-15': (36, 36, 'order', 'min', 'e1c5265e1c6784c0ca3a0e05361eee567919e5df3ac0fb4014f941b0e9a19306'),
    'ferry-16': (38, 38, 'order', 'min', 'c9e05418b0975fdf023b5885f63ba6a18146d4fc05a8793241d6144fd7194dda'),
    'freight-01': (8, 8, 'order', 'min', '6f5e5f8ad9205a8c0aff8485847227e58139b28e4f4fb39c4cd03c3f49f1a52a'),
    'freight-02': (10, 10, 'order', 'min', '28f1f0bd7302b30787924d18d5691d102ec12051041299fc98f4552789862347'),
    'freight-03': (12, 12, 'order', 'min', '13329dec0784064dc236ee28c28b69adce3a519d427c77aa2c3a2df518fd5ff9'),
    'freight-04': (14, 14, 'order', 'min', 'd8c63114105e3d33528da9374f1e0e5e0b7fede5a6dddfbb4e540825e5483f23'),
    'freight-05': (16, 16, 'order', 'min', 'c64aa1b8057af9c2d0651e14139069b608299bdfd99765c232a2062b6ccb85d5'),
    'freight-06': (18, 18, 'order', 'min', 'f8fedb5db246d1de4e835ef2f182c3bd8507b6bf9540172ecb6fa6ce3c5f52e0'),
    'freight-07': (20, 20, 'order', 'min', '5ebe04827a7a7da606c3cd1ad255e473e8e35bafbccb82713802df07a66e601c'),
    'freight-08': (22, 22, 'order', 'min', 'b7ccc29a70acd6735e38b2e4bdc5448f1fdbc9477c6772a8fca20ad6c229650e'),
    'freight-09': (24, 24, 'order', 'min', '925c4556f92fe281ba9ca6910f54375d64c0d7212274cf5f4e9f5393eaf36605'),
    'freight-10': (26, 26, 'order', 'min', 'd97a2adc22b2c7043ba5644c3be4dbe870ce100773e8f08e4724a6c31839b048'),
    'freight-11': (28, 28, 'order', 'min', '7fae382ad8da4f68ab97f58f0aae9d6e83551d658ae5a1aff9218c070b0678e5'),
    'freight-12': (30, 30, 'order', 'min', '1d55fc3af89ae57dafdbeba34a8b9fe7765987ffe06d62186be3a46477bcf0e3'),
    'freight-13': (32, 32, 'order', 'min', '9f8e8965bed27fc830bffb9138a4c0c3618a3e0afe7a694239066155dc3c51e4'),
    'freight-14': (34, 34, 'order', 'min', '02830cbfa208e188f480764829ab5766bc2c14b05ebedc60a7f6fec7245dafa2'),
    'freight-15': (36, 36, 'order', 'min', '2393e45a6c16fd035d8047e5976234f7730089362ba50618f71b6d1b801273fc'),
    'freight-16': (38, 38, 'order', 'min', 'aa6a0cc2dab566b02cb0a56cd6521cfe6a9d3ad0afc13301fd7acd4c4c7330f9'),
    'frequencies-01': (8, 3, 'assign', 'min', 'bbfe04f6b0ffc11ce8bedb2182384398927a00f74a1a54d324271806c542678f'),
    'frequencies-02': (10, 3, 'assign', 'min', '975f0868f3af430ec2f84b89974dfa73bd96b6a23a4d36ad78d6198b8ecb0832'),
    'frequencies-03': (12, 3, 'assign', 'min', 'a71a9be8d24f8024ff0c5a11dff3945b9ac24c4a0ebc93145fd193ab2b77d4d5'),
    'frequencies-04': (14, 3, 'assign', 'min', '801bfc82cf7cfc6a3c5fa0b11f0019ab3da851509e613d835fe0adeefe7114e2'),
    'frequencies-05': (16, 3, 'assign', 'min', '88c50948e539bd93cff9f12edbb1ec91354a1e4b0d11ab42d4dacc222b6efd82'),
    'frequencies-06': (18, 3, 'assign', 'min', '08dc353d6e119a8a67c6510048c01baf338d78c733966b1bbc4124b6bb4b4aca'),
    'frequencies-07': (20, 4, 'assign', 'min', '1a8f5570c63a2008a9aee34595676cae459366a61ae0e279bc16f1c66b09359a'),
    'frequencies-08': (22, 4, 'assign', 'min', '884db46552027c242eb57623460d637cc07d94e55c6a8b3302dccd5d4e6825de'),
    'frequencies-09': (24, 4, 'assign', 'min', '4a4c34fa25fb0a9613faf239ecba5b47ddac25ee817364eaa19b84babb606b96'),
    'frequencies-10': (26, 4, 'assign', 'min', '21b54539b56236f177d982e1cc3df9c67a8930cb751b62847158dc72faac141b'),
    'frequencies-11': (28, 4, 'assign', 'min', '0e87f3af77f6839c5b55aa5973a99787152a5cbb69a926398c48c064adc125de'),
    'frequencies-12': (30, 4, 'assign', 'min', '43e0df4602a11355f2ad5d017d8ad8b1368e0a0635807beb414b15d8f0a8878d'),
    'frequencies-13': (32, 5, 'assign', 'min', '842674f0054c00c41b0a0a6b7d18181ad29389565ce408ab9dfb45655506f5b7'),
    'frequencies-14': (34, 5, 'assign', 'min', 'd759d4ea07e907539a5621422f0471df182415c42f6494972810e8dd6a031302'),
    'frequencies-15': (36, 5, 'assign', 'min', '7054d0582a03ca0915faa657f9d455011a4d449aa689d535d0b47f2b7db47582'),
    'frequencies-16': (38, 5, 'assign', 'min', 'fcd705c3c4a7a8c79b7dd919267e8242c27a101ab1117fb3c7f429064a0d3c60'),
    'latency-01': (8, 8, 'order', 'min', '4dae6eecd54e41c4a7f1425450d00ca42179ce2f4d34b82096a0809c9ada8209'),
    'latency-02': (10, 10, 'order', 'min', '7fc3132053b0fb0347b74c64258b7e8eaf754901ea30d40e2f630453c40aeaaa'),
    'latency-03': (12, 12, 'order', 'min', '3141a7dad4cb67d45d22e5b108746d74737179966c8fc7a0b224b96d63621b60'),
    'latency-04': (14, 14, 'order', 'min', 'c0be01a4f29ddb10ad0fc30d3312af9de21cd6c3dd898f4dd2c5728a03f95768'),
    'latency-05': (16, 16, 'order', 'min', 'e2149f0396c43f0ba01347cf5fa6cb877b7f6a9764a403b4e36bac32f0e18cfd'),
    'latency-06': (18, 18, 'order', 'min', '89561e28ee03a49731a774e4f41b08b64fd69de3811ddb90eda6330ae20b1a14'),
    'latency-07': (20, 20, 'order', 'min', 'a41aa748d1bd7efa3b2941d32d5a48fbb11ad4b52b45404fd0700d64f61cf581'),
    'latency-08': (22, 22, 'order', 'min', '8bf6969772861c8057e547061a87aa994418eefebb2c37681caf6fdd4a8fca8d'),
    'latency-09': (24, 24, 'order', 'min', 'a6548daf23ad268f728e2554664bc49581e17944058b64b4c8d84fe3a6ada957'),
    'latency-10': (26, 26, 'order', 'min', '03328e87626443f4fd161a4b2dbe0d55993299370a514e337b050e21a4da6ffc'),
    'latency-11': (28, 28, 'order', 'min', '633789c5a5b7b3470d67c591ee9bf31948a39a0a1c1f1c3361203fda63dafbdc'),
    'latency-12': (30, 30, 'order', 'min', '22a9fc741823c3e1a5e886edab81cdcc38c959a2a2888ed6736bae8b305822f6'),
    'latency-13': (32, 32, 'order', 'min', 'bbee440ca5e9279422b8f8e746899a8f2c372e45c1d00627ab2e686417b00168'),
    'latency-14': (34, 34, 'order', 'min', '0781dab01cb19a74e8ac3ef064bb4a27f0024f4e120e58ab98b5001d72c4466a'),
    'latency-15': (36, 36, 'order', 'min', '21f01b2b775e92b8d39aeb5605a4aff61bc1348046be6017098149c9ca15ba7f'),
    'latency-16': (38, 38, 'order', 'min', '8636fe09826bd7f81614ea3cdd67bf20a4567203b0eee7d90cc69c951beb161a'),
    'libraries-01': (3, 8, 'set', 'min', '8ad17ca932b71b70642cb862a832a54e6cc11e30a7c758b7cb0903c42344c469'),
    'libraries-02': (3, 10, 'set', 'min', 'aa88f1be8993af331a1db39d9626ddaf58ecb31b8ab313ec6064dc4e2344cbd6'),
    'libraries-03': (3, 12, 'set', 'min', '79650dfd6e1d965702f87c0dc8a577ff12619626753e026ab26ba0a846471164'),
    'libraries-04': (4, 14, 'set', 'min', '665c18ce43244d45865676b18991664af271af82d0b1f90e034959e864ab9f1b'),
    'libraries-05': (4, 16, 'set', 'min', '5e40e75dcafd9f544a8ea250b93a440e39ba7a0b82e105d77f12a726ed627da8'),
    'libraries-06': (4, 18, 'set', 'min', '3530d92531b182ad30ead5f50580c5ab077766541909362a7aff73891962d450'),
    'libraries-07': (5, 20, 'set', 'min', '8bbd5b8157d103a8e060da52d9a70ce63c628e534f6577051fcc615d421466de'),
    'libraries-08': (5, 22, 'set', 'min', '198e81880af4dcd365df319eb9fe4f91d6eeafe10543d733943dfd7379e287a2'),
    'libraries-09': (5, 24, 'set', 'min', 'a524748d75d11cc3f0205b447cb31f3fae0be3f2f57bf44bc6e5d74366d39ad8'),
    'libraries-10': (6, 26, 'set', 'min', '312cb4029852854ed130e112cf27e41ce26db5c33105f14469e94d90a9b2c67d'),
    'libraries-11': (6, 28, 'set', 'min', '1a80b4a982af735926b932b9673ea16c76a636d90e3932b1592b800f2f38f507'),
    'libraries-12': (6, 30, 'set', 'min', '81c2210a091fbcf9272541ff742f34eac9a35986703fab775843c88bc7912e97'),
    'libraries-13': (7, 32, 'set', 'min', 'c65e410fe33b67b36a5a0134d9e213e0b7db1552584ff4854a615d20063550ab'),
    'libraries-14': (7, 34, 'set', 'min', '4660c990384f690ff34e969655791338594673d6bae0f9dd923abbcf8efbce3c'),
    'libraries-15': (7, 36, 'set', 'min', 'df60d9dc77f411b947f94e2cac4bcb631c26d31aadbe749a8210f64b7ddfbed4'),
    'libraries-16': (8, 38, 'set', 'min', '9038529533897ae653822290121c0f2f8ad0c6d1446813196d9b09fbc234d6a0'),
    'line-01': (8, 8, 'order', 'min', 'b86e9bf5d354f07ce2237469718b034543b51969d91c8bde79c618cad9e15d81'),
    'line-02': (10, 10, 'order', 'min', 'b58691aaea0565cb15edc18888517d6026c23ab643d2561b96df2acd64d46963'),
    'line-03': (12, 12, 'order', 'min', 'cb650cefb57229e0c97cad96afcd0238df65511df49a5881db71ef8bb24cf035'),
    'line-04': (14, 14, 'order', 'min', '21762dca6881d9823da47fcd59a613175db3ae3a3d22912423bb9087373a7737'),
    'line-05': (16, 16, 'order', 'min', '96d66de8a340031f9f29f438f615a1490dc92b6962fb3f223910df83fbe80782'),
    'line-06': (18, 18, 'order', 'min', '7b3354bae0f49ef552d8548b993552408578527dcb8934b96c41bd3d6bbc8a2e'),
    'line-07': (20, 20, 'order', 'min', 'f1608d98d97791ba8e48b3bbe2743d6adc7a5f4121cac6d867bd0f4fbb7a0df7'),
    'line-08': (22, 22, 'order', 'min', 'fca3f8ac7db9ac7f068713e7383f38526b022d8ee1f67cb6f709ef7b7c666c4a'),
    'line-09': (24, 24, 'order', 'min', '3b297bd4fd8e214bf5d8da98677cc79a5048b7870bcb7eab95c14445e37a23bb'),
    'line-10': (26, 26, 'order', 'min', '13c1e518bccda4c542ddf3bfe83232bdbe9ca3c0fd39fd81baa6f98b6e36bb7f'),
    'line-11': (28, 28, 'order', 'min', 'fb0fb832d041c9a46c948d8bf50a8800d2a674a1c04f1e078057d38ed88132a9'),
    'line-12': (30, 30, 'order', 'min', '5d3a8edd005f8950ec9c39db4977bfe27ee3f96953ad8f9183bff6f2ba2f50f7'),
    'line-13': (32, 32, 'order', 'min', '91830137fbf20b08719f2972576922553939f90e2896b2e8e2617386d7730a04'),
    'line-14': (34, 34, 'order', 'min', 'a1bc8a34867a2de9b9341176c2ac14d5457fab49f2ef7907a65c693a2598987a'),
    'line-15': (36, 36, 'order', 'min', '68259e4de397cb8351124e7d797c1567369f150efc608a039c12f1f4b9ac22b4'),
    'line-16': (38, 38, 'order', 'min', 'e2876d581f3c0df4146b926d539d957746ca483a744597419dc4a7891d8106bb'),
    'linefree-75': (150, 5625, 'set', 'min', '766765cde414388fcce316e91fb10fe299099f73d4889cd9ea0c165eb743cc89'),
    'linefree-77': (154, 5929, 'set', 'min', '964a8d252454eda5990edd71848eaa27ddf268dda5b2ae1a77c9831de22c9d81'),
    'linefree-79': (158, 6241, 'set', 'min', 'b2f3b533672e7f3cf4f957690184e40b1e9930e6705c76bafa6e676875f44a76'),
    'linefree-80': (160, 6400, 'set', 'min', 'e658d9da0e9f301b191dd1db0494f8656c775954b627a7ad9554f65190aedd8f'),
    'linefree-81': (162, 6561, 'set', 'min', '358646e105064b1b693030595be153b7f96815c55381254be8e0d19027f820c1'),
    'linefree-82': (164, 6724, 'set', 'min', 'c4a93ea72f56666bbbdbe1dc53a19f4052eaf54df0be8b0abeb13773df608291'),
    'linefree-83': (166, 6889, 'set', 'min', '88a761a4df700202f98dc6c0d00fdac41f61aa69b3e30a4e76623e94af056a47'),
    'loop-01': (8, 8, 'order', 'min', '879b85edb848d417f06d0b3f93cb9fa1149dfc2deabf0e55ddc24ffdcef6cd91'),
    'loop-02': (10, 10, 'order', 'min', '5412c981239f9da49b7115faa4003c2e75ce5a68c92f07533799b8519322309b'),
    'loop-03': (12, 12, 'order', 'min', 'd7706241c5a8101b0f0315e06f61127366b01f59b2f5aaaebe5f142ece2d9c45'),
    'loop-04': (14, 14, 'order', 'min', '59350ebb84a40f0e2e0e30be18a6540ec2a110a6c140149d43cfeddfcb5c76fc'),
    'loop-05': (16, 16, 'order', 'min', '2536538abd9d0a3487a259dbb700b5a2b7187a376d5fee6b7b6efdad5741d9ce'),
    'loop-06': (18, 18, 'order', 'min', '34b31bc1e5df13781d8b7898c9e671f77d817ade0a473100a43ce2eafe6a3f42'),
    'loop-07': (20, 20, 'order', 'min', '9cc34a6cf58623897bda91a7c28284b11b448b309ac4b1b761d984ff36927fb3'),
    'loop-08': (22, 22, 'order', 'min', '162fb8416238095ce793ef90de618bc8229be3c12c0a15056bed1d7e11145190'),
    'loop-09': (24, 24, 'order', 'min', 'f82176f72d7238d5bc4e40777e0ca0d78795f0fffe443581ae90b1cf440efdad'),
    'loop-10': (26, 26, 'order', 'min', '782d941bfcdba201c6fa4352605e1f756237cf3cbc4064bc11a9fe4826700c07'),
    'loop-11': (28, 28, 'order', 'min', '904800e47dd4c9110d4da0a786ca25526cfef16dc7bda9f2859e30fccff220f6'),
    'loop-12': (30, 30, 'order', 'min', '10388bf89d99dc6427abef137ed75f270e0ee40128fd37ffefefb3188d1abefc'),
    'loop-13': (32, 32, 'order', 'min', '9d0469923994e65d05f2d516c1340ec3806206beef950f6723c755d8cf673472'),
    'loop-14': (34, 34, 'order', 'min', 'ac3cc66dede7139b256e63d34e4ce6b7261021878bb4fbe0cce0c162b0f91a53'),
    'loop-15': (36, 36, 'order', 'min', 'bde3aff237f8e06a82eb9e716364f9b7b9dc03d2f056b2966ea0dd72cd887088'),
    'loop-16': (38, 38, 'order', 'min', 'ebae8588129f1c8822f4d7618814ede7df53b06f1939098c15e1b5de90523aa5'),
    'memory-01': (8, 8, 'order', 'min', 'aa1b8b67cef98947fe147fc263f09bc0c99cbdbf1ff6b8c473fdc6ab76b1f420'),
    'memory-02': (10, 10, 'order', 'min', '1678254a4fc3aeb2a1572c98799f90f4a074a8801791e70a0c928591a35cce2e'),
    'memory-03': (12, 12, 'order', 'min', '009337ca92034c34b7d31b9e58c77f6c9bba8dcfc67d6c4fa3d116c63060184c'),
    'memory-04': (14, 14, 'order', 'min', '15a610162a531937812973c3eaa788a2c5d700355256d58299cbe7094eac42bf'),
    'memory-05': (16, 16, 'order', 'min', '9efe4b48f1cd52442df5adcd7f60267bce1658abb36be06641f26d8163aeff5c'),
    'memory-06': (18, 18, 'order', 'min', 'b2f438cac8e663a1504e13c5e6c0556b6dba4c555ba35155520fa92a689d1e43'),
    'memory-07': (20, 20, 'order', 'min', '64c87da767681792307a7049c55fe487090e4bfd101e896c13c814efe05d0938'),
    'memory-08': (22, 22, 'order', 'min', 'bfb5eef3061ed9301c72246a62070988c97f78939775d3688f1e523d42552df8'),
    'memory-09': (24, 24, 'order', 'min', 'dabe4e96247eaa87becb32eee203f213fd283215b054ca2c0f96d5b61c45e4e2'),
    'memory-10': (26, 26, 'order', 'min', '3687b62f1c1c7dba6d730bb342d6c5b5bfedfb678f7c36579c56fcba1342f093'),
    'memory-11': (28, 28, 'order', 'min', 'c5b738d4bd6c213344e3b2803dcd6a35bcf563652a08506da4e0dd405087eb8d'),
    'memory-12': (30, 30, 'order', 'min', '18a61b7aaa7a18677b171833dc6219391672ac758118e83a8aa7737b2c926a56'),
    'memory-13': (32, 32, 'order', 'min', '663f11414549e64b6eaa328ed02c1defea3e6208404f118531df0b98a37e2950'),
    'memory-14': (34, 34, 'order', 'min', '6ae835175bc0972abaf12f0d635d892757711b578f70c0921d4c5799752c1fa8'),
    'memory-15': (36, 36, 'order', 'min', 'd0a5c8ef254e7bee302922a3fb25f98f97e55bf50188c563f43fb0602682ba6e'),
    'memory-16': (38, 38, 'order', 'min', '725e74db3e8bb0ae33a1c16c891101cc4d7d04d3fedc702b7c0112e07d713b67'),
    'mosaic-01': (9, 9, 'order', 'min', 'a89b3a48aea816cca5f15473cbffb7bb3a7246714e6ce8902cca732575853913'),
    'mosaic-02': (12, 12, 'order', 'min', '17b7c40dafdcd46d3e2fb1c7f2ed3c239d6998f9c523385a39576f2d35a4a875'),
    'mosaic-03': (15, 15, 'order', 'min', 'ae2dd22508f5bb4b390ce536c8cb7dc790a63f0e0b4070a18c05fffcf436383e'),
    'mosaic-04': (18, 18, 'order', 'min', 'ca9d610b2b13cccae4810cb22209a59df6f3de082f909e11f79f4645d78c728b'),
    'mosaic-05': (12, 12, 'order', 'min', 'de2d38bfae2c34eece14ef44eb217ae1e573bd37b3b5b48ea7b959bbe3391719'),
    'mosaic-06': (16, 16, 'order', 'min', 'aaf08864cf017bd6d54e5f512a2c93056c38d70b0fd31a687b6a46d8c5efb93e'),
    'mosaic-07': (20, 20, 'order', 'min', '51721ae28c82a5b122823e5584882471e4543822f2cdcd78ac7f5471921f7857'),
    'mosaic-08': (24, 24, 'order', 'min', 'c74cfa39f4baf2ad6bf8525a31c88b187b141683b0ac7429a5038c2ce388de13'),
    'mosaic-09': (15, 15, 'order', 'min', '52be946180abc7beed440171b0b21b13ebdd28cf0e04b4fe414f97434d00ce77'),
    'mosaic-10': (20, 20, 'order', 'min', '746ddb878c0aecc93b26727b5a2d5514c1d08a224a85a052ddea859333fd8f83'),
    'mosaic-11': (25, 25, 'order', 'min', 'cb70e1400487cefabb6372af53ab56b3edff921a4715109794e122cc5d37ef88'),
    'mosaic-12': (30, 30, 'order', 'min', '015fa149db8e689d69dd2e7b1c37fd8df78ab4528eeb8079e6e055f1366735b2'),
    'mosaic-13': (18, 18, 'order', 'min', 'f1ee5f51eff83f17290a388948df22665d03e390d6089cb3ae5d57092b44286e'),
    'mosaic-14': (24, 24, 'order', 'min', '94a8c82983a61c40f9d39ffc234c7cf48afbb3caf389339ab9e824cda5d43544'),
    'mosaic-15': (30, 30, 'order', 'min', 'c29a14e82cb7ea8e57dfd07a8625d8391ebf8dcf09ce76e6b8507d4b04503da9'),
    'mosaic-16': (36, 36, 'order', 'min', '5de72596ec08e16b807d452e652cce90cc80905d73ed155d21c2f849ee4c511f'),
    'paint-01': (8, 8, 'order', 'min', '9c58917f5bb511f016977201f5996b6939d8b4f94b96d30f7eeecb9fa4697add'),
    'paint-02': (10, 10, 'order', 'min', '69f352649ee45c736fe2e55d98cb3e7644e968970e4b04432e40a3d26255fd95'),
    'paint-03': (12, 12, 'order', 'min', 'a8796026ecd5c9b4dc304e842b6c30b7b9bdb6ec3867930b4b7ed25e6363bc57'),
    'paint-04': (14, 14, 'order', 'min', 'cdf1ba651666bf1b0a3312ed6399d5fed303e7935230b7b321c4390ba2e0c468'),
    'paint-05': (16, 16, 'order', 'min', 'b761769b28713deb15bfc467c1ca9f6b24bbd4b44c73df1d249ed162070c10eb'),
    'paint-06': (18, 18, 'order', 'min', 'c82d53d443c02ea91bf7f0dc1e06bd9f6608e594d49fce5530880403b3d8ef0c'),
    'paint-07': (20, 20, 'order', 'min', 'd4c8a9c650b7c5528d0eb24649fd369bfce18d1670c8f7ba84c8b0873565c81b'),
    'paint-08': (22, 22, 'order', 'min', '7adc3882e529d40666ec1010bf0828659ed3d8f917c3bd496426ec8647f653c2'),
    'paint-09': (24, 24, 'order', 'min', '2fdf44051f9bd856defb09211825ffba90947956300c0d3adf20b5d20dc53b40'),
    'paint-10': (26, 26, 'order', 'min', '8dcf3250807c60f3e80610eb2f1b57431db8c20f1278fd1c781ef6f4c92c00b6'),
    'paint-11': (28, 28, 'order', 'min', 'd1fa87f1e35225c9c8f439d33cf821cb3b3b4eb69cd6ecf40e19298a261897b0'),
    'paint-12': (30, 30, 'order', 'min', '039e39fe11fef9294e4c1db10149cb0cac5a3fec7817cf4ee23086c084f2eabc'),
    'paint-13': (32, 32, 'order', 'min', '95c3135146f0ab235943c8cb6fbe5062f188ab59c53fad987a80dde173f832eb'),
    'paint-14': (34, 34, 'order', 'min', 'a19ea9d90bd1aa807ef75276359ff86f76947fd5c14cac4973517dc18d89a60b'),
    'paint-15': (36, 36, 'order', 'min', '5d0a26a4ed3aef048935bcb797ce2c379f5aef86a8b4b0f59f3aef66e5cb938d'),
    'paint-16': (38, 38, 'order', 'min', 'd66e7ef98391e5b54cf7476c6d6bdc38b325b7b1a6b0ecec0d04861c2deebadc'),
    'peace-23': (136, 2, 'assign', 'max', '15adcd77db6c2675088d3c02c0b715c5f9d2aee3bed9416cbdf45852c6b1c73a'),
    'peace-25': (148, 2, 'assign', 'max', 'f50bc2a586635f56548a31df6e383f87a9b45be7840cc16d2e5f160c5b37187c'),
    'peace-27': (160, 2, 'assign', 'max', '28d1364b48e773b14d305eb4108e91c7f28a92066d3daba153f28b87727989a1'),
    'peace-29': (172, 2, 'assign', 'max', '3442e243ef5ba7fe9064f4b2467a683ba46c6b7c0ebc92c6313ded4d0a50b459'),
    'peace-31': (184, 2, 'assign', 'max', 'dc5bcd724b55751a9876de2353af21e52aa99e902611aca0b9575c89e32aea00'),
    'peace-33': (196, 2, 'assign', 'max', '76a3b4636fb38ac7ce8ad02a786a011dac16ebda4d983c993d023d9fe1258f65'),
    'peace-35': (208, 2, 'assign', 'max', '925605e536030f34acd89e84a6eb8d3939a398ad74660fece54008a122c7812e'),
    'peak-01': (8, 3, 'assign', 'min', 'ac981a3a131c07ab09bb169ffc2413784cd0ec0c9447989e6878902219b6ab6d'),
    'peak-02': (10, 3, 'assign', 'min', 'ff2cba3fcbab2605b5aaee57701a0411b19d16eddf535e45da49f656419832f7'),
    'peak-03': (12, 3, 'assign', 'min', '97a4ad497643f438c7550a04cce15cc51728976ca9048a204b1cb4dcca35d999'),
    'peak-04': (14, 3, 'assign', 'min', '043a8f0c5773952de7c9e56ab666c47922cf14db7e027d0db131881023932522'),
    'peak-05': (16, 4, 'assign', 'min', '9e7b28164510fa1196467eecdd341f2128623a6bc08b7ff65898d449ac3a1b0e'),
    'peak-06': (18, 4, 'assign', 'min', 'ca58e47418516d54d29e64d5ab170b82944ace9adeceb8bd50c238bb6eff257d'),
    'peak-07': (20, 4, 'assign', 'min', '54093b0bedc1b7b2c32dc0ebcafeb3c8f48aaa91984d2791cea43f7477f6fbf0'),
    'peak-08': (22, 4, 'assign', 'min', 'd4278a73ecefd644c4166d6140f608f40e9c7e271a90a4fbf99bcbf3ee7bf218'),
    'peak-09': (24, 5, 'assign', 'min', '53d2aa20ded947e3832654895f9390ed8873dc33f329b4d1b4ada952c9b9f5f6'),
    'peak-10': (26, 5, 'assign', 'min', 'd0b7d7bf53fb40215cad723704324756627b7cfbc3721666e06c7974f59feeef'),
    'peak-11': (28, 5, 'assign', 'min', '5b062e9e48170179d699e03b0d1019e25722944e4b1b7b4af89599429f696094'),
    'peak-12': (30, 5, 'assign', 'min', '24bf04a55582d9da43999ba819a7a0ae66cb2ee5dbe31502da1ce3dbcbfcb49a'),
    'peak-13': (32, 6, 'assign', 'min', '3c5794142508b500db4ad1df1dc11e574a6be1638c9f447e53dbb9f054cb8287'),
    'peak-14': (34, 6, 'assign', 'min', 'a91ed7b94f35e4f7d1242c39fe105993b780f17e3c3fda55a09202d84d12f7d1'),
    'peak-15': (36, 6, 'assign', 'min', '132ba14028cc8b2f7ba8c95b7f2fdcdfb49c7ebd1b556c6855dfe4e8aa5ec054'),
    'peak-16': (38, 6, 'assign', 'min', 'b83877a193371190b7c318a050bb6da3c722b1fea1fb39cdca8a8c0dccee31d5'),
    'planes-01': (12, 36, 'set', 'min', 'c66337fac3df6a38feb9ed537af472c21a4fd57aa9ae0d249f3b1002ab09aac7'),
    'planes-02': (14, 49, 'set', 'min', 'effc9adfa30e901b8a8d0eba89fabfb22f3dd1a3f727be5485d063a6069aabbb'),
    'planes-03': (16, 64, 'set', 'min', '9699b2fc7b72bc205a97f1177568ab8c5c7ffb8b2f39da8edb2c5c87b68967a6'),
    'planes-04': (18, 81, 'set', 'min', '3b9300704bd2695c255e2c7f15465422c0e06ce3c86d22f07c482af59b390fbb'),
    'planes-05': (20, 100, 'set', 'min', '606ec1f4b032f9c8d9e84e0587be72bb5010f3c8d4edbe69ec8bbc7c4051be98'),
    'planes-06': (22, 121, 'set', 'min', '02aea77fd3d6d389fdcaad573f00e0b2d5648e92130d47cf2d490f2638d4bd43'),
    'planes-07': (24, 144, 'set', 'min', '8fa4ed6964f3ef2fec1686b4f8a9b2a224f4cfd4d8333f538c50f45bb5367e9c'),
    'planes-08': (26, 169, 'set', 'min', '7fb0f3e1ff59ff8fca0036b8a498c6871a1b3d15414afb6ff909642694bbd4bd'),
    'planes-09': (28, 196, 'set', 'min', '10ba4e2e26f7e7151d9fd046245c3d7de6218cee18e6f99f5877526a986e44cf'),
    'planes-10': (30, 225, 'set', 'min', '7b75da670282af41b17415caddf5409f42e59f33424baad531f9e5d6cd6b3d5d'),
    'planes-11': (32, 256, 'set', 'min', '4a43f45bb8afb7f87e52dc7636453c52505a6db97f2512fdbb8538b8b7191581'),
    'planes-12': (34, 289, 'set', 'min', '7c503fb3f179365aa63a5d2105da4263c66a3bbdfd95fbae39a511f7aacb54cd'),
    'planes-13': (36, 324, 'set', 'min', '46d1d795bf7bd8a77af50f7a2dda834505310fe76cfd938de3fe554f437264d4'),
    'planes-14': (38, 361, 'set', 'min', '82b56a8a8491c006f09d232b78ea9936fc7512a5f5856c5a6a7c5d8080313533'),
    'planes-15': (40, 400, 'set', 'min', '88de22eb88b6c26d7c02170892d29009363057a93bd8c4a2d6c76c7e6b505d54'),
    'planes-16': (42, 441, 'set', 'min', '8cf42d5b2e5a5d64c862b72fcd9f530be5d0dd8eaeee685520cb7481fcde140e'),
    'press-01': (8, 8, 'order', 'min', '94a9baeedc1650d9cdf7436425c6942491713f05a0194e21066841d443e76d33'),
    'press-02': (10, 10, 'order', 'min', '2e73c6c2842bae565055ee37a1cfd0d70c7098fbb5689fec4775b0209ebdec40'),
    'press-03': (12, 12, 'order', 'min', 'fa31dce04408516da4d26c7a47011781f5080f6f4afdb8448d6c4d71837260ad'),
    'press-04': (14, 14, 'order', 'min', '9ab5aa34aacf13877d3605717662a2c301ec65f99cfe16692d54c09f55d198bf'),
    'press-05': (16, 16, 'order', 'min', 'cc619dc37e76d134d249e73b88d2dc0ebcb302b5ef268ffb520040cf6ce7a53e'),
    'press-06': (18, 18, 'order', 'min', '98666f53c3cd2408c0924a9e5aecb55a87e6798c9122eb1d320f40e5ca446497'),
    'press-07': (20, 20, 'order', 'min', 'dd69c9bb936a68012bf1e0b0e7b4a03575c1724b4a15d65129789de3d42a647c'),
    'press-08': (22, 22, 'order', 'min', 'd79224bccfaec8c5257512020ff4c48cca0fddca2b53a387adbf910e5722b36e'),
    'press-09': (24, 24, 'order', 'min', '7b0c9ccf8c340bd52910c824645a36c7eb8586ca034b1f4e3956152e9c86aba0'),
    'press-10': (26, 26, 'order', 'min', 'a44e9dd3ffa0bb9c2a3caedab474f751ab92c6995e2a98ef2055fcf28e082cee'),
    'press-11': (28, 28, 'order', 'min', 'c12d4a0127a204f73e4bad1724f75d17caac09180165eb44ef4d085abd816b07'),
    'press-12': (30, 30, 'order', 'min', '78077a4cca48eda56b560ee480fd5a2dec64edb987e2b98ec7322e5ddb05a735'),
    'press-13': (32, 32, 'order', 'min', 'f682e0924b7745fa98a4c0818f2c13ed31b59eb57f4016f717e49ea49d001cab'),
    'press-14': (34, 34, 'order', 'min', '944a7e3bd94cc4f27ed59be1cf9c69a4817da8893b3f1fe7bf2fb6cea1948b4c'),
    'press-15': (36, 36, 'order', 'min', 'd730842860a0257f3695d353cc03c23525bf70b903060e7b4a4640078bedef02'),
    'press-16': (38, 38, 'order', 'min', '4b6d133185d2799ebfe3a49ecdf4620801987dd3dee6bcd09785795a24851544'),
    'queens-01': (8, 8, 'order', 'min', 'c08a7e5718f4ed255aef76a1cdbf42fe600dbbc811758268a70066050afcc19e'),
    'queens-02': (10, 10, 'order', 'min', '21c49c947ef7c7b30a368f700a3988074000d98196e61fc29424ff86e14d3b2f'),
    'queens-03': (12, 12, 'order', 'min', '25f6da85db0eff066c0d7cbc09dcde9f86df0920f17995d84005dee31f98d024'),
    'queens-04': (14, 14, 'order', 'min', '02c64d7c6afdf2591b8d1026078b810ed661adad26b19636a44203b791e89f69'),
    'queens-05': (16, 16, 'order', 'min', '89fc72cc82abb5988af4ecf785035d586ac93b96266ffd82ade52d36841d2394'),
    'queens-06': (18, 18, 'order', 'min', '72062f957c97f84433e0203919495fd5a14f01592d1a90b7d6cbcf4db64a779b'),
    'queens-07': (20, 20, 'order', 'min', 'ce6787dbd2857e56aeb8e250b3cf622f3d56c9d4941d1fdb1ad45221f60dd594'),
    'queens-08': (22, 22, 'order', 'min', '6aaffb1074fbeb33cd66932727cd1b9bcfedca1bfe91e952ec27230a5e657843'),
    'queens-09': (24, 24, 'order', 'min', '21e842831d13a89ea85da901f2d4ccf376de3f9ad3bc3527a4dc350afcd1cb71'),
    'queens-10': (26, 26, 'order', 'min', 'd56f9b748f6c3400106785d7f0baf310622f1ec86435bcf4049e3fecb5e087bd'),
    'queens-11': (28, 28, 'order', 'min', 'c8e32149150da396421dd3a970c54291b8ba219f1c7d296aa8dddd4bd45ff358'),
    'queens-12': (30, 30, 'order', 'min', 'b759496e5d6130d852250f6342762dd06905b20b1f21bc73c809b95483f84147'),
    'queens-13': (32, 32, 'order', 'min', '40c5c7c1ead5b3fcb9405e03f0d268ff718c88e04c6abac436f3f537104dbb3d'),
    'queens-14': (34, 34, 'order', 'min', '387c74dba1b3aaa0213637a426586088117dd7bc0f573db5a42a50934e7cdaa2'),
    'queens-15': (36, 36, 'order', 'min', '75ecb1ef6c9cac3b5326cb4e067caa693f7ceec70fb481632b5235da6b73666e'),
    'queens-16': (38, 38, 'order', 'min', 'b7f1b1258a6507eca3d47da3afa3003feb18638b2f66d0f320444c1d52e373ed'),
    'refuge-01': (3, 8, 'set', 'max', '4e8107e72e7768e984a8470f16249fa0222c68bb0cdd9873ea0c5ebe69095edd'),
    'refuge-02': (3, 10, 'set', 'max', '24392fbb3137c23d3d5dfc742789094cc622de1265a58a0ebcb2f941c741228c'),
    'refuge-03': (3, 12, 'set', 'max', 'cc4f1b9a9d7ffd401d22a9c661eafacc437ddc03627a440d5a1fa372c1763b0b'),
    'refuge-04': (4, 14, 'set', 'max', 'b93b5caaa329d00bd00744dee1e96ee694e33281a03a148478cdc5c424558c0d'),
    'refuge-05': (4, 16, 'set', 'max', '326dc3c705e611378be508dd04a2d6064e4e6ab1dde6e902e16238e77769d784'),
    'refuge-06': (4, 18, 'set', 'max', '4deffbf0a9520a9199ec22e8443e53005b5161c3314ef0328c144c994e4e476c'),
    'refuge-07': (5, 20, 'set', 'max', 'd963a1bb67dd8188e2585b9c8b0d2fec3e25e32d9b2541cb02c21a30e9a7c009'),
    'refuge-08': (5, 22, 'set', 'max', '417c66881a756639d3d321a5959bc31d816beb0b9e308dec1756d1a92a73ca89'),
    'refuge-09': (5, 24, 'set', 'max', 'cd4ce579287440849cbca5c4fb81a28209c113a24a7dc3236d77bbe3f12bf527'),
    'refuge-10': (6, 26, 'set', 'max', '42739af0ac6402416929cc63fce4acb1854427c47922dd2e4fda02d7ac7f738d'),
    'refuge-11': (6, 28, 'set', 'max', '9b96de116c4562b34097076ffcc15a0a9832dc2e408ed54e7c1d3e7ef6d032a4'),
    'refuge-12': (6, 30, 'set', 'max', 'b037d14ab2284fda997ed9e95524821f53512b2bd53d2857486055a788881493'),
    'refuge-13': (7, 32, 'set', 'max', '5b4312ab8a97c7dce0c864bace50db2ff7730dafae0bd8b168e53aa33efed984'),
    'refuge-14': (7, 34, 'set', 'max', 'e0d25b61cba4cad69143195e62da5fc2dfbef39a1d17074e8fc2c2c00f51c993'),
    'refuge-15': (7, 36, 'set', 'max', '8c9a2ce3d689da7ed35e25eef40562d116268464941827a1b71c111142d4f044'),
    'refuge-16': (8, 38, 'set', 'max', 'a648d1a2875a83376f9ae2a45b187e30bf95e5e2bf50bd98bd82deda8fa19308'),
    'rhythm-01': (6, 22, 'set', 'max', 'af5d7da85c4bd6db6501d8e710fd490e8479cb10b87f95346c54b218dbff6211'),
    'rhythm-02': (7, 31, 'set', 'max', 'c542843f6860fe66b0df908e8db42a229037a37c41c35db4e19ccf83ab995920'),
    'rhythm-03': (8, 41, 'set', 'max', 'e0de5c46e51c48d1013d49c5bfbe5d88a11b28d225f781f2a16ad3814dbc151f'),
    'rhythm-04': (9, 53, 'set', 'max', 'b949a90f068625dd8422a14a8972c3f30ae7fcaea45731c7ee2e31729baca3e0'),
    'rhythm-05': (10, 66, 'set', 'max', '77ea974aaf072e825f04b0f31f9af0a255fb1fbc55842e10a862335295378115'),
    'rhythm-06': (11, 81, 'set', 'max', 'a22703ca6d3b9cfa47bc08063f2aed0c262fb7a9888b721baf5ba23d95e2005c'),
    'rhythm-07': (12, 97, 'set', 'max', '7ed03c4b5189968a772b8b3f0e0b504b8dc4a61748be6aa7a3da0a8ff5f7e22d'),
    'rhythm-08': (13, 114, 'set', 'max', 'c998f196904ab261c03582f19489ad61e01108c07b0156001c90fccd8bbda2d7'),
    'rhythm-09': (14, 133, 'set', 'max', '07606561e5d8c8f4274f3b7b5e30221795205294855eac3bd319fbb12f148d29'),
    'rhythm-10': (15, 154, 'set', 'max', '6fbaedcc53359b5f28c7fb43267b885f6bebf9060eccd8a3e54a7fbdf9abe983'),
    'rhythm-11': (16, 176, 'set', 'max', '550d1bddb099a2b32a72251c4b8d2fdf0265b1a22f7d6bf5a72ec90b04cab972'),
    'rhythm-12': (17, 199, 'set', 'max', '6d93480c4baa6ceccbaa2ba36cb096caf55bc100016cf514594e186fabc9e86e'),
    'rhythm-13': (18, 224, 'set', 'max', '6283fd117530a08f3529eda514cb3882ed08031442df1889677c47ef49412306'),
    'rhythm-14': (19, 250, 'set', 'max', '2c09dcac98b6c488f38c8d8df33c22c257b8fdd49edc2af78df71a2cf8d3b167'),
    'rhythm-15': (20, 278, 'set', 'max', 'a5d90ff1c56ad26a9d59101fde705ea8744e85d2bcfd5a960093298d377c43a3'),
    'rhythm-16': (21, 307, 'set', 'max', '1d3350c174a5adcbc83726531e1a293f7fd29c6c4c2621944aa5836794d7227b'),
    'shade-01': (3, 8, 'set', 'max', '1619d138a593d9f35ef745f78dddcdb9a49c4f089050d36dc7ec63bdcbda9019'),
    'shade-02': (3, 10, 'set', 'max', 'a802b2f5c4f0904f0159ceeb2d1223c71bec9b42ca3718f8d8c6a201b10167c2'),
    'shade-03': (3, 12, 'set', 'max', '89610b9968b8f7503ab1e91d28b56462797e4a86a0ce03514be5d4a19ec12dac'),
    'shade-04': (4, 14, 'set', 'max', 'cbacb9c74052b74c3cfbed14597bad333967758c9db3c888165cba4baa60ed57'),
    'shade-05': (4, 16, 'set', 'max', '957a79b506148ad9463979711cd2cebb1a1927b3671f3ec8008d8af16bfaf63f'),
    'shade-06': (4, 18, 'set', 'max', 'fce6072f2026785cf6b924d33c290bc7736bcff2282a17b9c3018cfc49e0a71f'),
    'shade-07': (5, 20, 'set', 'max', '7c367c3e3760c7d7e9dc5afa512f74e9532bb2e969628dd048b10e04acc10cfa'),
    'shade-08': (5, 22, 'set', 'max', 'f53ef59dfc6e6d2d61e21db5e141c2286f4e4a63bfd20448cf03b55cb730edc8'),
    'shade-09': (5, 24, 'set', 'max', '4204176db339d8e2b5230474913512c0c25c3eba4bd7031d5419aff6217aced0'),
    'shade-10': (6, 26, 'set', 'max', '9f7565484e7262dabed8e66f1c14e810abae2b2145473575113fdfc992869e13'),
    'shade-11': (6, 28, 'set', 'max', 'e6df72a7f97eeabe25825fd86457cac4bdea7bcf40e1d3a4214a9ef05e9ef8d4'),
    'shade-12': (6, 30, 'set', 'max', 'bde84cc2a7c0fd16236f88b62c29894b1fe33889ae8143574c2b71cba08b6495'),
    'shade-13': (7, 32, 'set', 'max', 'bb7b7b967a7898c78cfecdb0f9ffd54ef159733558b1185b2c75ddf0f6fdbdd3'),
    'shade-14': (7, 34, 'set', 'max', 'b771b23324f8dd3c70051a7aba44d711d7a395d639d39ec6e5c081c6747b91f6'),
    'shade-15': (7, 36, 'set', 'max', '449c1cb580749bcf30b6ebbc92e5aadbc0e59e854032fae54fc13461dd0689bd'),
    'shade-16': (8, 38, 'set', 'max', 'd2e61fc014a873ecfb7a916cb4968cb9e124bfb69060368ffe53c618cd37967b'),
    'shelves-01': (8, 8, 'order', 'min', 'd41dbdbd7fbaeeedcc79988d266c0874ba11d00639ef71a892f2c272900b24b5'),
    'shelves-02': (10, 10, 'order', 'min', '7697a4fcfff78379f44aca40bd0f419390326e861ca15c063d7c2a37ea2c9eef'),
    'shelves-03': (12, 12, 'order', 'min', '4db3cf2468e633d05535eb9d0ae02e7b4da864eb0ca39b34a8b6084abf3d9099'),
    'shelves-04': (14, 14, 'order', 'min', 'c65929acee7421ea0400eb8500d9433ab463d715302baa79a2c75370860f776a'),
    'shelves-05': (16, 16, 'order', 'min', 'f72fd83ca56c2ea751370c64bee4b7a6c547b172937c645463a2a3de90277048'),
    'shelves-06': (18, 18, 'order', 'min', 'c2d01d147bd057e8592991ed02079c1147cef1fa58a02c55ce25e25a99ea55bf'),
    'shelves-07': (20, 20, 'order', 'min', '3517a48962ba1538f085b2ead8d4a0c1d85c631a471d25da641fbc402d92dc32'),
    'shelves-08': (22, 22, 'order', 'min', '800929b906cbee370329ffa16112cc8c9a83895f468a9c3b7e59b5f885b6b9e2'),
    'shelves-09': (24, 24, 'order', 'min', '291b7c1a52817c460852820d7880d2e6c19e656a81c0a56192e22ab544c52a4d'),
    'shelves-10': (26, 26, 'order', 'min', '93f3953d858d6a8234db63a16f84dbae8623c3b002a06e5c8bad9bbd3951c685'),
    'shelves-11': (28, 28, 'order', 'min', 'ab373b9d137418cce586e3a0f0ee04af234102e9b75f43c3c6c2d4c8ca67d8fe'),
    'shelves-12': (30, 30, 'order', 'min', '0982c7569646fb21d9a5d2230b4b621b585636f4b1fd8ce4e919a4ae84ca993a'),
    'shelves-13': (32, 32, 'order', 'min', '9aa93078d20c775bb7462c0e4d25cd36168c4fdd1cc19c2f3cce7245bc343925'),
    'shelves-14': (34, 34, 'order', 'min', '1261c09a12f4edef4b58d6bacfd99c7e04d94785aa1d57a476122f4a7f6e83cf'),
    'shelves-15': (36, 36, 'order', 'min', '6e9b51d4292e8209f538b749add46b025066c9944509e197fb90742eb1cf636e'),
    'shelves-16': (38, 38, 'order', 'min', '4ce4560322a36566db854e67a73f855452a32adf2ef749b3ccd7784384295481'),
    'solar-01': (3, 8, 'set', 'min', '88def62a6da01b333a33677e6702054b7db52a7e7ae09d57ec6287fbbc48a583'),
    'solar-02': (3, 10, 'set', 'min', '76ca7616d3d11fa79fbef49e4bc96ab3d50a836b6e261d43f42cba2b82266b43'),
    'solar-03': (3, 12, 'set', 'min', 'e3532215468cd40f62e380c95c63596844178a140cd8ab892cb74964bcd8746f'),
    'solar-04': (4, 14, 'set', 'min', 'f02069de9aa916fa05ec05c967c308848a086f6623b0f8895ed783a2fe22a092'),
    'solar-05': (4, 16, 'set', 'min', '8a885a6854367ec00a18dd6f81a560fa7fc38c2f0b3a7fb1f95814b76cbc57e7'),
    'solar-06': (4, 18, 'set', 'min', '78e21aa8c9d97dda2f152bbe6ba2e932d46a075d05fe418b2aefe0f8230adbdf'),
    'solar-07': (5, 20, 'set', 'min', '92913fa25b741762f21b708338995b71166314fed318234360aa0d38d8bf6cbc'),
    'solar-08': (5, 22, 'set', 'min', '9c898ee8bf44a6612202f16ee075c5956bedb49fe0f7147673f839846a1e47a5'),
    'solar-09': (5, 24, 'set', 'min', '85528bb34d2cd72089da273f11670fb127435a562922e577ffb002b0be62c744'),
    'solar-10': (6, 26, 'set', 'min', '4feefc2efb5ca5bd014a2b2c3fc90ffb9cd21f7aa4c8108132fb22272dc50685'),
    'solar-11': (6, 28, 'set', 'min', 'b0cf70b9ca5b871f37c85fd822c46ea9e4a062aeaaac8e03cdfa7e17a054fbe7'),
    'solar-12': (6, 30, 'set', 'min', 'efca47ef491ec493d19f33718f24239d5118d658c31ed2cca74a4a34fe12e937'),
    'solar-13': (7, 32, 'set', 'min', '5031fd0c92e0dfae428d02f849f3269287efe2b73b325d348aa189dd770e4a30'),
    'solar-14': (7, 34, 'set', 'min', '6ee96e53ec6e3bd34208224b8bac9c8844fa312ef3ee2d1b0f17245566b74da4'),
    'solar-15': (7, 36, 'set', 'min', 'c5e3d28e2eecc8913c580cf1a36ee7ff920b27d56bf6646b159da2c6199fd190'),
    'solar-16': (8, 38, 'set', 'min', 'b340c172970aa8326d98cff5cc9b77f7a1ace99e2517571117f4ccebd748e923'),
    'strings-01': (8, 8, 'order', 'min', 'ff170442ccf0457c400543598ceaafcb64888a2c8a81a9a63a8f0be9c4cae797'),
    'strings-02': (10, 10, 'order', 'min', 'ccaf77d80c890a5aa8e7f9f973375c4cea92515d5665184f09440c39b68c8ffe'),
    'strings-03': (12, 12, 'order', 'min', 'c0e5f2021e902a2f74175c7aed86363a837a0b35afa3fd7f34fb1704a5ca8195'),
    'strings-04': (14, 14, 'order', 'min', '3e6a4105e600a6b9aee16b8c920b79f13311ffb4ff35a5efc6bbf16d8a5db2ed'),
    'strings-05': (16, 16, 'order', 'min', '1f58064659a28a4118f4308b695f065e3e96c57aacda8894aea1d4be341f8ac7'),
    'strings-06': (18, 18, 'order', 'min', '4b5ed744f39fbdc430964c0b73f57d325994724816d3e97bbd4cfcd9c443bd17'),
    'strings-07': (20, 20, 'order', 'min', 'ae6fc5605b947d427b535d65c41db20b4364b2f438d6f11c1630de996094868b'),
    'strings-08': (22, 22, 'order', 'min', '79a0deedef7dcc962bf5420ed350491355c3b535f12371d20d0d38b0486e5745'),
    'strings-09': (24, 24, 'order', 'min', 'a775d29beb4f0f58a2e77323b73dfc90995c608c02fb598c67dff74664997543'),
    'strings-10': (26, 26, 'order', 'min', 'fa3f1252a7cc8390e7eea84a21f716c83149bfa5dcaf102efe848cb215323eec'),
    'strings-11': (28, 28, 'order', 'min', '966f30f129317dcb50db1ab381cf0ad08c85d610f81c1f304eee0f6baccc21fe'),
    'strings-12': (30, 30, 'order', 'min', '8462eb05a1d9ee14d7a5af65f5e6ae87f7fed950876831ecc19c7727613054e9'),
    'strings-13': (32, 32, 'order', 'min', '875abfcee6506da11d33fff5571a307f59fe5c4ca7e15687a0286c9eb793fe61'),
    'strings-14': (34, 34, 'order', 'min', '725cdf4eeee79887a400c87523904650c16ed395be19f0abaff63ff30ee16629'),
    'strings-15': (36, 36, 'order', 'min', 'c76d0fb66ef3a38f4f998f13ac8574ecf7092a9b443768808b86e8cb53f776ee'),
    'strings-16': (38, 38, 'order', 'min', 'ffe20f9ced365e6e51898a9af92dbc39b01487e1ac8d96b3e43d851e29986405'),
    'triangle-12': (24, 1000001, 'assign', 'max', '725ad85090cd50416138026ce1294496b50b8f8c2c42fab550425c8fd7fc17a1'),
    'triangle-13': (26, 1000001, 'assign', 'max', 'ae960ea76ff2754a53324b2c31a653a646708055f45ed54f1fc410d800a90f3f'),
    'triangle-14': (28, 1000001, 'assign', 'max', '2e83473cd3d35efc112c1883dbce55aaed6a0ed22a64ea7ae5f47a1b39e7dc8e'),
    'triangle-15': (30, 1000001, 'assign', 'max', '233ae335a386bf21ac1887fcf738ffa2f78586bbaeba2dde103a968dbb240efe'),
    'triangle-16': (32, 1000001, 'assign', 'max', '1a5166a0abaa97ec52af512e7c7a364ce1c3861ea524895b433d8583cd521685'),
    'triangle-17': (34, 1000001, 'assign', 'max', '189dce067caebc809835fa0a2527d3d8e446978a7cb66fcb054b06d51608445f'),
    'triangle-18': (36, 1000001, 'assign', 'max', 'dc51af06c31a47ba73d45f4a784827f1b83f6af6418e2b2dc6a0e51f871172d0'),
    'wetland-01': (3, 8, 'set', 'min', '4ccffd5a2bf8824be22f0767c9ec8cc75e9bbbd270a1badc58e8ede09c9d84e0'),
    'wetland-02': (3, 10, 'set', 'min', 'b1b459a3d1f669dd3ead073211dbe432507b9fe50dc05323590dc54740f43f0d'),
    'wetland-03': (3, 12, 'set', 'min', '11f8ec7c493067f5868c945d9e8757a5c5692b4ab0a96f064dd931696d14fb3d'),
    'wetland-04': (4, 14, 'set', 'min', 'dead52088caa3debce32cfaceb6a6fb01433bf16a20c93363daf585b819b06c8'),
    'wetland-05': (4, 16, 'set', 'min', 'a3b8dce334af1ee76071774896652d48c857222750cc84b579a3fa81d9944f3a'),
    'wetland-06': (4, 18, 'set', 'min', 'b9d1c1adbad0728289d51042077cb2d725e45a2d880d06f50e78b03886284713'),
    'wetland-07': (5, 20, 'set', 'min', 'fe1084b8585badca2deecbccc7a75332b93a0ea14219564f98de1d3be1b4dc40'),
    'wetland-08': (5, 22, 'set', 'min', '2f9cd9c10b2e3a2663bd925e11ec14f83bbb03e0533b8c7347a8bbe512e657f9'),
    'wetland-09': (5, 24, 'set', 'min', '5aa0b62bdcddb132385e909e9a614fb4e24ce9ae159ae60e360bf981eae47f30'),
    'wetland-10': (6, 26, 'set', 'min', '0421df44a79c6142b78322f3d663b0c6fa004d8ada8989cc39ee1e6216a4733f'),
    'wetland-11': (6, 28, 'set', 'min', '870173a73b9ea7402272b7844b91f3a34dfa4653c05006fc99457175fb7daa17'),
    'wetland-12': (6, 30, 'set', 'min', 'e57048b08a149e79f6447025a0a5453b16c277ce416b4e414db7b85b8ed3715e'),
    'wetland-13': (7, 32, 'set', 'min', 'c868f2f4464c99d3abe617aeea6b989ac97ee42fa5d74c4c6268bf61a5cfb160'),
    'wetland-14': (7, 34, 'set', 'min', 'a00cf56928b2b81dbae53a968a550e13d89d30965a1df7ae1ee2fde33e377d84'),
    'wetland-15': (7, 36, 'set', 'min', 'fb817b10f42a36afe5c20763d0e08e5f109ab951bb33e959049179489b2fd027'),
    'wetland-16': (8, 38, 'set', 'min', '0b1662e01eaeff6e632f589063a4c38fba4cbd25f140e8adff98a796b30c3bf5'),
    'wind-01': (3, 8, 'set', 'max', '1b0d94915149febfcd8e21b3c21031a79de55b869501acca6fff6d8f5e991bc7'),
    'wind-02': (3, 10, 'set', 'max', '6d23b501ef3cd96ded91c2da597f9485630cb12e63333e9ea6f8a8ca9715c916'),
    'wind-03': (3, 12, 'set', 'max', 'bbffc1812e03d33823ba2b75791e29236114474771c28f60513b0978e7dfebee'),
    'wind-04': (4, 14, 'set', 'max', '50ab5bbe7ec6ecd0c1302d65b7a860d251f3f74f8720da27165f46068d342ec9'),
    'wind-05': (4, 16, 'set', 'max', 'f525e918953fb7b3a84e74b18e4e2e29e9c6cb62b9752fd19563e19c820c69cf'),
    'wind-06': (4, 18, 'set', 'max', '214ad01fbcf607c40e01618eabe702d184a138ba708d065fb3e2bbb8190d3cf5'),
    'wind-07': (5, 20, 'set', 'max', '298cb58234cce73d6678f871b11acd41ad493c832f2bec8c0a29072f5691eec3'),
    'wind-08': (5, 22, 'set', 'max', 'd9044c9f3d2e8e995829c674bca8fc2357afcc867c1f9d60dbffe6f16bc38fa1'),
    'wind-09': (5, 24, 'set', 'max', '334d7568ba6c8ac1311092f9e7b9357bf4ea9ec08a06eda314e61e5d4af665f0'),
    'wind-10': (6, 26, 'set', 'max', '1a4c13277b16f5350cda502a47912102a187c379d18b1d418ec5e795a50ffc2c'),
    'wind-11': (6, 28, 'set', 'max', 'ee47d78ca2cb06cd22fe99fb2a61c2adf0b22cc87911b523d804794d2afc8299'),
    'wind-12': (6, 30, 'set', 'max', '8255c3efddb81ccf0bba9948557b9be5617afc38a580d1d4e5968738bea4cadd'),
    'wind-13': (7, 32, 'set', 'max', '84c1e6a246dc8f8ed81b2c298ff2f251862ef8b3d1cb6274a44c3eca78e400e9'),
    'wind-14': (7, 34, 'set', 'max', '1f054fbb27a27844d326b18311004082d52007d6b5e3f9e27d0c9bd6917a5d47'),
    'wind-15': (7, 36, 'set', 'max', 'cd7b8ae9dd63ea98cd745a0ca8d9e2049fa511579a35c70de2f0dc21c74a4496'),
    'wind-16': (8, 38, 'set', 'max', '862be534d44a82372ed57bbe44ab9561b35a7181f986a8881d555c62f9f5c534'),
    'workers-01': (8, 3, 'assign', 'min', '182b029907ec369fd8903dd6512175ac58c420cd5880715488a1907d590d52a1'),
    'workers-02': (10, 3, 'assign', 'min', '4b8e244900e587b93022ea7ae62906d74039394c3b462b1295c982633e948337'),
    'workers-03': (12, 3, 'assign', 'min', 'bed1915e5192160b52bbba4c39ea4bbd2a6bcd9833ca64b35699dbdf9dde4197'),
    'workers-04': (14, 3, 'assign', 'min', 'e4230c53c29e292dadfdb46abd86510e77eccccd3b3856781e532efdf6607b77'),
    'workers-05': (16, 4, 'assign', 'min', '1fc6a8ec454ee6805e62c27f82167534dcde57a9ed0a2665dfa1575d0e3c0a23'),
    'workers-06': (18, 4, 'assign', 'min', '627ce94a3743aa3577def663630bb0b745b7eec9819e9e610b13948bed556288'),
    'workers-07': (20, 4, 'assign', 'min', 'd1d8b50dbbd3be1eca7ff85990b35f6a04dc73f071a96cd6f52bcfdfc1e6841b'),
    'workers-08': (22, 4, 'assign', 'min', '910f96a01bf2efddc12849c7129f1139159709cfb1c8223bf0c516d311fa136d'),
    'workers-09': (24, 5, 'assign', 'min', 'b027ad52047d45cc35f41cac1f35bd04413e4dc75e833667a0674f013f865ce7'),
    'workers-10': (26, 5, 'assign', 'min', 'c48a6ec3c47ae1888a00e0fe2a7bedb67aeac54f3a12ea08145dfbfb6f1beb75'),
    'workers-11': (28, 5, 'assign', 'min', 'f883b02e6ebe029181b2c68d02bffe01b8ec1454107bfce5cc2d3e823b4d408e'),
    'workers-12': (30, 5, 'assign', 'min', '5e5859de76d2e5621411230db1989f953ae10d30b433c4065b2dd5d87a2e3692'),
    'workers-13': (32, 6, 'assign', 'min', '4e82e38e7921fd75a5a429b05936fa27d25c7a236c39f8a389ed0204acc28e21'),
    'workers-14': (34, 6, 'assign', 'min', 'd7b89d77f66d283079029cbce16502660c8d3291f8d8bf6d63d71cef2fecbba9'),
    'workers-15': (36, 6, 'assign', 'min', '765030ed96b95cf75e9476835809b435c475ef31be26932fb4c06930e2310e94'),
    'workers-16': (38, 6, 'assign', 'min', 'c65d498ba47e627e32ae3917dda1733d63e5674917ab69b3fdfb4fb29f68107c'),
}

if __name__ == "__main__":
    main()
