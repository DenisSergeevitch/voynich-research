"""Blind viewing sheets for diagram features. Never render the text in labels.
Use a local browser for viewing. The images are original native JPEG streams.
"""
from __future__ import annotations
from hashlib import sha256
from random import Random
from pathlib import Path
from math import floor,ceil
import argparse, os
from html import escape
from distance import HERE, ROOT, STUDY, BOXES, locate, read
from labels import save

REFS = Path(os.environ.get("VOYNICH_REFS", ROOT.parent/"sources-voynich-2026-12-12"))
META = read(STUDY/"resultats/31-reperes/register.json")


def frames():
    import csv
    _, fixed, _ = locate()
    with (HERE/"plan/classes.csv").open() as f:
        labels = sorted(r["locus"] for r in csv.DictReader(f) if r["plan"]=="figure_device")
    assert len(labels)==len(set(labels))==60
    coords = {k:fixed[k+"#1"] for k in labels}
    ledger = {loc:dict(locus=loc,x=(b[0]+b[2])//2,y=(b[1]+b[3])//2)
              for loc,b in coords.items()}
    for series,seed in [("A",3910337),("B",407039)]:
        order = labels.copy()
        Random(seed).shuffle(order)
        for i,j in enumerate(order,1):
            ledger[j][series]=series+f"{i:02}"
    return ledger


def image_info(pg, sources):
    import cv2, numpy as np
    f=META[pg]["native"]
    blob=next((p/f for p in (BOXES,REFS) if (p/f).is_file()))
    source = "additional" if blob.parent==BOXES else "external"
    raw=blob.read_bytes()
    assert sha256(raw).hexdigest()==sources[source][f]["sha256"]
    height,width=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE).shape
    m=META[pg]["affine"]
    _,boxes=read(BOXES/(pg+".json"))
    bounds=[]
    for t in boxes:
        x,y,a,b=t[1:5]
        pts=[[e*i+g*h+k for e,g,k in m]for i in (x,x+a)for h in (y,y+b)]
        rect=[floor(min(p))for p in zip(*pts)]+[ceil(max(p))for p in zip(*pts)]
        bounds.append(rect)
    return blob,width,height,bounds


def card(row,series,info):
    x,y=row["x"],row["y"]
    blob,w,h,bounds=info
    a=x-405; b=y-405
    marks=[]
    for u,v,m,n in bounds:
        if m<a-32 or u>a+842 or v>b+842 or n<b-32:continue
        marks.append(f"M{u-24} {v-19}H{m+24}V{n+19}H{u-24}Z")
    marks.append(f"M{x-164} {y-68}h328v136h-328Z")
    return f'''<figure><svg viewBox="{a} {b} 810 810">
    <image href="{escape(blob.resolve().as_uri(),quote=True)}" width="{w}" height="{h}"/>
    <path fill="#36414b" d="{' '.join(marks)}"/>
    <circle fill="none" stroke-width="3" stroke="#dd610a" stroke-dasharray="10 10" cx="{x}" cy="{y}" r="300"/>
    <circle fill="#ff8b2d" cx="{x}" cy="{y}" r="10"/>
    </svg><figcaption>{row[series]}</figcaption></figure>'''


def build(out):
    out.mkdir(exist_ok=False, parents=True)
    loc=frames()
    reg=read(STUDY/"SOURCES.json")
    save(out/"key.csv",list(loc.values()))
    pages=sorted(set(k.split(".")[0] for k in loc))
    records={pg:image_info(pg,reg)for pg in pages}
    for series in "AB":
        target=out/series
        target.mkdir()
        order=sorted(loc.values(),key=lambda r:r[series])
        for i in range(0,len(order),12):
            html="""<!doctype html><meta charset="utf-8"><style>
            body{background:#ece7dc;display:grid;grid-template-columns:repeat(3,420px);gap:6px;margin:4px}
            figure{margin:0;position:relative;background:#cfcfca}
            figcaption{font:bold 22px monospace;background:#151e24;color:white;
             padding:3px 8px;position:absolute;left:0;top:0}
            svg{width:420px;height:420px;display:block}
            </style>"""
            html+="".join(card(u,series,records[u["locus"].split(".")[0]])for u in order[i:i+12])
            (target/f"{i//12+1}.html").write_text(html)


def capture(out):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as app:
        br=app.chromium.launch(headless=True,channel="chrome")
        page=br.new_page(viewport={"width":1280,"height":1706})
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.route("**/*",lambda route:route.continue_() if route.request.url.startswith("file:")else route.abort())
        for path in sorted(out.glob("[AB]/*.html")):
            dest=path.with_suffix(".png")
            if dest.exists():raise FileExistsError(dest)
            page.goto(path.resolve().as_uri(),wait_until="load")
            assert page.locator("svg image").count()==12
            page.screenshot(path=str(dest),full_page=True)
        br.close()
        assert not errors


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--capture",action="store_true")
    args=p.parse_args()
    if args.out.resolve().is_relative_to(ROOT.resolve()):raise SystemExit("Use an external directory")
    if args.capture:capture(args.out)
    else:build(args.out)
