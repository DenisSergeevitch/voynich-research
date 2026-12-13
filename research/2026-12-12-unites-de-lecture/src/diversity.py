"""Tight maximum for distinct word outputs. Keep a concrete full table."""
from __future__ import annotations
import argparse
from collections import defaultdict,Counter
from pathlib import Path
from study import HOME,load_rows,save,dump,folder,fingerprint
from null_limits import decode
from twentysix import (Domains,Index,ALL,ALPHA,CORE,CASES,ISOLATED,COUPLED,
    partition,info,render,read_pool,block,books,IDS,all_b,prepare,shells,visible,suffix_groups)

def offers(parts,values,known,cap,shortcut=True):
    """Unions for a free single variable. Each literal pattern is injective in it."""
    forms=sorted(set(parts))
    opts={}
    safe=[]
    # No optimal completion adds more than cap words. If > cap*#forms
    # different full choices exist, at least one has all outputs disjoint
    # from any such completion, by a union bound. Build it at the end.
    for v in values:
        outputs=frozenset(v.join(shape)for shape in forms)
        if shortcut and len(outputs)==len(forms) and len(values)>cap*len(forms):
            safe.append((v,outputs))
            if len(safe)>cap*len(forms):return (),safe
        gain=outputs-known
        if gain not in opts:opts[gain]=v
    order=sorted(opts,key=lambda o:(-len(o),opts[o]))
    result=[]
    for o in order:
        # A choice contributing a subset can never improve on a superset.
        if len(order)>200 or not any(o<other for v,other in result):
            result.append((opts[o],o))
    return result,()

def maximise(known,variables,cap,incumbent=0,shortcut=True):
    """Exact when better than the given incumbent, otherwise return no choice."""
    independent=[];flex={};guaranteed={};free=0
    for key,(pieces,values)in variables.items():
        reduced,safe=offers(pieces,values,known,cap,shortcut)
        if safe:
            guaranteed[key]=safe;free+=len(safe[0][1])
        else:
            if not reduced:return incumbent,None
            flex[key]=reduced;independent.append(key)
    order=sorted(independent,key=lambda c:len(flex[c]))
    # A bound independent of the choices so far.
    upper=[0]*(len(order)+1)
    for j in range(len(order)-1,-1,-1):
        upper[j]=upper[j+1]+len(flex[order[j]][0][1])
    best=incumbent;win=None
    def rec(i,used,ans):
        nonlocal best,win
        now=len(known)+len(used)+free
        if now+upper[i]<=best:return
        if i==len(order):
            taken=used|known
            win=ans.copy()
            for k,vs in guaranteed.items():
                v,e=next((v,o)for v,o in vs if taken.isdisjoint(o))
                taken=taken|e;win[k]=v
            assert len(taken)==now<=cap
            best=now
            return
        name=order[i]
        for v,extras in flex[name]:
            if now+len(extras)+upper[i+1]<=best:break
            if now+len(extras-used)+upper[i+1]<=best:continue
            ans[name]=v
            rec(i+1,used|extras,ans)
            if best==now+upper[i]:break
    rec(0,frozenset(),{})
    return best,win

def component_limits(h,g,t,n,cap,ks,low,high,db):
    # With n and II fixed, each remaining word includes only one unknown sign.
    literals={n.join(v)for v in h["n"]}|{cap.join(v)for v in h["I"]}|{(cap+n).join(v)for v in h["In"]}
    rest={u:(h[u],db.get(h[u]))for u in ISOLATED}
    rest["i"]=(h["i"]+tuple((a,n+b)for a,b in h["in"]),low)
    rest["J"]=(tuple((a,n+b)for a,b in h["Jn"]),high)
    rest["K"]=(h["K"]+((t["C"],t["a"]+cap+n),),ks)
    return g|literals,rest

def candidate(db,layout,row,lower):
    words,tiers,outer=layout
    t=decode(row["core"],CORE)
    cap=int(row["bound"])
    h={u:shells(q,u,t)for u,q in outer.items()if u!="IKn"}
    g={render(w,t)for w in tiers["core"]}
    assert len(g)==int(row["core_outputs"])
    best=lower;key=None;examined=0;selected=0
    for n,cap_ii,low,high,ks in suffix_groups(db,h,t):
        examined+=1
        known,c=component_limits(h,g,t,n,cap_ii,ks,low,high,db)
        bound=len(known)+sum(len(set(q))for q,vs in c.values())
        if bound<=best:continue
        selected+=1
        optimum,answer=maximise(known,c,cap,best)
        if answer is not None:
            best=optimum
            key=t|{"I":cap_ii,"n":n}|answer
            values={render(w,key)for w in words}
            assert len(values)==best and values<=db.ix.pool and set(key)==set(ALL)
        if best==cap:break
    return best,key,examined,selected

def exact(rows,db,layout,idx):
    words,tiers,outer=layout
    start=max(rows,key=lambda r:int(r["sample_outputs"]))
    win=start
    best=int(start["sample_outputs"])
    table=decode(start["sample"],ALL)
    tested=0;states=0;searched=0
    for r in sorted(rows,key=lambda r:(-int(r["bound"]),-int(r["sample_outputs"]),r["core"])):
        if int(r["bound"])<=best:break
        tested+=1
        optimum,pick,n,b=candidate(db,layout,r,best)
        states+=n;searched+=b
        if pick is not None:
            best=optimum;table=pick;win=r
    assert len({render(w,table)for w in words})==best
    assert all(render(w,table)in db.ix.pool for w in words)
    header={k:win[k]for k in ("inventory","scope","reverse")}
    rev=int(win["reverse"]);freq=Counter();types=Counter()
    for w in words:
        result=info(w,table,rev);freq[result]+=len(idx[w]);types[result]+=1
    summary=dict(**header,forms=len(words),positions=sum(freq.values()),branches=len(rows),
       assessed=tested,states=states,searched=searched,first=int(start["sample_outputs"]),
       loose=max(int(r["bound"])for r in rows),maximum=best,parent=win["parent"],
       sample=visible([table[u]for u in ALL]),distinct_letters=len(set("".join(table.values()))),
       peak=max(freq.values()),top=freq.most_common(1)[0][0],
       mass_i=sum(n for w,n in freq.items()if set(w)=={"i"}),nulls="".join(u for u in ALL if not table[u]),
       hash=fingerprint([(w,info(w,table,rev))for w in words]))
    details=[dict(**header,group=w,eva=idx[w][0]["eva"],n=len(idx[w]),first=idx[w][0]["locus"],
          slot=idx[w][0]["slot"],output=info(w,table,rev))for w in words]
    distribution=[dict(**header,word=x,n=n,forms=types[x])for x,n in freq.most_common()]
    print(summary,flush=True)
    return summary,details,distribution

def run(tmp,out,root=HOME/"resultats",shared=None):
    old=read_pool(shared or prepare(tmp,root),root)
    larger=old|block(books(),IDS)
    idx=all_b();rows=load_rows(root/"53-alphabet/branches.csv")
    summary=[];detail=[];dist=[]
    for src,pool in (("old",old),("new",larger)):
        for rev in (0,1):
            db=Domains(Index(w[::-1]if rev else w for w in pool))
            for sc in CASES:
                chosen=[r for r in rows if r["inventory"]==src and r["scope"]==sc and int(r["reverse"])==rev]
                s,d,t=exact(chosen,db,partition(idx,sc),idx)
                summary.append(s);detail+=d;dist+=t
            del db
    folder(out)
    save(out/"summary.csv",summary)
    save(out/"winners.csv",detail)
    save(out/"distribution.csv",dist)
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
