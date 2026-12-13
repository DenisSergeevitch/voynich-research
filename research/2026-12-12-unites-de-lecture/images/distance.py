"""Compare local label/paragraph matches to other labels on the same face."""
from __future__ import annotations
from collections import Counter,defaultdict
from fractions import Fraction
from pathlib import Path
from hashlib import sha256
from math import floor,ceil,lcm,sqrt,factorial
from random import Random
import argparse,csv,json,os
from labels import HERE,ROOT,dump,save
from robust import allocate,multiply,probability

STUDY=HERE.parent
BOXES=Path(os.environ.get("VOYNICH_MORE",ROOT.parent/"sources-unites-2026-12-12"))
PROOF="3f42a9ea7fca69379598489e64bea6c939fb718e01b91786d1b55233677d7670"
def read(p):return json.loads(p.read_text(encoding="utf8"))
def keys(s,view):
    for t in s.split():
        if view=="edge":
            loc,rank=t.split("#")
            yield loc+"#"+rank.split("/")[1]
        else:yield t
def locate():
    f=STUDY/"resultats/31-reperes/register.json"
    assert sha256(f.read_bytes()).hexdigest()==PROOF
    meta=read(f)
    src=read(STUDY/"SOURCES.json")["additional"]
    pinned=read(HERE/"reperes.json")
    actual={};fixed={};details=[]
    pages=sorted({k.split(".")[0] for k in pinned})
    for pg in pages:
        name=pg+".json"
        b=(BOXES/name).read_bytes().rstrip(b"\n")
        assert sha256(b).hexdigest()==src[name]["sha256"]
        idx,boxes=json.loads(b)
        m=meta[pg]["affine"]
        used=set()
        for k,(j,w,*v)in pinned.items():
            if not k.startswith(pg+"."):continue
            assert j not in used
            used.add(j)
            t=boxes[j];assert idx[t[0]][0]==w,(k,idx[t[0]][0],w)
            x,y,a,b=t[1:5]
            pts=[[e*i+f*h+g for e,f,g in m]for i in (x,x+a)for h in (y,y+b)]
            r=[floor(min(p))for p in zip(*pts)]+[ceil(max(p))for p in zip(*pts)]
            actual[k]=tuple(r);fixed[k]=tuple(v or r)
            details.append(dict(page=pg,key=k,word=w,layout_index=j,scan=meta[pg]["native"],register_p95=meta[pg]["p95"],
                    x0=r[0],y0=r[1],x1=r[2],y1=r[3],adjusted=" ".join(map(str,v)),source=src[name]["url"]))
    return actual,fixed,details

def read_events(path,view,scope="all"):
    registry=read(HERE/"reperes.json")
    with path.open(encoding="utf8")as f:
        ls=[r for r in csv.DictReader(f)if r["view"]==view]
    seen=set()
    for r in ls:
        r["own"]=r["locus"]+"#1"
        r["prose"]=tuple(keys(r["matches"],view))
        assert len(r["prose"])==int(r["total"])
        for t in [r["own"],*r["prose"]]:
            assert registry[t][1]==r["word"]and t.startswith(r["page"]+".")
            assert t not in seen
            seen.add(t)
    assert len(ls)==60
    if view=="edge":assert seen==set(registry)and len(seen)==88
    if scope=="all":return ls
    return [r for r in ls if r["sheet"]!=scope]

def cost(x,y,metric):
    # Squared distance in double pixels to make ties exact.
    if metric=="boundary":
        a,b=(2*max(0,x[i]-y[i+2],y[i]-x[i+2])for i in (0,1))
    else:
        a,b=((x[i]+x[i+2])-(y[i]+y[i+2]) for i in (0,1))
    return b*b+(a*a if metric!="height"else 0)

def groups(rows,group):
    a=defaultdict(list)
    for r in rows:
        n=int(r["n"])
        key=(r["page"],r["kind"]if group!="page"else "",(0 if n<=4 else 1 if n<=6 else 2)if group=="bin"else "")
        a[key].append(r)
    return list(a.values())

