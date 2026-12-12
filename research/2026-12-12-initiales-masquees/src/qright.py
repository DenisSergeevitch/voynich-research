"""Does the marker retain observable information about the next written group?"""
from __future__ import annotations
from collections import defaultdict,Counter
from dataclasses import dataclass
import math
import numpy as np
from corpus import alphabet, dump, write_csv
from qdata import marks, take
from evaluate import sign_test, mean, holm, seal_objects


@dataclass(frozen=True,slots=True)
class Visible:
    group: str
    hand: str
    section: str
    end: str
    base: str
    q: int


def right(e):
    x=e.x
    return Visible(x.group,x.hand,x.section,x.end,x.base,e.q)


def terms(v):
    g=v.group
    return (("g",g),("s",g,v.hand,v.section),("e",g,v.end),
            ("f",g,v.base[-1]),("b",g,v.base),("q",g,v.q))


def obs(e):
    return (e.following[0],e.following[-1])


SIGNS=("first","last")


class NextModel:
    def __init__(self,events,tr):
        self.abc=alphabet(tr)
        self.idx={s:i for i,s in enumerate(self.abc)}
        width=len(self.abc)
        self.global_p=np.full((2,width),.5)
        blocks=defaultdict(lambda:np.zeros((2,width)))
        for e in events:
            if e.kind!="direct" or not e.following:
                raise ValueError("Triples only")
            u,v=[self.idx[t] for t in obs(e)]
            self.global_p[0,u]+=1
            self.global_p[1,v]+=1
            for k in terms(right(e)):
                blocks[k][0,u]+=1
                blocks[k][1,v]+=1
        self.global_p/=self.global_p.sum(axis=1,keepdims=True)
        self.counts={k:(float(a[0].sum()),a) for k,a in blocks.items()}

    def update(self,k,prob,mass):
        if k not in self.counts:
            return prob
        n,v=self.counts[k]
        return (v+mass*prob)/(n+mass)

    def predict(self,v):
        g,s,e,f,b,q=terms(v)
        p_g=self.update(g,self.global_p,80)
        p_base=p_g
        for key,mass in zip((s,e,f,b),(120,140,90,40)):
            p_base=self.update(key,p_base,mass)
        p_add=p_base*(self.update(q,p_g,400)/p_g)**.45
        p_add/=p_add.sum(axis=1,keepdims=True)
        return p_base,p_add


def predict_next(fit,test,tr,out=None):
    train,queries=take(fit,triples=True),take(test,triples=True)
    sheets=set(e.sheet for e in train)
    if not train or any(e.sheet in sheets for e in queries):
        raise ValueError("Invalid training fold")
    model=NextModel(train,tr)
    forecasts=[]
    cache={}
    for e in queries:
        v=right(e)
        if v not in cache:
            cache[v]=model.predict(v)
        forecasts.append(cache[v])
    if out is not None:
        rows=[]
        for e,dists in zip(queries,forecasts,strict=True):
            r=dict(locus=e.loc,slot=e.index+1,sheet=e.sheet,q=e.q,base=e.x.base,previous_end=e.x.end)
            for i,n in enumerate(SIGNS):
                for m,dist in zip(("base","add"),dists):
                    r[f"{n}_{m}"]=model.abc[dist[i].argmax()]
            rows.append(r)
        write_csv(out/"Right-forecasts.csv",rows)
        dump(out/"Right-forecast-hash.json",dict(points=seal_objects(rows),
            distributions=seal_objects([[p.tolist() for p in pair] for pair in forecasts])))
    return model,queries,forecasts


def score_next(model,queries,forecasts,out=None):
    rows=[]
    for e,dists in zip(queries,forecasts,strict=True):
        r=dict(locus=e.loc,slot=e.index+1,sheet=e.sheet,q=e.q,group=e.x.group,hand=e.x.hand,
               section=e.x.section,base=e.x.base,previous_end=e.x.end)
        for i,n in enumerate(SIGNS):
            truth=obs(e)[i]
            r[n]=truth
            for m,dist in zip(("base","add"),dists):
                r[f"{n}_{m}"]=model.abc[dist[i].argmax()]
                r[f"{n}_{m}_bits"]=-math.log2(dist[i,model.idx[truth]])
                r[f"{n}_{m}_hit"]=int(r[f"{n}_{m}"]==truth)
        rows.append(r)
    if out is not None:
        write_csv(out/"Right-scores.csv",rows)
    return rows


