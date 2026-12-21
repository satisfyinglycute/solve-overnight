"""Offline audit for the 75-by-75 repair experiment. Requires Python 3.10+ and a C compiler."""
from itertools import combinations
import argparse, json, pathlib, re, subprocess, tempfile, os
root=pathlib.Path(__file__).resolve().parent
def verify_core(cells):
    assert len(set(cells))==len(cells)==148 and all(0<=x<5625 for x in cells)
    xy=[(x%75,x//75) for x in cells]
    for (a,b),(c,d),(e,f) in combinations(xy,3):
        if (a-e)*(d-f)==(c-e)*(b-f):
            raise ValueError("A core contains a triple")
def run():
    p=argparse.ArgumentParser()
    p.add_argument("--through",type=int,default=6,choices=range(12))
    p.add_argument("--core",type=int,choices=range(4))
    p.add_argument("--engine",choices=("sieve","rings"),default="sieve")
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        exe=pathlib.Path(d)/("test.exe" if os.name=="nt" else "test")
        subprocess.run([os.environ.get("CC","cc"),"-std=c11","-O3",str(root/(a.engine+".c")),"-o",str(exe)],check=True)
        for i in ([a.core] if a.core is not None else range(4)):
            src=root/("core%d.txt"%i)
            verify_core(list(map(int,src.read_text().split())))
            result=subprocess.run([str(exe),str(src),str(a.through)],check=True,text=True,stdout=subprocess.PIPE)
            print("core",i,result.stdout,flush=True)
            actual=[int(v) for v in re.findall(r"^excluded k=(\d+) ",result.stdout,re.M)]
            if actual!=list(range(a.through+1)) or "FOUND" in result.stdout:
                raise ValueError("Inspect the output. Exclusion incomplete or candidate found.")
if __name__=="__main__":run()
