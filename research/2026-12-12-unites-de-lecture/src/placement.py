"""Locate graphic comparisons without using box sizes as a visual classifier."""
from __future__ import annotations
from collections import Counter
from itertools import chain
from difflib import SequenceMatcher
from pathlib import Path
import argparse,importlib.util,sys,re
from study import REPO,HOME,EXTRA,EXTERNAL,PRIOR,digest,read,dump,save,folder,load_rows
from material import blocks
from corpus import IVT,FNS,read_pin,printable
from image_sources import inputs,native,PILOT

CALIBRATION=HOME.parent/"2026-11-18-noms-dans-une-phrase/enumeration/verticale/reperer.py"
EXPECTED="eeed83c071b5141957429ddae4b5f29a7f591a0d4c2db3fdd243d5fe5f8471b2"
DIGITS=re.compile(r"(q?o)?([kt])(ee?)(dy|y)")
GC=re.compile(r"(4?o)?([hk])(cc?|C)([78]9|9)")
END=re.compile(r"([ao])([lr])$")
AOTARGET=("f24v.15","f46r.5","f77r.23")

def import_code():
    if digest(CALIBRATION.read_bytes())!=EXPECTED:raise ValueError("Changed source geometry")
    spec=importlib.util.spec_from_file_location("geometry_original",CALIBRATION)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.cv2.setNumThreads(1)
    return module

def bypage(page):
    doc=read_pin(IVT/FNS["IT"]).decode("latin1").splitlines()
    loci=[];tokens=[]
    for ln in doc:
        m=re.match(r"^<("+page+r"\.\w+),(.)(..)>\s*(.*)",ln)
        if not m or m[2]=="!":continue
        # Follow the earlier atlas only to recover box positions. The scored P0
        # observations still use the strict, unmerged transcription at the same rank.
        text=m[4].replace("<->",".").replace("<~>",".")
        clean=re.sub(r"<[^>]*>|!","",text).replace(",","").strip(".")
        for j,w in enumerate(clean.split("."),1):
            if not w:continue
            tokens.append(w)
            loci.append((m[1],j))
    if len(set(loci))!=len(loci):raise ValueError("duplicate loci")
    return loci,tokens

def place(pg,row,reg):
    m,qa=reg.recaler(EXTRA/row["reference"],native(row))
    idx,pos=read(EXTRA/row["layout"])
    boxes=[idx[t[0]][0] for t in pos]
    loci,words=bypage(pg)
    table={}
    for b in SequenceMatcher(None,words,boxes,autojunk=False).get_matching_blocks():
        for k in range(b.size):
            i=b.a+k;j=b.b+k
            assert words[i]==boxes[j]
            table[loci[i]]=dict(word=words[i],number=j,box=reg.boite(pos[j],m),block=b.size)
    summary=dict(page=pg,native=row["scan"],matches=qa["points"],
          p95=round(qa["erreur_p95_pixel"],3),affine=[[round(float(x),9)for x in c]for c in m],
          boxes=len(pos),it=len(words),aligned=len(table),strong=sum(v["block"]>=3 for v in table.values()))
    assert qa["dimensions"]==[row["width"],row["height"]]
    return table,summary

def extract(pg,rows,maps,pending,seen):
    output=[]
    z,it,g=maps
    for loc,l in z.items():
        if l.page!=pg:continue
        if loc not in it:continue
        r=it[loc]
        if len(r.words)!=len(l.words) or l.breaks!=r.breaks:continue
        t=g.get(loc)
        parallel=bool(t and len(l.words)==len(t.words) and t.breaks==l.breaks)
        for j,w in enumerate(l.words,1):
            pr=(loc,j) in pending
            h=r.words[j-1]
            if not h or (not pr and w!=h):continue
            eva=printable(h,"ZL");e=DIGITS.fullmatch(eva)
            ao=END.search(eva)
            if not e and not ao and not pr:continue
            item=rows.get((loc,j))
            info=dict(page=pg,locus=loc,slot=j,sheet=l.sheet,hand=l.hand,group=l.group,word=eva,
                      gc=t.words[j-1] or "" if parallel else "",
                      box_id="",block="",x0="",y0="",x1="",y1="",context="",category="",sample="",
                      family="",pilot=int(pg in PILOT))
            if pr:
                info.update(family="query",category="withheld",context="",sample="query")
            elif e:
                co=GC.fullmatch(info["gc"])
                valid=bool(co and e[1]==({"4o":"qo","o":"o",None:None}[co[1]]) and
                         e[2]=={"h":"k","k":"t"}[co[2]] and e[3]==("e" if co[3]=="c" else "ee") and
                         e[4]==("y" if co[4]=="9" else "dy"))
                info.update(family="loops",category=co[3] if valid else "",sample="valid" if valid else "source",
                         context=(e[1] or "")+e[2]+"."+e[4])
            else:
                info.update(family="end",category=ao[1],sample="valid",context=eva[:-2]+"."+ao[2])
            if item and item["word"]==eva:
                x0,y0,x1,y1=item["box"]
                info.update(box_id=item["number"],block=item["block"],x0=x0,y0=y0,x1=x1,y1=y1)
                if item["block"]<3:info["sample"]="short_alignment"
            else:info["sample"]="unplaced"
            seen[info["family"]+"_"+info["sample"]]+=1
            output.append(info)
    return output

def run(out,root=HOME/"resultats"):
    index=inputs()
    reg=import_code()
    maps=[{l.loc:l for l in chain(*blocks(k))} for k in ("ZL","IT","GC")]
    pending={(r["locus"],int(r["slot"])) for r in load_rows(root/"11-restitution/uncertain.csv") if r["consensus"]}
    assert len(pending)==6
    summary={};samples=[];seen=Counter()
    for pg,note in sorted(index.items()):
        slots,info=place(pg,note,reg)
        summary[pg]=info
        samples+=extract(pg,slots,maps,pending,seen)
    print("totals",seen,flush=True)
    assert sum(q["boxes"] for q in summary.values())==5824
    out=folder(out)
    dump(out/"register.json",summary)
    dump(out/"counts.json",dict(seen))
    save(out/"slots.csv",samples)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
