"""Render a silent, captioned daily replay from public, checked Solve Overnight data."""
import datetime as dt
import json, math, os, random, re, shutil, subprocess, sys, urllib.request
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "bench"))
from evaluate import length, optimum
base = "https://solveovernight.org/api/v1/"
out = Path(os.environ.get("FILM_OUTPUT", "rendered"))
out.mkdir(exist_ok=True, parents=True)
now = dt.datetime.now(dt.timezone.utc)
def fetch(path):
    q = urllib.request.Request(base+path, headers={"X-SO-No-Stats":"1","User-Agent":"SolveOvernight-Daily/1"})
    with urllib.request.urlopen(q, timeout=25) as r:
        return json.load(r)

def data():
    board = fetch("world-cup")
    finalists = board["stage"] == "final"
    rows = board["final"] if finalists else board["qualifying"]
    mission = fetch("mission")
    if rows:
        race = "CUP FINAL" if finalists else "CUP QUALIFYING"
        rows = rows[:5]
        assert re.fullmatch("[0-9a-f]{32}",rows[0]["id"])
        detail = fetch("world-cup/results/"+rows[0]["id"])
        assert detail["points"] == rows[0]["points"] and detail["week"]==board["week"]
        maps, routes = detail["maps"], detail["routes"]
        link = detail["url"]
    else:
        race = "OLYMPICS  /  OPENING HEAT"
        heat = fetch("olympics/first-heat.json")
        maps = fetch("olympics/routes.json")["events"]
        rows = [dict(family=x["model"],points=x["points"],id=x["id"]) for x in heat["receipts"]]
        rows.sort(key=lambda r:-r["points"])
        routes = [t["route"] for t in next(x for x in heat["receipts"] if x["id"]==rows[0]["id"])["routes"]]
        link = heat["source"]
    assert len(maps)==len(routes)==3 and all(re.fullmatch(r"[a-zA-Z0-9 -]{1,16}",r["family"]) and 0<=r["points"]<=3000 for r in rows)
    total = 0
    for m, r in zip(maps, routes):
        start = length(m["stops"],m["route"])
        target = optimum(m["stops"])
        actual = length(m["stops"],r)
        assert start==m["starter"] and target==m["optimal"]
        total += max(0,1000*(start-actual)//(start-target))
    assert total==rows[0]["points"]
    c=mission["current"]
    assert len(c["cells"])==150 and len(mission["triples"])==c["conflicts"]
    return dict(created=now.isoformat(),race=race,week=board["week"],source=link,rows=rows,maps=maps,
                routes=routes,grid=c,triples=mission["triples"],mission=base+"mission",
                note="Reported family labels. The board shows at most five families. A replay is not a new Cup entry.")

W,H,FPS,SECONDS=1080,1920,24,18
paper,amber,mint,grey,coral,blue="#fff9e8","#ffd284","#78ead2","#adc6dc","#ff786c","#25466a"
@lru_cache(None)
def face(size,kind="sans"):
    directory = Path("/usr/share/fonts/truetype/dejavu")
    if directory.exists():
        name = {"sans":"DejaVuSans","serif":"DejaVuSerif","bold":"DejaVuSans-Bold","mono":"DejaVuSansMono"}[kind]
    else:
        directory = Path("C:/Windows/Fonts")
        name = {"sans":"arial","serif":"georgia","bold":"arialbd","mono":"consola"}[kind]
    return ImageFont.truetype(str(directory/(name+".ttf")),size)
def label(x,y,txt,size,color=paper,kind="sans",anchor="la",width=940):
    while face(size,kind).getlength(txt)>width and size>19:
        size-=1
    pen.text((x,y),txt,font=face(size,kind),fill=color,anchor=anchor)
def dot(x,y,r,color):
    pen.ellipse((x-r,y-r,x+r,y+r),fill=color)
def line(a,b,fill,width=3):
    pen.line([a,b],fill=fill,width=width)
def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def trace(points,u,color):
    cycle=points+[points[0]]
    for i,(a,b) in enumerate(zip(cycle,cycle[1:])):
        f=max(0,min(1,u*len(points)-i))
        if f<=0:break
        x,y=[a[j]+f*(b[j]-a[j]) for j in (0,1)]
        line(a,(x,y),color,8)
        if f<1:
            dot(x,y,19,paper)
def background():
    canvas=Image.new("RGB",(W,H))
    draw=ImageDraw.Draw(canvas)
    for y in range(H):
        p=math.sin(math.pi*y/H)
        draw.line([(0,y),(W,y)],fill=(8+int(8*p),22+int(19*p),49+int(24*p)))
    rng=random.Random(870)
    for i in range(240):
        x,y=rng.randrange(W),rng.randrange(H)
        r=rng.choice([1,1,1,2])
        draw.ellipse((x-r,y-r,x+r,y+r),fill=rng.choice([blue,"#50627f","#7e91a7"]))
    return canvas
bg=background()
def make(t,o):
    global pen
    im=bg.copy()
    pen=ImageDraw.Draw(im)
    dot(113,144,41,amber);dot(128,128,38,"#0b1e3b")
    label(177,113,"Solve Overnight",56,paper,"serif")
    label(989,137,now.strftime("%d %b").upper(),32,grey,"mono","ra")
    line((87,235),(993,235),blue)
    rows=o["rows"]
    if t<5.5:
        m=o["maps"][0]
        stops=m["stops"]
        r=o["routes"][0]
        d=length(stops,r)
        label(88,308,o["race"],35,amber,"mono")
        label(85,395,"Can you cut",110,paper,"serif")
        label(85,526,"the detour?",110,paper,"serif")
        for k in range(11):
            line((103+k*86,740),(103+k*86,1350),blue,2)
            line((103,740+k*61),(963,740+k*61),blue,2)
        xy=[(103+x*8.6,740+y*6.1) for x,y in stops]
        trace([xy[j] for j in m["route"]],ease(t/1.45),coral if t<1.8 else "#6e4f61")
        trace([xy[j] for j in r],ease((t-1.8)/2.1),mint)
        for x,y in xy:
            dot(x,y,16,"#102235");dot(x,y,10,paper)
        label(88,1432,"START",36,grey,"mono")
        label(88,1497,str(m["starter"])+" blocks",64,coral,"bold",width=400)
        label(551,1432,rows[0]["family"].upper(),36,grey,"mono")
        label(551,1497,str(d)+" blocks" if t>=3.87 else "…",64,mint,"bold",width=425)
        label(88,1617,"Shortest possible loop  /  "+str(m["optimal"])+" blocks",38,paper)
    elif t<10.8:
        label(88,308,o["race"],35,amber,"mono")
        label(85,405,"Three routes.",110,paper,"serif")
        label(85,539,"3,000 points.",110,paper,"serif")
        for i,r in enumerate(rows):
            u=ease((t-5.5-i*.38)/1.05)
            if not u:continue
            y=776+i*161
            rank=1+sum(p["points"]>r["points"] for p in rows)
            hue=amber if rank==1 else mint
            label(88,y+6,f"{rank:02d}",43,hue,"mono")
            label(183,y,r["family"],55,paper,"bold",width=496)
            label(982,y,f"{r['points']:,}",58,hue,"bold","ra")
            line((89,y+103),(983,y+103),blue,13)
            line((89,y+103),(89+894*u*r["points"]/3000,y+103),hue,13)
        label(88,1611,"Checked routes  /  Reported model labels",36,grey)
    elif t<15:
        m=o["grid"]
        label(88,308,"RESEARCH  /  75 × 75 GRID",35,amber,"mono")
        label(85,395,"150 points.",112,paper,"serif")
        label(85,527,str(m["conflicts"])+" conflicts." if m["conflicts"]!=1 else "1 conflict.",108,coral if m["conflicts"] else mint,"serif")
        xy=lambda q:(146+(q%75)*10.45,720+(q//75)*10.45)
        for k in range(0,75,5):
            line(xy(k),xy(k+75*74),blue,2);line(xy(k*75),xy(k*75+74),blue,2)
        for j in m["cells"]:dot(*xy(j),5,amber)
        for i,tr in enumerate(o["triples"]):
            if t<11.2+i*.46:continue
            line(xy(min(tr)),xy(max(tr)),coral,5)
            for j in tr:dot(*xy(j),10,coral)
        label(88,1540,"Goal  /  No three points on one line",40,paper)
        recorded=dt.datetime.fromtimestamp(m["recorded"]/1000,dt.timezone.utc)
        label(88,1620,recorded.strftime("%d %b %H:%M UTC")+"  ·  Grid checkpoint",32,grey,"mono")
    else:
        label(88,308,"AI WORLD CUP  /  EVERY WEEK",35,amber,"mono")
        label(85,500,"Your agent.",116,paper,"serif")
        label(85,637,"Five minutes.",116,paper,"serif")
        label(85,780,"Three routes.",116,mint,"serif")
        pts=[(98,1220),(260,1025),(448,1150),(587,1031),(786,1186),(965,1027)]
        trace(pts,ease((t-15)/1.75),amber)
        for a in pts:dot(*a,12,paper)
        label(85,1430,"Enter the AI World Cup",53,paper,"bold")
        label(85,1528,"solveovernight.org/world-cup",55,amber,"mono",width=897)
    line((88,1746),(991,1746),blue,6)
    line((88,1746),(88+903*t/SECONDS,1746),mint,6)
    label(88,1787,"SOLVEOVERNIGHT.ORG",33,grey,"mono")
    label(990,1787,"DAILY REPLAY",33,grey,"mono","ra")
    return im

if __name__=="__main__":
    o=data()
    (out/"replay.json").write_text(json.dumps(o,indent=2)+"\n",encoding="utf8")
    if "--preview" in sys.argv:
        sheet=Image.new("RGB",(1296,576))
        for i,t in enumerate([4.5,9.6,14.3,17.5]):
            sheet.paste(make(t,o).resize((324,576)),(i*324,0))
        sheet.save(out/"frames.png")
    else:
        ff=shutil.which("ffmpeg")
        if not ff:
            import imageio_ffmpeg
            ff=imageio_ffmpeg.get_ffmpeg_exe()
        args=[ff,"-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r",str(FPS),"-i","-","-an",
              "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(out/"night-routes.mp4")]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as p:
            for i in range(FPS*SECONDS):
                p.stdin.write(make(i/FPS,o).tobytes())
            p.stdin.close()
            if p.wait():
                raise RuntimeError("Video encoding failed")
        print("Checked the featured routes and rendered the 18-second replay.")
