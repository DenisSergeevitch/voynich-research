"""Complete non-empty search. Use the largest inventory once for all its sub-inventories."""
from __future__ import annotations
import argparse,csv
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations,product
from study import HOME,read,save,load_rows,folder,dump,fingerprint
from grid import LABELS,SIGNS,render
from lexicons import vocabulary

AXES=("four","same_bar","same_loop","both")
LAYERS={"original":("original",),"split":("split",),"double":("original","split"),
        "Dante":("original","split","UD"),"large":("original","split","UD","UniMorph")}
TAGS=tuple((lg,label)for lg in ("latin","italien","union")for label in LAYERS)
INDEX={t:i for i,t in enumerate(TAGS)}
MAIN=INDEX["union","large"]
ALL=(1<<len(TAGS))-1

def inventory(data):
    # Pack which dictionaries contain a word. One global enumeration is sufficient.
    mask={};counts=[]
    for i,(lg,layer) in enumerate(TAGS):
        v=set().union(*(data[b,lg]for b in LAYERS[layer]))
        counts.append(dict(language=lg,level=layer,forms=len(v),sha256=fingerprint(sorted(v))))
        for w in v:mask[w]=mask.get(w,0)|(1<<i)
    assert len(mask)==counts[-1]["forms"]
    return mask,counts

def candidates(words):
    # Q is a non-empty prefix. For Q held fixed, shorten the common remainder by D.
    # It has the form O K E D Y, all five of its strings nonempty. B = O K E.
    byq=defaultdict(set)
    for s in words:
        for m in range(1,len(s)-3):  # shorter remainder O K E Y can be length four
            tail=s[m:]
            if tail in words:byq[s[:m]].add(tail)
    for q,found in sorted(byq.items()):
        if len(found)<2:continue
        trees=defaultdict(set)
        for long in found:
            for stop in range(4,len(long)):
                short_y=long[stop:]
                for cut in range(3,stop):
                    b=long[:cut]
                    if b+short_y in found:
                        trees[long[cut:stop],short_y,b[0]].add(b)
        for (d,y,initial),bases in sorted(trees.items()):
            partitions=defaultdict(set)
            for b in bases:
                for j in range(1,len(b)-1):
                    o=b[:j]
                    for n in range(j+1,len(b)):
                        partitions[o].add((b[j:n],b[n:]))
            for o,alts in sorted(partitions.items()):
                # The first and diagonal positions define the whole rectangle.
                # Both arms may collapse. Neither can disappear from the key.
                z=sorted(alts)
                for k,e in z:
                    for t,u in z:
                        if (k,u) in alts and (t,e) in alts:
                            yield q,o,k,t,e,u,d,y

def classify(k,t,e,b):
    return ("both" if k==t and e==b else "same_bar" if k==t else
            "same_loop" if e==b else "four")

def query(values):
    q,o,k,t,e,f,d,y=values
    grid=tuple(p+o+h+b+z+y for h in (k,t)for p in ("",q)for b in (e,f)for z in ("",d))
    extra=(d+y,k+f+d+y,k+e+d+y,o+k+e+o+d+y,o+k+y,o+t+y,q+o+k+y,q+o+t+y,t+e+d+y)
    return grid,extra

def bits(mask):
    while mask:
        v=mask&-mask
        yield v.bit_length()-1
        mask-=v

def narrowing(hist):
    """All subset-survivor counts by a Boolean zeta transform."""
    tall=[hist.get(i,0)for i in range(512)]
    for j in range(9):
        for m in range(512):
            if not m&(1<<j):tall[m]+=tall[m|(1<<j)]
    return tall

def sweep(words,rev,extra,beyond,need):
    if rev:words={w[::-1]:a for w,a in words.items()}
    seen=set();surv=[]
    hist=defaultdict(Counter)
    reached=Counter()
    for values in candidates(words):
        q,o,k,t,e,u,d,y=values
        axis=classify(k,t,e,u)
        g,a=query(values)
        common=ALL
        for x in set(g):
            common&=words[x]
        assert common&(1<<MAIN)
        checks=tuple(words.get(x,0)for x in a)
        for j in bits(common):
            match=sum((1<<m)for m,mask in enumerate(checks) if (mask>>j)&1)
            hist[j,axis][match]+=1
            if match==511:
                key=dict(zip(SIGNS,values))
                assert tuple(render(x,key) for x in LABELS)==g and tuple(render(x,key) for x in extra)==a
                name,layer=TAGS[j]
                sig=fingerprint(key)
                if (j,sig) in seen:raise ValueError("A duplicate")
                seen.add((j,sig))
                more=[render(x,key)for x in beyond]
                hit=[bool(words.get(s,0)&(1<<j))for s in more]
                many=sum(hit)
                output=dict(language=name,level=layer,reverse=int(rev),axis=axis,key=sig,**key,
                            grid_unique=len(set(g)),all_unique=len(set(g+a)),repeat=int(e*2==u),
                            probes=len(beyond),hits=many,
                            miss=" ".join(s for s,w in zip(beyond,hit,strict=True)if not w),
                            hits_multi=sum(n for x,n in zip(beyond,hit,strict=True) if len(x)>1))
                surv.append(output)
                reached[j,axis,many]+=1
    for j,(lg,level) in enumerate(TAGS):
        if level=="original":
            expected=need["full-"+lg,"reverse"if rev else"direct"]
            observed={sig for i,sig in seen if i==j}
            if observed!=expected:raise ArithmeticError((lg,rev,len(observed),len(expected)))
    return hist,surv,reached

