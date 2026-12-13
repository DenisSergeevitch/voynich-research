"""Post hoc duplication and boundary audit after the long degenerate hit."""
from __future__ import annotations
from pathlib import Path
from collections import Counter
import argparse
from study import HOME,EXTRA,EXTERNAL,read,load_rows,folder,save,dump,compile_cpp,fingerprint,digest
from panel7 import read_pool
from inventories import prepare
from siena import books,block,IDS,patterns,compute,summary
from coverage import rates
from word_scale import capture,layout
from blocks108 import start,analyse
from panel import files
from grid import normaliser
import re

def extract(source,hit,where=None):
    begin,end=map(int,(hit["origin"],hit["stop"]))
    rev=int(hit["reverse"])
    if where is not None:
        if rev:begin=where
        else:end=where
    p=files(EXTERNAL)["italien:"+source]
    text=p.read_text(encoding="utf8",errors="ignore")
    j=0;skip=400;start=None;s=[]
    for z in re.finditer(r"\S+",text):
        w=normaliser(z[0])
        if not w:continue
        if skip>0:skip-=1;continue
        if j+len(w)>begin:
            if start is None:start=text.count("\n",0,z.start())+1
            s.append(w[max(0,begin-j):end-j])
        j+=len(w)
        if j>=end:
            return dict(id=hit["id"],source=source,sha256=digest(p.read_bytes()),first=start,
                       last=text.count("\n",0,z.end())+1,reverse=rev,begin=begin,end=end,
                       letters="".join(sorted(set("".join(s)))), normalized="".join(s))
    raise ValueError("span")

def locate(root):
    p=root/"65-suite-continue"
    hits=load_rows(p/"hits.csv");ends=load_rows(p/"extensions.csv")
    refs=load_rows(p/"references.csv")
    mapping={r["index"]:r["name"].split(":")[-1]for r in load_rows(root/"19-seize-formes/sources.csv")}
    extensions={int(t["id"]):int(t["stop"])for t in ends if t["ninth"]=="1"}
    examples=[]
    for h in hits:
        i=int(h["id"])
        if i in extensions or h["shortest"]=="1":
            key=refs[int(h["book"])]["reference"]
            x=extract(mapping[key],h,extensions.get(i))
            assert len(x["normalized"])==x["end"]-x["begin"]
            examples.append(x)
    return examples

def run(tmp,out,root=HOME/"resultats",shared=None):
    src=shared or prepare(tmp,root)
    pool=read_pool(src,root)
    docs=books();d=docs[213]
    earlier=[(j,a,b)for j,a,b in d["records"]if 235<=int(j)<=240]
    repeated=[(j,a,b)for j,a,b in d["records"]if 241<=int(j)<=246]
    assert [(a,b)for j,a,b in earlier]==[(a,b)for j,a,b in repeated]
    assert len(earlier)==5
    twice=d["letters"][57453:59302]
    assert twice=="".join("".join(a)for j,a,b in earlier)==d["letters"][59302:61151]and len(twice)==1849
    keep=[(j,a,b)for j,a,b in d["records"]if j not in {x[0]for x in repeated}]
    raw=[w for j,a,b in keep for w in a];split=[w for j,a,b in keep for w in b]
    stream="".join(raw);assert stream=="".join(split)==d["letters"][:59302]+d["letters"][61151:]
    other=docs|{213:dict(words=raw,split=split,letters=stream,records=keep)}
    assert block(docs,IDS)==block(other,IDS)
    check=[]
    for ds,label in ((docs,"file"),(other,"one_copy")):
        stats,_=rates(ds,{("union","large"):pool})
        check.extend(dict(sample=label,**a)for a in stats if str(a["code"])in("213","four"))
    mask,sheets,_=layout(root)
    allrows=load_rows(root/"55-echelle/passages.csv")
    blocks=[]
    for lab,ws in (("standard",raw),("split",split)):
        adjusted=[]
        for pos in range(0,len(ws)-len(sheets)+1,len(sheets)):
            x=capture(ws[pos:pos+len(sheets)],mask,sheets)["mask"]
            adjusted.append(x)
            blocks.append(dict(convention=lab,position=pos,**x))
        base=[a for a in allrows if a["mode"]=="mask"and a["convention"]==lab]
        switched=[r for r in base if r["source"]!="ALIM"]+adjusted
        assert len(base)==len(switched)
        for metric in ("unique","omitted"):
            assert min(int(r[metric])for r in base)==min(int(r[metric])for r in switched)
    path=tmp/"clean.txt";lens=tmp/"lengths.txt"
    path.write_text("0 "+stream+"\n")
    lens.write_text("".join(" ".join(map(str,map(len,x)))+"\n"for x in (raw,split)))
    o,log=start(tmp,path,lens,compile_cpp("tandem",tmp))
    hits,more,summary1=analyse(tmp,o,path,lens,log,[dict(section="ALIM",sha256=digest(stream.encode()))])
    pats=patterns(root/"01-releves")
    rows=list(compute(compile_cpp("equations",tmp),pats,[stream],details="whole"))
    report=summary(pats,[r for r in rows if r["kind"]=="S"])
    data=dict(letters_before=len(d["letters"]),letters_after=len(stream),duplicated=len(twice),
              hash=digest(twice.encode()),passage_one=[j for j,a,b in earlier],
              passage_two=[j for j,a,b in repeated],words_removed=len(d["words"])-len(raw),
              split_removed=len(d["split"])-len(split),same_dictionary=True,
              longest=max(int(r["length"])for r in hits),positive=sum(r["all_written"]for r in hits),
              through8=sum(r["through8"]>0 for r in hits),through9=sum(r["through9"]>0 for r in hits),
              complete_lines=sum(r["full"]for r in report if r["empty_cap"]==3))
    print(data,flush=True)
    examples=locate(root)
    out=folder(out)
    for n,v in (("coverage",check),("examples",examples),("windows",blocks),("lines",report),
                ("matches",summary1),("hits",hits)):
        save(out/(n+".csv"),v)
    dump(out/"summary.json",data)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
