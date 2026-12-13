"""Independent constraints local to f106r and a feasibility witness on f108r."""
from __future__ import annotations
from bisect import bisect_left,bisect_right
from collections import Counter
from pathlib import Path
import argparse
from study import HOME,folder,load_rows,save,dump
from local_proof import FIX,read_pool,prepare,block,books,IDS,key,info,subset,PAGES,questions
from itertools import combinations
from math import comb

def solve(words):
    """Generate every table satisfying the five common forms, and record both sixth terms."""
    front=sorted(words)
    back=sorted(s[::-1]for s in words)
    def right(index,start,before):
        lo=bisect_right(index,start)
        hi=bisect_left(index,start+"{",lo)
        for j in range(lo,hi):
            w=index[j]
            if len(w)>=before:yield w
    for v in front:                              # y C e d y
        n=len(v)
        for j in range(1,(n-3)//2+1):
            y=v[:j]
            if not v.endswith(y):continue
            p=v[j:n-j]
            for m in range(2,len(p)):
                ce,d=p[:m],p[m:]
                if d+p+y not in words:continue   # d C e d y
                for h in range(1,m):
                    c,e=ce[:h],ce[h:]
                    tail=e+y
                    for prefix in right(front,ce,m+2+len(tail)):
                        if not prefix.endswith(tail):continue      # C e o k e y
                        ok=prefix[m:-len(tail)]
                        for l in range(1,len(ok)):
                            o,k=ok[:l],ok[l:]
                            if ok+c+o not in words:continue       # o k C o
                            z=(ok+e+d+y)[::-1]
                            first=ce+o in words
                            second=c+ok+y in words
                            for whole in right(back,z,len(z)+1):
                                q=whole[len(z):][::-1]            # q o k e d y
                                yield (q,o,k,c,e,d,y),first,second

def visible(vals,rev,ws,pool):
    t=dict(zip(FIX,vals,strict=True))
    assert all(t.values())
    names=[info(w,t,rev)for w in ws]
    assert all(w in pool for w in names)
    miss=info(FIX,t,rev)
    return dict(reverse=rev,values=".".join(vals),terms=" ".join(ws),output=" ".join(names),
                full=miss,hit=int(miss in pool))

def check_all(root,inventory,pool,panels):
    rows=load_rows(root/"61-conflits/maximal.csv")
    minimal=load_rows(root/"61-conflits/minimal.csv")
    result=[]
    for j,terms in enumerate(panels):
        pg=PAGES[j]
        masks=[]
        for r in rows:
            if (r["inventory"],r["page"],r["silent"])!=(inventory,pg,"0"):continue
            t=key(r["values"]);rev=int(r["reverse"])
            assert all(t.values())and info(FIX,t,rev)in pool
            z=sum(1<<i for i,w in enumerate(terms)if info(w,t,rev)in pool)
            assert int(r["mask"])==z
            masks.append(z)
        for k in (5,6):
            absent=[]
            n=0
            for a in combinations(range(len(terms)),k):
                n+=1
                m=sum(1<<u for u in a)
                if not any((m&z)==m for z in masks):absent.append(m)
            assert n==comb(len(terms),k)
            conflicts=[int(x["mask"])for x in minimal if x["inventory"]==inventory and x["page"]==pg]
            assert set(absent)==(set(conflicts)if k==6 else set())
            result.append(dict(inventory=inventory,page=pg,size=k,all=n,covered_with_anchor=n-len(absent),
                        uncovered=len(absent),checking=" ".join(map(str,sorted(absent)))))
    return result

def evaluate(pool,panels):
    common="Ceokey dCedy okCo qokedy yCedy".split()
    query=common+["Ceo","Coky"]
    pair=["Ceo","Coky"]
    raw=[];answer=[]
    for rev in (0,1):
        counts=Counter()
        lex={s[::-1] for s in pool}if rev else pool
        for v,f,s in solve(lex):
            counts[f,s]+=1
            targets=common+[w for ok,w in zip((f,s),pair,strict=True)if ok]
            r=visible(v,rev,targets,pool)
            assert not r["hit"]or not(f or s)
            t=dict(zip(FIX,v,strict=True))
            assert all((info(w,t,rev)in pool)==ok for w,ok in zip(pair,(f,s),strict=True))
            raw.append(dict(page=PAGES[0],Ceo=int(f),Coky=int(s),**r))
        answer.extend(dict(reverse=rev,Ceo=f,Coky=s,count=counts[f,s])for f in (0,1)for s in (0,1))
    g="Ceody okCd okCey qody qokeCy qokedy".split()
    r=visible(tuple("iiratus"),1,g,pool)
    assert not r["hit"]and set(g)<=set(panels[1])and set(query)<=set(panels[0])
    raw.append(dict(page=PAGES[1],Ceo="",Coky="",**r))
    return raw,answer

def run(tmp,out,root=HOME/"resultats",shared=None):
    path=shared or prepare(tmp,root)
    lex=read_pool(path,root)
    panels,_=questions(root)
    diag=[];rows=[];sums=[]
    for n,terms in (("old",lex),("new",lex|block(books(),IDS))):
        diag.extend(check_all(root,n,terms,panels))
        matches,counts=evaluate(terms,panels)
        print(n,len(matches),[r for r in counts if r["count"]],flush=True)
        rows.extend(dict(inventory=n,**r)for r in matches)
        sums.extend(dict(inventory=n,**r)for r in counts)
    out=folder(out)
    save(out/"coverage.csv",diag)
    save(out/"keys.csv",rows)
    save(out/"counts.csv",sums)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
