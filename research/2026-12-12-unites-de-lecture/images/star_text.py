"""Keep the three meanings of size apart: motif diameter, glyph count, text box."""
from __future__ import annotations
import argparse,csv,random
from itertools import combinations
from collections import defaultdict
from pathlib import Path
import numpy as np
from labels import HERE,marker,save,dump
from stars import contents,P,band,TOL,N,similarity
def tables(path):
    with (path/"drawings.csv").open()as f:d=list(csv.DictReader(f))
    for pg,field in zip(P,("1","")):
        a=sorted((r for r in d if r["page"]==pg),key=lambda r:r["id"])
        random.Random(681734).shuffle(a)
        for r,s in zip(a,contents("etoiles-mesures"+field+".csv"),strict=True):
            assert r["id"]==s["id"]
            r["size"]=sum(float(s[j])for j in ("right","left","top","bottom"))/2
            r["uncertain"]=s["uncertainty"]
            if r["locus"]:
                r["box"]=int(r["x1"])-int(r["x0"])
                r["units"]=len(marker(r["same"],"group"))if r["same"]else ""
    return [r for r in d if r["locus"]]
def score(data,src):
    pg=np.array([r["page"]for r in data]);s=np.array([r["size"]for r in data])
    u=[marker(r[src],"group")for r in data];m=np.array(list(map(len,u)))
    text=np.array([r["box"]for r in data])
    def strata(kind):
        groups=defaultdict(list)
        for i,name in enumerate(pg):groups[name,band(m[i])if kind else 0].append(i)
        return [np.array(g)for g in groups.values()]
    def residual(a,groups):
        a=a.copy()
        for j in groups:
            a[:,j]-=a[:,j].mean(axis=1,keepdims=True)
        return a
    def statistic(rows,cond,control=False):
        full=rows
        if control:full=residual(rows,strata(True))
        centred=residual(full,strata(False))
        kernel=similarity(u)*(pg[:,None]!=pg[None,:])
        guess=(centred@kernel)/((pg[:,None]!=pg[None,:]).sum(axis=1))
        if not cond:
            for i in range(len(pg)):
                q=[j for j,p in enumerate(pg)if p!=pg[i]]
                assert abs(np.mean([kernel[i,j]*(full[0,j]-np.mean(full[0,q]))for j in q])-guess[0,i])<TOL
        predictions={"dice_adjusted"if control else "dice":guess}
        if not cond and not control:predictions.update(length=m[None,:],box=text[None,:])
        for feat,g in predictions.items():
            for threshold in (0,20):
                parts=[];ns=[]
                for jj in strata(False):
                    a,b=np.array(list(combinations(jj,2))).T
                    values=[];counts=[]
                    for i in range(0,len(rows),500):
                        delta=full[i:i+500,a]-full[i:i+500,b]
                        good=(abs(delta)>TOL)&(abs(delta)>=threshold-TOL)
                        k=g if len(g)==1 else g[i:i+500]
                        net=(k[:,a]-k[:,b])*np.sign(delta)
                        wins=np.where(net>TOL,1.,np.where(net<-TOL,0.,.5))
                        den=good.sum(1)
                        assert min(den)>0
                        values.extend((wins*good).sum(1)/den);counts.extend(den)
                    parts.append(np.asarray(values))
                    ns.append(int(counts[0]))
                total=(parts[0]+parts[1])/2
                greater=int(sum(total>=total[0]-TOL))-1
                yield dict(test=feat,permutation="band"if cond else "panel",minimum=threshold,
                           pairs1=ns[0],pairs2=ns[1],rate1=float(parts[0][0]),rate2=float(parts[1][0]),
                           mean=float(total[0]),expected=float(np.mean(total[1:])),ge=greater,p=(1+greater)/len(total))
    for cond in (False,True):
        rng=np.random.default_rng(681735+int(cond))
        matrix=np.tile(s,(N+1,1))
        for jj in strata(cond):
            matrix[1:,jj]=s[jj][np.argsort(rng.random((N,len(jj))),axis=1)]
        for flag in (False,True):
            yield from statistic(matrix,cond,flag)
def control():
    answers={}
    for key,literals in (("same",["abc","abc"]),("different",["abc","xyz"])):
        rows=[dict(page=pg,size=float(95+60*y),box=100,form=literals[y])for pg in P for y in [0,1,0,1]]
        first=next(score(rows,"form"));v=first["mean"]
        assert v==(.5 if key=="same"else 1)
        answers[key]=v
    return answers
def run(src,out):
    answers=control()
    data=tables(src)
    results=[]
    for only in (True,False):
        for mode in ("same","IT","ZL"):
            group=[r for r in data if r[mode]and (not only or r["attachment"]=="clear")]
            n1=sum(r["page"]==P[0]for r in group)
            for result in score(group,mode):
                a=dict(attach="clear"if only else "all",source=mode,n1=n1,n2=len(group)-n1,**result)
                if only and mode=="same"and a["minimum"]==0:print(a)
                results.append(a)
    out.mkdir(parents=True)
    save(out/"scores.csv",results)
    save(out/"labels.csv",[{j:r.get(j,"")for j in ("page","id","locus","attachment","size","uncertain","box","units","same","IT","ZL")}for r in data])
    dump(out/"calibration.json",dict(controls=answers,repetitions=N,seeds=[681735,681736]))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--source",type=Path,default=HERE/"etoiles")
    a=p.parse_args();run(a.source,a.out)