def forward_effect(rows):
    ans={}
    for n in SIGNS:
        totals=defaultdict(float)
        for r in rows:
            totals[r["sheet"]]+=r[f"{n}_base_bits"]-r[f"{n}_add_bits"]
        delta=[r[f"{n}_add_hit"]-r[f"{n}_base_hit"] for r in rows]
        ans[n]=dict(n=len(rows),sheets=len(totals),won_sheets=sum(t>0 for t in totals.values()),
            hits={k:sum(r[f"{n}_{k}_hit"] for r in rows) for k in ("base","add")},
            wins=delta.count(1),losses=delta.count(-1),
            gain=math.fsum(totals.values())/len(rows) if rows else None,p=sign_test(list(totals.values())))
    return ans


def overlap(a,b):
    """Number of concordant pairs and expectation, divided by n, for each row of permutations."""
    # a holds permuted marker rows, b one vector of endpoint codes.
    n=len(b)
    if n<2:
        raise ValueError("Singleton stratum")
    q=int(a[0].sum())
    groups=defaultdict(list)
    for i,t in enumerate(b):
        groups[t].append(i)
    p=(q*(q-1)+(n-q)*(n-q-1))/(n*(n-1))
    match=np.zeros(a.shape[0],dtype=np.int64)
    possible=0
    for idx in groups.values():
        size=len(idx)
        if size==1:
            continue
        r=a[:,idx].sum(axis=1,dtype=np.int64)
        match+=(r*(r-1)+(size-r)*(size-r-1))//2
        possible+=size*(size-1)//2
    return (match-p*possible)/n,possible


def conditional(rows,tr,reps=4999,seed=1212722,extra=()):
    y=marks(tr)[1]
    group=defaultdict(list)
    for row in rows:
        k=(row["group"],row["hand"],row["section"],row["base"],row["previous_end"]==y)
        group[k+tuple(row[a] for a in extra)].append(row)
    rng=np.random.default_rng(seed)
    totals=np.zeros((2,reps+1))
    n_usable=pairs=both=both3=obs3=0
    different=[0,0]
    usable=[0,0]
    for k,v in sorted(group.items()):
        n=len(v)
        p=np.asarray([r["q"] for r in v],dtype=np.int8)
        if not 0<p.sum()<n:
            continue
        both+=1
        n_usable+=n
        pairs+=n*(n-1)//2
        if n<3:
            continue
        both3+=1
        obs3+=n
        shuffled=np.empty((reps+1,n),dtype=np.int8)
        shuffled[0]=p
        shuffled[1:]=rng.permuted(np.broadcast_to(p,(reps,n)),axis=1)
        for j,endpoint in enumerate(SIGNS):
            vj,_=overlap(shuffled,[r[endpoint] for r in v])
            if vj.max()>vj.min():
                different[j]+=1
                usable[j]+=n
            totals[j,:]+=vj
    tests={}
    for i,endpoint in enumerate(SIGNS):
        vec=totals[i]
        tests[endpoint]=dict(stat=float(vec[0]),p=float(np.count_nonzero(vec>=vec[0]-1e-11)/(reps+1)),
                  null_mean=float(vec[1:].mean()),null_sd=float(vec[1:].std()),
                  varying_strata=different[i],n_varying=usable[i])
    return dict(n=len(rows),all_strata=len(group),mixed=both,n_mixed=n_usable,
           n_pairs=pairs,mixed_at_least_three=both3,observations_at_least_three=obs3,
           shuffles=reps,seed=seed,tests=tests,holm=holm({k:t["p"] for k,t in tests.items()}))


def forward(fit,test,tr,out=None,reps=4999,seed=1212722):
    model,qs,forecast=predict_next(fit,test,tr,out)
    rows=score_next(model,qs,forecast,out)
    fx=forward_effect(rows)
    tests=conditional(rows,tr,reps,seed)
    return dict(effects=fx,conditional=tests,
                signal={k:(fx[k]["gain"] or 0)>0 and tests["holm"][k]<=.05 for k in SIGNS})
