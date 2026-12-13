"""Rebuild blind viewing sheets in arbitrary orders. Unmodified JPEGs, SVG viewport only."""
from __future__ import annotations
import argparse
import base64
import csv
from functools import lru_cache
import gzip
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

from alignment import HERE, STUDY, save

RECTANGLES = STUDY/"resultats/68-initiales/rectangles.csv"
REGISTER = STUDY/"references/allen-2026-11-22/register.json.gz"
RECT_SHA = "3f11cbdf3ee59fd10238046c0f7c8f291d6f2c526ed2b4ef155192156906e018"
REG_SHA = "9db9364fcbf166c7720b25fcb2d1f9fde1e8709529d7fe3dbb989f1a3d61e5ab"
CASES = {
    "f106r.45.w2": "okain", "f106r.45.w3": "okain", "f106r.33.w7": "akair,aiir",
    "f79v.27.w3": "akain", "f104v.39.w3": "a,kain", "f112r.27.w3": "aky",
    "f114r.17.w7": "akaiin", "f108v.12.w3": "akey", "f115v.43.w8": "aky",
    "f113v.47.w7": "ar,akal", "f66r.62.w6": "akar,{i'h},y", "f116r.37.w3": "oiin",
}
POINTS = {"f106r.33.w7":(1620,2378), "f108v.12.w3":(1022,934),
          "f115v.43.w8":(2328,2959), "f113v.47.w7":(1783,3027), "f66r.62.w6":(1228,1164)}
W, H = 82, 76


def digest(s):
    return sha256(s.encode("utf8")).hexdigest()


@lru_cache(maxsize=1)
def build():
    assert sha256(RECTANGLES.read_bytes()).hexdigest()==RECT_SHA
    assert sha256(REGISTER.read_bytes()).hexdigest()==REG_SHA
    with RECTANGLES.open() as f:
        selected = {r["id"]:r for r in csv.DictReader(f) if r["level"]=="49"}
    with gzip.open(REGISTER) as f:
        images, positions = json.load(f)
    controls = [r for r in selected.values() if r["set"]=="control" and r["hand"]=="3"
                and r["options"]=="1" and not r["id"].startswith("f116r.37.")]
    labels = {}
    for page in sorted(set(r["page"] for r in controls)):
        candidates = [r for r in controls if r["page"]==page]
        pairs = [(a["id"], b["id"]) for a in candidates for b in candidates
                 if a["category"]=="a" and b["category"]=="o" and a["suffix"]==b["suffix"]
                 and a["id"].split(".w")[0]!=b["id"].split(".w")[0]]
        if pairs:
            for uid in min(pairs,key=lambda t:digest("|".join(t))):
                labels[uid]="paired"
    assert len(labels)==16
    for r in controls:
        if r["page"]=="f106r" and r["word"] in {"okain","okaiin","aiin"}:
            labels[r["id"]]="local"
    assert len(labels)==22 and not set(labels).intersection(CASES)
    labels.update({k:"probe" for k in CASES})
    cards = {}
    for uid, group in labels.items():
        pg=uid.split(".")[0]
        if uid in POINTS:
            x,y=POINTS[uid]
            r=positions[uid]
            assert r["image"]==pg
            x0,y0,x1,y1=r["ink"]
            assert x0<=x<=x1 and y0<=y<=y1
            origin="observed"
        else:
            r=selected[uid]
            x=(int(r["x0"])+int(r["x1"]))//2
            y=(int(r["y0"])+int(r["y1"]))//2
            origin="detector"
        key=CASES[uid] if uid in CASES else r["word"]
        image=images[pg]
        x-=W//2
        y-=H//2
        assert x>=0 and y>=0 and x+W<=image["width"] and y+H<=image["height"]
        oid=image["url"].split("/")[-5]
        cards[uid]=dict(uid=uid, group=group, page=pg, transcription=key, origin=origin,
                        oid=oid, x=x, y=y, w=W, h=H, **image)
    assert len({(r["oid"],r["x"],r["y"]) for r in cards.values()})==34
    return cards


def order(series):
    if not re.fullmatch(r"[A-Z]{1,3}",series):
        raise ValueError("Short uppercase series ID required")
    cards=build()
    keys=sorted(cards, key=lambda k:digest("VM408.v1/"+series+"/"+k))
    return [dict(code=f"{series}{i:02}",**cards[k]) for i,k in enumerate(keys,1)]


def sheet(rows, scans):
    sources = {}
    articles=[]
    for r in rows:
        oid=r["oid"]
        if oid not in sources:
            path = next((base/(oid+".jpg") for base in scans if (base/(oid+".jpg")).is_file()),None)
            if not path:
                raise FileNotFoundError(oid+".jpg")
            data=path.read_bytes()
            assert sha256(data).hexdigest()==r["sha256"]
            payload=base64.b64encode(data).decode("ascii")
            sources[oid]=f'<image id="i{len(sources)+1}" href="data:image/jpeg;base64,{payload}" width="{r["width"]}" height="{r["height"]}"/>'
        ref=list(sources).index(oid)+1
        articles.append(f'''<figure><svg viewBox="{r["x"]} {r["y"]} {W} {H}">
        <use href="#i{ref}"/></svg><figcaption>{escape(r["code"])}</figcaption></figure>''')
    return """<!doctype html><meta charset="utf-8">
    <style>*{margin:0}body{background:#f3eee2;display:grid;grid-template-columns:repeat(4,282px);gap:8px;padding:8px}
    figure{background:#ffffff}svg{display:block;width:282px}
    figcaption{font:bold 18px monospace;text-align:center;padding:3px}
    </style><svg width="0" height="0" style="position:absolute;width:0"><defs>"""+''.join(sources.values())+\
    "</defs></svg>"+''.join(articles)


def capture(folder):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as app:
        browser=app.chromium.launch(headless=True,channel="chrome")
        page=browser.new_page(viewport={"width":1168,"height":100})
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith("file:") else r.abort())
        for f in sorted(folder.glob("*.html")):
            dest=f.with_suffix(".png")
            if dest.exists():raise FileExistsError(dest)
            page.goto(f.resolve().as_uri(),wait_until="load")
            assert page.locator("figure").count() in {16,18}
            page.screenshot(path=str(dest),full_page=True)
        browser.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--scans", type=Path, nargs="+")
    p.add_argument("--series", nargs="+",default=["V"])
    p.add_argument("--capture",action="store_true")
    args=p.parse_args()
    if args.capture:
        if args.out.resolve().is_relative_to(STUDY.parents[1].resolve()):
            raise ValueError("Use external directory")
        for s in args.series:capture(args.out/s)
    else:
        if args.scans and args.out.resolve().is_relative_to(STUDY.parents[1].resolve()):
            raise ValueError("Keep photograph sheets outside the repository")
        args.out.mkdir(parents=True, exist_ok=False)
        for s in args.series:
            rows=order(s)
            save(args.out/(s+".csv"),rows)
            if args.scans:
                dest=args.out/s
                dest.mkdir()
                for j in (0,16):
                    (dest/f"{1+j//16}.html").write_text(sheet(rows[j:16 if j==0 else 34],args.scans))
