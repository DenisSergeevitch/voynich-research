"""Prospective evaluation of graph position. No edits to scans or transcriptions."""
from __future__ import annotations
import argparse
from pathlib import Path
from statistics import fmean
from collections import Counter,defaultdict
from itertools import product
import numpy as np
from study import HOME,save,dump,load_rows,folder
from crossbar import inventory,measure
from ovals import ridge,auc

SETS=("fit","test","A")
VERSIONS=[(0,0,49),(0,0,40),(0,0,58)]+[(x,y,49)for x,y in product((-4,0,4),repeat=2)if x or y]
STATS=("path","level","bridge","support","line","geometry")
SIDES=("eC","Ce","R")
def subset(r):
    return "A" if r["group"]=="A"else r["part"]

def dims(r):return [int(r[b])-int(r[a])for a,b in [("x0","x1"),("y0","y1")]]
def box(rows,presence=False):
    items=[r for r in rows if subset(r)=="fit"and(presence or r["category"]!="R")]
    data=np.array([dims(r)for r in items],float)
    avg=data.mean(axis=0);sd=data.std(axis=0)
    def feature(r):
        return (np.array(dims(r),float)-avg)/sd
    def target(r):
        ok=(r["category"]!="R"if presence else r["category"]=="eC")
        return "a"if ok else"o"
    train=[(feature(r),target(r))for r in items]
    return ridge(train,[feature(r)for r in rows],.10)

def classify(m):
    good=m["contrast"]>=27 and m["peak"]>=5
    val=m["path"]
    direction="eC"if val>0 else"Ce"if val<0 else"?"
    select=direction if good and abs(val)>=.10 else "?"
    level=max(m["left_level"],m["right_level"])
    detected=level>=.60 and good
    return dict(quality=int(good),direct=direction,decision=select,level_max=level,
                bar=int(detected),combined=select if detected else"R"if good else"?")

def score(a):
    z=[r for r in a if r["category"]!="R"]
    count=Counter(r["category"]for r in a)
    def positive(r):return r["category"]=="eC"
    p=sum(map(positive,z));n=len(z)-p
    basic=dict(eC=p,Ce=n,R=count["R"],total=len(a),binary=len(z),bad=sum(not r["quality"]for r in a))
    values={}
    for method in ("direct","decision","geometry_label","combined"):
        b=Counter(r["category"]for r in z if r["category"]==r[method])
        values.update({method+"_eC":b["eC"],method+"_Ce":b["Ce"],
            method+"_right":sum(b.values()),method+"_skip":sum(r[method]=="?"for r in z),
            method+"_balanced":.5*(b["eC"]/p+b["Ce"]/n)if p and n else None})
    for k in STATS:
        values["auc_"+k]=auc([r[k]for r in z if positive(r)],[r[k]for r in z if not positive(r)])
    m=sum(r["bar"]for r in z)
    correct=sum(not r["bar"] and r["quality"]for r in a if r["category"]=="R")
    values.update(bar_yes=m,bar_no=correct,full_right=correct+values["combined_right"],
              geometry_yes=sum(r["geom_bar"]>0 for r in z),geometry_no=sum(r["geom_bar"]<0 for r in a if r["category"]=="R"),
              bar_auc=auc([r["level_max"]for r in z],[r["level_max"]for r in a if r["category"]=="R"]))
    return dict(**basic,**values)

def grouped(rows,key):
    groups=defaultdict(list)
    for r in rows:
        groups[tuple(r[k]for k in key)].append(r)
    return groups

def contrasts(rows):
    keep=[r for r in rows if r["category"]!="R"]
    for terms in (("hand",),("sheet",),("prefix","suffix"),("hand","prefix","suffix"),
                     ("sheet","hand","prefix","suffix"),("page","hand","prefix","suffix")):
        data=[]
        for codes,items in sorted(grouped(keep,terms).items()):
            a=[r["path"]for r in items if r["category"]=="eC"]
            b=[r["path"]for r in items if r["category"]=="Ce"]
            if not a or not b:continue
            data.append(dict(condition=".".join(terms),values=".".join(codes),rare=len(a),common=len(b),
                      difference=fmean(a)-fmean(b),auc=auc(a,b)))
        yield ".".join(terms),data

def run(out,root=HOME/"resultats"):
    base=inventory(root)
    dims_side=box(base);dims_present=box(base,True)
    readings=[];scores=[];byset=[];bench=[];details=[]
    for r,x,y in zip(base,dims_side,dims_present,strict=True):
        if int(r["block"])<3:raise AssertionError("Position missing")
        original={k:r[k] for k in ("page","locus","slot","group","sheet","hand","part","category","prefix","suffix","eva")}
        blind={k:r[k] for k in ("page","prefix","suffix","x0","x1","y0","y1")}
        for dx,dy,level in VERSIONS:
            m=measure(blind,dx,dy,level/100)
            ob=classify(m)
            readings.append(dict(**original,set=subset(r),dx=dx,dy=dy,cut=level,**m,
                geometry=x,geometry_label="eC"if x>0 else"Ce"if x<0 else"?",geom_bar=y,**ob))
    for name in SETS:
        allrows=[r for r in readings if r["set"]==name]
        for dx,dy,level in VERSIONS:
            sample=[r for r in allrows if (r["dx"],r["dy"],r["cut"])==(dx,dy,level)]
            scores.append(dict(set=name,dx=dx,dy=dy,cut=level,**score(sample)))
            if (dx,dy,level)!=(0,0,49):continue
            for condition,vals in contrasts(sample):
                bench.append(dict(set=name,condition=condition,strata=len(vals),rare=sum(r["rare"]for r in vals),
                    common=sum(r["common"]for r in vals),positive=sum(r["difference"]>0 for r in vals),
                    effect=fmean(r["difference"] for r in vals)if vals else None,
                    auc=fmean(r["auc"] for r in vals)if vals else None))
                details.extend(dict(set=name,**v)for v in vals)
            for var in (("hand",),("sheet",),("prefix","suffix")):
                for code,data in sorted(grouped(sample,var).items()):
                    byset.append(dict(set=name,variable=".".join(var),value=".".join(code),**score(data)))
    core=[r for r in scores if r["dx"]==r["dy"]==0 and r["cut"]==49]
    t=next(r for r in core if r["set"]=="test")
    assert (t["Ce"],t["eC"],t["R"])==(34,5,19)
    ok=dict(rare=t["decision_eC"]>=4,common=t["decision_Ce"]>=27,
             auc=t["auc_path"]>=.85,advantage=t["decision_balanced"]>=t["geometry_label_balanced"]+.10)
    detect=dict(true=t["bar_yes"]>=32,control=t["bar_no"]>=16)
    result=dict(side=ok,presence=detect,position_pass=all(ok.values()),presence_pass=all(detect.values()))
    print(result,flush=True)
    out=folder(out)
    for name,rows in (("scores",scores),("groups",byset),("matched",bench),("strata",details),
                      ("sensitivity",readings),("primary",[r for r in readings if r["dx"]==r["dy"]==0 and r["cut"]==49])):
        save(out/(name+".csv"),rows)
    dump(out/"gate.json",result)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
