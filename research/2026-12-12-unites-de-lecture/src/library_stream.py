"""Run the f108r.7 unbounded word equation over the additional archived texts."""
from __future__ import annotations
import argparse
from collections import Counter
from pathlib import Path
from study import HOME,load_rows,read,save,dump,folder,compile_cpp
from blocks108 import start,analyse

def run(tmp,out,root=HOME/"resultats",source=None):
    register=load_rows(root/"74-bibliotheque/references.csv")
    for r in register:
        for k in ("id","n","standard","split"):r[k]=int(r[k])
    assert len(register)==2107
    exe=compile_cpp("tandem",tmp)
    path=source/"books.txt";bound=source/"limits.txt"
    result,log=start(tmp,path,bound,exe)
    f,x,z=analyse(tmp,result,path,bound,log,register)
    pos=[r for r in f if r["all_written"]or r["all_distinct"]or r["through9"]or r["shortest"]<=1]
    span={int(r["id"]):r for r in pos}
    refs=[];claims=Counter()
    groups={k:[r for r in pos if r["book"]==k]for k in {r["book"]for r in pos}}
    with path.open() as src:
        for j,row in enumerate(src):
            num,s=row.split();assert int(num)==j
            for r in groups.get(j,[]):
                a=s[r["origin"]:r["stop"]]
                if r["reverse"]:a=a[::-1]
                x0=r["A"];x1=r["B"];x2=r["C"];x3=r["D"]
                B,C=a[:x1],a[x1:x1+x2];A=a[x1+x2:x1+x2+x0]
                d=x1+x2+x0+x1;D=a[d:d+x3]
                words=[B+C,A+B+D+C,D+C,A+B+C]
                assert "".join(words)==a
                claims[min(len(set(a)),10)]+=1
                refs.append(dict(id=r["id"],reference=register[j]["reference"],position=r["origin"],
                    stop=r["stop"],reverse=r["reverse"],shortest=r["shortest"],all_written=r["all_written"],
                    individual=r["all_distinct"],through9=r["through9"],word_count=len(set(words)),symbols=len(set(a)),
                    demonstration="|".join(words)if len(a)<=32 else ""))
    assert len(span)==len(refs)
    stats=dict(documents=len(register),letters=sum(t["n"]for t in register),events=len(f),
               squares=sum(int(i["squares"])for i in log),mirrors=sum(int(i["mirrors"])for i in log),
               minimum=min(r["shortest"]for r in f),positive=sum(r["all_written"]for r in f),
               distinct7=sum(r["all_distinct"]for r in f),distinct4=sum(r["distinct"]==4 for r in f),
               split=sum(r["split"]for r in f),standard=sum(r["standard"]for r in f),
               through8=sum(r["through8"]>0 for r in f),through9=sum(r["through9"]>0 for r in f),
               standard8=sum(r["standard8"]for r in x),split8=sum(r["split8"]for r in x),
               max_length=max(r["length"]for r in f))
    assert stats["letters"]==read(root/"74-bibliotheque/summary.json")["letters"]
    out=folder(out)
    for name,rows in (("coverage",log),("hits",f),("summary",z),("extensions",x),("review",refs)):
        save(out/(name+".csv"),rows,columns=list(rows[0])if rows else ["id"])
    dump(out/"results.json",stats)
    print(stats,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True);p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,source=a.source)
