"""Reunite native photographs and position maps. Only download if requested."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,re
from pathlib import Path
from urllib.parse import urlsplit
from time import sleep
from labels import HERE,ROOT,dump
INDEX=ROOT/"voynich_resources/yale/image_index.json"
INDEX_HASH="3c59a5759c384faab8d5cd073a07b1c6f3278c6da8a1cc8ddbba109c60351e19"
FOLIO="https://www.voynichese.com/2/data/folio/"
VALID=re.compile(r"(?:f[0-9]+[rv][1-3]?\.(?:ref\.jpg|json)|[0-9]+\.jpg)")
def sha(b):return hashlib.sha256(b).hexdigest()
def want(spec):
    assert sha(INDEX.read_bytes())==INDEX_HASH
    yale={t["url"]:t for t in json.loads(INDEX.read_text())}
    eligible=json.loads((HERE.parent/"SOURCES.json").read_text())["additional"]
    d={}
    for pg,row in spec.items():
        assert re.fullmatch(r"f[0-9]+[rv][1-3]?",pg),pg
        file=row["scan"]
        assert yale[row["url"]]["sha256"]==row["sha256"]and row["url"].split("/")[-5]+".jpg"==file
        d[file]={"url":row["url"],"sha256":row["sha256"]}
        for ext,path in ((".ref.jpg","image/glance/color/large/"+pg+".jpg"),(".json","script/"+pg+".js")):
            name=pg+ext
            d[name]=eligible.get(name,{"url":FOLIO+path})
    return d
def checked(name,data,row):
    if row.get("ignore_final_lf"):data=data.rstrip(b"\n")
    if "sha256"in row and sha(data)!=row["sha256"]:raise ValueError("changed "+name)
    if name.endswith(".jpg"):
        if data[:2]!=b"\xff\xd8" or len(data)<5000:raise ValueError("invalid jpeg "+name)
    elif name.endswith(".json"):
        names,values=json.loads(data)
        assert all(isinstance(v[0],str)for v in names)
        assert all(len(t)>=5 and 0<=t[0]<len(names)for t in values)
    return data
def download(row):
    url=row["url"];a=urlsplit(url)
    if a.scheme!="https" or a.netloc not in {"www.voynichese.com","collections.library.yale.edu","raw.githubusercontent.com"}:
        raise ValueError("Unsupported host")
    assert url.startswith((FOLIO,"https://collections.library.yale.edu/iiif/2/",
                          "https://raw.githubusercontent.com/lrozanova/voynich-units/66f8adaadc120f93e8a4c906685ba66a9d3ab847/"))
    return subprocess.check_output(["curl","--proto","=https","--proto-redir","=https","--location","--silent",
        "--show-error","--fail","--max-time","55","--max-filesize","20000000",url])
def collect(spec,roots,out,online,pins=None):
    if out.resolve().is_relative_to(ROOT.resolve()):raise ValueError("Use a new external directory")
    out.mkdir(exist_ok=True,parents=True)
    done={};bad=[]
    for name,row in want(spec).items():
        assert VALID.fullmatch(name)
        if pins:
            assert row["url"]==pins[name]["url"]
            row=pins[name]
        dst=out/name
        if dst.is_symlink():raise ValueError("symlink")
        src=next((root/name for root in [out,*roots] if (root/name).is_file()),None)
        try:
            if not src and not online:
                bad.append(name);continue
            if not src:sleep(.35)
            b=checked(name,src.read_bytes() if src else download(row),row)
            if not dst.exists():
                with dst.open("xb")as f:f.write(b)
            if not src:print("NEW",name,len(b),flush=True)
            done[name]=dict(row,sha256=sha(b))
        except Exception as e:
            print(name,str(e)[:200],flush=True)
            bad.append(name)
    print("ASSETS",len(done),"MISSING",len(bad)," ".join(bad)[:500],flush=True)
    return done,bad
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--spec",type=Path,required=True)
    p.add_argument("--roots",type=Path,nargs="*",default=[])
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--record",type=Path)
    p.add_argument("--freeze",type=Path)
    p.add_argument("--download",action="store_true")
    a=p.parse_args()
    pins=json.loads(a.freeze.read_text())if a.freeze else None
    done,bad=collect(json.loads(a.spec.read_text()),a.roots,a.out,a.download,pins)
    if a.record:dump(a.record,done)
    if bad:raise SystemExit(1)
