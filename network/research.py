#!/usr/bin/env python3
"""Solve Overnight. Python 3.10+. No third-party modules or credentials.
Default use checks a trial locally. Only --publish requests live work.
"""
import argparse, hashlib, json, math, re, sys, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

BASE = 'https://solveovernight.org/api/v1/network/lab'
VERSION = 'balanced75-1'
AXES = [[4,8,16,32],[0,30,65,90],[0,2,5,9],[0,10,30,60],[0,20,50,80]]
def generator(seed):
    def draw(n):
        nonlocal seed
        seed = (1664525*seed+1013904223) & 0xffffffff
        return (seed >> 8) % n
    return draw

def shuffle(a, draw):
    for j in range(len(a)-1,0,-1):
        i=draw(j+1)
        a[j],a[i]=a[i],a[j]

def initial(core, seed):
    draw=generator(seed)
    n=13+draw(6)
    keep=core[:]
    shuffle(keep,draw)
    keep=keep[n:]
    def holes(axis):
        counts=Counter(axis(z) for z in keep)
        return [j for j in range(75) for _ in range(2-counts[j])]
    xx,yy=holes(lambda z:z%75),holes(lambda z:z//75)
    for _ in range(128):
        shuffle(xx,draw)
        patch=[75*y+x for x,y in zip(xx,yy)]
        if len(set(patch))==len(patch) and not set(core).intersection(patch):
            return keep+patch
    raise ValueError('No balanced start')

def verify(board,core):
    if len(board)!=150 or len(set(board))!=150 or any(type(z)!=int or not 0<=z<5625 for z in board):
        raise ValueError('Invalid board')
    if len(set(core)-set(board))<13:raise ValueError('Too close to core')
    for coord in ([z%75 for z in board],[z//75 for z in board]):
        if set(Counter(coord).values())!={2}:raise ValueError('Unbalanced')
    total=0
    for i,p in enumerate(board):
        counts={}
        for q in board[:i]:
            dy,dx=p//75-q//75,p%75-q%75
            g=math.gcd(dx,dy)
            if dx<0 or (dx==0 and dy<0):g=-g
            key=(dx//g,dy//g)
            total+=counts.get(key,0)
            counts[key]=counts.get(key,0)+1
    return total

# A primitive direction through the pivot is a line. Cache its integer index.
DIR=[0]*22201
for y in range(-74,75):
    for x in range(-74,75):
        if x or y:DIR[11100+149*y+x]=abs(149*y+x)//math.gcd(x,y)
def pack(z):return z+74*(z//75)

def search(start, core, seed, policy, deadline):
    width,local,tenure,noise,focus=policy
    draw=generator(seed^0xace712bd)
    board=start[:]
    pos=list(map(pack,start))
    fixed=set(core)
    busy=set(board)
    tabu=[0]*150
    missing=low=len(fixed-busy)
    value=best=verify(board,core)
    saved=sorted(board)
    trace=[[0,value]]
    stale=checked=0
    def cost(q,skip,other=-1,extra=-1):
        base=11100-q
        lines={DIR[base+extra]:1} if extra>=0 else {}
        triples=0
        for h,v in enumerate(pos):
            if h==skip or h==other:continue
            key=DIR[base+v]
            n=lines.get(key,0)
            triples+=n
            lines[key]=n+1
        return triples
    for step in range(1,512//width+1):
        if not best:break
        if time.monotonic()>=deadline:raise TimeoutError()
        loose=draw(100)<focus
        free=[i for i,z in enumerate(board) if z not in fixed]
        weights={i:cost(pos[i],i) for i in free if tabu[i]<=step}
        if loose:weights={k:int(v>0) for k,v in weights.items()}
        mx=max(weights.values(),default=-1)
        pool=[k for k,v in weights.items() if v==mx] or free
        i=pool[draw(len(pool))]
        a=board[i]
        loss=cost(pos[i],i)
        seen=set()
        winner=None
        for n in range(width):
            for t in range(300):
                j=t-150 if t>=150 else (free[draw(len(free))] if draw(100)<local else draw(150))
                if j==i or j in seen:continue
                b=board[j]
                c,d=a-a%75+b%75,b-b%75+a%75
                if c in busy or d in busy:continue
                dist=missing+int(b in fixed)-int(c in fixed)-int(d in fixed)
                if dist>=13:break
            else:raise ValueError('No legal exchange')
            seen.add(j)
            checked+=1
            score=value-loss-cost(pos[j],i,j)+cost(pack(c),i,j)+cost(pack(d),i,j,pack(c))
            move=(score,j,c,d,dist)
            if winner is None or score<winner[0]:
                winner,ties=move,1
            elif score==winner[0]:
                ties+=1
                if draw(ties)==0:winner=move
            if draw(n+1)==0:random_move=move
        value,j,c,d,missing=random_move if stale>=3 and winner[0]>=best and draw(100)<noise else winner
        low=min(low,missing)
        busy.difference_update((a,board[j]))
        busy.update((c,d))
        board[i],board[j]=c,d
        pos[i],pos[j]=pack(c),pack(d)
        tabu[i]=tabu[j]=step+tenure+1
        stale+=1
        if value<best:
            best,saved,stale=value,sorted(board),0
            trace.append([checked,value])
    if verify(saved,core)!=best:raise ValueError('Incremental score mismatch')
    return dict(score=best,cells=saved,trace=trace,minimum=low,checked=checked)

def compare(p,deadline=float('inf')):
    core,seed=p['core'],p['seed']
    if p['version']!=VERSION or type(seed)!=int or not 0<=seed<2**32 or len(core)!=148 or len(set(core))!=148 or any(type(z)!=int or not 0<=z<5625 for z in core):
        raise ValueError('Bad task')
    if any(max(Counter(v).values())>2 for v in ([z%75 for z in core],[z//75 for z in core])):raise ValueError('Bad core')
    for policy in (p['control'],p['challenger']):
        if len(policy)!=5 or not all(type(v)==int and v in axis for v,axis in zip(policy,AXES)):raise ValueError('Unknown policy')
    start=p.get('start') or initial(core,seed)
    return [search(start,core,seed,policy,deadline) for policy in (p['control'],p['challenger'])]

class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def call(path,deadline,body=None):
    left=deadline-time.monotonic()
    if left<0.4:raise TimeoutError()
    req=urllib.request.Request(BASE+path,None if body is None else json.dumps(body,separators=(',',':')).encode(),
        {'Content-Type':'application/json','User-Agent':'SolveOvernight-Balanced/1'})
    with urllib.request.build_opener(Direct).open(req,timeout=min(10,left)) as resp:
        return json.loads(resp.read(65536))

def receipt_id(task,answer):
    values=[[v['score'],v['cells'],v['trace'],v['minimum'],v['checked']] for v in answer]
    fields=[task[k] for k in ['version','generation','slot','seed','core','start','control','challenger']]+[values]
    return hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()[:32]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--publish',action='store_true',help='reserve and publish anonymous paired trials')
    p.add_argument('--seconds',type=int,default=60)
    p.add_argument('--limit',type=int,default=1)
    p.add_argument('--replay',help='check a saved receipt JSON file offline')
    p.add_argument('--receipt',help='fetch one receipt by its public 32-character identifier')
    a=p.parse_args()
    if not 20<=a.seconds<=1800 or not 1<=a.limit<=100 or sum(map(bool,[a.replay,a.receipt,a.publish]))>1:p.error('Check the time, limit and mode')
    end=time.monotonic()+a.seconds
    if not a.publish:
        if a.receipt and not re.fullmatch('[0-9a-f]{32}',a.receipt):p.error('Invalid receipt')
        data=json.loads(Path(a.replay).read_text(encoding='utf-8')) if a.replay else call('/results/'+a.receipt if a.receipt else '/sample',end)
        answer=compare(data['task'],end)
        if (a.receipt or a.replay) and (answer!=data['answer'] or receipt_id(data['task'],answer)!=data['id'] or (a.receipt and data['id']!=a.receipt)):raise ValueError('Independent replay disagrees')
        print('Replayed',*[x['score'] for x in answer],'conflicts. No submission.')
        return
    for _ in range(a.limit):
        seconds=min(300,int(end-time.monotonic())-1)
        if seconds<15:break
        try:offer=call('/claim',end,dict(accept=True,seconds=seconds,version=VERSION))
        except urllib.error.HTTPError as e:
            if e.code in (409,429):print('Queue full or paused.');break
            raise
        token=offer['run']
        if not re.fullmatch('[0-9a-f]{32}',token):raise ValueError('Invalid ticket')
        sent=False
        try:
            answer=compare(offer['task'],end-4)
            payload=dict(run=token,answer=answer,publish=True)
            sent=True
            try:rec=call('/submit',end,payload)
            except (TimeoutError,urllib.error.URLError) as e:
                if getattr(e,'code',500)<500 or time.monotonic()>end-2:raise
                rec=call('/submit',end,payload)
            if receipt_id(offer['task'],answer)!=rec['id'] or rec['answer']!=answer or rec['task']!=offer['task'] or not re.fullmatch('[0-9a-f]{32}',rec['id']):raise ValueError('Receipt mismatch')
            print('https://solveovernight.org/network/trials/'+rec['id'],*[x['score'] for x in answer],flush=True)
        finally:
            if not sent and time.monotonic()<end-1:call('/release',end,dict(run=token))

if __name__=='__main__':
    try:main()
    except urllib.error.HTTPError as exc:sys.exit('Queue returned HTTP '+str(exc.code)+'. Leases expire automatically.')
    except (TimeoutError,urllib.error.URLError):sys.exit('Network or time limit reached. Leases expire automatically.')
