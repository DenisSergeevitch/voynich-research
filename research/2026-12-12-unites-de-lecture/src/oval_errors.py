"""Apply the 17-way sensitivity rule to ALL controls. Count duplicate impacts."""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
from pathlib import Path
from study import HOME,save,load_rows,dump,folder
from material import blocks
from contours import SHIFTS,observe,signal,scores,read_scan
from pages_b import all_notes
from image_sources import native

def variants(root):
    d=root/"68-initiales"
    records=load_rows(d/"register.csv")
    rects=load_rows(d/"rectangles.csv")
    vals=load_rows(d/"scores.csv")
    # Do not change the detector at any contrast. Re-evaluate the unshifted
    # rectangles too, so the primary model comparison is an executable check.
    taps=defaultdict(dict)
    for r in vals:
        if r["dx"]==r["dy"]=="0":
            taps[r["id"]][(r["scope"],int(r["level"]),0,0)]=r
    original=sum(map(len,taps.values()))
    assert original==3*len(rects)
    bank,_,_,_=observe(root)
    points=[];notes=all_notes()
    for r in rects:
        if r["level"]!="49":continue
        box=tuple(int(r[x])for x in ("x0","y0","x1","y1"))
        group=tuple(int(r[x])for x in ("left","top","right","bottom"))
        img=read_scan(native(notes[r["page"]]))
        for dx,dy in SHIFTS:
            v=signal(img,box,group,49,dx,dy)
            if v is None:continue
            points.append((dict(id=r["id"],hand=r["hand"],word=r["word"],sheet=r["sheet"],dx=dx,dy=dy),v))
    details=[]
    for r in scores(bank,points):
        if r["scope"]!="sheet":continue
        k=r["id"]
        tag=("sheet",49,r["dx"],r["dy"])
        check=taps[k].get(tag)
        if check:
            assert check["prediction"]==r["prediction"]and abs(float(check["shape"])-r["shape"])<1e-7
        taps[k][tag]=r
        details.append(dict(id=k,dx=r["dx"],dy=r["dy"],shape=round(r["shape"],9),vote=r["prediction"]))
    prev={r["id"]:r for r in load_rows(d/"checks.csv")}
    replies=[]
    for r in records:
        if r["set"]=="omitted":continue
        k=r["id"];v=taps[k]
        first=v.get(("sheet",49,0,0))
        a=sum(u["prediction"]=="a"for u in v.values())
        o=sum(u["prediction"]=="o"for u in v.values())
        both=(len(v)==17)
        stable="a"if a==17 else "o"if o==17 else ""
        p=first["prediction"]if first else ""
        score=round(float(first["shape"]),9) if first else ""
        values=[float(x["shape"])for x in v.values()]
        if r["set"]in ("probe","conflict"):
            assert (a,o,len(v),stable)==tuple(int(prev[k][x])for x in ("a","o","trials"))+(prev[k]["stable"],)
        if stable:assert stable==p
        replies.append(dict(id=k,set=r["set"],sheet=r["sheet"],hand=r["hand"],word=r["word"],
                    ref=r["category"],primary=p,score=score,n=len(v),a=a,o=o,
                    low=round(min(values),9)if v else "",high=round(max(values),9)if v else "",
                    stable=stable,reason="unplaced"if not first else "incomplete"if not both else "all"if stable else "varies"))
    return replies,details

def rates(replies):
    study=[r for r in replies if r["set"]=="control"]
    rows=[]
    for z in ("all","ok…","okain","okaiin","otherwise"):
        for h in ("all",*sorted(set(r["hand"]for r in study))):
            for a in ("a","o"):
                q=[r for r in study if r["ref"]==a and h in (r["hand"],"all")and
                     (z in ("all",r["word"])or(z=="ok…"and r["word"].startswith("ok"))
                      or(z=="otherwise"and not r["word"].startswith("ok")))]
                if not q:continue
                v=[r for r in q if r["primary"]];w=[r for r in q if r["stable"]]
                wrong=[r for r in w if r["stable"]!=a]
                rows.append(dict(selection=z,hand=h,reference=a,total=len(q),located=len(v),
                    primary_errors=sum(r["primary"]!=a for r in v),maximum=max((r["score"]for r in v),default=""),
                    unanimous=len(w),wrong=len(wrong),miss=len(q)-len(w),
                    failures=" ".join(r["id"]for r in wrong)))
    return rows

def doubles(root,replies):
    regs=load_rows(root/"31-reperes/positions.csv")
    lookup={(r["locus"],int(r["slot"])):r for r in regs}
    assert len(lookup)==len(regs)
    locs={l.loc:l for half in blocks("ZL")for l in half if l.group=="B"}
    fix=("f106r.45",3)
    assert lookup[fix]["units"]=="okain"
    seen={r["id"]:r for r in replies}
    pairs=[];n=0
    for (k,j),r in lookup.items():
        t=lookup.get((k,j+1))
        if not t or not locs[k].pair(j-1):continue
        assert r["right_inside"]==t["left_inside"]=="1"
        n+=1
        x,y=r["units"],t["units"]
        x2="akain"if(k,j)==fix else x
        y2="akain"if(k,j+1)==fix else y
        if x!=y and x2!=y2:continue
        a,b=[seen.get(f"{k}.w{l}",{}) for l in (j,j+1)]
        st=a.get("stable","")+b.get("stable","")
        pairs.append(dict(locus=k,slot=j,word=r["eva"],sheet=r["sheet"],hand=r["hand"],
             original=int(x==y),variant=int(x2==y2),left=r["GC"],right=t["GC"],
             both_controls=int(a.get("set")==b.get("set")=="control"),
             placed=int(bool(a.get("primary")and b.get("primary"))),
             unanimous=st if len(st)==2 else ""))
    impact=[]
    for typ in ("okain","akain"):
        sizes=Counter(r["sheet"] for r in regs if r["units"]==typ)
        other=sizes.copy();other["T4"]+=1 if typ=="akain"else -1
        impact.append(dict(word=typ,old=sum(sizes.values()),old_sheets=sum(v>0 for v in sizes.values()),
                   new=sum(other.values()),new_sheets=sum(v>0 for v in other.values())))
    return pairs,dict(pairs=n,original=sum(r["original"]for r in pairs),variant=sum(r["variant"]for r in pairs),
        placed=sum(r["placed"]for r in pairs),both_controls=sum(r["both_controls"]for r in pairs),
        signed=dict(Counter(r["unanimous"]for r in pairs)),impact=impact)

def run(out,root=HOME/"resultats"):
    replies,details=variants(root)
    by=rates(replies)
    p,summary=doubles(root,replies)
    out=folder(out)
    for name,rows in (("calls",replies),("shifts",details),("metrics",by),("doubles",p)):
        save(out/(name+".csv"),rows)
    dump(out/"impact.json",summary)
    print(summary,flush=True)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--out",type=Path,required=True)
    run(a.parse_args().out)
