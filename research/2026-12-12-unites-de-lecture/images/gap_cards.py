"""Offline temporary review cards. Render with a browser. No scan re-encoding."""
from __future__ import annotations
from pathlib import Path
from html import escape
import argparse,csv,json
from random import Random
from labels import HERE
from artefacts import checked

def card(row,scan,meta,zoom):
    x0,x1,y,dy=[int(row[k])for k in ("left_x","right_x","y","dy")]
    n=row["blind"]
    w=x1-x0;ctr=(x0+x1)//2
    width=max(w+90,415)if zoom else max(w+65,270)
    height=round(max(400,0.70*width) if not zoom else max(670,.84*width))
    x,l=ctr-width//2,y-height//2
    iw,ih=meta["dims"]
    paths=[]
    # Mask all mapped words, including those above and below the target.
    for q,(a,b,c,d) in enumerate(meta["boxes"]):
        if a>x+width+36 or c<x-36 or b>l+height+30 or d<l-30:continue
        pad=14 if q in (int(row["b0"]),int(row["b1"])) else 10
        paths.append(f'M{a-pad} {b-12}H{c+pad}V{d+12}H{a-pad}Z')
    # Extra strip over all text flanking the interruption on this line.
    paths.append(f'M{x} {y-74}H{x0+13}V{y+74}H{x}Z')
    paths.append(f'M{x1-13} {y-74}H{x+width}V{y+74}H{x1-13}Z')
    tr=max(1.5,width/165)
    return f'''<figure><svg viewBox="{x} {l} {width} {height}" preserveAspectRatio="xMidYMid meet">
    <image width="{iw}" height="{ih}" href="{escape(scan.resolve().as_uri(),quote=True)}"/>
    <path fill="#242c33" d="{" ".join(paths)}"/>
    <path stroke="#f66a28" fill="none" stroke-width="{tr}" d="M{x} {y-dy//2}H{x0+13} M{x1-13} {y+dy//2}H{x+width}"/>
    </svg><div>{n}</div></figure>'''

def render(scans,plans,dest,zoom=False):
    dest.mkdir(parents=True)
    spec=json.loads((HERE/"panneaux.json").read_text())
    pins=json.loads((HERE/"SOURCES.json").read_text())
    maps=json.loads((plans/"maps.json").read_text())
    with (plans/"boundaries.csv").open()as f:rows=sorted((r for r in csv.DictReader(f)if r["blind"]),key=lambda t:t["blind"])
    if zoom:Random(483959).shuffle(rows)
    checked_ids=set()
    batch=16 if zoom else 25
    for j in range(0,len(rows),batch):
        cards=[]
        for row in rows[j:j+batch]:
            pg=row["page"];s=spec[pg]
            if pg not in checked_ids:
                checked(s["scan"],(scans/s["scan"]).read_bytes(),pins[s["scan"]])
                checked_ids.add(pg)
            cards.append(card(row,scans/s["scan"],dict(**maps[pg],dims=s["dimensions"]),zoom))
        w,g,h=(274,4,291) if zoom else (216,5,237)
        page=f"""<!doctype html><html><meta charset="utf-8"><title>Inspection {1+j//batch}</title><style>
        *{{margin:0}}body{{display:grid;grid-template-columns:repeat({g},{w}px);gap:3px;background:#f8edd8}}
        figure{{position:relative}}svg{{display:block;background:#242c33;width:{w}px;height:{h}px}}
        div{{position:absolute;top:0;left:0;background:#ffc569;color:#0b1320;font:bold 14px monospace;padding:2px 5px}}</style>
        <body>{''.join(cards)}</body></html>"""
        with (dest/f"plan{1+j//batch:02d}.html").open("x") as f:f.write(page)
    return w*g+3*(g-1)

def capture(dest,width):
    from playwright.sync_api import sync_playwright
    with sync_playwright()as c:
        browser=c.chromium.launch(channel="chrome",headless=True)
        for f in sorted(dest.glob("plan*.html")):
            page=browser.new_page(viewport=dict(width=width,height=50),device_scale_factor=1)
            page.route("**/*",lambda r:r.continue_() if r.request.url.startswith("file:")else r.abort())
            page.goto(f.resolve().as_uri(),wait_until="load")
            page.screenshot(path=str(f.with_suffix(".png")),full_page=True)
            print(f.name,flush=True)
            page.close()
        browser.close()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scans",type=Path,required=True)
    p.add_argument("--plans",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--wide",action="store_true")
    p.add_argument("--capture",action="store_true")
    a=p.parse_args()
    w=render(a.scans,a.plans,a.out,a.wide)
    if a.capture:capture(a.out,w)
