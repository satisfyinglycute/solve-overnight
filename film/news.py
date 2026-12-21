"""Make one twelve-second, silent research short from a public evidence package."""
import json, math, re, subprocess, sys, textwrap
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw
import render as r
from render import dot, line, trace, grey, mint, amber, paper, blue, coral

@lru_cache(maxsize=80)
def lettering(text,size,colour,kind,anchor,width):
    # Whole captions stay unchanged across hundreds of frames.
    while size>19 and r.face(size,kind).getlength(text)>width:
        size-=1
    font=r.face(size,kind)
    x0,y0,x1,y1=font.getbbox(text,anchor=anchor)
    layer=Image.new("RGBA",(x1-x0+4,y1-y0+4))
    ImageDraw.Draw(layer).text((2-x0,2-y0),text,font=font,fill=colour,anchor=anchor)
    return layer,x0-2,y0-2

def label(x,y,text,size,colour=paper,kind="sans",anchor="la",width=940):
    layer,dx,dy=lettering(text,size,colour,kind,anchor,width)
    canvas.paste(layer,(x+dx,y+dy),layer)

def normalised_circles(data):
    raw=data["submission"]["candidate"]
    if len(raw)!=26 or any(len(c)!=3 for c in raw):
        raise ValueError("Expected 26 triples")
    # Legacy receipts store integer millionths. Exact receipts use unit-square
    # decimal strings. Reject mixed units before calling the graphics library.
    if all(type(x) is int for c in raw for x in c):scale=1_000_000
    elif all(type(x) is str for c in raw for x in c):scale=1
    else:raise ValueError("Unknown circle format")
    circles=[[float(x)/scale for x in c] for c in raw]
    if not all(0<rad<=.5 and rad-1e-12<=min(x,y,1-x,1-y) for x,y,rad in circles):
        raise ValueError("Circle outside the unit square")
    if not math.isclose(sum(c[2] for c in circles),float(data["unitScore"]),rel_tol=1e-12):
        raise ValueError("Radius sum does not match receipt")
    return circles

