"""What remains of the 85 constraints when every y is a free substring?"""
from __future__ import annotations
import argparse,subprocess
from pathlib import Path
from bisect import bisect_left
from collections import Counter
from study import HOME,save,load_rows,dump,compile_cpp,folder
from budgets import data,info,key
from grid import render
from proofs import shortest
from inventories import export,prepare,series
from panel7 import read_pool
from siena import block,books,IDS

BASE=tuple("Ceo qo Ced okCd qokCd qoked Cd Ceod Co kCeo ok okCo qod qok qoko".split())

def contains(s,pieces):
    if len(pieces)==1:return s==pieces[0]
    left,right=pieces[0],pieces[-1]
    if len(left)+len(right)>len(s)or not s.startswith(left)or not s.endswith(right):return False
    pos=len(left);end=len(s)-len(right)
    for mid in pieces[1:-1]:
        pos=s.find(mid,pos,end)
        if pos<0:return False
        pos+=len(mid)
    return True

class Flexible:
    def __init__(self,pool,rev):
        self.a=sorted(w[::-1]if rev else w for w in pool)
        self.b=sorted(w[::-1]for w in self.a)
        self.cache={}
    def lookup(self,pieces):
        if pieces in self.cache:return self.cache[pieces]
        b=pieces[-1][::-1];a=pieces[0]
        spans=[(bisect_left(book,s),bisect_left(book,s+"{"))for book,s in ((self.a,a),(self.b,b))]
        reverse=spans[0][1]-spans[0][0]>spans[1][1]-spans[1][0]
        book=self.b if reverse else self.a
        for i in range(*spans[int(reverse)]):
            s=book[i][::-1]if reverse else book[i]
            if contains(s,pieces):
                self.cache[pieces]=s;return s
        self.cache[pieces]=""
        return ""

def word_series():
    d=data()
    q={w:n[1] for w,n in d.items()if n[1]}
    assert set(BASE)=={w for w in q if "y"not in w}
    optional={w:n[2] for w,n in d.items()if not n[1]and "y"not in w}
    return {"extra":optional,
            "terminal":{w:n for w,n in q.items()if w.endswith("y")and w.count("y")==1},
            "all_y":{w:n for w,n in q.items()if "y"in w},
            "all_y_rare":{w:n[2]for w,n in d.items()if not n[1]and "y"in w}}

def report(src,keys,scope,words,masks):
    fits=Counter()
    loss=[sum(words[w]for j,w in enumerate(words)if code>>j&1)for code in masks]
    for w in words:fits[w]=0
    for m in masks:
        for j,w in enumerate(words):fits[w]+=int(not(m>>j&1))
    failure=shortest(masks)
    summary=dict(inventory=src,scope=scope,types=len(words),n=sum(words.values()),keys=len(keys),
                 pass_all=masks.count(0),best_mass_loss=min(loss),best_types_loss=min(m.bit_count()for m in masks),
                 minimal=len(failure),size=failure[0].bit_count()if failure else 0)
    mini=[dict(inventory=src,scope=scope,mask=v,tests=" ".join(w for j,w in enumerate(words)if v>>j&1))
            for v in failure]
    counts=[dict(inventory=src,scope=scope,units=w,count=words[w],solutions=fits[w])for w in words]
    results=[dict(inventory=src,id=i+1,scope=scope,miss=m.bit_count(),lost=l,mask=m)
                for i,(m,l)in enumerate(zip(masks,loss,strict=True))]
    return summary,mini,counts,results

def run(tmp,out,root=HOME/"resultats",shared=None):
    source=shared or prepare(tmp,root)
    old=read_pool(source,root);pools={"old":old,"new":old|block(books(),IDS)}
    refs={"old":source,"new":export(tmp/"large.txt",pools["new"],series(root)[0])}
    exe=compile_cpp("without_y",tmp)
    detail=[];results=[];summaries=[];tests=[];hits=[]; examples=[];catalog={}
    groups=word_series()
    for src,lex in pools.items():
        path=tmp/(src+".csv")
        subprocess.run([exe,refs[src],path],check=True)
        ks=load_rows(path)
        tags={(int(r["reverse"]),r["values"])for r in ks}
        assert len(tags)==len(ks)and ks
        catalog[src]=tags
        codes={s:[]for s in groups}
        for rev in (0,1):
            idx=Flexible(lex,rev)
            for i,r in enumerate(ks,1):
                if int(r["reverse"])!=rev:continue
                t=key(r["values"])
                assert not t["y"]and all(t[c]for c in "qokCed")
                vals=[info(w,t,rev)for w in BASE]
                assert set(vals)<=lex
                detail.append(dict(inventory=src,id=i,reverse=rev,values=r["values"],
                     outputs=" ".join(vals),distinct=len(set(vals)),letters="".join(sorted(set("".join(vals)))) ))
                for s,terms in groups.items():
                    failed=0
                    for j,w in enumerate(terms):
                        pattern=tuple(render(f,t)for f in w.split("y"))
                        if "y"in w:
                            claim=idx.lookup(pattern)
                            if claim:
                                assert contains(claim,pattern)
                                assert (claim[::-1]if rev else claim)in lex
                        else:
                            claim=pattern[0]if info(w,t,rev) in lex else ""
                        if not claim:failed|=1<<j
                        if len(ks)<=2500 and s!="terminal":
                            examples.append(dict(inventory=src,id=i,scope=s,units=w,
                                pattern="*".join(pattern),example=claim[::-1]if rev else claim,success=int(bool(claim))))
                    assert len(codes[s])==i-1
                    codes[s].append(failed)
        for s,ws in groups.items():
            tot,minimal,counts,lines=report(src,ks,s,ws,codes[s])
            summaries.append(tot);results.extend(lines);tests.extend(minimal);hits.extend(counts)
            print(tot,flush=True)
    assert catalog["old"]<=catalog["new"]
    out=folder(out)
    for name,rows in (("keys",detail),("members",results),("counts",hits),("conflicts",tests),
                      ("summary",summaries),("outputs",examples)):
        if rows:save(out/(name+".csv"),rows)
    dump(out/"design.json",dict(base=BASE,groups=groups))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
