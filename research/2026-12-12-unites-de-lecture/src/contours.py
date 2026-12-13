"""Transfer a fixed ink statistic from human traced contours to original B/W pixel samples.

Adapted masks and coordinates: Ryan Allen, Voynich glyph map,
ryanallen.com/voynich, CC BY 4.0. See references/allen-2026-11-22.
No image output. No training on G2 or any named target.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
import argparse,math
import numpy as np
import cv2
from study import HOME,EXTRA,EXTERNAL,read,load_rows,dump,save,digest,folder
from map_source import get,HUMAN
from uncertain import other_rows,EXTRA as CATEGORIES
from corpus import printable
from ovals import ridge,summary
from ink import raster,rect
cv2.setNumThreads(1)
MAIN="f55v.2.w5"
OTHER={MAIN:4,"f106r.45.w3":1,"f106r.1.w4":3,"f41v.5.w5":5,
       "f103v.23.w9":1,"f115r.11.w5":4,"f106v.17.w2":4}
COMPARE=[("f50r.3.w4",4,"o",(997,572,1023,594)),
         ("f55v.2.w4",2,"o",(1500,511,1534,542)),
         ("f55v.2.w4",3,"a",(1538,511,1569,540))]
SHIFTS=list(product((-2,0,2),repeat=2))
LEVELS=(49,40,58)

def describe(xx,yy,w,h):
    """Use the stage-13 relative bins and ridge score on unmodified pixels."""
    n=len(xx)
    if not n:return None
    assert min(xx)>=0 and max(xx)<w and min(yy)>=0 and max(yy)<h
    cx=(xx+.5)/w;cy=(yy+.5)/h
    def bins(nx,ny):
        a=np.bincount((cy*ny).astype(int)*nx+(cx*nx).astype(int),minlength=nx*ny)
        return (a*(nx*ny)/(w*h)).tolist()
    shape=np.array(bins(6,5)+bins(4,3)+[w/h,n/(w*h),cx.mean(),cy.mean(),
                       np.mean((cx-.5)*(cy-.5))*8],float)
    dims=np.array([w/25,h/25,w/h,n/(w*h)],float)
    return shape,dims

def signal(d,box,group,level,dx,dy):
    u,v,j,k=box
    x0,y0,x1,y1=group
    assert 0<=x0<x1<=d.shape[1] and 0<=y0<y1<=d.shape[0]
    assert 0<=u+dx<j+dx<=d.shape[1] and 0<=v+dy<k+dy<=d.shape[0]
    black,white=np.percentile(d[y0:y1,x0:x1],[3,80])
    threshold=white-(white-black)*level/100
    if white-black<27:return None
    yy,xx=np.nonzero(d[v+dy:k+dy,u+dx:j+dx]<threshold)
    return describe(xx,yy,j-u,k-v)

def traced(points,width,box):
    u,v,j,k=box
    a=np.array(points,dtype=np.int64)
    assert len(a)==len(set(points))
    return describe(a%width-u,a//width-v,j-u,k-v)

def find(img):
    name=img["url"].split("/")[-5]+".jpg"
    for d in (EXTRA,EXTERNAL):
        p=d/name
        if p.is_file():
            assert digest(p.read_bytes())==img["sha256"]
            return p
    return None

@lru_cache(maxsize=2)
def read_scan(path):
    img=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
    assert img is not None
    img.setflags(write=False)
    return img

def stuff(wid,pos,x,word,category,group,kind,box,reason=""):
    return dict(id=wid,index=pos,page=x.page,sheet=x.sheet,hand=x.hand,
           group=x.group,section=x.section,word=word,category=category,set=group,
           provenance=kind,reason=reason,**dict(zip(("x0","y0","x1","y1"),box,strict=True)))

def observe(root):
    _,images,cards,points=get(points=True)
    reg,alt=({l.loc:l for l in other_rows(name,EXTERNAL,("P0",*CATEGORIES))[0]}for name in ("ZL","IT"))
    uncertain={r["locus"]+".w"+r["slot"]for r in load_rows(root/"01-releves/readings.csv")}
    bank=[];allrows=[];modes=Counter();absences=[]
    def admit(r,representation,feat,level=0,dx=0,dy=0):
        item=dict(r,source=representation,level=level,dx=dx,dy=dy)
        if feat is None:
            absences.append(item)
        else:allrows.append((item,feat))
    def readings(item,img,box,outer,special=False):
        for lev in LEVELS:
            for dx,dy in (SHIFTS if special and lev==49 else [(0,0)]):
                admit(item,"pixels",signal(img,box,outer,lev,dx,dy),lev,dx,dy)
    for wid in sorted(set(points)|set(OTHER)):
        loc,j=wid.rsplit(".w",1)
        k=int(j)-1
        c=cards[wid];x=reg.get(loc);y=alt.get(loc)
        where=images[c["image"]]
        ref=c["eva"]
        eligible=bool(x and y and len(x.words)==len(y.words)and x.breaks==y.breaks
                      and len(x.words)>k and x.words[k] and x.words[k]==y.words[k]
                      and printable(x.words[k],"ZL")==ref and "?"not in ref
                      and x.sheet!="G2"and wid not in uncertain and wid not in OTHER)
        if not eligible and wid not in OTHER:continue
        if not ("a"in ref or "o"in ref):continue
        path=find(where)
        for n,(letter,num,*box)in enumerate(c["glyphs"],1):
            if letter not in "ao"or(wid in OTHER and OTHER[wid]!=n):continue
            assert ref[n-1]==letter and letter in ("a","o")
            item=stuff(wid,n,x,ref,letter,"train"if eligible else "probe",c["action"],box)
            if wid in points:
                pix=points[wid][n-1]
                assert int(num)==len(pix)
                desc=traced(pix,where["width"],box)
                assert desc is not None
                if eligible:bank.append((item,desc))
                admit(item,"trace",desc)
            if path is not None:
                img=read_scan(path)
                assert list(img.shape)==[where["height"],where["width"]]
                readings(item,img,box,c["ink"],not eligible)
            else:
                assert eligible
                modes[letter]+=1
    positions={r["locus"]+".w"+r["slot"]:r for r in load_rows(root/"31-reperes/positions.csv")}
    for wid,pos,letter,box in COMPARE:
        r=positions[wid];x=reg[r["locus"]]
        assert r["eva"][pos-1]==letter and x.sheet=="G2"
        item=stuff(wid,pos,x,r["eva"],letter,"control","manual_box",box)
        where=images[cards[wid]["image"]]
        readings(item,read_scan(find(where)),box,rect(r),True)
    for r in load_rows(root/"13-encre/ovals.csv"):
        if r["threshold"]!="49":continue
        wid=r["locus"]+".w"+r["slot"];x=reg[r["locus"]]
        assert x.sheet==r["sheet"]
        if r["family"]=="end"and cards.get(wid,{}).get("trust")in HUMAN:continue
        cat="probe" if r["family"]=="query"else "end"
        if r["placed"]=="1":
            u,v,w,h=map(int,(r["x"],r["y"],r["w"],r["h"]))
            box=(u,v,u+w,v+h)
        else:box=(0,0,0,0)
        item=stuff(wid,len(r["word"])-1,x,r["word"],r["category"],cat,"detector",box)
        if r["placed"]!="1":
            admit(item,"pixels",None,49);continue
        readings(item,raster(r["page"]),box,rect(r),cat=="probe")
    assert len({(r["id"],r["index"])for r,v in bank})==len(bank)
    assert {r["id"]for r,v in allrows if r["set"]=="probe"}>=set(OTHER)
    assert all(r["sheet"]!="G2"and r["id"]not in OTHER for r,v in bank)
    return bank,allrows,absences,modes

def scores(bank,allrows):
    result=[]
    for method in ("sheet","hand","sheet_word"):
        groups=defaultdict(list)
        for r,v in allrows:
            label=(r["hand"],)if method=="hand"else (r["sheet"],r["word"]if method=="sheet_word"else "")
            groups[label].append((r,v))
        for k,ary in sorted(groups.items()):
            if method=="hand":train=[(r,v)for r,v in bank if r["hand"]!=k[0]]
            else:train=[(r,v)for r,v in bank if r["sheet"]!=k[0]and r["word"]!=k[1]]
            freq=Counter(r["category"]for r,v in train)
            same={r["word"]for r,v in train}
            assert min(freq["a"],freq["o"])>=3
            pred,dim=[ridge([(v[i],r["category"])for r,v in train],[v[i]for r,v in ary],1.)
                      for i in (0,1)]
            for j,((r,v),s,d) in enumerate(zip(ary,pred,dim,strict=True)):
                result.append(dict(**r,scope=method,n_a=freq["a"],n_o=freq["o"],seen=int(r["word"]in same),
                       shape=s,baseline=d,prediction=("o"if s<0 else "a"if s>0 else "")))
    return result

def aggregate(result):
    batches=defaultdict(list);stats=[];main={}
    for r in result:
        if r["set"]not in ("train","end"):continue
        for lab in ("all","hand"+r["hand"],"seen"+str(r["seen"])):
            batches[r["set"],r["source"],r["level"],r["scope"],lab].append(r)
    for k,v in sorted(batches.items()):
        for metric in ("shape","baseline"):
            z=summary([(r[metric],r["category"])for r in v])
            for name in ("balanced","AUC"):
                z[name]=round(z[name],9)if z[name]is not None else None
            row=dict(set=k[0],source=k[1],level=k[2],scope=k[3],selection=k[4],model=metric,
                  groups=len({r["id"]for r in v}),sheets=len({r["sheet"]for r in v}),**z)
            stats.append(row)
            if k[4]=="all"and k[3]=="sheet"and ((k[0:3]==("train","trace",0))or
                    (k[0:3]==("end","pixels",49))):
                main[k[0],metric]=row
    return stats,main

def decisions(results,absences,main):
    checks={}
    for kind in ("train","end"):
        x=main[kind,"shape"];d=main[kind,"baseline"]
        checks[kind]=dict(auc=x["AUC"]>=.8,a=x["correct_a"]/x["a"]>=.7,
                       o=x["correct_o"]/x["o"]>=.7,gain=x["balanced"]-d["balanced"]>=.05)
    ctr=[r for r in results if r["set"]=="control"and r["scope"]=="sheet"and r["level"]==49 and not(r["dx"]or r["dy"])]
    assert len(ctr)==3
    checks["controls"]=all(r["prediction"]==r["category"]for r in ctr)
    checks["pass"]=all(all(checks[k].values())for k in ("train","end"))and checks["controls"]
    ids=defaultdict(list);omit=Counter()
    for r in results:
        if r["set"] in ("probe","control"):ids[r["id"],r["index"]].append(r)
    for r in absences:
        if r["set"] in ("probe","control"):omit[r["id"],r["index"]]+=1
    scores=[]
    for k,rows in sorted(ids.items()):
        def single(method,source="pixels",lev=49):
            got=[r["shape"]for r in rows if r["source"]==source and r["scope"]==method and not (r["dx"]or r["dy"])and r["level"]==lev]
            return got[0] if got else None
        q=[r for r in rows if r["scope"]in ("sheet","hand")and (r["scope"]=="sheet"or not(r["dx"] or r["dy"]))]
        v=[r["shape"]for r in q]
        status="a"if min(v)>0 else "o"if max(v)<0 else ""
        if omit[k]or len(q)<14:status=""
        m=rows[0]
        scores.append(dict(id=k[0],index=k[1],sheet=m["sheet"],hand=m["hand"],source=m["provenance"],
                  category=m["category"],role=m["set"],sheet_trace=single("sheet","trace",0),
                  sheet_49=single("sheet"),hand_49=single("hand"),sheet_40=single("sheet",lev=40),
                  sheet_58=single("sheet",lev=58),checks=len(v),positive=sum(s>0 for s in v),low=min(v),high=max(v),
                  stable=status,decision=status if checks["pass"]and m["set"]=="probe"else ""))
    return checks,scores

def run(out,root=HOME/"resultats"):
    bank,observed,omitted,missing=observe(root)
    print("Training",Counter(r["category"]for r,v in bank),"photos missing",missing,flush=True)
    scored=scores(bank,observed)
    stats,main=aggregate(scored)
    gate,probes=decisions(scored,omitted,main)
    gate["absent_photos"]=dict(missing)
    print(gate,flush=True)
    out=folder(out)
    save(out/"training.csv",[r for r,v in bank]);save(out/"omitted.csv",omitted)
    save(out/"scores.csv",scored);save(out/"evaluation.csv",stats);save(out/"queries.csv",probes)
    dump(out/"gate.json",gate)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