def draw(t,story):
    global canvas
    canvas=im=r.bg.copy()
    r.pen=ImageDraw.Draw(im)
    dot(112,143,41,amber);dot(126,127,38,"#0b1e3b")
    label(175,110,"Solve Overnight",56,paper,"serif")
    label(988,130,story["date"][:10],32,grey,"mono","ra")
    line((81,229),(998,229),blue)
    label(81,278,story["kind"].upper(),33,mint,"mono",width=910)
    title=textwrap.wrap(story["title"],27)[:2]
    for i,part in enumerate(title):label(78,348+85*i,part,72,paper,"serif",width=922)
    data=story["data"]
    phase=r.ease(min(1,t/5.3))
    metric=story["metric"]
    if story["id"].startswith(("classic-","champion-")):
        i=min(2,int(t/3))
        m=data["maps"][i]
        if len(m["stops"])>100 or not all(0<=v<=100 for p in m["stops"] for v in p):
            raise ValueError("Unexpected map extent")
        pts=[(186+x*7.1,540+y*7.1) for x,y in m["stops"]]
        route=[pts[n] for n in data["routes"][i]]
        trace(route,r.ease((t-i*3)/2.35),mint)
        for p in pts:dot(*p,10,amber)
        caption="Route %d  /  %d stops  /  cost %d"%(i+1,len(pts),data["distances"][i])
        detail="Family and method are self-reported. "+data["method"]+"."
    elif story["id"]=="grid-neighbourhoods":
        cells=data["cores"][0]["core"]
        for n,z in enumerate(cells):
            x,y=192+(z%75)*9.3,541+(z//75)*9.3
            if n<137:dot(x,y,5,mint)
            elif t<4 or int((t-4)*3)<n-137:dot(x,y,8,amber)
            else:r.pen.ellipse((x-9,y-9,x+9,y+9),outline=coral,width=3)
        caption="148 original cells   /   11 omissions"
        detail="Any way below four conflicts must drop at least 12 points from each core. The full problem is open."
    elif story["id"]=="grid-review":
        # One marker per endpoint choice. The last 129 close in the second pass.
        for i in range(2432):
            x=130+13*(i%64)
            y=594+15*(i//64)
            checked=(i<2303 and i<2303*r.ease(t/4.5)) or (i>=2303 and i-2303<129*r.ease((t-5)/3))
            dot(x,y,4,(mint if i<2303 else amber) if checked else blue)
        caption="2,303 first pass   /   129 joint check"
        detail="Three packet families closed. The wider 75 × 75 problem remains open."
    elif story["id"].startswith(("grid-","network-")):
        packet=data.get("packet",{})
        cells=packet.get("core",data.get("cells"))
        if len(cells)>150 or any(type(z) is not int or not 0<=z<5625 for z in cells):
            raise ValueError("Unknown grid")
        xy=lambda c:(196+(c%75)*9.3,540+(c//75)*9.3)
        for i in range(0,76,5):
            v=i*9.3
            line((196+v,540),(196+v,1238),blue,2)
            line((196,540+v),(894,540+v),blue,2)
        for z in cells[:int(phase*len(cells))]:dot(*xy(z),5,mint)
        if packet:
            x,y=xy(packet["pivot"])
            q=26+math.sin(t*3)*6
            r.pen.ellipse((x-q,y-q,x+q,y+q),outline=amber,width=5)
            dot(x,y,7,amber)
            caption="75 × 75   /   Pivot for packet #%d"%packet["id"]
            detail="%d choices still open. This tests one restricted family of repairs."%data["receipt"]["open"]
        else:
            caption="150 cells   /   551,300 triples checked"
            detail="Zero conflicts would meet the row bound. Independent review still matters."
    elif data.get("challenge")=="circles":
        circles=normalised_circles(data)
        r.pen.rectangle((196,541,884,1229),outline=grey,width=3)
        for i,(x,y,rad) in enumerate(circles):
            x,y=196+688*float(x),541+688*(1-float(y))
            q=688*float(rad)*r.ease((t-i*.13)/1.2)
            if q>1:r.pen.ellipse((x-q,y-q,x+q,y+q),fill="#153957",outline=mint if i%4 else amber,width=4)
        metric=metric.split(" ")[0][:12]+"… total radius" if len(metric)>30 else metric
        caption="26 circles   /   unit square"
        detail="The checker uses exact decimal inputs. An improvement does not prove optimality."
    elif story["id"]=="spherical-21":
        changes=[float(x[2])-float(x[3]) for x in data["codes"]]
        for i,v in enumerate(changes):
            x=141+i*39
            h=(max(0,v)/max(1e-18,max(changes)))**.5*565*r.ease((t-i*.12)/1.5)
            line((x,1190),(x,1190-h),mint if i!=changes.index(max(changes)) else amber,20)
        caption="Decrease in cosine bound   /   √ scale"
        detail="The Table of Spherical Codes accepted these constructions. The optima remain open."
    else:
        dot(540,878,254,blue);dot(540,878,226,"#0e2540")
        r.pen.arc((286,624,794,1132),-90,phase*360-90,fill=mint,width=26)
        label(540,850,"Checked",72,paper,"serif","ma")
        caption="Solve Overnight   /   checked result"
        detail="Compare the submission with the previous site best. External records need a separate check."
    label(540,1290,caption,34,grey,"mono","ma",910)
    label(540,1398,metric,73,amber,"bold","ma",916)
    for i,s in enumerate(textwrap.wrap(detail,43)[:3]):label(540,1530+i*53,s,39,paper,"sans","ma",902)
    line((83,1745),(997,1745),blue);line((83,1745),(83+914*min(1,t/12),1745),amber,5)
    label(540,1794,"solveovernight.org/newsroom",38,mint,"mono","ma")
    return im

def main():
    sid=sys.argv[1]
    assert re.fullmatch("[a-z0-9-]{4,60}",sid)
    story=r.fetch("newsroom/"+sid)
    if story["id"]!=sid or not story["data"]:raise ValueError("Missing evidence")
    if "--preview" in sys.argv:
        draw(7.5,story).resize((324,576)).save(r.out/(sid+".png"));return
    print("Rendering",sid,flush=True)
    path=r.out/(sid+".mp4")
    args=["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","24","-i","-","-an","-c:v","libx264","-preset","ultrafast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for frame in range(288):proc.stdin.write(draw(frame/24,story).tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError("Encoding failed")
    info=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,nb_frames","-of","csv=p=0",str(path)])
    if info.strip()!=b"1080,1920,288":raise ValueError("Unexpected video format")
    (r.out/(sid+".json")).write_text(json.dumps(story,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
if __name__=="__main__":main()
