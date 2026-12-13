"""Separate the repeated contents abbreviations from the prose of Valerius Maximus IX."""
from __future__ import annotations
import argparse, re
from pathlib import Path
from study import HOME,digest,save,folder,load_rows,dump,compile_cpp
from blocks108 import start,analyse
from library_expansion import corpus,split

def versions():
    raw=next(b.decode("utf-8-sig")for n,b,_ in corpus()if n=="valmax9.txt")
    lines=raw.splitlines()
    a=[(i,line.strip())for i,line in enumerate(lines,1)if i>=181 and line.strip()]
    assert [s for i,s in a[-3:]]==["Valerius Maximus","The Latin Library","The Classics Page"]
    kept=[];idx=[]
    for i,r in a[:-3]:
        tag,s=r.split(maxsplit=1)
        assert re.fullmatch(r"9\.\d+\.(?:(?:init|ext|mil|rom)\.)*\d*",tag)
        kept.append(s)
        idx.append(dict(line=i,header=tag,start=s.split()[0],letters=sum(map(len,split(s)[0]))))
    before="\n".join(lines[:180])+" 9.1.init."
    assert len("".join(split(before)[0]))==317
    assert kept[0].startswith("Blandum etiam")
    books={"as_saved":raw,"index_and_header":before,
           "from_Blandum":raw.split("Blandum etiam",1)[1],"prose":"\n".join(kept)}
    books["from_Blandum"]="Blandum etiam"+books["from_Blandum"]
    assert "".join(split(before)[0]+split(books["from_Blandum"])[0])=="".join(split(raw)[0])
    return books,idx

def run(tmp,out,root=HOME/"resultats"):
    variants,lines=versions()
    path=tmp/"books.txt";bound=tmp/"limits.txt";reg=[]
    with path.open("x")as f,bound.open("x")as g:
        for j,(name,s) in enumerate(variants.items()):
            u,v=split(s)
            t="".join(u)
            print(j,t,file=f)
            for a in (u,v):print(" ".join(str(len(x))for x in a),file=g)
            reg.append(dict(id=j,section=name,sha256=digest(t.encode()),n=len(t)))
    exe=compile_cpp("tandem",tmp)
    result,log=start(tmp,path,bound,exe)
    hits,matches,u=analyse(tmp,result,path,bound,log,reg)
    summary=[];traces=[]
    bridge=load_rows(root/"75-suite-latine/review.csv")
    seen={(int(r["position"]),int(r["stop"]),int(r["reverse"]))for r in bridge if int(r["all_written"])}
    assert {r["reference"]for r in bridge if int(r["all_written"])}=={"valmax9.txt"}
    for r in reg:
        a=[b for b in hits if b["book"]==r["id"]]
        b=[s for s in a if s["all_written"]]
        if r["id"]==0:
            assert len(b)==sum(bool(int(r["all_written"]))for r in bridge)
            assert seen=={(s["origin"],s["stop"],s["reverse"])for s in b}
        ids={s["id"]for s in b}
        x=[m for m in matches if m["id"]in ids]
        traces.extend(dict(section=r["section"],**s)for s in x)
        distinct=[]
        for h in b:
            t="".join(split(variants[r["section"]])[0])[h["origin"]:h["stop"]]
            distinct.append(len(set(t)))
        summary.append(dict(**r,events=len(a),positive=len(b),ways=sum(v["all_written"]for v in b),
            standard=sum(s["standard"]for s in b),split=sum(s["split"]for s in b),
            origin=min((v["origin"]for v in b),default=""),end=max((v["stop"]for v in b),default=""),
            symbols_max=max(distinct,default=""),extended8=len(x),extended9=sum(s["ninth"]for s in x),
            written8=sum(s["written"]for s in x),written9=sum(s["written"]*s["ninth"]for s in x)))
    out=folder(out)
    save(out/"paragraphs.csv",lines)
    save(out/"extensions.csv",traces)
    save(out/"summary.csv",summary)
    save(out/"hits.csv",hits)
    print([(v["section"],v["positive"],v["written8"])for v in summary],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(folder(a.tmp),a.out)
