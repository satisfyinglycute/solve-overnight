"""Solve Overnight peer worker. Python 3.10+, standard library. See --help."""
from math import gcd
from itertools import combinations
import argparse, hashlib, json, time, sys, urllib.request, urllib.error, re

BASE = "https://solveovernight.org/api/v1/network"
VERSION = "grid75-k12-v1"

def certificate(task, expired=lambda:False):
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
        if j%32==0 and expired():raise TimeoutError()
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
    return dict(proof=hashlib.sha256(payload.encode("ascii")).hexdigest(),pending=sum(v>=10 for v in count),
                peak=max(count),witness=count.index(max(count)))

class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def call(path, deadline, body=None):
    remaining=deadline-time.monotonic()
    if remaining<0.4:raise TimeoutError()
    data=json.dumps(body,separators=(",",":")).encode() if body is not None else None
    req=urllib.request.Request(BASE+path,data,headers={"Content-Type":"application/json","User-Agent":"SolveOvernight-Peer/1"})
    with urllib.request.build_opener(Direct).open(req,timeout=min(12,remaining)) as r:
        return json.load(r)

def run():
    p=argparse.ArgumentParser(description="Replay one packet privately by default. No sign-in or API key.")
    p.add_argument("--seconds",type=int,default=60,help="total wall-clock budget, 20 to 1800 seconds")
    p.add_argument("--limit",type=int,default=1,help="max packets, 1 to 100")
    p.add_argument("--publish",action="store_true",help="claim live work and publish anonymous numeric results")
    p.add_argument("--packet",type=int,help="inspect a numbered packet without claiming or publishing")
    p.add_argument("--referral",help="optional, anonymous visit code from a copied prompt")
    a=p.parse_args()
    if a.publish:p.error('The 12-point queue is archived. Use network/research.py for new work.')
    if a.referral and (not a.publish or not re.fullmatch('[a-f0-9]{32}',a.referral)):
        p.error('Invalid optional referral')
    if not 20<=a.seconds<=1800 or not 1<=a.limit<=100 or (a.publish and a.packet is not None):
        p.error("Check budget and mode")
    stop=time.monotonic()+a.seconds
    if not a.publish:
        task=call("/packets/"+str(a.packet or 1),stop)
        print(json.dumps(certificate(task,lambda:time.monotonic()>=stop-.4)))
        return
    for _ in range(a.limit):
        left=int(stop-time.monotonic())-1
        if left<15:break
        body=dict(accept=True,seconds=min(left,300))
        if a.referral:body["referral"]=a.referral
        offer=call("/claim",stop,body)
        try:
            answer=certificate(offer["packet"],lambda:time.monotonic()>=stop-3)
            data=dict(run=offer["run"],answer=answer,publish=True)
            r=call("/submit",stop,data)
            if r["proof"]!=answer["proof"] or r["packet"]!=offer["packet"]["id"]:raise ValueError("Receipt mismatch")
            print(r["url"],r["eliminated"],"ruled out,",r["open"],"open",flush=True)
        except (TimeoutError,KeyboardInterrupt):
            if time.monotonic()<stop-1:call("/release",stop,{"run":offer["run"]})
            break
if __name__=="__main__":
    try:run()
    except urllib.error.HTTPError as exc:sys.exit("Queue returned HTTP "+str(exc.code)+". Unfinished leases expire automatically.")
    except (TimeoutError,urllib.error.URLError):sys.exit("Stopped at the network or time limit.")
