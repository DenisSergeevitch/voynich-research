"""Recount the expanded extension without using Python's intermediate tables."""
from __future__ import annotations
from collections import Counter
import argparse,subprocess
from pathlib import Path
from study import HOME,folder,fingerprint,load_rows,save,read,compile_cpp
from more_letters import sets
from recount26 import ORDER,SEVEN,groups
from strong import all_b

def run(tmp,out,root=HOME/"resultats",source=None):
    pool=sets(source,root)["expanded"]
    idx=all_b();ws=groups(idx,"sheet")
    origin=load_rows(root/"85-nuls/keys.csv")
    end=root/"86-plafond"
    limit=read(end/"result.json")
    tests=tmp/"only_sheet.in"
    winners=[]
    with tests.open("x") as f:
        for rev in (0,1):
            chosen=[r for r in origin if int(r["reverse"])==rev]
            win,=[r for r in load_rows(end/"summary.csv")if int(r["reverse"])==rev]
            print(rev,"sheet",len(ws),len(chosen),win["maximum"],file=f)
            print(*ws,file=f)
            for r in chosen:
                x=r["values"].split(".")
                assert len(x)==8 and x[-1]=="-"
                print(*x[:-1],file=f)
            t=dict(zip(SEVEN+"ERltSarspmfTPFiIJnK",win["sample"].split("."),strict=True))
            assert limit["order"]=="".join(t)
            print(*(t[x] for x in ORDER),file=f)
            freq=Counter();record=[]
            for w in ws:
                v="".join(t[k]for k in w).replace("-","")
                if rev:v=v[::-1]
                assert v in pool
                freq[v]+=len(idx[w])
                record.append((w,v))
            example=sorted((q["group"],q["output"]) for q in load_rows(end/"example.csv")if int(q["reverse"])==rev)
            assert record==example and len(freq)==int(win["maximum"])
            assert int(win["peak"])==max(freq.values())
            winners.append(dict(reverse=rev,seven=len(chosen),maximum=len(freq),frequency=fingerprint(sorted(freq.items()))))
    exe=compile_cpp("cross26",tmp);dest=tmp/"direct.csv"
    subprocess.run([exe,source/"expanded.txt",tests,dest,"1"],check=True)
    cpp=load_rows(dest);py=load_rows(end/"counts.csv")
    assert len(cpp)==len(py)==2
    for r,prev,win in zip(cpp,py,winners,strict=True):
        assert int(r["reverse"])==int(prev["reverse"])==win["reverse"]
        for field in ("seven","maximum"):assert int(r[field])==win[field]
        for field,orig in (("twelve","start"),("sixteen","core"),("bases","bases"),
                 ("extended","extendible"),("total","total"),("literal_i","literal_i"),
                 ("literal_e","literal_e"),("both","both")):
            if prev[orig]!=r[field]:raise ArithmeticError((field,prev[orig],r[field]))
    assert sum(int(q["total"]) for q in cpp)==limit["total"]
    assert max(int(q["maximum"]) for q in cpp)==limit["maximum"]
    out=folder(out)
    save(out/"counts.csv",cpp)
    save(out/"witnesses.csv",winners)
    print(cpp,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(folder(a.tmp),a.out,source=a.source)
