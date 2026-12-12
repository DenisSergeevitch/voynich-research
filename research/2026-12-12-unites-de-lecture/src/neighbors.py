"""Conditional predictions across sheets, from editorial readings only."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import chain
from pathlib import Path
import argparse,re
import numpy as np
from study import HOME,read,load_rows,dump,save,folder
from material import blocks
from corpus import printable
from transcribe import predict

REPS=9999
SEED=212745
PAIR=re.compile(r"(?<![cC])(?:C|cc)(?![cC])")
NEXT=("q","o","d","ch_sh","other")
PREV=("y","l","r","n","other")
VARIANTS=("next","skeleton","half","isolated","previous")

def match(x,y,table):
    if not x or not y or x.count("E")!=1:return
    findings=list(PAIR.finditer(y))
    if len(findings)!=1:return
    a=findings[0]
    if predict(y,table)!=printable(x,"ZL"):return
    if predict(y[:a.start()],table)!=printable(x[:x.index("E")],"ZL"):return
    if predict(a.group(),table)!="ee":return
    return a.group(),PAIR.sub("_",y)

def candidates(root):
    d=load_rows(root/"11-restitution/symbols.csv")
    table={v["input"]:v["eva"] for v in d if v["source"]=="GC" and
           v["target"]=="eva" and v["assigned"]=="1"}
    it,gc=({l.loc:l for l in chain(*blocks(k))}for k in ("IT","GC"))
    log=Counter()
    cases=[]
    for part,lines in zip(("fit","test"),blocks("ZL"),strict=True):
        for l in lines:
            i=it.get(l.loc);g=gc.get(l.loc)
            log["zl_lines"]+=1
            if not i or not g:continue
            if not len(l.words)==len(i.words)==len(g.words) or not l.breaks==i.breaks==g.breaks:continue
            log["frame"]+=1
            d={}
            for j,(x,u,y) in enumerate(zip(l.words,i.words,g.words,strict=True)):
                if x!=u:continue
                m=match(x,y,table)
                if m:d[j]=m
            for j,(variant,stem) in d.items():
                x=l.words[j]
                def neighbor(k):
                    return l.words[k] if l.pair(min(k,j)) and i.words[k]==l.words[k] else ""
                p=neighbor(j-1);n=neighbor(j+1)
                prior=p[-1:] if p[-1:] in PREV[:4] else ("other" if p else "")
                post=("ch_sh" if n[:1] in ("C","S") else n[:1] if n[:1] in NEXT[:3] else
                      ("other" if n else ""))
                cases.append(dict(locus=l.loc,page=l.page,sheet=l.sheet,hand=l.hand,group=l.group,
                  section=l.section,part=part,slot=j+1,n=len(l.words),half=int(2*j>=len(l.words)),
                  word=printable(x,"ZL"),gc=g.words[j],variant=variant,stem=stem,
                  alone=int(j-1 not in d and j+1 not in d),previous=printable(p,"ZL"),
                  next=printable(n,"ZL"),before=prior,after=post))
    log.update(cases=len(cases),pages=len(set(t["page"]for t in cases)),
               sheets=len(set(t["sheet"]for t in cases)),both=sum(bool(t["before"] and t["after"]) for t in cases))
    return cases,log

def strata(cases,kind):
    assert kind in VARIANTS
    groups=defaultdict(list)
    field="before" if kind=="previous" else "after"
    for r in cases:
        if kind=="isolated" and not r["alone"]:continue
        if not r[field]:continue
        key=(r["sheet"],r["part"],r["page"],r["word"],
             r["stem"] if kind=="skeleton" else "",r["half"] if kind=="half" else "")
        groups[key].append(r)
    return {k:t for k,t in sorted(groups.items()) if len({r["variant"] for r in t})==2}

def matrix(groups,kind,random=False,seed=SEED,batches=REPS,p_rate=0.):
    # Axis order replicate, sheet, neighbour class. Do not pool a large sheet's strata.
    sheets=sorted({k[0] for k in groups})
    counts=Counter(k[0]for k in groups)
    classes=PREV if kind=="previous" else NEXT
    field="before" if kind=="previous" else "after"
    res=np.zeros((batches if random else 1,len(sheets),len(classes)))
    rng=np.random.default_rng(seed)
    for k,t in groups.items():
        n=len(t);a=sum(r["variant"]=="cc"for r in t)
        m=np.eye(len(classes))[[classes.index(r[field])for r in t]]
        if random:
            u=rng.random((batches,n))
            if p_rate:
                assert kind=="next"
                u-=(rng.random((batches,1))<p_rate)*m[:,0][None,:]
            lab=(u.argsort(axis=1).argsort(axis=1)<a).astype(float)
        else:lab=np.array([[float(r["variant"]=="cc")for r in t]])
        res[:,sheets.index(k[0]),:]+=((lab/a-(1-lab)/(n-a))@m)/counts[k[0]]
    return res

def score(z):
    n=z.shape[1]
    if n<2:raise ValueError("Need at least two sheets")
    return (((z.sum(axis=1)**2).sum(axis=1)-(z*z).sum(axis=(1,2)))/(n*(n-1)))

def right_p(x,y):
    return float((1+(np.asarray(y)>=x-1e-11).sum())/(len(y)+1))

def quantify(cases,kind):
    groups=strata(cases,kind)
    by={k[0]:k[1] for k in groups}
    sheets=sorted(by)
    if len(sheets)<2:
        return dict(variant=kind,sheets=len(sheets),stat=None),[],[]
    field="before" if kind=="previous" else "after"
    classes=PREV if kind=="previous" else NEXT
    details=[]
    for k,t in groups.items():
        items={"cc":[r for r in t if r["variant"]=="cc"],"C":[r for r in t if r["variant"]=="C"]}
        row=dict(variant=kind,sheet=k[0],part=k[1],page=k[2],word=k[3],stem=k[4],half=k[5])
        for c,u in items.items():
            row["n_"+c]=len(u)
            row["positions_"+c]=" ".join(r["locus"]+"#"+str(r["slot"])for r in u)
            row["outcomes_"+c]=" ".join(r[field] for r in u)
        details.append(row)
    obs=matrix(groups,kind)[0]
    assert np.max(abs(obs.sum(axis=1)))<1e-12
    stat=float(score(obs[None])[0])
    pred=(obs.sum(axis=0)-obs)/(len(sheets)-1)
    q=(obs*pred).sum(axis=1)
    assert abs(q.mean()-stat)<1e-12
    split=np.array([by[s]=="test" for s in sheets])
    hold=float(obs[split].mean(axis=0)@obs[~split].mean(axis=0)) if split.any() and (~split).any() else None
    rows=[]
    for j,s in enumerate(sheets):
        h=dict(kind=kind,sheet=s,part=by[s],strata=sum(k[0]==s for k in groups),dot=float(q[j]))
        h.update({"obs_"+k:float(obs[j,i])for i,k in enumerate(classes)})
        h.update({"forecast_"+k:float(pred[j,i])for i,k in enumerate(classes)})
        rows.append(h)
    null=score(matrix(groups,kind,True))
    swaps=np.random.default_rng(SEED+1).choice((-1,1),(REPS,len(sheets),1))
    sheet_null=score(obs[None]*swaps)
    drop=[float(score(np.delete(obs,i,axis=0)[None])[0]) for i in range(len(sheets))] if len(sheets)>2 else []
    sims=[]
    if kind=="next":
        ref=np.sort(null)
        for idx,alpha in enumerate((0.,.25,.5,1.)):
            z=matrix(groups,kind,True,seed=SEED+100+idx,batches=1000,p_rate=alpha)
            t=score(z)
            p=(len(null)+1-np.searchsorted(ref,t-1e-11))/(len(null)+1)
            sims.append(dict(rate=alpha,detected=int((p<=.05).sum()),n=len(t),
                    mean=float(t.mean()),delta_q=float(z[:,:,0].mean())))
    return dict(variant=kind,n=sum(map(len,groups.values())),strata=len(groups),
           faces=len({k[2]for k in groups}),sheets=len(sheets),test_sheets=int(split.sum()),
           n_cc=sum(r["variant"]=="cc"for t in groups.values()for r in t),stat=stat,
           signs_positive=int((q>1e-12).sum()),split_dot=hold,drop_min=min(drop,default=None),
           drop_max=max(drop,default=None),p=right_p(stat,null),sheet_p=right_p(stat,sheet_null),
           null_avg=float(null.mean()),p95=float(np.quantile(null,.95)),simulations=sims,
           delta={k:float(obs[:,i].mean())for i,k in enumerate(classes)}),details,rows

def run(dest,root=HOME/"resultats"):
    cases,log=candidates(root)
    stats={};detail=[];forecasts=[]
    for kind in VARIANTS:
        stats[kind],d,rows=quantify(cases,kind)
        detail.extend(d);forecasts.extend(rows)
    r=stats["next"]
    checks=dict(n=r["sheets"]>=10,permutation=r["p"]<=.05,swaps=r["sheet_p"]<=.05,
            drop=(r["drop_min"] or 0)>0,split=(r["split_dot"] or 0)>0,
            skeleton=(stats["skeleton"]["stat"] or 0)>0,half=(stats["half"]["stat"] or 0)>0)
    out=folder(dest)
    save(out/"positions.csv",cases)
    save(out/"strata.csv",detail)
    save(out/"predictions.csv",[{k:r.get(k,"") for k in sorted({z for x in forecasts for z in x})}for r in forecasts])
    full=dict(log=dict(log),tests=stats,permutations=REPS,seed=SEED,checks=checks,pass_all=all(checks.values()))
    dump(out/"summary.json",full)
    return full

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out)["checks"])
