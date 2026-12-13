"""Retest the small fixed conflicts and the two local pages after adding texts."""
from __future__ import annotations
import argparse,subprocess
from collections import Counter
from pathlib import Path
from study import HOME,compile_cpp,folder,save,load_rows,dump
from local_proof import questions,PAGES
from regions import resolve
from panel7 import ALPH, FIX, key, info
from pages_b import SIX,NINE
from budgets import data,SCOPE
from nine import solutions
from more_letters import sets
from joint import collections,merge,parse

def lists(root):
    groups=collections(root)
    weights=data()
    for j,name in enumerate(SCOPE):
        groups[name]=Counter({k:v[j]for k,v in weights.items()if v[j]})
    groups.update(six=Counter(SIX),nine=Counter(NINE))
    sub,_=questions(root)
    for pg,terms in zip(PAGES,sub,strict=True):groups[pg]=Counter([FIX]+terms)
    for i,r in enumerate(load_rows(root/"61-conflits/minimal.csv")):
        if r["inventory"]=="new":groups[r["page"]+"_"+str(i+1)]=Counter(r["terms"].split())
    assert sum(g.total()for k,g in groups.items()if k in SCOPE)==3861
    return groups

def measure(model,rev,tab,groups,pool,base):
    terms=sorted(set().union(*groups.values()))
    values={s:info(merge(s,model),tab,rev) for s in terms}
    row={}
    for name in ("frequent","sheet","all","two_pages","full_pages","other_B","A","six","nine","f106r","f108r"):
        w=groups[name]
        missed=[s for s in w if values[s]not in pool]
        row[name+"_miss"]=len(missed)
        row[name+"_lost"]=sum(w[s]for s in missed)
        row[name+"_distinct"]=len({values[s]for s in w})
        row[name+"_add"]=sum(values[s]in pool and values[s]not in base for s in w)
    row["keodky"]=values["keodky"]
    row["known"]=int(values["keodky"]in pool)
    row["failures"]=" ".join(s for s in sorted(groups["full_pages"])if values[s]not in pool)
    return row

def fixed(root,tag,pool):
    for r in load_rows(root/"74-bibliotheque/solutions.csv"):
        if r["inventory"]==tag and r["outputs"]!="see nine.py":
            rev=int(r["reverse"])
            v=dict(zip(ALPH,r["values"].split("."),strict=True))
            assert [info(w,v,rev)for w in SIX]==r["outputs"].split()
            yield "six",rev,r["values"]
    for rev in (0,1):
        lex={s[::-1]for s in pool}if rev else pool
        for tab in sorted(solutions(lex)):
            yield "nine",rev,".".join(tab)

def run(tmp,out,root=HOME/"resultats",source=None):
    pools=sets(source,root)
    base=pools["plus"]-{"ferare"}
    groups=lists(root)
    ex1=compile_cpp("regions",tmp)
    ex2=compile_cpp("joint",tmp)
    records=[];checks=[];totals=[]
    scopes={k:sorted(v)for k,v in groups.items()if FIX in v}
    old={(int(r["model"]),int(r["reverse"]),r["values"])for r in load_rows(root/"63-deux-pages/keys.csv")if r["inventory"]=="new"}
    assert len(old)==175
    for tag,pool in pools.items():
        entries=source/(tag+".txt")
        ret,_=resolve(tmp,ex1,entries,list(scopes.values()),tag)
        assert len(ret)==2*len(scopes)
        for r in ret:
            name=list(scopes)[int(r["query"])]
            rev=int(r["reverse"]);txt=r["witness"]
            if txt:
                tab=key(txt)
                assert all(tab.values())and all(info(w,tab,rev)in pool for w in scopes[name])
            checks.append(dict(inventory=tag,scope=name,rev=rev,n=len(scopes[name]),
                terms=" ".join(scopes[name]),possible=int(bool(txt)),witness=txt))
        loc=tmp/(tag+"-joined.csv")
        subprocess.run([ex2,entries,loc],check=True)
        joined=[(int(r["model"]),int(r["reverse"]),r["values"])for r in load_rows(loc)]
        print(tag,"joint",len(joined),flush=True)
        assert len(set(joined))==len(joined)and old<=set(joined)
        seen=set()
        def add(label,model,rev,txt,prior):
            assert (label,rev,txt)not in seen
            seen.add((label,rev,txt))
            t=parse(txt)if model>=0 else dict(zip(ALPH,txt.split("."),strict=True))
            q=measure(model,rev,t,groups,pool,base)
            assert not q[(label if model<0 else "two_pages")+"_miss"]
            if model>=0:assert {k for k,v in t.items()if not v}==({"C"},{"e"},set())[model]
            records.append(dict(inventory=tag,panel=label,model=model,reverse=rev,values=txt,
                prior=int(prior),letters="".join(sorted(set("".join(t.values())))),
                distinct_values=len(set(t[z]for z in ALPH)),**q))
        for label,rev,txt in fixed(root,tag,pool):add(label,-1,rev,txt,False)
        for m,r,t in joined:add("joint"+str(m),m,r,t,(m,r,t)in old)
        for label in ("six","nine","joint0","joint1","joint2","previous"):
            sub=[r for r in records if r["inventory"]==tag and (r["prior"]if label=="previous"else r["panel"]==label)]
            if label in ("six","nine"):
                assert len(sub)==sum(int(r["n"])for r in load_rows(root/"74-bibliotheque/counts.csv")
                    if r["scope"]==label and r["inventory"]==tag)
            for name in ("frequent","sheet","all","two_pages","full_pages","other_B","A","f106r","f108r"):
                totals.append(dict(inventory=tag,panel=label,scope=name,tables=len(sub),
                    reverse=sum(r["reverse"]for r in sub),
                    exact=sum(not r[name+"_miss"]for r in sub),
                    minimum=min((r[name+"_lost"]for r in sub),default=""),
                    known=sum(r["known"]for r in sub),
                    distinct=max((r[name+"_distinct"]for r in sub if not r[name+"_miss"]),default="")))
    out=folder(out)
    save(out/"witnesses.csv",checks)
    save(out/"tables.csv",records)
    save(out/"counts.csv",totals)
    dump(out/"panels.json",{k:dict(v)for k,v in groups.items()})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("tmp","out","source"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,source=a.source)
