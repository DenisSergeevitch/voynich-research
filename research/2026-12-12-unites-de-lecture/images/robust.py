"""Post-hoc controls on local text mentions. Integer arithmetic for exact tails."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import permutations,product
from fractions import Fraction
from math import factorial,lcm
from pathlib import Path
from functools import lru_cache
import argparse,csv,re
from labels import HERE,eligible,family,dump,save
from mentions import blocks,unit,alternatives,TRAIN,corpus
from successor import raw_data,tokens

def spans(raw):
    # Compare within uninterrupted spans. Never use a partial word touching a weak space.
    s=re.sub(r"<![^>]*>|<@[^>]*>|<%>|<\$>","",raw).translate(str.maketrans("","","{}!"))
    spans=re.split(r"<[~-]>",s)
    begin=0;items=[]
    for seg_index,span in enumerate(spans):
        parts=span.split(".")
        for i,w in enumerate(parts):
            if re.fullmatch(r"[a-z]+",w):
                items.append((w,seg_index,i,i-len(parts),begin+1))
            begin+=1+w.count(",")
    return len(spans),begin,items

@lru_cache(None)
def pooled(view,kinds=("P0",),section="B"):
    docs,pages=raw_data()
    flat=defaultdict(lambda:defaultdict(list))
    def note(page,w,entry):
        if entry not in flat[page][w]:flat[page][w].append(entry)
    if view in ("strict","separate","join")and kinds==("P0",):
        for r in corpus("both",view)[0]:
            if r["section"]==section:note(r["page"],r["word"],r["locus"]+"#"+str(r["slot"]))
        return flat
    for loc in dict.fromkeys(k for v in docs.values()for k in v):
        p=loc.split(".")[0]
        if pages[p]["I"]!=section:continue
        z=docs["ZL"].get(loc,{})
        it=docs["IT"].get(loc,{})
        if view in ("ZL","IT"):
            src=docs[view].get(loc,{})
            if src.get("kind") in kinds:
                for w,g,i,j,slot in spans(src["raw"])[2]:note(p,w,f"{loc}#{slot}")
            continue
        if z.get("kind")not in kinds or z["kind"]!=it.get("kind"):continue
        gz,nz,left=spans(z["raw"]);gi,ni,right=spans(it["raw"])
        if view=="strong":
            x,c1=tokens(z["raw"],"separate");y,c2=tokens(it["raw"],"separate")
            assert len(x)==nz and len(y)==ni
            if nz!=ni or c1!=c2:continue
        for w,a,l1,r1,slot1 in left:
            for t,b,l2,r2,slot2 in right:
                if w!=t:continue
                if view=="line":pass
                elif view=="strong":
                    if slot1!=slot2:continue
                else:
                    assert view in ("edge","left","right")
                    if gz!=gi or a!=b:continue
                    if not((view!="left"and r1==r2)or(view!="right"and l1==l2)):continue
                if view=="line" and any(q.startswith(loc+"#")for q in flat[p][w]):continue
                note(p,w,f"{loc}#{slot1}/{slot2}")
    return flat

def bath(placement="joined"):
    return [unit(r)for r in eligible(family(),placement)if r["section"]=="B"and r["kind"]in ("Ln","Lt")]
def multiply(left,right):
    v=Counter()
    for x,n in left.items():
        for y,m in right.items():v[x+y]+=n*m
    return v
def probability(poly,seen):
    n=sum(poly.values());k=sum(v for u,v in poly.items() if u>=seen)
    if seen not in poly:raise ValueError((seen,poly))
    expected=Fraction(sum(i*c for i,c in poly.items()),n)
    return dict(obs=seen,expected=float(expected),p=float(Fraction(k,n)),tail=str(Fraction(k,n)),count=n,
                floor=min(poly),ceiling=max(poly))

def allocate(mat,check=False):
    # Count assignments of distinct columns to row slots, collecting equal row patterns.
    n=len(mat);profiles=Counter(mat)
    assert all(len(r)==n for r in mat)
    values=tuple(profiles)
    counts=tuple(profiles.values())
    # A dynamic programme over the remaining capacities of each pattern.
    todo={counts:Counter({0:1})}
    for j in range(n):
        rest=defaultdict(Counter)
        for key,poly in todo.items():
            for k,m in enumerate(key):
                if not m:continue
                after=key[:k]+(m-1,)+key[k+1:]
                weight=values[k][j]
                acc=rest[after]
                for t,c in poly.items():acc[t+weight]+=m*c
        todo=rest
    poly=todo[(0,)*len(values)]
    assert sum(poly.values())==factorial(n)
    if check:
        assert n<=8
        brute=Counter(sum(row[j]for row,j in zip(mat,perm,strict=True))for perm in permutations(range(n)))
        assert brute==poly
    return poly
@lru_cache(None)
def cached(mat):
    return allocate(mat)
def exact(rows,words,sz,allow=False):
    groups=blocks([r for r in rows if words.get(r["page"])],sz)
    total=Counter({0:1});obs=0;expected=Fraction()
    for seq in groups:
        mat=tuple(tuple(int(any(w in words[r["page"]]for w in alternatives(c["word"],allow))) for c in seq)for r in seq)
        obs+=sum(row[i]for i,row in enumerate(mat))
        total=multiply(total,cached(mat))
        expected+=Fraction(sum(map(sum,mat)),len(mat))
    info=probability(total,obs)
    assert info["expected"]==float(expected)
    return dict(n=sum(map(len,groups)),sheets=len({r["sheet"]for v in groups for r in v}),
                panels=len({r["page"]for v in groups for r in v}),**info)
def page_control(rows,words,method,metric):
    per=defaultdict(list);name={}
    for r in rows:
        p=r["page"]
        if words.get(p):per[p].append(r["word"]);name[p]=r["sheet"]
    pages=sorted(per)
    weights=Counter(name.values())
    if method=="unrestricted":groups=[pages]
    if method=="same_sheet":groups=[[p for p in pages if name[p]==s] for s in sorted(weights)]
    if method=="volume":
        order=sorted(pages,key=lambda p:(sum(len(q)for q in words[p].values()),p))
        groups=[order[k:k+2]for k in range(0,len(order),2)]
    div={p:(1 if metric=="hits"else len(per[p])* (weights[name[p]]if metric=="sheet"else 1))for p in pages}
    scale=lcm(*div.values())
    normalizer=scale*(1 if metric=="hits"else len(pages)if metric=="page"else len(weights))
    def score(p,q):
        return sum(x in words[q]for x in per[p])*(scale//div[p])
    poly=Counter({0:1})
    for labels in groups:
        mat=tuple(tuple(score(p,q)for q in labels)for p in labels)
        poly=multiply(poly,cached(mat))
    info=probability(poly,sum(score(p,p)for p in pages))
    for k in ("obs","expected","floor","ceiling"):info[k]/=normalizer
    return dict(method=method,metric=metric,n=len(pages),sheets=len(weights),**info,
                assignment="|".join(" ".join(g)for g in groups))
def test():
    for n in range(1,8):
        for m in range(3):
            mat=tuple(tuple(int((i*7+j*3+i*j)%5<m)for i in range(n)) for j in range(n))
            allocate(mat,True)
    assert spans("<%>oto.ko,ar<->chor.ol<$>")== (2,5,[("oto",0,0,-2,1),("chor",1,0,-2,4),("ol",1,1,-1,5)])
    r=probability(multiply(Counter({0:1,2:1}),Counter({0:1,2:1})),4)
    assert r["tail"]=="1/4" and r["expected"]==2.
    mat=tuple(tuple(int(i==j)for i in range(10))for j in range(10))
    assert allocate(mat)[10]==1 and allocate(mat)[0]==1334961
def run(out,previous):
    test()
    rows=bath()
    with (previous/"results.csv").open()as fp:
        ref={(r["style"],int(r["exclude"]),int(r["prefix"]),r["group"]):r for r in csv.DictReader(fp)if r["section"]=="B"}
    whole=[];pages=[];quits=[];cases=[]
    severe=bath("without_vertical_neighbours")
    for view in ("strict","separate","join","strong","edge","line","ZL","IT","left","right","expanded"):
        words=pooled("edge",("P0","P1","Pb"))if view=="expanded"else pooled(view)
        for allow in (False,True):
            for sz in (False,True):
                for drop in (False,True):
                    seq=[r for r in rows if not(drop and r["sheet"]in TRAIN)]
                    meta=dict(view=view,exclude=int(drop),prefix=int(allow),group="length" if sz else "bin")
                    res=exact(seq,words,sz,allow)
                    whole.append(dict(**meta,**res))
                    if view in ("strict","separate","join"):
                        base=ref[(view,int(drop),int(allow),meta["group"])]
                        assert int(base["hits"])==res["obs"] and int(base["eligible"])==res["n"]
                        assert abs(res["expected"]-float(base["expected"]))<=1e-12
                        assert abs(res["p"]-float(base["p"]))<.023
        for r in rows:
            refs=words.get(r["page"],{}).get(r["word"],[])
            cases.append(dict(view=view,**r,total=len(refs),matches=" ".join(refs)))
        if view not in ("strict","separate","strong","edge","expanded"):continue
        for method in ("unrestricted","same_sheet","volume"):
            for metric in ("hits","page","sheet"):
                pages.append(dict(view=view,**page_control(rows,words,method,metric)))
        changes={"vertical":severe,"remove_three":[r for r in rows if r["locus"] not in ("f75v.52","f77r.3","f84r.4")],
                 "outside":[r for r in rows if r["sheet"]not in TRAIN]}
        for k in ("kind","page","sheet","word"):
            for value,n in sorted(Counter(r[k]for r in rows).items()):
                if k=="word"and n==1:continue
                changes["drop_"+k+"_"+value]=[r for r in rows if r[k]!=value]
        for omit,seq in changes.items():
            for sz in (False,True):
                quits.append(dict(view=view,choice=omit,group="length" if sz else "bin",**exact(seq,words,sz)))
    out.mkdir(parents=True)
    for k,a in (("all",whole),("panels",pages),("drop",quits),("cases",cases)):save(out/(k+".csv"),a)
    for a in whole:
        if not a["exclude"] and not a["prefix"]:print(a["view"],a["group"],a["n"],a["obs"],a["expected"],a["p"])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("out","previous"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.out,a.previous)
