"""Test q after a known end, retaining a fixed masked word base."""
from __future__ import annotations
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
import numpy as np
from corpus import dump, write_csv, printable
from qdata import Left, Event, take, marks
from evaluate import sign_test, mean, holm, seal_objects


def logit(p):
    return math.log(p)-math.log1p(-p)


def keys(x):
    g,h,i,r,f,b,e=x.group,x.hand,x.section,x.role,x.last,x.base,x.end
    return (("g",g),("s",g,h,i),("p",g,h,i,f,r),("l",g,min(len(b),8)),
            ("a",g,b[1:2]), ("b",g,b), ("e",g,e))


class Model:
    """Only pairs within continuous training lines enter fitting."""
    def __init__(self,events):
        if not events or any(e.kind!="direct" for e in events):
            raise ValueError("Direct pairs only")
        self.freq=Counter()
        self.pref=Counter()
        self.global_p=(1+sum(e.q for e in events))/(2+len(events))
        for e in events:
            for k in keys(e.x):
                self.freq[k]+=1
                self.pref[k]+=e.q

    def rate(self,k,p,m):
        return (self.pref[k]+m*p)/(self.freq[k]+m)

    def predict(self,x):
        g,s,p,l,a,b,e=keys(x)
        pg=self.rate(g,self.global_p,40)
        pr=self.rate(p,self.rate(s,pg,40),30)
        base=(.15*pr+.25*self.rate(l,pr,70)+.30*self.rate(a,pr,60)+.30*self.rate(b,pr,12))
        z=logit(base)+.7*(logit(self.rate(e,pg,30))-logit(pg))
        adjusted=1./(1.+math.exp(-z))
        return base,adjusted,self.freq[b]


def qpred(fit,test,out=None):
    train=take(fit)
    model=Model(train)
    predictions=[]
    sheets={e.sheet for e in train}
    for e in test:
        if e.sheet in sheets:
            raise ValueError("Sheet leakage")
        x=e.x
        p,r,n=model.predict(x)
        predictions.append(dict(locus=e.loc,slot=e.index+1,sheet=e.sheet,group=x.group,
                          hand=x.hand,section=x.section,role=x.role,last=int(x.last),
                          kind=e.kind,base=x.base,end=x.end,base_n=n,p_base=p,p_end=r,
                          hat_base=int(p>.5),hat_end=int(r>.5)))
    if out is not None:
        write_csv(out/"Q-forecasts.csv",predictions)
        dump(out/"Q-forecast-hash.json",{"sha256":seal_objects(predictions)})
    return predictions


def qscore(predictions,test,tr="ZL",out=None):
    marker,y=marks(tr)
    scored=[]
    for row,e in zip(predictions,test,strict=True):
        if (row["locus"],row["slot"]-1)!=e.key():
            raise ValueError("Mismatched mask")
        v=e.q
        dx=dict(row,q=v,prev_y=int(e.x.end==y),page=e.page,folio=e.folio,previous_loc=e.previous_loc,
                previous=printable(e.previous,tr),visible_base=printable(e.x.base,tr),
                token=printable(marker*v+e.x.base,tr),repeat=int(e.previous==marker*v+e.x.base))
        for m in ("base","end"):
            p=dx["p_"+m]
            dx["hit_"+m]=int(dx["hat_"+m]==v)
            dx["bits_"+m]=-math.log2(p if v else 1-p)
        dx["gain"]=dx["bits_base"]-dx["bits_end"]
        scored.append(dx)
    if out is not None:
        write_csv(out/"Q-scores.csv",scored)
    return scored


def qi(rows,interval=False):
    """Paired sheet totals. All denominators refer to eligible events."""
    if not rows:
        return {"n":0}
    n=len(rows)
    data=defaultdict(lambda:[0,0.,0])
    d=[]
    for r in rows:
        delta=r["hit_end"]-r["hit_base"]
        d.append(delta)
        v=data[r["sheet"]]
        v[0]+=1
        v[1]+=r["gain"]
        v[2]+=delta
    a=sum(r["prev_y"] for r in rows)
    b=n-a
    h=sum(r["q"] for r in rows if r["prev_y"])
    j=sum(r["q"] for r in rows if not r["prev_y"])
    v=np.array([data[k] for k in sorted(data)],dtype=float)
    rate1=h/a if a else None
    rate0=j/b if b else None
    ans=dict(n=n,sheets=len(data),informative=int((v[:,1]!=0).sum()),
        won_sheets=int((v[:,1]>0).sum()),n_y=a,q_y=h,n_other=b,q_other=j,
        rate_y=rate1,rate_other=rate0,difference=(rate1-rate0 if a and b else None),
        bits_gain=mean([r["gain"] for r in rows]),hits_gain=sum(d),
        wins=d.count(1),losses=d.count(-1),p=sign_test(v[:,1]))
    if interval:
        rng=np.random.default_rng(1212748)
        tot=v[rng.integers(0,len(v),size=(10000,len(v)))].sum(axis=1)
        ans["gain_95"]=np.percentile(tot[:,1]/tot[:,0],[2.5,97.5]).tolist()
        ans["accuracy_95"]=np.percentile(tot[:,2]/tot[:,0],[2.5,97.5]).tolist()
        ans["by_sheet"]=dict(sorted(data.items()))
    q=h+j
    for m in ("base","end"):
        tp=sum(r["q"]*r["hat_"+m] for r in rows)
        tn=sum((1-r["q"])*(1-r["hat_"+m]) for r in rows)
        ans[m]=dict(bits=mean([r["bits_"+m] for r in rows]),hits=tp+tn,tp=tp,tn=tn,
                  acc=(tp+tn)/n,tpr=tp/q if q else None,tnr=tn/(n-q) if q<n else None,
                  predicted_q=sum(r["hat_"+m] for r in rows),
                  balanced=(tp/q+tn/(n-q))/2 if 0<q<n else None)
    return ans


