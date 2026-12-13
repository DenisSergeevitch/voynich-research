"""Show each whole plant with boxes obscured and non-lexical markers."""
from collections import defaultdict
from html import escape
from pathlib import Path
from random import Random
import json,csv,argparse
from gap_cards import HERE,capture,checked
def group(cards):
    with (cards/"boundaries.csv").open()as f:
        rows=defaultdict(list)
        for row in csv.DictReader(f):
            if row["blind"]:rows[row["page"]].append(row)
    panels=sorted(rows)
    Random(10648).shuffle(panels)
    return [(pg,sorted(rows[pg],key=lambda t:(int(t["y"]),int(t["left_x"])))) for pg in panels]

def masked(data,rows,file,dim,code):
    iw,ih=dim
    width=iw if iw<3450 else round(.725*ih)
    center=round(sum((s[0]+s[2])/2 for s in data["boxes"])/len(data["boxes"]))
    x=max(0,min(iw-width,center-width//2))
    cmds=[]
    for l,t,r,b in data["boxes"]:
        cmds.append(f'M{l-16} {t-17}H{r+16}V{b+17}H{l-16}Z')
    for row in rows:
        x0,x1,y=[int(row[k])for k in ("left_x","right_x","y")]
        # Avoid hiding a separate break on the same line.
        cmds.append(f'M{x0-170} {y-51}H{x0+12}V{y+51}H{x0-170}Z')
        cmds.append(f'M{x1-12} {y-51}H{x1+158}V{y+51}H{x1-12}Z')
    marks=[];taken=[]
    for i,row in enumerate(rows,1):
        x0,x1,y,dy=[int(row[k])for k in ("left_x","right_x","y","dy")]
        assert x<=x0<x1<=x+width
        y0,y1=y-dy//2,y+dy//2
        j=x0-63
        u=0
        while any(abs(j-a)<106 and abs(y0+u-b)<72 for a,b in taken):u-=70
        taken.append((j,y0+u))
        marks.append(f'<path d="M{x0} {y0}l-55 -7v14Z M{x1} {y1}l55 -7v14Z" fill="#ffcc50" stroke="#ffc632" stroke-width="3"/>')
        marks.append(f'<path d="M{j} {y0+u}L{x0} {y0}" stroke="#ffca49" stroke-width="6"/>')
        marks.append(f'<rect x="{j-66}" y="{y0+u-33}" width="94" height="67" rx="9" fill="#ffc245"/>')
        marks.append(f'<text x="{j-20}" y="{y0+u+22}" font-family="monospace" font-weight="bold" text-anchor="middle" font-size="62" fill="#101e28">{i}</text>')
    return f'''<figure><svg viewBox="{x} 0 {width} {ih}">
    <image width="{iw}" height="{ih}" href="{escape(file.resolve().as_uri(),quote=True)}"/>
    <path fill="#233444" d="{" ".join(cmds)}"/>
    {''.join(marks)}</svg><figcaption>{code} · {len(rows)}</figcaption></figure>'''

def render(scans,cards,dest):
    dest.mkdir(parents=True)
    spec=json.loads((HERE/"panneaux.json").read_text())
    pins=json.loads((HERE/"SOURCES.json").read_text())
    maps=json.loads((cards/"maps.json").read_text())
    pages=group(cards)
    for j in range(0,len(pages),4):
        cards=[]
        for num,(pg,rows) in enumerate(pages[j:j+4],j+1):
            s=spec[pg];name=s["scan"]
            checked(name,(scans/name).read_bytes(),pins[name])
            cards.append(masked(maps[pg],rows,scans/name,s["dimensions"],f'G{num:02}'))
        html='''<!doctype html><html><meta charset="utf-8"><style>
        *{margin:0}body{display:grid;grid-template-columns:repeat(2,517px);gap:4px;background:#ead7ad}
        figure{position:relative}svg{display:block;background:#202729;width:517px;height:692px}
        figcaption{position:absolute;top:0;left:0;background:#fcbd45;color:#102436;font:bold 17px monospace;padding:2px 5px}</style>
        <body>'''+''.join(cards)+'</body></html>'
        with (dest/f"plan{1+j//4:02d}.html").open("x") as f:f.write(html)
    return 1038
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scans",type=Path,required=True)
    p.add_argument("--plans",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--capture",action="store_true")
    a=p.parse_args()
    w=render(a.scans,a.plans,a.out)
    if a.capture:capture(a.out,w)
