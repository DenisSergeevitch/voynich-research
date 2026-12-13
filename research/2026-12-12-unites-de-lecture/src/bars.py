"""Conservative registration and transcription witnesses for ech, che and eee."""
from __future__ import annotations
import argparse,re,hashlib
from itertools import chain
from collections import Counter
from pathlib import Path
from study import HOME,EXTRA,read,dump,digest,load_rows,folder,save
from image_sources import INDEX,INDEX_SHA,BOX,REF
from placement import place,import_code
from pages_b import all_notes,conservative
from material import blocks
from witnesses import parse,trace
from corpus import printable

BLOBS={
    "f7r": "c2a6c3589c41719f41db1b8860746df412c3a1b7",
    "f20r": "1045df2d0fcd6d4b6fad0ed266779d30ee3060f1",
    "f21r": "e2ac1f8562f2d5406424e50bfc6c78969cb14bec",
    "f89r1": "d584a1e109eefa649eb6a3f104ec91f391ff6ede",
    "f96r": "8c612e76a5ff9cbda5e464526e06ca88423ceecf",
    "f99r": "2bc081421ed2060fe186367781ce4909b2c5d91b"
}
FORM=re.compile(r"((?:q?o)?[kt])(eC|Ce|R)(dy|y)")
# GC d -> eee was learned in stage 11 (45/45). Keep first, narrower
# conversion and extended conversion visible as separate columns.
V101=re.compile(r"((?:4?o)?[hk])(1c|c1|ccc|cC|Cc|d)([78]?9)")
NEW_A={"f7r.9","f20r.9","f21r.3","f23v.2","f89r1.8","f96r.8","f99r.42"}

def inventory():
    assert digest(INDEX.read_bytes())==INDEX_SHA
    yale={"f"+s["label"]:s for s in read(INDEX) if s.get("url")}
    notes={};files={}
    for pg,expected in BLOBS.items():
        ya=yale[pg if pg!="f89r1"else "f88v and 89r"]
        scan=ya["url"].split("/")[-5]+".jpg"
        ref=pg+".ref.jpg";layout=pg+".json"
        raw=(EXTRA/layout).read_bytes().rstrip(b"\n")
        assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==expected
        assert digest((EXTRA/scan).read_bytes())==ya["sha256"]
        notes[pg]=dict(scan=scan,reference=ref,layout=layout,new=True,pilot=False,
             native_url=ya["url"],native_sha256=ya["sha256"],width=ya["width"],height=ya["height"])
        files[scan]=dict(url=ya["url"],sha256=ya["sha256"])
        files[layout]=dict(url=BOX+pg+".js",sha256=digest(raw),blob=expected,ignore_final_lf=True)
        files[ref]=dict(url=REF+pg+".jpg",sha256=digest((EXTRA/ref).read_bytes()))
    return dict(notes=notes,files=files)

def witness(z,slot,other,source):
    r=other.get(z.loc)
    if not r or len(r.words)!=len(z.words)or z.breaks!=r.breaks:return ""
    w=r.words[slot-1]
    return (w or "?") if source in ("CD","FG","GC") else printable(w,source)

def pattern(s,prefix,suffix):
    if not (m:=V101.fullmatch(s)):return ""
    left=m[1].translate(str.maketrans("4hk","qkt"))
    right="dy" if len(m[3])==2 else "y"
    if (left,right)!=(prefix,suffix):return ""
    return {"c1":"eC","1c":"Ce","ccc":"R","Cc":"R","cC":"R","d":"R"}[m[2]]

def run(out,root=HOME/"resultats"):
    add=inventory()
    assert read(HOME/"BARS.json")==add
    photos=all_notes()|add["notes"]
    b={(r["locus"],int(r["slot"])):r for r in load_rows(root/"31-reperes/positions.csv")}
    raw={k:{l.loc:l for l in chain(*blocks(k))}for k in ("IT","GC")}
    raw.update({k:parse(k)for k in ("CD","FG")})
    traces={k:trace(k,raw[k])[0]for k in ("CD","FG")}
    reg=import_code();a={};stats={}
    for pg in sorted(set(BLOBS)|{"f23v"}):
        words,report=place(pg,photos[pg],reg)
        stats[pg]=report
        new=conservative(pg,report,words,reg)
        for (loc,j),item in (words|new).items():
            a[loc,j]=dict(method="local"if(loc,j)in new else "original",
               id=item["number"],block=item["block"],eva=item["word"],
               **dict(zip(("x0","y0","x1","y1"),item["box"])))
    records=[]
    for part,lines in zip(("fit","test"),blocks("ZL"),strict=True):
        for l in lines:
            t=raw["IT"].get(l.loc)
            if not t or len(l.words)!=len(t.words)or l.breaks!=t.breaks:continue
            for j,(w,tw) in enumerate(zip(l.words,t.words,strict=True),1):
                if not w or w!=tw or not(m:=FORM.fullmatch(w)):continue
                if l.group=="A" and (m[1],m[3])!=("qok","y"):continue
                if l.group not in ("A","B"):continue
                item=(a if l.group=="A"else b).get((l.loc,j))
                eva=printable(w,"ZL")
                if item and item["eva"]!=eva:raise ValueError("wrong group")
                s=dict(page=l.page,locus=l.loc,slot=j,group=l.group,hand=l.hand,sheet=l.sheet,part=part,
                      category=m[2],prefix=m[1],suffix=m[3],units=w,eva=eva,url=photos[l.page]["native_url"])
                for field in ("method","id","block","x0","y0","x1","y1"):
                    s[field]=item[field]if item else ""
                s.update({k:witness(l,j,v,k)for k,v in raw.items()})
                s.update({k+"_source":traces[k].get(l.loc,[""])[0]for k in ("CD","FG")})
                s.update(gc_read=pattern(s["GC"],m[1],m[3]))
                s["gc_narrow"]=s["gc_read"]if "d"not in s["GC"]else ""
                assert s["IT"]==eva
                records.append(s)
    assert {s["locus"]for s in records if s["group"]=="A"}==NEW_A
    assert len(records)==197
    assert Counter(s["category"]for s in records if s["group"]=="B")==dict(Ce=135,eC=19,R=36)
    summary=[]
    for part,group in (("fit","B"),("test","B"),("both","A")):
        for cat in ("Ce","eC","R"):
            seq=[r for r in records if r["group"]==group and r["category"]==cat and part in (r["part"],"both")]
            summary.append(dict(part=part,group=group,category=cat,n=len(seq),sheets=len({r["sheet"]for r in seq}),
               strong=sum(int(r["block"]or 0)>=3 for r in seq),missing=sum(not r["method"]for r in seq),
               **{k:sum(r[k]==r["eva"]for r in seq)for k in ("CD","FG")},
               gc_narrow=sum(r["gc_narrow"]==cat for r in seq),gc=sum(r["gc_read"]==cat for r in seq),
               other_gc=sum(bool(r["gc_read"])and r["gc_read"]!=cat for r in seq)))
    out=folder(out)
    dump(out/"alignment.json",stats);save(out/"locations.csv",records);save(out/"counts.csv",summary)
    print("three arcs",len(records),Counter(r["category"]for r in records if int(r["block"]or 0)>=3))
    return records

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    p.add_argument("--manifest",action="store_true")
    a=p.parse_args()
    if a.manifest:dump(HOME/"BARS.json",inventory())
    if a.out:run(a.out)
