"""Mask a group or a sign, learning the list of competing forms outside each fold."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import chain
from pathlib import Path
import argparse
import numpy as np
from study import HOME,folder,save,dump,fingerprint
from contexts import consensus,inventory,registry,build,isq,family,prefix
from single_e import strata
from within_line import common

TASKS=("q","frame","prefix","e")
DIRECT=("edges","length","stem","stem_width","stem_e","stem_width_e")
INVERSE=("stem","tail","tail_q","initials")
def variants(task):return INVERSE if task=="e"else DIRECT

def label(r,task):
    if task=="e":return r["added"]
    if task=="frame":return int(family(r["post"]))
    return int(isq(r["post"]))

def predictors(r,task,kind):
    assert task in TASKS and kind in variants(task)
    s=r["stem"]
    p=r["prev"];n=r["width"];j=r["slot"]
    f=dict(section=r["section"],hand=r["hand"],paragraph=r["role"],band=(4*(j-1))//n,
            forward=min(5,j),back=min(5,n-j),line=min(n,15),
            prev1=p[:1],prevlast=p[-1:],prevsize=min(8,len(p)),
            initial=s[0],final=s[-1],final2=s[-2:],first2=s[:2])
    if kind not in ("edges","length"):f["stem"]=s
    if task=="prefix":
        x=prefix(r["post"])
        assert x.startswith("o")
        f.update(second=x[1:2],end=x[-1],size=min(8,len(x)),residual=x[:3])
    if task!="e":
        if kind in ("length","stem_width","stem_width_e"):
            f["width"]=len(r["units"])
        if kind in ("stem_e","stem_width_e"):f["extra"]=r["added"]
    else:
        if kind in ("tail","tail_q"):
            x=r["post"].removeprefix("q")
            f.update(x1=x[:1],x2=x[:2],end=x[-1],size=min(8,len(x)))
        if kind=="tail_q":f["postq"]=int(isq(r["post"]))
        if kind=="initials":f["next1"]=r["post"][:1]
    return [k+"="+str(v)for k,v in f.items()]

def logistic(arr,y):
    """Newton with backtracking, unit L2 penalty and unpenalised intercept."""
    beta=np.zeros(arr.shape[1])
    if y.min()==y.max():raise ValueError("Only one training class")
    beta[0]=np.log(y.mean()/(1-y.mean()))
    def cost(b):
        t=arr@b
        return np.logaddexp(0,(1-2*y)*t).sum()+.5*np.dot(b[1:],b[1:])
    for _ in range(50):
        x=arr@beta
        p=1/(1+np.exp(-x))
        grad=arr.T@(p-y);grad[1:]+=beta[1:]
        if np.max(abs(grad))<1e-8:return beta
        w=arr*np.sqrt(p*(1-p))[:,None]
        H=w.T@w
        H.flat[::len(beta)+1]+=1
        H[0,0]-=1
        step=np.linalg.solve(H,grad)
        size=1.
        baseline=cost(beta)
        while cost(beta-size*step)>baseline-.0001*size*np.dot(grad,step)+1e-11:
            size*=.5
            if size<1e-7:raise ArithmeticError("No descent")
        beta-=size*step
    raise ArithmeticError("No convergence")

def predictions(train,test,task,kind):
    data=[predictors(r,task,kind)for r in train]
    ix={v:j+1 for j,v in enumerate(sorted({f for row in data for f in row}))}
    hot=np.zeros((len(train),1+len(ix)));hot[:,0]=1
    for i,row in enumerate(data):hot[i,[ix[v]for v in row]]=1
    y=np.array([label(r,task)for r in train],float)
    pars=logistic(hot,y)
    return [float(1/(1+np.exp(-(pars[0]+sum(pars[ix[f]]for f in predictors(r,task,kind)if f in ix)))))
            for r in test]

def choose(rows,outer,scope):
    if outer=="paired":
        return list(chain(*strata(rows,("primary","outside")[scope]).values()))
    return [r for r in rows if r["prev"]and r["post"]and r["outside"]==scope]

def splits(data,group):
    a,b=data[group]
    keys=sorted({l.sheet for l in chain(a,b)})
    held={l.sheet for l in b}
    yield "fixed",held
    for s in keys:yield "sheet",{s}

def subset(parts,select):
    return tuple([l for l in seq if select(l.sheet)]for seq in parts)

def task_rows(train,dests,task):
    def take(rows):return [r for r in rows if task!="prefix"or family(r["post"])]
    train=take(train)
    test=[(k,r)for k,v in dests.items()for r in take(v)]
    if not test or len(set(label(r,task)for r in train))<2:return []
    t=[r for k,r in test]
    pred={kind:predictions(train,t,task,kind)for kind in variants(task)}
    out=[]
    for j,(source,r)in enumerate(test):
        assert all(0<p[j]<1 for p in pred.values())
        row=dict(target=source,locus=r["locus"],slot=r["slot"],sheet=r["sheet"],part=r["part"],
           skeleton=r["stem"],observed=r["units"],post=r["post"],task=task,y=label(r,task),
           train_n=len(train),train_y=sum(label(x,task)for x in train))
        row.update({k:round(p[j],11)for k,p in pred.items()})
        out.append(row)
    return out

def cross(data,group,method):
    pool=data[group]
    if method=="paired":
        fixed=registry(inventory(pool))
        paired=build(pool,fixed)
    for scheme,hold in splits(data,group):
        learn=subset(pool,lambda s:s not in hold)
        if method=="paired":fixedreg=fixed
        else:fixedreg=registry(inventory(learn))
        known=build(learn,fixedreg)
        holdouts={group:build(subset(pool,lambda s:s in hold),fixedreg)}
        if group=="B" and method=="learned":
            for name in ("ZL_out","IT_out"):
                holdouts[name]=build(subset(data[name],lambda s:s in hold),fixedreg)
        for outside in (0,1):
            if method=="paired":
                all_rows=choose(paired,method,outside)
                fit=[r for r in all_rows if r["sheet"]not in hold]
                targets={group:[r for r in all_rows if r["sheet"]in hold]}
            else:
                fit=choose(known,method,outside)
                targets={k:choose(v,method,outside)for k,v in holdouts.items()}
            assert {r["sheet"]for r in fit}.isdisjoint(hold)
            assert all(x["sheet"]in hold for v in targets.values()for x in v)
            for task in TASKS:
                for r in task_rows(fit,targets,task):
                    yield dict(outer=method,scheme=scheme,outside=outside,**r)

def flip(u):
    # Meet in the middle instead of enumerating up to 2**28 sums in RAM.
    def signed(x):
        v=np.zeros(1)
        for d in x:v=np.r_[v+d,v-d]
        return v
    mid=len(u)//2;a=signed(u[:mid]);b=np.sort(signed(u[mid:]))
    return float((len(b)-np.searchsorted(b,sum(u)-a-1e-9)).sum()/(len(a)*len(b)))

def score(records):
    groups=defaultdict(list)
    for row in records:
        groups[tuple(row[k]for k in ("outer","scheme","outside","target","task"))].append(row)
    results=[];individual=[]
    for (outer,scheme,other,target,task),rows in sorted(groups.items()):
        assert len(rows)==len({(r["locus"],r["slot"])for r in rows})
        sheets=sorted({r["sheet"]for r in rows})
        y=np.array([r["y"]for r in rows])
        bits={};hit={}
        for kind in variants(task):
            p=np.array([r[kind]for r in rows])
            bits[kind]=-np.log2(np.where(y,p,1-p))
            hit[kind]=(p>=.5)==y
        pairs=[("stem","initials"),("stem","tail"),("tail","tail_q"),("stem","tail_q")]if task=="e"else [
           ("stem","stem_e"),("edges","length"),("stem","stem_width"),("length","stem_e"),
           ("stem_width","stem_e"),("stem_width","stem_width_e")]
        for base,full in pairs:
            header=dict(outer=outer,scheme=scheme,outside=other,target=target,task=task,base=base,full=full)
            delta=bits[base]-bits[full]
            ds=[];av=[]
            for s in sheets:
                v=np.array([r["sheet"]==s for r in rows])
                ds.append(float(delta[v].sum()));av.append(float(delta[v].mean()))
                individual.append(dict(**header,sheet=s,n=int(v.sum()),gain=ds[-1],avg=av[-1],
                     baseline=int(hit[base][v].sum()),hits=int(hit[full][v].sum())))
            results.append(dict(**header,n=len(rows),present=int(y.sum()),sheets=len(ds),
                  singleton=sum(sum(r["sheet"]==s for r in rows)==1 for s in sheets),
                  baseline=int(hit[base].sum()),hits=int(hit[full].sum()),
                  gain_hits=int(hit[full].sum()-hit[base].sum()),base_bits=float(bits[base].mean()),
                  full_bits=float(bits[full].mean()),gain=float(delta.mean()),
                  equal_weight=float(np.mean(av)),positive=sum(v>1e-10 for v in av),
                  p=flip(av),p_weighted=flip(ds)))
    return results,individual

def run(dest,root=HOME/"resultats"):
    _,data=common()
    records=[]
    for group in ("B","A"):
        for outer in ("learned","paired"):
            print(group,outer,flush=True)
            records.extend(cross(data,group,outer))
    summary,by=score(records)
    flags={}
    for task in TASKS:
        base,full=("stem","initials")if task=="e"else ("stem","stem_e")
        r=[x for x in summary if x["outer"]=="learned" and x["target"]=="B"and not x["outside"]
          and x["task"]==task and x["base"]==base and x["full"]==full]
        assert {x["scheme"]for x in r}=={"sheet","fixed"}
        flags[task]=dict(positive=all(x["gain"]>0 and x["gain_hits"]>0 for x in r),
                         enough=max(x["sheets"]for x in r)>=10,flips=all(x["p"]<=.05 for x in r),
                         sheet_p=next(x["p"]for x in r if x["scheme"]=="sheet"))
    out=folder(dest)
    save(out/"predictions.csv",records,columns=list(dict.fromkeys(k for r in records for k in r)))
    save(out/"metrics.csv",summary)
    save(out/"sheets.csv",by)
    dump(out/"checks.json",flags)
    return flags

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out))
