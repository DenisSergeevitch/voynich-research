"""Exact complete 26-unit support on the enlarged lexicon, recurring across bifolios."""
from __future__ import annotations
import argparse,gc,itertools
from math import prod
from pathlib import Path
from study import HOME,load_rows,save,dump,folder,fingerprint
from more_letters import sets
from panel7 import key,info
from grid import render
from twelve import group,get_domains,NEW
from twentysix import ALL,CORE,ALPHA,Domains,Index,partition,all_b,extend,report,visible
from diversity import exact

def run(tmp,out,root=HOME/"resultats",source=None):
    lex=sets(source,root)["expanded"]
    assert len(lex)==1116639
    idx=all_b()
    layout=partition(idx,"sheet")
    assert len(layout[0])==826 and sum(len(idx[w]) for w in layout[0])==8790
    ws,solo,rest=group(idx,"sheet",ALPHA)
    assert set(ws)==set(layout[1]["base"])
    first=load_rows(root/"85-nuls/keys.csv")
    assert len(first)==8036
    seven=[w for w in ws if not set(w)&set(NEW)]
    assert len(seven)==85
    results=[];summary=[];details=[];freq=[];steps=[]
    for rev in (0,1):
        db=Domains(Index(w[::-1] if rev else w for w in lex))
        cache={};book=[];attempts=[];n=0;total=0
        for r in first:
            if int(r["reverse"])!=rev:continue
            t=key(r["values"])
            assert all(render(w,t) in db.ix.pool for w in seven)
            dom=get_domains(t,solo,db.ix,cache)
            count=prod(map(len,dom.values()))
            total+=count
            if int(r["id"])%500==0:
                print(rev,r["id"],total,n,len(book),len(cache),flush=True)
            if not count:continue
            for vs in itertools.product(*(dom[u] for u in NEW)):
                t12=t|dict(zip(NEW,vs,strict=True))
                if not all(render(w,t12) in db.ix.pool for w in rest):continue
                n+=1
                tag=dict(inventory="expanded",scope="sheet",reverse=rev,parent=n)
                q,valid=extend(db,layout,idx,lex,rev,t12)
                attempts.append(dict(**tag,base=visible(t12.values()),**q))
                book.extend(dict(**tag,**v) for v in valid)
        print("extended",rev,n,len(book),flush=True)
        attempts_sum=report("expanded","sheet",layout,idx,book,attempts)[rev]
        results.append(attempts_sum)
        s,ds,fs=exact(book,db,layout,idx)
        summary.append(s);details+=ds;freq+=fs
        steps.append(dict(reverse=rev,candidates=total,accepted=n,branches=len(book),
           attempts_sha=fingerprint(attempts),cores_sha=fingerprint(book)))
        del db,cache,book,attempts
        gc.collect()
    total=sum(r["total"] for r in results)
    limit=max(r["maximum"] for r in summary)
    prev=next(r for r in load_rows(root/"53-alphabet/summary.csv")if r["reverse"]=="both"and
         r["scope"]=="sheet" and r["inventory"]=="new")
    assert total>=int(prev["total"]) and limit>=49
    out=folder(out)
    for name,data in (("steps",steps),("counts",results),("summary",summary),("example",details),("distribution",freq)):
        save(out/(name+".csv"),data)
    dump(out/"result.json",dict(total=total,maximum=limit,keys=len(first),lexicon=len(lex),
         nulls=min(r["min_nulls"] for r in results),order=ALL))
    print("combined",total,limit,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(folder(a.tmp),a.out,source=a.source)