def exact(rows,local=False,extra=()):
    """Exact conditional upper tail of sum of q after y. No fitted rates."""
    groups=defaultdict(lambda:[0,0,0,0])
    attrs=(("page",) if local else ())+("group","hand","section","base","last")+tuple(extra)
    for row in rows:
        groups[tuple(row[k] for k in attrs)][2*row["prev_y"]+row["q"]]+=1
    pmf=np.array([1.])
    bias=0
    expected=weight=qy=n=both=vary=ny=no=diff_yes=diff_no=0
    for k,(c,d,e,f) in sorted(groups.items()):
        a=e+f
        b=c+d
        if not a or not b:
            continue
        both+=1
        h=d+f
        nt=a+b
        ny+=a
        no+=b
        expected+=h*a/nt
        w=a*b/nt
        weight+=w
        diff_yes+=w*f/a
        diff_no+=w*d/b
        qy+=f
        n+=nt
        # T given margins, support [max(0,h-b),min(a,h)]
        lo,hi=max(0,h-b),min(a,h)
        bias+=lo
        if hi>lo:
            vary+=1
            denom=math.comb(nt,h)
            dist=[math.comb(a,i)*math.comb(b,h-i)/denom for i in range(lo,hi+1)]
            pmf=np.convolve(pmf,dist)
    if abs(pmf.sum()-1)>1e-8:
        raise ValueError("Conditional distribution lost mass")
    return dict(all_strata=len(groups),strata=both,both_outcomes=vary,n=n,n_y=ny,n_other=no,
        observed=qy,expected=expected,weight=weight,rate_y=diff_yes/weight if weight else None,
        rate_other=diff_no/weight if weight else None,
        difference=(diff_yes-diff_no)/weight if weight else None,
        p=min(1.,float(pmf[qy-bias:].sum())),offset=bias,support=len(pmf))


def match(direct,breaks):
    attrs=("group","hand","section","base","last","prev_y")
    key=lambda r:tuple(r[a] for a in attrs)
    index=defaultdict(list)
    for r in direct:
        index[key(r)].append(r)
    pairs=[(r,index[key(r)]) for r in breaks if key(r) in index]
    control=[mean([v["q"] for v in same]) for r,same in pairs]
    return dict(n=len(pairs),eligible=len(breaks),distinct_strata=len(set(key(r) for r,b in pairs)),
        distinct_controls=len(set((v["locus"],v["slot"]) for _,b in pairs for v in b)),
        q_observed=sum(r["q"] for r,b in pairs),q_expected=math.fsum(control),
        after_y=sum(r["prev_y"] for r,b in pairs),rate=mean([r["q"] for r,b in pairs]),
        comparison=mean(control),delta=mean([r["q"]-v for (r,b),v in zip(pairs,control)]))


def primary(rows,interval=False):
    score=qi(rows,interval)
    ex=exact(rows)
    corr=holm(dict(predict=score.get("p",1.),exact=ex["p"]))
    achieved=(score["n"]>0 and score["bits_gain"]>.03 and score["hits_gain"]>0 and
              score["informative"]>=8 and corr["predict"]<=.05)
    return dict(direct=score,exact=ex,holm=corr,left=bool(achieved),
                both=bool(achieved and corr["exact"]<=.05 and (ex["difference"] or 0)>0))


def summarize(rows,full=True):
    direct=[r for r in rows if r["kind"]=="direct"]
    ans=primary(direct,full)
    ans["page"]=exact(direct,local=True)
    ans["breaks"]={}
    for k in ("drawing","turn","paragraph"):
        rs=[r for r in rows if r["kind"]==k]
        ans["breaks"][k]=dict(score=qi(rs),match=match(direct,rs),same_base=exact(rs))
    if full:
        cells={"sensitivity":[r for r in direct if not r["repeat"] and len(r["base"])>=3],
              "seen":[r for r in direct if r["base_n"]],
              "rare":[r for r in direct if 0<r["base_n"]<5],
              "common":[r for r in direct if r["base_n"]>=5],
              "unseen":[r for r in direct if not r["base_n"]]}
        for attr in ("role","last","group","hand","section"):
            for val in sorted(set(r[attr] for r in direct)):
                cells[f"{attr}_{val}"]=[r for r in direct if r[attr]==val]
        ans["subsets"]={k:dict(score=qi(v),exact=exact(v)) for k,v in cells.items()}
        ans["exact_with_line_role"]=exact(direct,extra=("role",))
    return ans
