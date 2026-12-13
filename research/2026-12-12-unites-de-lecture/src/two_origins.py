"""Independent-of-score box comparison. Never select a box based on its inferred letter."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
import argparse
from study import HOME,read,load_rows,save,dump,folder
from first_oval import scan_first
from contours import observe,get,scores,SHIFTS,LEVELS,signal,read_scan
from image_sources import native
from pages_b import all_notes

def iou(a,b):
    if not (a and b):return None
    x,y,u,v=a;l,t,r,k=b
    common=max(0,min(u,r)-max(x,l))*max(0,min(v,k)-max(y,t))
    return common/((u-x)*(v-y)+(r-l)*(k-t)-common)

def ext(origin,notes,images,cards,bank):
    rows=[];rect={};reasons={};features=[]
    for r in origin:
        k=r["id"];a=cards.get(k)
        if not a:continue
        z=notes[r["page"]]
        assert z["native_sha256"]==images[a["image"]]["sha256"]
        img=read_scan(native(z))
        x,y,b,t=a["ink"];h,w=img.shape
        group=(max(0,x-5),max(0,y-5),min(w,b+5),min(h,t+5))
        for lev in LEVELS:
            opt,reason=scan_first(img,group,lev)
            v=dict(id=k,level=lev,left=x,top=y,right=b,bottom=t,
                  options=len(opt),reason=reason,x0="",y0="",x1="",y1="")
            if opt:
                cost,*box=opt[0]
                v.update(dict(zip(("x0","y0","x1","y1"),box)))
                if lev==49:rect[k]=tuple(box)
                for dx,dy in (SHIFTS if lev==49 else [(0,0)]):
                    points=signal(img,box,group,lev,dx,dy)
                    if points is None:continue
                    features.append((dict(id=k,sheet=r["sheet"],hand=r["hand"],word=r["word"],
                                       level=lev,dx=dx,dy=dy),points))
            elif lev==49:reasons[k]=reason
            rows.append(v)
    calc=defaultdict(dict);detail=[]
    for r in scores(bank,features):
        if r["scope"]!="sheet"and (r["dx"]or r["dy"]):continue
        key=(r["scope"],r["level"],r["dx"],r["dy"])
        calc[r["id"]][key]=r
        detail.append(dict(id=r["id"],scope=r["scope"],level=r["level"],dx=r["dx"],dy=r["dy"],
                     score=round(r["shape"],9),prediction=r["prediction"]))
    return rows,rect,calc,reasons,detail

def matrix(root):
    train,_,_,_=observe(root)
    _,images,cards,_=get()
    notes=all_notes()
    r0=root/"68-initiales"
    origin=[r for r in load_rows(r0/"register.csv")if r["set"]!="omitted"]
    pos={r["id"]:tuple(int(r[c])for c in ("x0","y0","x1","y1"))
         for r in load_rows(r0/"rectangles.csv")if r["level"]=="49"}
    tab={r["id"]:r for r in load_rows(root/"69-stabilite/calls.csv")}
    coords,rect,calc,reasons,det=ext(origin,notes,images,cards,train)
    out=[]
    for r in origin:
        k=r["id"];u=tab[k];a=cards.get(k,{});v=calc[k]
        common=iou(pos.get(k),rect.get(k))
        assert len(v)<=17
        valid=int(bool(a) and r["source_box"]=="31")
        equivalent=bool(valid and common is not None and common>=.5)
        op=v.get(("sheet",49,0,0),{})
        tag=op.get("prediction","")
        yes=Counter(x["prediction"]for x in v.values())
        stable="a" if yes["a"]==17 else "o"if yes["o"]==17 else ""
        central=tag if equivalent and tag==u["primary"]else ""
        strict=stable if equivalent and stable==u["stable"]else ""
        if strict:assert central==strict
        out.append(dict(id=k,set=r["set"],sheet=r["sheet"],hand=r["hand"],word=r["word"],reference=r["category"],
                    branch=r["source_box"],map=a.get("eva",""),trust=a.get("trust",""),held=a.get("held",""),
                    valid=valid,delta=a["ink"][0]-int(r["left"])if a else "",old=u["primary"],previous=u["stable"],
                    score=round(op["shape"],9)if op else "",new=tag,n=len(v),a=yes["a"],o=yes["o"],stable=stable,
                    why=reasons.get(k,""),iou=round(common,8) if common is not None else "",similar=int(equivalent),
                    central=central,strict=strict))
    return out,coords,det

def report(rows):
    m=[]
    for context in ("all","ok…","okain","okaiin","other"):
        for ref in ("a","o"):
            target=[r for r in rows if r["set"]=="control"and r["reference"]==ref and
                     (context in ("all",r["word"])or(context=="ok…"and r["word"].startswith("ok"))
                      or(context=="other"and not r["word"].startswith("ok")))]
            if not target:continue
            same=[r for r in target if r["valid"]]
            base=dict(context=context,reference=ref,n=len(target),available=len(same),
                paired=sum(r["iou"]!=""for r in same),similar=sum(r["similar"]for r in same))
            for key in ("old","new","previous","stable","central","strict"):
                used=[r for r in same if r[key]]
                wrong=[r for r in used if r[key]!=ref]
                m.append(dict(**base,rule=key,called=len(used),wrong=len(wrong),missed=len(target)-len(used),
                         exceptions=" ".join(r["id"]for r in wrong)))
    return m

def change(root):
    records=load_rows(root/"31-reperes/positions.csv")
    def state(changed=False):
        idx=defaultdict(Counter)
        for r in records:
            x=r["units"]
            if changed and r["locus"]=="f106r.45"and r["slot"]=="3":
                assert x=="okain";x="akain"
            idx[x][r["sheet"]]+=1
        return idx
    result={}
    for name,flag in (("multi",False),("all",True)):
        for split in ("two_sheets","two_occurrences"):
            def weights(idx):
                return {w:sum(s.values()) for w,s in sorted(idx.items()) if
                      (flag or len(w)>1) and (len(s) if split=="two_sheets"else sum(s.values()))>=2}
            a,b=weights(state()),weights(state(True))
            assert a.keys()==b.keys()and [k for k in a if a[k]!=b[k]]==["okain"]
            result[name+"_"+split]=dict(types=len(a),before=sum(a.values()),after=sum(b.values()),
                changed=["okain"],removed=[],added=[])
    groups=defaultdict(list)
    for r in records:
        if r["six"]=="1":groups[r["eva"]].append(r)
    cases={}
    for key,items in sorted(groups.items()):
        kept=[r for r in items if (r["locus"],r["slot"])not in {("f55v.2","5"),("f57r.3","5")}]
        cases[key]=dict(before=len(items),after=len(kept),sheets=sorted({r["sheet"]for r in kept}),
                       locations=[r["locus"]+".w"+r["slot"]for r in kept])
    return dict(change=result,omit=cases)

def run(out,root=HOME/"resultats"):
    rows,coords,details=matrix(root)
    rates=report(rows)
    impact=change(root)
    out=folder(out)
    for nm,z in (("calls",rows),("boxes",coords),("metrics",rates),("scores",details)):
        save(out/(nm+".csv"),z)
    dump(out/"impact.json",impact)
    for r in rates:
        if r["context"]=="all"and r["rule"]=="strict":print(r)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
