"""Exact subalphabet feasibility. A word containing *any* exception is unconstrained."""
from __future__ import annotations
import argparse,subprocess
from pathlib import Path
from collections import Counter
from itertools import combinations
from study import HOME,load_rows,save,dump,folder,compile_cpp
from budgets import ALPH,data,info
from panel7 import read_pool,key
from inventories import export,series,prepare
from siena import books,block,IDS

def solve(tmp,exe,path,pools,queries,id="run"):
    rows=[]
    for i,(inventory,ref) in enumerate(path.items()):
        src=tmp/f"{id}-{i}.txt";dest=tmp/f"{id}-{i}.csv"
        with src.open("x")as f:
            for rev in (0,1):
                for j,ws in enumerate(queries):
                    if ws:print(j,rev,len(ws),*ws,file=f)
        subprocess.run([exe,ref,src,dest],check=True)
        arr=load_rows(dest)
        assert len(arr)==2*sum(bool(s)for s in queries)
        for r in arr:
            ws=queries[int(r["id"])]
            t=key(r["values"]);rev=int(r["reverse"])
            assert int(r["n"])==len(ws)
            if r["solved"]=="1":
                assert all(t[c] for c in "".join(ws))
                assert all(info(w,t,rev)in pools[inventory]for w in ws)
            else:assert not any(t.values())
            rows.append(dict(inventory=inventory,**r))
    return rows

def letters(kept):
    return "".join(c for c in ALPH if c in kept)

def classify(selections,queries,rows,pools):
    solved={(r["inventory"],int(r["id"]),int(r["reverse"])):r["values"]
             for r in rows if r["solved"]=="1"}
    if len(pools)==2:
        assert all((new,j,rev)in solved for old,j,rev in solved if old=="old"for new in ("new",))
    result=[];report=[];status={}
    for src in pools:
        for name,words in selections.items():
            for mode in ("both","0","1"):
                allowed=[0,1]if mode=="both"else [int(mode)]
                possible={}
                for n in range(8):
                    for choose in combinations(ALPH,n):
                        keep=frozenset(choose)
                        fields=tuple(sorted(w for w in words if set(w)<=keep))
                        j=queries.index(fields)
                        hit=next((rev for rev in allowed if(src,j,rev)in solved),None)
                        valid=hit is not None or not fields
                        tab=solved.get((src,j,hit),"")
                        if hit is not None:
                            t=key(tab)
                            outputs={info(w,t,hit)for w in fields}
                            assert outputs<=pools[src]
                        possible[keep]=dict(inventory=src,scope=name,orientation=mode,keep=letters(keep),n=n,
                                excepted=letters(set(ALPH)-keep),removed=7-n,id=j,
                                constraints=len(fields),mass=sum(words[w]for w in fields),valid=int(valid),
                                solved=""if hit is None else hit,example=tab,
                                different=len(outputs)if hit is not None else 0 if valid else "")
                        if not valid:possible[keep]["different"]=""
                possible[frozenset()]["different"]=0
                for keep,r in possible.items():
                    down=[possible[keep-{k}]["valid"]for k in keep]
                    above=[possible[keep|{k}]["valid"]for k in set(ALPH)-keep]
                    if r["valid"]:assert all(down)
                    else:assert not any(above)
                    r["maximal"]=int(r["valid"]and not any(above))
                    r["minimal_failure"]=int(not r["valid"]and all(down))
                result.extend(possible.values())
                missing=[k for k,r in possible.items()if r["minimal_failure"]]
                sufficient=[k for k,r in possible.items()if r["maximal"]]
                best=max(map(len,sufficient))
                for keep,r in possible.items():
                    assert r["valid"]==all(not m<=keep for m in missing)
                    assert r["valid"]==any(keep<=s for s in sufficient)
                status[src,name,mode]=possible
                report.append(dict(inventory=src,scope=name,orientation=mode,forms=len(words),
                       marks=sum(words.values()),min_exceptions=7-best,
                       minimal_conflicts=" ".join(letters(s)for s in missing),
                       possible_exceptions=" ".join(letters(set(ALPH)-s)for s in sufficient if len(s)==best),
                       maximal_sets=" ".join(letters(s)for s in sufficient),
                       highest_coverage=max(r["mass"]for r in possible.values()if r["valid"])))
    return result,report,status

def query_list(selections):
    seen={()}
    for words in selections.values():
        for n in range(1,8):
            for keep in combinations(ALPH,n):
                seen.add(tuple(sorted(w for w in words if set(w)<=set(keep))))
    return sorted(seen,key=lambda x:(len(x),x))

def run(tmp,out,root=HOME/"resultats",shared=None):
    src=shared or prepare(tmp,root)
    old=read_pool(src,root);pools={"old":old,"new":old|block(books(),IDS)}
    files={"old":src,"new":export(tmp/"large.txt",pools["new"],series(root)[0])}
    idx=data()
    selections={name:{k:r[j]for k,r in idx.items()if r[j]}for j,name in ((1,"sheet"),(2,"all"))}
    queries=query_list(selections)
    exe=compile_cpp("subalph",tmp)
    calls=solve(tmp,exe,files,pools,queries)
    sets,report,status=classify(selections,queries,calls,pools)
    for (src,name,mode),z in status.items():
        if name=="all":
            assert all(not r["valid"] or status[src,"sheet",mode][k]["valid"]for k,r in z.items())
    out=folder(out)
    save(out/"calls.csv",calls);save(out/"subsets.csv",sets);save(out/"summary.csv",report)
    dump(out/"queries.json",queries)
    for r in report:
        if r["orientation"]=="both":print(r,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
