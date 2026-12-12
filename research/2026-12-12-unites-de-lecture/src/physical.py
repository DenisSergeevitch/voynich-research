"""Prospective comparison of unmodified ink at the same EVA forms."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import product
from statistics import fmean
from pathlib import Path
import argparse,re,math,json
from study import HOME,load_rows,dump,save,folder
from ink import inventory,measure
from ovals import measure_end,ridge,summary
from placement import AOTARGET
LEVELS=(49,40,58)

def describe(terms):
    bysheet=defaultdict(list);byhand=defaultdict(list)
    for r in terms:
        bysheet[r["sheet"]].append(r["difference"])
        byhand[r["hand"]].append(r)
    effects={s:fmean(h)for s,h in sorted(bysheet.items())}
    effect=fmean(effects.values()) if effects else None
    p=None
    drops=[]
    if effects:
        q=list(effects.values())
        p=sum(fmean(z*x for z,x in zip(seq,q,strict=True))>=effect-1e-10 for seq in
              product((-1,1),repeat=len(q)))/(2**len(q))
        if len(q)>1:drops=[fmean(q[:i]+q[i+1:]) for i in range(len(q))]
    return dict(strata=len(terms),sheets=len(effects),positive=sum(t>0 for t in effects.values()),
            n1=sum(t["n1"] for t in terms),n0=sum(t["n0"] for t in terms),
            pairs=sum(t["n1"]*t["n0"] for t in terms),effect=effect,p=p,
            drop_min=min(drops,default=None),drop_max=max(drops,default=None),by_sheet=effects)

def compare(recs,match,stat):
    terms=defaultdict(lambda:[[],[]])
    for s in recs:
        if not s["valid"]:continue
        if match=="length":
            key=s["context"];label=int(s["category"]!="c")
        else:
            if s["category"]=="c":continue
            key=s["word"] if match=="eva" else re.sub("cc|C","_",s["gc"])
            label=int(s["category"]=="cc")
        terms[s["page"],s["hand"],s["sheet"],key][label].append(s[stat])
    pairs=[]
    for (pg,h,sh,key),(v0,v1) in sorted(terms.items()):
        if v0 and v1:
            pairs.append(dict(sheet=sh,page=pg,hand=h,condition=key,n1=len(v1),n0=len(v0),
                      mean1=fmean(v1),mean0=fmean(v0),difference=fmean(v1)-fmean(v0)))
    return pairs

def loop_groups(data):
    stats=[];pairs=[];records=[];support=[]
    for level,phase in product(LEVELS,("pilot","test")):
        rows=[]
        for r in data:
            if r["family"]!="loops" or int(r["pilot"])!=int(phase=="pilot"):continue
            m=dict(**r,threshold=level,phase=phase,**measure(r,level/100))
            rows.append(m)
        records.extend(rows)
        for cls in ("C","cc","c"):
            z=[r for r in rows if r["category"]==cls]
            support.append(dict(threshold=level,phase=phase,category=cls,n=len(z),
                   valid=sum(v["valid"] for v in z),lost=sum(1-v["valid"] for v in z)))
        for match in ("eva","gc","length"):
            for stat in (("width","box") if match=="length" else ("gap","zero","width","box","path","light")):
                key=dict(threshold=level,phase=phase,match=match,stat=stat)
                p=compare(rows,match,stat)
                pairs.extend({**key,**v} for v in p)
                for hand in ("all","1","2","3"):
                    summary_=describe([r for r in p if hand=="all" or r["hand"]==hand])
                    stats.append(dict(**key,hand=hand,**summary_))
    return stats,pairs,records,support

def loop_gate(stats):
    def take(match,stat,hand="all",threshold=49):
        return next(r for r in stats if r["phase"]=="test" and r["threshold"]==threshold and
                  r["match"]==match and r["stat"]==stat and r["hand"]==hand)
    r=take("eva","gap")
    yes=lambda r:r["effect"] is not None and r["effect"]>0.
    checks=dict(pixel=yes(r) and r["effect"]>=1,n=r["sheets"]>=5,p=r["p"] is not None and r["p"]<=.05,
             hands=all(yes(take("eva","gap",hand))for hand in ("2","3")),
             levels=all(yes(take("eva","gap",threshold=k))for k in LEVELS),
             control=(take("length","width")["effect"] or 0)>=10)
    return dict(checks=checks,eligible=all(checks.values()))

def earlier(r):
    return r["word"][:-2]+"."+r["word"][-1]

def oval_groups(data):
    rows=[];scores=[];pilot=[]
    d=[r for r in data if r["family"]=="end" or (r["family"]=="query" and r["locus"] in AOTARGET)]
    for lev in LEVELS:
        measurements=[]
        for r in d:
            m,v=measure_end(r,lev/100)
            measurements.append((dict(**r,threshold=lev,**m),v))
        tr=[(r,v)for r,v in measurements if r["pilot"]=="1" and v is not None]
        train=[(v,r["category"]) for r,v in tr]
        if lev==49:
            for p in sorted(set(r["page"] for r,v in tr)):
                for k in (.01,.1,1.):
                    partial=[(v,r["category"])for r,v in tr if r["page"]!=p]
                    held=[(v,r["category"])for r,v in tr if r["page"]==p]
                    q=ridge(partial,[v for v,c in held],k)
                    pilot.append(dict(page=p,ridge=k,**summary([(s,c)for s,(v,c) in zip(q,held,strict=True)])))
        test=[(r,v) for r,v in measurements if r["pilot"]=="0" and v is not None]
        results=ridge(train,[v for r,v in test])
        masks={}
        for (r,v),score in zip(test,results,strict=True):
            loc=earlier(r)
            if loc not in masks:masks[loc]=[(vv,f["category"])for f,vv in tr if earlier(f)!=loc]
            alt=ridge(masks[loc],[v])[0]
            r.update(pred=score,alternative=alt,kept=len(masks[loc]))
        for r,v in measurements:
            if "pred" not in r:r.update(pred=None,alternative=None,kept=None)
            rows.append(r)
        standard=[r for r,v in measurements if r["pilot"]=="0" and r["family"]=="end"]
        for trk in ("pred","alternative"):
            for name,cond in [
                 ("all",lambda r:True),
                 *(("hand-"+h,lambda r,h=h:r["hand"]==h) for h in sorted({x["hand"] for x in standard})),
                 *(("suffix-"+h,lambda r,h=h:r["word"][-1]==h) for h in "lr"),
                 *(("page-"+pg,lambda r,pg=pg:r["page"]==pg)for pg in sorted(set(r["page"] for r in standard))),
                 *(("sheet-"+sh,lambda r,sh=sh:r["sheet"]==sh)for sh in sorted(set(r["sheet"] for r in standard)))]:
                sub=[r for r in standard if cond(r)]
                z=[(r[trk],r["category"])for r in sub if r[trk] is not None]
                scores.append(dict(threshold=lev,variant=trk,stratum=name,total=len(sub),coverage=len(z)/len(sub),
                               **summary(z)))
    return rows,scores,pilot

def examine(positions,holdout):
    scores={v["stratum"]:v for v in holdout if v["threshold"]==49 and v["variant"]=="pred"}
    def balanced(x):return scores[x]["balanced"] or 0.
    report={}
    for loc in AOTARGET:
        items=[r for r in positions if r["locus"]==loc and r["family"]=="query"]
        if len(items)!=3:raise ValueError(loc)
        u=items[0]
        full=[r for r in items if r["pred"] is not None]
        boxes=[(r["x"]+r["w"]/2,r["y"]+r["h"]/2) for r in full]
        close=sum(1 for i,a in enumerate(boxes) for b in boxes[:i] if math.dist(a,b)<=8)
        pred=["a" if r["pred"]>0 else "o" if r["pred"]<0 else "tie" for r in full]
        checks=dict(coverage=scores["all"]["coverage"]>=.8,general=balanced("all")>=.85,
             hand=balanced("hand-"+u["hand"])>=.8,suffix=balanced("suffix-"+u["word"][-1])>=.8,
             levels=len(pred)==3 and len(set(pred))==1 and "tie" not in pred,same_center=close>0,
             agreement=bool(full) and all(r["alternative"] is not None and r["pred"]*r["alternative"]>0 for r in full))
        report[loc]=dict(checks=checks,eligible_before_visual=all(checks.values()),
                            signs=pred,centers=boxes,decisions=[r["pred"] for r in items])
    return report

def run(destination,root=HOME/"resultats"):
    d=inventory(root,None)
    ls,pairs,records,support=loop_groups(d)
    rows,scores,initial=oval_groups(d)
    out=folder(destination)
    dump(out/"loops.json",ls)
    save(out/"contrasts.csv",pairs);save(out/"positions.csv",records);save(out/"quality.csv",support)
    save(out/"ovals.csv",rows);save(out/"heldout.csv",scores);save(out/"training.csv",initial)
    gates=dict(loops=loop_gate(ls),ovals=examine(rows,scores))
    dump(out/"gates.json",gates)
    print(gates)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