def rank_events(rows,boxes,group,metric,stat,save_detail=False):
    data=groups(rows,group);panels=Counter()
    for g in data:
        if len(g)>1:panels[g[0]["page"]]+=sum(bool(r["prose"])for r in g)
    panels=+panels

    ns=Counter(next(r["sheet"]for r in rows if r["page"]==p)for p in panels)
    matrices=[];per=Counter();counts=Counter();events=[]
    for g in data:
        n=len(g);pg=g[0]["page"];sheet=g[0]["sheet"]
        if not panels[pg]or n<2 or not any(v["prose"]for v in g):continue
        mat=[]
        for i,r in enumerate(g):
            if not r["prose"]:
                mat.append((Fraction(),)*n)
                continue
            vals=[]
            for t in g:
                vals.append(min((cost(boxes[t["own"]],boxes[x],metric),x)for x in r["prose"]))
            d=[v[0] for v in vals]
            if stat=="wins":
                s=[Fraction(2*sum(z>dc for z in d)+d.count(dc)-1,2*(n-1))for dc in d]
                assert sum(s)==Fraction(n,2)
            else:
                assert stat=="first"
                s=[Fraction(int(dc==min(d)),d.count(min(d)))for dc in d]
                assert sum(s)==1
            per[sheet]+=s[i]/(panels[pg]*ns[sheet]);counts[sheet]+=1
            mat.append(tuple(v/(panels[pg]*ns[sheet]*len(ns))for v in s))
            if save_detail:
                order=sorted(range(n),key=lambda j:d[j])
                events.append(dict(page=pg,sheet=sheet,kind=r["kind"],locus=r["locus"],word=r["word"],
                    all_matches=r["matches"],nearest=vals[i][1],px=round(sqrt(d[i])/2,2),rank=1+sum(z<d[i]for z in d),
                    n=n,ties=d.count(d[i]),value=float(s[i]),alternatives=" ".join(g[j]["locus"]+"="+str(round(sqrt(d[j])/2,1))for j in order)))
        matrices.append(mat)
    if not ns:return None,[]
    scale=lcm(*(x.denominator for q in matrices for row in q for x in row))
    poly=Counter({0:1});obs=0
    for mat in matrices:
        m=tuple(tuple(int(x*scale)for x in row)for row in mat)
        obs+=sum(row[i]for i,row in enumerate(m))
        poly=multiply(poly,allocate(m,check=len(m)<=6))
    assert Fraction(obs,scale)==sum(per.values())/len(ns)
    tail=probability(poly,obs)
    result=dict(informative=sum(counts.values()),abstain=sum(bool(r["prose"])for r in rows)-sum(counts.values()),
        panels=len(panels),sheets=len(ns),score=obs/scale,expected=tail["expected"]/scale,p=tail["p"],exact=tail["tail"],
        assignments=tail["count"],by_sheet=json.dumps({k:float(v)for k,v in sorted(per.items())},sort_keys=True),
        all_positive=all(x>Fraction(1,2)for x in per.values())if stat=="wins"else "")
    if stat=="wins":assert abs(result["expected"]-0.5)<1e-12
    return result,events

def synthetic():
    rng=Random(131211)
    ls=[];boxes={}
    for pg in range(4):
        for index in range(4):
            name=f"p{pg}_{index}"
            u,v=(120*index+50,rng.randrange(-20,21))
            boxes[name]=(u-36,v-15,u+36,v+15);boxes[name+"x"]=(u-32,v+11,u+40,v+41)
            ls.append(dict(page=str(pg),sheet=str(pg),kind="Ln",n=5,own=name,prose=(name+"x",)))
    def score():return rank_events(ls,boxes,"kind","center","wins")[0]
    pos=score()
    assert pos["score"]==1 and pos["exact"]=="1/"+str(factorial(4)**4)
    null=[]
    for _ in range(500):
        for k in range(0,16,4):
            labels=[r["own"]for r in ls[k:k+4]]
            rng.shuffle(labels)
            for r,b in zip(ls[k:k+4],labels,strict=True):r["own"]=b
        null.append(score())
    return dict(seed=131211,positive=pos,null=len(null),mean=sum(r["score"]for r in null)/len(null),false_at_01=sum(r["p"]<=.01 for r in null))

def run(out,base):
    check=synthetic()
    print("Calibration",check,flush=True)
    assert 0<=check["false_at_01"]<=12 and .47<=check["mean"]<=.53
    centers,fixed,coords=locate()
    results=[];details=[]
    for view in ("edge","strict"):
        for group,metric,fix,drop in [
          ("kind","center",0,"all"),("bin","center",0,"all"),("page","center",0,"all"),
          ("kind","center",1,"all"),("kind","height",0,"all"),("kind","boundary",0,"all"),
          ("kind","center",0,"M3")]:
            for stat in ("wins","first"):
                ls=read_events(base/"robustesse/cases.csv",view,drop)
                head=dict(view=view,group=group,metric=metric,fix=fix,scope=drop,stat=stat)
                info,events=rank_events(ls,fixed if fix else centers,group,metric,stat,stat=="wins")
                results.append({**head,**info})
                for q in events:details.append({**head,**q})
    out.mkdir(parents=True)
    save(out/"results.csv",results);save(out/"locations.csv",coords);save(out/"rank.csv",details);dump(out/"controls.json",check)
    print(results[0],results[14])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--base",type=Path,default=HERE)
    a=p.parse_args();run(a.out,a.base)
