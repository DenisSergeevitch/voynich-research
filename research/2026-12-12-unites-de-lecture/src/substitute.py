"""Match a specific single e to one replacement or deletion. Post-selection."""
from __future__ import annotations
import argparse
from collections import defaultdict,Counter
from itertools import chain,product
from pathlib import Path
from fractions import Fraction
from statistics import median
from study import HOME,load_rows,dump,save,folder
from strong import all_b
from contexts import consensus,family,isq
from decompose import contrast,q,frame
from remainders import select
from twelve import ALPHA
from corpus import printable

CODES=("E","R","o","d","C","S")
INS="eERodkCltS"
def pairs_for(words,plus,minus):
    unique=defaultdict(list)
    candidates=set(words)
    for w in words:
        if w.count(plus)!=1 or w.startswith(plus)or w.endswith(plus):continue
        before,after=w.split(plus)
        base=before+minus+after
        if base not in candidates:continue
        if minus and base.count(minus)!=1:continue
        unique[base].append((w,plus,minus))
    # One observed lengthening or one unambiguous substitution per base.
    return [(b,x[0][0])for b,x in unique.items()if len(x)==1]

def widths(root):
    d={}
    for r in load_rows(root/"31-reperes/positions.csv"):
        d[r["locus"],int(r["slot"])]=int(r["x1"])-int(r["x0"])
    return d

def registry(parts,words,width):
    by=defaultdict(list)
    for side,lines in zip(("fit","test"),parts,strict=True):
        for l in lines:
            for j,w in enumerate(l.words):
                if not(w in words and l.pair(j-1)and l.pair(j)):continue
                other=l.words[j+1]
                by[w].append(dict(locus=l.loc,slot=j+1,sheet=l.sheet,part=side,page=l.page,
                        hand=l.hand,section=l.section,width=width[l.loc,j+1],units=w,
                        eva=printable(w,"ZL"),post=other,prev=l.words[j-1]))
    return by

def groups(pairs,by):
    d=defaultdict(list)
    for a,b in pairs:
        for v,w in enumerate((a,b)):
            for r in by[w]:
                k=(r["sheet"],r["part"],r["page"],r["hand"],a,b)
                d[k].append(dict(**r,added=v))
    return {k:t for k,t in sorted(d.items())if len({r["added"]for r in t})==2}

def match_width(g,ratio):
    # Each occurrence used at most once. Exact optimization by sequence alignment.
    # Match in increasing order after log transformation of the positive widths.
    from functools import lru_cache
    import math
    out={}
    for key,rows in g.items():
        a,b=([r for r in rows if r["added"]==i]for i in (0,1))
        for seq in (a,b):seq.sort(key=lambda r:(r["width"],r["locus"],r["slot"]))
        @lru_cache(maxsize=None)
        def go(i,j):
            if i==len(a)or j==len(b):return 0,0.,()
            best=min(go(i+1,j),go(i,j+1))
            x,y=a[i]["width"],b[j]["width"]
            if max(x,y)<=min(x,y)*ratio:
                n,v,rest=go(i+1,j+1)
                best=min(best,(n-1,v+abs(math.log(x/y)),((i,j),)+rest))
            return best
        ids=go(0,0)[2]
        if ids:out[key]=[r for i,j in ids for r in (a[i],b[j])]
    return out

def study(groups,tag,scope):
    results=[]
    for f,fn in (("q",q),("frame",frame)):
        item=contrast(groups,fn,tag,scope,None)
        if item:
            scores={}
            for i in (0,1):
                arr=[r["width"]for t in groups.values()for r in t if r["added"]==i]
                scores["width"+str(i)]=median(arr)
            results.append(dict(field=f,**scores,**item))
    return results

def run(dest,root=HOME/"resultats"):
    words=select(all_b(),"sheet",set(ALPHA))
    parts=consensus("B")
    by=registry(parts,set(words),widths(root))
    comparisons=[];codes=[];tags=[]
    for plus,minus in [("e",u)for u in CODES]+[(u,"")for u in INS]:
        name=plus+"_"+(minus or "-")
        permitted=pairs_for(words,plus,minus)
        g=groups(permitted,by)
        if minus:
            assert all(len(a)==len(b)for a,b in permitted)
        for a,b in permitted:
            codes.append(dict(rule=name,base=a,with_sign=b,eva0=printable(a,"ZL"),eva1=printable(b,"ZL"),
             base_n=len(by[a]),marked_n=len(by[b]),characters=int(len(printable(a,"ZL"))==len(printable(b,"ZL"))),
             strata=sum(k[4]==a for k in g)))
        conditionals={"all":g,"final_y":{k:v for k,v in g.items()if k[4].endswith("y")},
                      "fit":{k:v for k,v in g.items()if k[1]=="fit"},
                      "test":{k:v for k,v in g.items()if k[1]=="test"}}
        for n in (5,10,20):conditionals["width"+str(n)]=match_width(g,1+n/100)
        for scope,sub in conditionals.items():
            comparisons.extend(study(sub,name,scope))
            if scope in ("all","width10"):
                for k,t in sub.items():
                    for i,r in enumerate(t):
                        tags.append(dict(rule=name,filter=scope,base=k[4],with_sign=k[5],
                           pair=i//2 if scope=="width10"else "",**r))
    out=folder(dest)
    save(out/"forms.csv",codes)
    save(out/"positions.csv",tags)
    save(out/"comparisons.csv",comparisons)
    summary={r["label"]:(r["n"],r["mean_delta"])for r in comparisons if r["scope"]=="all"and r["field"]=="q"}
    dump(out/"summary.json",summary)
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out))