def tests(hist,survivors,extra):
    out=[];minimal=[];sensitivity=[];dist=[]
    for j,(lg,tag) in enumerate(TAGS):
        for way in ("direct","reverse","both"):
            sides=([0,1] if way=="both" else [int(way=="reverse")])
            start=dict(language=lg,level=tag,direction=way)
            for k in (*AXES,"distinct_bars","all"):
                use=AXES if k=="all"else ["four","same_loop"] if k=="distinct_bars"else [k]
                ct=Counter()
                for part in sides:
                    for b in use:ct.update(hist[part][j,b])
                z=narrowing(ct)
                rows=[r for r in survivors if r["language"]==lg and r["level"]==tag and
                      r["reverse"] in sides and r["axis"] in use]
                assert z[511]==len(rows)
                if k=="distinct_bars":
                    sets=[i for i,val in enumerate(z) if not val and all(z[i^(1<<j)]for j in bits(i))]
                    minimum=min((s.bit_count()for s in sets),default=None)
                    for s in sets:
                        minimal.append(dict(**start,mask=s,size=s.bit_count(),
                            needed=" ".join(extra[i] for i in bits(s)),shortest=int(s.bit_count()==minimum)))
                    for i,word in enumerate(extra):
                        sensitivity.append(dict(**start,relaxed=word,remaining=z[511^(1<<i)]))
                    for code,n in sorted(ct.items()):
                        dist.append(dict(**start,correct=code.bit_count(),missing=" ".join(extra[j]for j in bits(511-code)),n=n))
                out.append(dict(**start,axis=k,grid=z[0],all25=z[511],
                    best_additional=max((v.bit_count()for v in ct),default=None),
                    best_distinct=max((r["all_unique"]for r in rows),default=None),
                    distinct25=sum(r["all_unique"]==25 for r in rows),
                    best_further=max((r["hits"]for r in rows),default=None),
                    best_multi=max((r["hits_multi"]for r in rows),default=None),
                    reads_more=sum(r["hits"]==r["probes"]for r in rows)))
    return out,minimal,sensitivity,dist

def run(out,root=HOME/"resultats"):
    extra=read(root/"19-seize-formes/probe.json")["additional"]
    assert extra==["dy","kEdy","kedy","okeody","oky","oty","qoky","qoty","tedy"]
    test=load_rows(root/"19-seize-formes/counts.csv")
    beyond=[r["units"]for r in test if r["units"]not in list(LABELS)+extra and
          int(r["fit"])+int(r["test"])>=10 and min(int(r["fit"]),int(r["test"]))>0]
    need=defaultdict(set)
    for row in load_rows(root/"21-confusions/unabridged.csv"):
        need[row["collection"],row["direction"]].add(row["key"])
    d,source,regs=vocabulary(root)
    words,counts=inventory(d)
    del d
    print("Inventory",len(words),"new probes",beyond,flush=True)
    hist=[];survivors=[]
    for rev in (False,True):
        h,ss,_=sweep(words,rev,extra,beyond,need)
        hist.append(h)
        survivors.extend(ss)
        print("reverse",rev,"complete",len(ss),flush=True)
    totals,minimum,drop,dist=tests(hist,survivors,extra)
    out=folder(out)
    dump(out/"queries.json",dict(grid=LABELS,extra=extra,further=beyond))
    save(out/"sources.csv",sorted(source,key=lambda r:int(r["index"])))
    save(out/"inventory.csv",counts)
    save(out/"supplements.csv",regs)
    save(out/"summary.csv",totals)
    save(out/"survivors.csv",sorted(survivors,key=lambda r:(r["language"],r["level"],r["reverse"],r["key"])))
    save(out/"minimal.csv",minimum,["language","level","direction","mask","size","needed","shortest"])
    save(out/"drop.csv",drop)
    save(out/"distribution.csv",dist)
    return totals

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
