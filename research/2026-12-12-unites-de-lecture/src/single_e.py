"""Same-page group pairs differing only in one inserted single e."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import chain
from pathlib import Path
import argparse
import numpy as np
from study import HOME,dump,save,folder
from strong import all_b
from material import blocks
from corpus import printable
from neighbors import PREV,NEXT,score,right_p
from twelve import ALPHA
from remainders import select

SEED=735021
REPS=9999
RATES=(0.,.25,.50,1.)
SIMS=1000
SLOTS=("initial","internal","final","alone")
LABELS=tuple("prev_"+c for c in PREV)+tuple("next_"+c for c in NEXT)
KINDS=("primary","half","same_width","isolated","interior","unique","without_two",
       "only_two","outside","trim","placement","placement_outside","without_ch","without_sh")

def registry(idx):
    groups=defaultdict(list)
    for w in select(idx,"sheet",set("".join(idx))):
        if w.count("e")<=1:groups[w.replace("e","")].append(w)
    return {w:(s,len(t)-1,int(not set(s)<=set(ALPHA)))for s,t in groups.items()
          if s in t and len(t)>1 for w in t}

def cases():
    idx=all_b()
    table=registry(idx)
    members=[{w for w,v in table.items()if v[2]==i} for i in range(2)]
    it={l.loc:l for l in chain(*blocks("IT"))}
    out=[]
    for part,lines in zip(("fit","test"),blocks("ZL"),strict=True):
        for l in lines:
            i=it.get(l.loc)
            if not i or l.group!="B" or len(l.words)!=len(i.words) or l.breaks!=i.breaks:continue
            for j,(w,u)in enumerate(zip(l.words,i.words,strict=True)):
                if not w or w!=u or w not in table:continue
                stem,alternatives,other=table[w]
                def get(k):
                    if l.pair(min(j,k)) and i.words[k]==l.words[k]:return l.words[k]
                    return ""
                p=get(j-1);n=get(j+1)
                length=len(l.words)
                slot="alone"if length==1 else "initial"if not j else "final"if j==length-1 else "internal"
                out.append(dict(locus=l.loc,page=l.page,sheet=l.sheet,section=l.section,hand=l.hand,
                   part=part,slot=j+1,width=length,half=int(2*j>=length),place=slot,
                   units=w,eva=printable(w,"ZL"),stem=stem,variants=alternatives,
                   outside=other,added=int(w!=stem),boundary=int(w.startswith("e")or w.endswith("e")),
                   isolated=int(not ({p,n}&members[other])),prev=p,post=n))
    assert len(out)==sum(len(idx[w])for w in table)
    return out

def strata(arr,kind):
    assert kind in KINDS
    by=defaultdict(list)
    for r in arr:
        if r["outside"]!=int("outside"in kind):continue
        if not kind.startswith("placement") and not(r["prev"] and r["post"]):continue
        if kind=="isolated"and not r["isolated"]:continue
        if kind=="interior"and r["boundary"]:continue
        if kind=="unique"and r["variants"]!=1:continue
        if kind=="without_two"and r["stem"]in ("Cdy","Sdy"):continue
        if kind=="only_two"and r["stem"]not in ("Cdy","Sdy"):continue
        if kind=="without_ch"and r["stem"]=="Cdy":continue
        if kind=="without_sh"and r["stem"]=="Sdy":continue
        extra=r["half"]if kind=="half"else r["width"]if kind=="same_width"else ""
        k=(r["sheet"],r["part"],r["page"],r["hand"],r["stem"],extra)
        by[k].append(r)
    return {k:t for k,t in sorted(by.items())if len({r["added"]for r in t})==2}

def features(rows,kind):
    if kind.startswith("placement"):return np.eye(len(SLOTS))[[SLOTS.index(x["place"])for x in rows]]
    def encode(r):
        p,n=r["prev"],r["post"]
        if kind=="trim":
            p=p.replace("e","");n=n.replace("e","")
        a=p[-1:]if p[-1:]in PREV[:4]else "other"
        b="ch_sh"if n[:1]in ("C","S")else n[:1]if n[:1]in NEXT[:3]else "other"
        return PREV.index(a),NEXT.index(b)
    u,v=zip(*(encode(r)for r in rows))
    return np.concatenate((np.eye(5)[list(u)],np.eye(5)[list(v)]),axis=1)

def matrix(groups,kind,rng=None,num=1,rate=0.,vary=False):
    counts=Counter(k[0]for k in groups);ss=sorted(counts)
    d=4 if kind.startswith("placement")else 10
    out=np.zeros((num,len(ss),d))
    if vary:sign=rng.choice((-1,1),(num,len(ss)))
    for k,rows in groups.items():
        h=ss.index(k[0]);m=features(rows,kind)
        label=np.array([[r["added"]for r in rows]],float)
        n=len(rows);a=int(label.sum())
        if rng is not None:
            rank=rng.random((num,n))
            if rate:
                assert kind=="primary"
                strength=(rng.random((num,1))<rate)
                if vary:strength=strength*sign[:,h:h+1]
                rank-=strength*m[:,5][None,:]
            label=(rank.argsort(axis=1).argsort(axis=1)<a).astype(float)
        out[:,h,:]+=((label/a-(1-label)/(n-a))@m)/counts[k[0]]
    return out

def sign_p(z,signs):
    # All unordered cross-sheet products. The denominator cancels.
    n=z.shape[1]
    v,w=np.triu_indices(n,k=1)
    products=(z@z.transpose(0,2,1))[:,v,w]
    test=products.sum(axis=1)
    samples=signs[:,v]*signs[:,w]
    hits=np.zeros(len(z),int)
    for start in range(0,len(z),80):
        s=slice(start,start+80)
        null=products[s]@samples.T
        hits[s]=(null>=test[s,None]-1e-11*n*(n-1)/2).sum(axis=1)
    return (1+hits)/(1+len(signs))

def diagnostics(z,split):
    n=z.shape[1]
    if n<3:return None,None
    dots=(z@z.transpose(0,2,1))
    u=dots.sum(axis=1)-np.diagonal(dots,axis1=1,axis2=2)
    drop=(u.sum(axis=1,keepdims=True)-2*u)/((n-1)*(n-2))
    cross=(z[:,split].mean(axis=1)*z[:,~split].mean(axis=1)).sum(axis=1)if split.any()and(~split).any()else None
    return drop,cross

def calibrate(groups,null,signs,split):
    ref=np.sort(null)
    out=[]
    for i,(rate,vary)in enumerate([(p,False)for p in RATES]+[(p,True) for p in RATES[1:]]):
        z=matrix(groups,"primary",np.random.default_rng(SEED+100+i),SIMS,rate,vary)
        t=score(z);drop,cross=diagnostics(z,split)
        p=(len(null)+1-np.searchsorted(ref,t-1e-11))/(len(null)+1)
        ps=sign_p(z,signs)
        joint=(p<=.05)&(ps<=.05)
        out.append(dict(rate=rate,vary=vary,n=len(t),permutation=int((p<=.05).sum()),
                  swaps=int((ps<=.05).sum()),joint=int(joint.sum()),
                  stable=int((joint&(drop.min(axis=1)>0)&(cross>0)).sum()),
                  delta_q=float(z[:,:,5].mean()),stat=float(t.mean())))
    return out

def quantify(arr,kind,seed):
    groups=strata(arr,kind)
    by={k[0]:k[1]for k in groups}
    sheets=sorted(by)
    assert len({(k[0],k[1])for k in groups})==len(sheets)
    labels=SLOTS if kind.startswith("placement")else LABELS
    rows=[];strats=[]
    for k,items in groups.items():
        note=dict(kind=kind,sheet=k[0],part=k[1],page=k[2],hand=k[3],stem=k[4],extra=k[5])
        for v in (0,1):
            t=[r for r in items if r["added"]==v]
            note["n"+str(v)]=len(t)
            note["ids"+str(v)]=" ".join(r["locus"]+"#"+str(r["slot"]) for r in t)
            note["outcomes"+str(v)]=" ".join("+".join(labels[i] for i in np.flatnonzero(line))
                                            for line in features(t,kind))
        strats.append(note)
    split=np.array([by[x]=="test"for x in sheets])
    core=dict(kind=kind,seed=seed,n=sum(map(len,groups.values())),strata=len(groups),
       faces=len({k[2]for k in groups}),sheets=len(sheets),families=len({k[4]for k in groups}),
       test_sheets=int(split.sum()),added=sum(r["added"]for t in groups.values()for r in t))
    if len(sheets)<2:return dict(**core,stat=None),rows,strats
    z=matrix(groups,kind)
    obs=z[0];n=len(obs)
    assert np.max(abs(obs.sum(axis=1)))<1e-12
    stat=float(score(z)[0])
    pred=(obs.sum(axis=0)-obs)/(n-1)
    q=(obs*pred).sum(axis=1)
    assert abs(q.mean()-stat)<1e-12
    for j,s in enumerate(sheets):
        row=dict(kind=kind,sheet=s,part=by[s],strata=sum(k[0]==s for k in groups),dot=float(q[j]))
        row.update({"obs_"+k:float(obs[j,i])for i,k in enumerate(labels)})
        row.update({"forecast_"+k:float(pred[j,i])for i,k in enumerate(labels)})
        rows.append(row)
    z0=matrix(groups,kind,np.random.default_rng(seed),REPS)
    null=score(z0)
    signs=np.random.default_rng(seed+1).choice((-1.,1.),(REPS,n))
    sheet_null=score(z*signs[:,:,None])
    assert abs(sign_p(z,signs)[0]-right_p(stat,sheet_null))<1e-12
    drop,cross=diagnostics(z,split)
    sides={}
    if labels==LABELS:
        for side,subset in (("previous",slice(0,5)),("next",slice(5,10))):
            v=float(score(z[:,:,subset])[0])
            sides[side]=dict(stat=v,p=right_p(v,score(z0[:,:,subset])),
                              swaps=right_p(v,score(z[:,:,subset]*signs[:,:,None])))
        assert abs(sum(x["stat"]for x in sides.values())-stat)<1e-12
    return dict(**core,stat=stat,positive=int((q>1e-12).sum()),
          split_dot=float(cross[0])if cross is not None else None,
          drop_min=float(drop.min())if drop is not None else None,
          drop_max=float(drop.max())if drop is not None else None,
          p=right_p(stat,null),sheet_p=right_p(stat,sheet_null),
          null_avg=float(null.mean()),p95=float(np.quantile(null,.95)),
          delta={k:float(obs[:,i].mean())for i,k in enumerate(labels)},sides=sides,
          simulations=calibrate(groups,null,signs,split)if kind=="primary"else []),rows,strats

def run(dest,root=HOME/"resultats"):
    arr=cases()
    tests={};details=[];forecasts=[]
    for i,kind in enumerate(KINDS):
        tests[kind],rows,st=quantify(arr,kind,SEED+2*i)
        details.extend(st);forecasts.extend(rows)
    r=tests["primary"]
    checks=dict(n=r["sheets"]>=10,permutation=r["p"]<=.05,swaps=r["sheet_p"]<=.05,
            drop=(r["drop_min"] or 0)>0,split=(r["split_dot"] or 0)>0,
            **{k:(tests[k]["stat"] or 0)>0 for k in ("interior","half","without_two")})
    out=folder(dest)
    save(out/"positions.csv",arr);save(out/"strata.csv",details)
    save(out/"predictions.csv",forecasts,columns=sorted({k for r0 in forecasts for k in r0}))
    full=dict(tests=tests,permutations=REPS,seed=SEED,checks=checks,pass_all=all(checks.values()))
    dump(out/"summary.json",full)
    return full

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out)["checks"])
