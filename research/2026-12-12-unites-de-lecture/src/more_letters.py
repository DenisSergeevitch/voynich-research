"""Reassess a whole-word exemption without enumerating already-satisfied subsets."""
from __future__ import annotations
from pathlib import Path
import argparse
from collections import Counter
from study import HOME,save,read,load_rows,folder,dump,compile_cpp,fingerprint
from subalph import query_list,solve,classify
from panel7 import key,info,ALPH
from budgets import data

def sets(source,root):
    items=read(root/"74-bibliotheque/summary.json")
    a,b=[(source/f"{k}.txt").read_text().splitlines()[48:]for k in ("plus","expanded")]
    assert len(a)==890349 and "ferare"in a and len(b)==items["expanded"]and fingerprint(b)==items["dictionary"]
    small,large=set(a),set(b)
    assert small<=large
    return {"plus":small,"expanded":large}

def run(tmp,out,root=HOME/"resultats",source=None):
    pools=sets(source,root)
    masses=data()
    selections={name:{k:r[j]for k,r in masses.items()if r[j]}for j,name in ((1,"sheet"),(2,"all"))}
    queries=query_list(selections)
    assert [list(v)for v in queries]==read(root/"71-exceptions/queries.json")
    prior=load_rows(root/"71-exceptions/calls.csv")
    inherited=[r for r in prior if r["inventory"]=="new"and r["solved"]=="1"]
    need=[int(r["id"])for r in prior if r["inventory"]=="new"and r["solved"]=="0"]
    cutoff=set()
    for j in set(need):
        # Only subalphabets with six or seven nominal variables are required.
        # If more than one exception is necessary we do not transfer the
        # previous minimum of two as an exact count.
        if len(set("".join(queries[j])))>=6:cutoff.add(j)
    selected=sorted(cutoff)
    exe=compile_cpp("subalph",tmp)
    fresh=solve(tmp,exe,{"expanded":source/"expanded.txt"},pools,[queries[i]for i in selected])
    checked=[];summary=[]
    for r in fresh:
        checked.append(dict(**dict(r,id=selected[int(r["id"])]),source="exact"))
    for r in inherited:
        j=int(r["id"]);rev=int(r["reverse"])
        if j in cutoff:continue
        if len(set("".join(queries[j])))<6:continue
        t=key(r["values"])
        assert all(info(w,t,rev)in pools["expanded"]for w in queries[j])
        checked.append(dict(**dict(r,inventory="expanded",steps="",checks="",options=""),source="witness"))
    for name,words in selections.items():
        for variable in (*ALPH,"-"):
            a=tuple(sorted(w for w in words if variable not in w))
            j=queries.index(a)
            rows=[r for r in checked if int(r["id"])==j]
            assert sorted(r["reverse"]for r in rows)==["0","1"]
            for r in rows:
                summary.append(dict(scope=name,variable=variable,types=len(a),mass=sum(words[w]for w in a),
                      reverse=r["reverse"],solved=r["solved"],witness=r["values"],source=r["source"]))
    out=folder(out)
    save(out/"calls.csv",checked);save(out/"summary.csv",summary)
    print([(r["scope"],r["variable"],r["reverse"])for r in summary if r["solved"]=="1"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,source=a.source)
