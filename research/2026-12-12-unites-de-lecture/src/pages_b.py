"""Register the selected B-style text positions on originals. No ink is changed."""
from __future__ import annotations
from pathlib import Path
from itertools import chain
from collections import Counter
import hashlib,argparse
import numpy as np
from study import HOME,EXTRA,read,dump,digest,folder,save,load_rows
from image_sources import INDEX,INDEX_SHA,BOX,REF
from placement import place,import_code,bypage
from strong import all_b
from material import blocks
from witnesses import parse,trace
from trace7 import images
from corpus import printable

PAGES="f26v f34v f39v f41r f43v f46v f55v f66v f84r f86v5 f94r f95r2".split()
SPECIAL={"f86v5":1006230,"f95r2":1006241}
SIX="qokCedy Ceody qokCey ykedy kCdy okeody".split()
NINE="qokCedy qokCdy Cedy qokedy qokey Ceky okCey kCedy dCedy".split()

def inventory():
    assert digest(INDEX.read_bytes())==INDEX_SHA
    src=read(INDEX)
    entries={};files={}
    for p in PAGES:
        number=SPECIAL.get(p)
        tag=next(r for r in src if (r["url"].split("/")[-5]==str(number)if number else r["label"]==p[1:]))
        scan=tag["url"].split("/")[-5]+".jpg"
        ref=p+".ref.jpg";name=p+".json"
        b=(EXTRA/name).read_bytes().rstrip(b"\n")
        blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        assert digest((EXTRA/scan).read_bytes())==tag["sha256"]
        if not number:files[scan]=dict(url=tag["url"],sha256=tag["sha256"])
        else:assert scan in read(HOME/"FREQUENT.json")["files"]
        files[ref]=dict(url=REF+p+".jpg",sha256=digest((EXTRA/ref).read_bytes()))
        files[name]=dict(url=BOX+p+".js",sha256=digest(b),blob=blob,ignore_final_lf=True)
        entries[p]=dict(scan=scan,reference=ref,layout=name,new=True,pilot=False,native_url=tag["url"],
                  height=tag["height"],width=tag["width"],native_sha256=tag["sha256"])
    assert len(files)==34
    return dict(notes=entries,files=files)

def all_notes():
    inv=inventory()
    assert inv==read(HOME/"PAGES_B.json")
    now=images()
    assert not set(now)&set(inv["notes"])
    return now|inv["notes"]

def conservative(pg,calibration,mapping,reg):
    """Rescue an out-of-order block only with unique flanking context.
    Require at least three immediate matches on *each* side. A single
    repeated centre cannot anchor itself. Keep geometry matches separate."""
    names,values=read(EXTRA/(pg+".json"))
    words=[names[v[0]][0]for v in values]
    slots,source=bypage(pg)
    used={x["number"]for x in mapping.values()}
    def contexts(u):
        return [tuple(u[j-3:j]+u[j+1:j+4])for j in range(3,len(u)-3)]
    a=contexts(source);b=contexts(words)
    mat=np.array(calibration["affine"])
    extra={}
    for i,t in enumerate(a,3):
        if slots[i]in mapping or a.count(t)!=1 or b.count(t)!=1 or not all(t):continue
        j=b.index(t)+3
        if j in used or words[j]!=source[i]:continue
        left=right=0
        while i>left and j>left and source[i-left-1]==words[j-left-1]:left+=1
        while i+right+1<len(source)and j+right+1<len(words)and source[i+right+1]==words[j+right+1]:right+=1
        if min(left,right)<3:raise ValueError("Missing context")
        extra[slots[i]]=dict(number=j,box=reg.boite(values[j],mat),word=source[i],block=1+left+right)
        used.add(j)
    return extra

def run(out,root=HOME/"resultats"):
    data=all_b()
    selected=sorted(chain(*data.values()),key=lambda u:(u["page"],u["locus"],u["slot"]))
    idx=all_notes()
    comp={k:{l.loc:l for l in chain(*blocks(k))}for k in ("ZL","IT","GC")}
    other={n:parse(n)for n in ("CD","FG")}
    traced={n:trace(n,v)[0]for n,v in other.items()}
    rows=[];checks={};reg=import_code();ref={}
    subset={w for w in data if set(w)<=set("qokCedy")and len(w)>1 and len(data[w])>=10}
    for n,pg in enumerate(sorted({r["page"]for r in selected}),1):
        mapping,stats=place(pg,idx[pg],reg);checks[pg]=stats
        local=conservative(pg,stats,mapping,reg)
        if n%10==0:print(n,pg,flush=True)
        for u in selected:
            if u["page"]!=pg:continue
            m=u["locus"];j=u["slot"];w=u["units"]
            el=comp["ZL"][m]
            coord=mapping.get((m,j),local.get((m,j)))
            row=dict(**u,six=int(w in SIX),nine=int(w in NINE),panel=int(w in subset),
                left_edge=int(j==1),right_edge=int(j==len(el.words)),left_inside=int(el.pair(j-2)),
                right_inside=int(el.pair(j-1)),method="",id="",block="",x0="",y0="",x1="",y1="")
            if coord and coord["word"]==u["eva"]:
                row.update(method="local" if (m,j)in local else "original",id=coord["number"],block=coord["block"],
                           **dict(zip(("x0","y0","x1","y1"),coord["box"])))
            refs={}
            for key,dd in (comp|other).items():
                raw=dd.get(m)
                ws=[printable(w,key)or"?"for w in raw.words]if raw else []
                if w in SIX:
                    refs[key]=dict(groups=ws,breaks=raw.breaks if raw else [],
                                archive=traced[key].get(m) if key in traced else None)
                    if raw and key in other:refs[key]["edition"]=raw.raw
                row[key]=ws[j-1]if len(ws)==len(el.words)else ""
            if w in SIX:
                ref[m]=dict(scan=idx[pg]["native_url"],readings=refs,registered={
                    str(s):x for (r,s),x in (mapping|local).items()if r==m})
            rows.append(row)
    out=folder(out)
    dump(out/"lines.json",ref);dump(out/"register.json",checks)
    save(out/"positions.csv",rows)
    summary=[]
    for label,seq in (("B",list(data)),("panel",sorted(subset)),("six",SIX),("nine",NINE),
                      *((w,[w])for w in sorted(subset))):
        words=set(seq);a=[r for r in rows if r["units"]in words]
        summary.append(dict(id=label,groups=len(words),positions=len(a),sheets=len({r["sheet"]for r in a}),
            pages=len({r["page"]for r in a}),photos=len({idx[r["page"]]["scan"]for r in a}),
            lines=len({r["locus"]for r in a}),internal=sum(not(r["left_edge"]or r["right_edge"])for r in a),
            surrounded=sum(r["left_inside"]and r["right_inside"]for r in a),strong=sum(int(r["block"]or 0)>=3 for r in a),
            original=sum(r["method"]=="original"for r in a),local=sum(r["method"]=="local"for r in a),
            missing=sum(not r["method"]for r in a),fit=sum(r["part"]=="fit"for r in a),
            test=sum(r["part"]=="test"for r in a),hand2=sum(r["hand"]=="2"for r in a),
            hand3=sum(r["hand"]=="3"for r in a),hand5=sum(r["hand"]=="5"for r in a),
            CD=sum(r["CD"]==r["eva"]for r in a),FG=sum(r["FG"]==r["eva"]for r in a)))
    save(out/"summary.csv",summary)
    print("registered",len(checks),Counter(r["method"] for r in rows),flush=True)
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-manifest",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.write_manifest:dump(HOME/"PAGES_B.json",inventory())
    if a.out:run(a.out)
