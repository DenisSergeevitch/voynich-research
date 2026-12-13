"""Sensitivity to translating pre-existing reference boxes on unmodified scans."""
from __future__ import annotations
import argparse
from collections import defaultdict
from itertools import product
from math import dist
from pathlib import Path
from study import HOME,read,load_rows,save,folder,dump
from physical import compare,describe,earlier
from ink import measure,raster
from ovals import ridge,measure_end,summary

MOVES=list(product((-4,0,4),repeat=2))
STAGES={"first":"13-encre","extension":"15-repetition"}
def shifted(r,x,y):
    m=dict(r,**{k:int(r[k])+v for k,v in zip(("x0","x1","y0","y1"),(x,x,y,y))})
    h,w=raster(m["page"]).shape
    if not 0<=m["x0"]<m["x1"]<=w or not 0<=m["y0"]<m["y1"]<=h:return None
    return m

def intervals(root):
    groups=defaultdict(list);stats=[]
    for stage,d in STAGES.items():
        for r in load_rows(root/d/"positions.csv"):
            if r["phase"]!="test" or r["threshold"]!="49":continue
            for x,y in MOVES:
                item=shifted(r,x,y)
                m=measure(item) if item else dict(gap=-1,valid=0)
                if x==y==0:assert all(int(r[k])==m[k]for k in ("valid","gap","m","y"))
                groups[x,y].append(dict(r,source=stage,gap=m["gap"],valid=m["valid"],outside=int(not item)))
    for (x,y),allrows in sorted(groups.items()):
        for col in ("first","extension","fresh","pooled"):
            rows=[r for r in allrows if col=="pooled" or r["source"]==col or (col=="fresh"and int(r.get("fresh",0)))]
            report=describe(compare(rows,"eva","gap"))
            if x==y==0:
                previous=read(root/STAGES["first" if col=="first"else"extension"]/"loops.json")
                check=next(r for r in previous if r.get("subset","first")==col and r["phase"]=="test"and
                      r["threshold"]==49 and r["stat"]=="gap"and r["match"]=="eva"and r["hand"]=="all")
                assert all(v==check[k]for k,v in report.items())
            del report["by_sheet"]
            stats.append(dict(dx=x,dy=y,group=col,all=len(rows),outside=sum(r["outside"]for r in rows),
                               measurable=sum(r["valid"] for r in rows),**report))
    return stats

def ovals(root):
    by=defaultdict(list);tr=defaultdict(list);results=[];targets=[]
    for stage,d in STAGES.items():
        for r in load_rows(root/d/"ovals.csv"):
            level=int(r["threshold"])
            if int(r["pilot"]):
                m,v=measure_end(r,level/100)
                if v is not None:tr[level].append((r,v))
                continue
            if r["family"]=="end"and level!=49:continue
            for x,y in MOVES:
                q=shifted(r,x,y)
                m,v=measure_end(q,level/100)if q else(dict(placed=0),None)
                by[level,x,y,stage].append((r,v,m,int(not q)))
    for (level,x,y,stage),rows in sorted(by.items()):
        ref=tr[level];train=[(v,r["category"])for r,v in ref]
        kept=[(r,v,m)for r,v,m,flag in rows if v is not None]
        predictions=iter(ridge(train,[v for r,v,m in kept]))
        standard=[]
        for r,v,m,flag in rows:
            score=next(predictions)if v is not None else None
            if x==y==0:
                assert (float(r["pred"])if r["pred"]else None)==score and int(r["placed"])==m["placed"]
            if r["family"]=="end":
                if v is not None:standard.append((score,r["category"]))
                continue
            alt=None;cx=cy=change=None
            if v is not None:
                reduced=[(vv,z["category"])for z,vv in ref if earlier(z)!=earlier(r)]
                alt=ridge(reduced,[v])[0]
                cx=m["x"]+m["w"]/2;cy=m["y"]+m["h"]/2
                if r["pred"]:
                    old=(int(r["x"])+int(r["w"])/2,int(r["y"])+int(r["h"])/2)
                    change=round(dist((cx,cy),old),4)
            if x==y==0:assert (float(r["alternative"]) if r["alternative"]else None)==alt
            targets.append(dict(dx=x,dy=y,locus=r["locus"],level=level,placed=m["placed"],cx=cx,cy=cy,
                  distance=change,score=score,alt=alt,sign=("o"if score<0 else"a"if score>0 else"tie")if score is not None else""))
        if standard:
            eligible=sum(r["family"]=="end"for r,*_ in rows)
            record=dict(dx=x,dy=y,stage=stage,n=eligible,scored=len(standard),coverage=len(standard)/eligible,
                         outside=sum(z[3] for z in rows),**summary(standard))
            results.append(record)
            if x==y==0:
                ref=next(r for r in load_rows(root/STAGES[stage]/"heldout.csv")if r["threshold"]=="49"and
                         r["variant"]=="pred"and r["stratum"]=="all")
                assert all(str(record[k])==ref[k]for k in ("coverage","balanced","AUC","correct_a","correct_o"))
    assert len(targets)==81 and len(results)==18
    return results,targets

def run(out,root=HOME/"resultats"):
    loops=intervals(root)
    ends,pred=ovals(root)
    out=folder(out)
    save(out/"loops.csv",loops);save(out/"ends.csv",ends);save(out/"locations.csv",pred)
    for q in sorted({r["locus"]for r in pred}):
        print(q,[(sign,sum(r["locus"]==q and r["sign"]==sign for r in pred)) for sign in ("a","o","")])
    return loops,ends,pred
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    run(p.parse_args().out)
