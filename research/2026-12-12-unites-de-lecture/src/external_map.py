"""Compare frozen loci to the external Tiers, without assigning majority votes."""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
from pathlib import Path
from study import HOME,EXTERNAL,dump,save,read,load_rows,folder
from map_source import get,HUMAN,LABELS,rect
from uncertain import other_rows,EXTRA
from crossbar import archive
from corpus import printable

TARGET="Eo doE lCeolSedy ytCEky ykEoCody yCEkEy Ey kEd Ck Cek ololCey qey dydydy Ceodkedy CeokCeo qodykey yCeoCy".split()
def wid(r):return r["locus"]+".w"+str(r["slot"])

def overlap(first,second):
    if not first or not second:return None
    a,b,c,d=first;x,y,z,w=second
    common=max(0,min(c,z)-max(x,a))*max(0,min(d,w)-max(y,b))
    return round(common/min((c-a)*(d-b),(z-x)*(w-y)),6)

def sets(root):
    unclear=load_rows(root/"01-releves/readings.csv")
    blocks=load_rows(root/"31-reperes/positions.csv")
    bars=load_rows(root/"42-traverses/locations.csv")
    from placement import AOTARGET
    ovals=[r for r in load_rows(root/"12-localisation/slots.csv")if r["family"]=="query"and r["locus"]in AOTARGET]
    targets=[r for r in blocks if r["units"]in TARGET]
    landmarks=load_rows(root/"01-releves/landmarks.csv")
    assert [len(r) for r in (unclear,blocks,bars,ovals,targets)]==[527,10732,197,3,18]
    return dict(uncertain=unclear,B=blocks,six=[r for r in blocks if r["six"]=="1"],
           nine=[r for r in blocks if r["nine"]=="1"],panel=[r for r in blocks if r["panel"]=="1"],
           disputed=targets,bars=bars,ovals=ovals,landmarks=landmarks)

def report(root,im,cards):
    locators={a.loc:a for a in other_rows("ZL",EXTERNAL,("P0",*EXTRA))[0]}
    table=archive()
    sheets=defaultdict(dict)
    for k,r in cards.items():
        line,slot=k.rsplit(".w",1)
        sheets[line][int(slot)]=r["eva"]
    detail=[];counts=[];anchors=[]
    for cohort,rows in sets(root).items():
        calls=Counter();kept=[]
        for r in rows:
            k=wid(r);m=cards.get(k)
            tier=m["trust"]if m else "missing"
            calls[tier]+=1
            if tier not in HUMAN and cohort not in ("uncertain","ovals","disputed","six","bars","nine"):continue
            pg=r["locus"].split(".")[0];image=im[m["image"]]if m else None
            loc=r["locus"];slot=int(r["slot"])
            a=locators.get(loc)
            if a is None:raise KeyError(loc)
            near=sheets[loc]
            neighbors=[]
            for n in (slot-1,slot+1):
                if n in near and 1<=n<=len(a.words)and a.words[n-1]:
                    neighbors.append(int(printable(a.words[n-1],"ZL")==near[n]))
            if image and pg in table:
                assert image["sha256"]==table[pg]["native_sha256"],(k,pg)
            own=rect(r)if r.get("x0")else None
            known=bool(m)and tier in HUMAN
            ext=m["eva"]if m else ""
            current=r.get("eva",r.get("ZL_word",r.get("word",r.get("ZL",""))))
            partial=m and any(c in ext for c in "?*@")
            dv=overlap(own,m["ink"])if m else None
            local=overlap(m.get("box"),m["ink"])if known else None
            row=dict(set=cohort,id=k,group=r.get("group",""),zl=current,witness=r.get("IT_word",r.get("IT","")),
                  gc=r.get("GC",r.get("gc","")),cd=r.get("CD_eva",r.get("CD","")),
                  fg=r.get("FG_eva",r.get("FG","")),first=r.get("choice_read",""),model=r.get("rendered",""),
                  tier=tier,action=m.get("action","")if known else "",external=ext,
                  complete=int(not partial)if m else None,other_holdout=m["held"]if m else None,
                  line=len(a.words),last_mapped=max(near,default=None),neighbors=len(neighbors),
                  neighboring_matches=sum(neighbors),overlap=dv,project_overlap=local,
                  scan=image["url"].split("/")[-5]if image else None,
                  **dict(zip(("x0","y0","x1","y1"),m["ink"]if m else (None,)*4)))
            detail.append(row)
            if known:
                kept.append(row)
                if cohort=="B"and dv is not None and (dv<.50 or current!=ext):anchors.append(row)
        for mode in (*LABELS,"missing","human"):
            p=[r for r in kept if r["tier"]==mode or mode=="human"]
            reported={name:sum(r[name]==r["external"]and r["complete"]for r in p)
                     for name in ("zl","first","model","witness")}
            counts.append(dict(set=cohort,tier=mode,all=len(rows),n=len(p)if mode=="human"else calls[mode],
                     pages=len({r["id"].split(".")[0] for r in p})if p else None,
                     complete=sum(r["complete"]for r in p)if p else None,
                     clear_boxes=sum(r["overlap"] is not None and r["overlap"]>=.50 for r in p)if p else None,
                     neighbor=sum(r["neighboring_matches"]>=1 for r in p)if p else None,
                     other_n=sum(bool(r["witness"])for r in p)if p else None,
                     **{name+"_same":v if p and any(r[name]for r in p) and not(name=="zl"and cohort=="uncertain")
                        else None for name,v in reported.items()}))
        assert sum(calls.values())==len(rows)
    return detail,counts,anchors

def run(out,root=HOME/"resultats"):
    meta,images,entries,_=get()
    details,counts,flags=report(root,images,entries)
    anchors=[r for r in details if r["tier"]in HUMAN]
    out=folder(out)
    save(out/"coverage.csv",counts)
    save(out/"compared.csv",details)
    save(out/"people.csv",anchors)
    save(out/"review.csv",flags)
    dump(out/"source.json",meta["source"])
    for p in counts:
        if p["tier"]=="human":print(p["set"],p["all"],p["n"],p["clear_boxes"],p["model_same"],p["other_n"],p["witness_same"])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    run(p.parse_args().out)
