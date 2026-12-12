"""Deterministic rendering counterexamples and independent checks of q loci."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import groupby
from pathlib import Path
import argparse
from corpus import EXTERNAL,load_corpus,write_csv,dump,printable,IVT,FNS,read_pin,LINE,ROOT,digest
from qdata import extract,take,marks
from qleft import qi,qpred,qscore,exact
import json

EXAMPLES=("f23r.6","f23v.6","f76r.16","f76r.19","f82r.4","f82r.17")


def key(e):
    return (e.loc,e.index,e.previous,e.x.base,e.q,e.x.last,e.x.role,e.x.group,e.x.hand,e.x.section)


def collision(rows,tr):
    cells=defaultdict(list)
    for e in rows:
        x=e.x
        k=(e.page,x.hand,x.group,x.section,x.last,x.role,e.previous,x.base)
        cells[k].append(e)
    repeated=divergent=ties=minimum=0
    loci=set()
    pages=set()
    cases=[]
    for k,v in sorted(cells.items()):
        if len(v)<2:
            continue
        repeated+=1
        q=sum(e.q for e in v)
        if not 0<q<len(v):
            continue
        divergent+=1
        ties+=q*2==len(v)
        minimum+=min(q,len(v)-q)
        pages.add(k[0])
        for e in v:
            loci.add(e.loc)
            cases.append(dict(id=divergent,page=e.page,group=e.x.group,hand=e.x.hand,section=e.x.section,
                role=e.x.role,last=int(e.x.last),previous=printable(e.previous,tr),
                base=printable(e.x.base,tr),locus=e.loc,slot=e.index+1,
                observed=printable(marks(tr)[0]*e.q+e.x.base,tr),q=e.q,
                following=printable(e.following,tr)))
    return dict(n=len(rows),cells=len(cells),repeated_cells=repeated,contradictions=divergent,
             occurrences=len(cases),min_mistakes=minimum,ties=ties,n_loci=len(loci),pages=sorted(pages)),cases


def samples(folder,out):
    rows={}
    for tr in ("ZL","IT","GC"):
        data=read_pin((Path(folder) if tr=="GC" else IVT)/FNS[tr]).decode("latin1")
        for i,row in enumerate(data.splitlines(),1):
            m=LINE.match(row)
            if m and m[1]+"."+m[2] in EXAMPLES:
                rows.setdefault(m[1]+"."+m[2],{})[tr]=dict(line=i,text=row)
    if len(rows)!=6 or not all(len(r)==3 for r in rows.values()):
        raise ValueError("Examples missing")
    dump(out/"examples.json",rows)
    index=json.loads((ROOT/"voynich_resources/yale/image_index.json").read_text())
    scans=[v for v in index if v["label"] in ("23r","23v","76r","82r")]
    if len(scans)!=4:
        raise ValueError("4 photographs expected")
    for r in scans:
        img=Path(folder)/(r["url"].split("/iiif/2/")[1].split("/")[0]+".jpg")
        if digest(img.read_bytes())!=r["sha256"]:
            raise ValueError("Wrong photograph")
    dump(out/"sources-scans.json",scans)


def run(folder,out):
    if out.exists():
        raise FileExistsError("Fresh output required")
    out.mkdir(parents=True)
    corpora,reserve,_,_=load_corpus(folder)
    result,sets={},{}
    for tr in ("ZL","IT","GC"):
        xs=corpora[tr]
        raw={k:take(extract([l for l in xs if (l.sheet in reserve)==v],tr)[0])
             for k,v in [("fit",False),("test",True)]}
        sets[tr]=raw
    for tr in ("ZL","IT","GC","ZL+IT"):
        result[tr]={}
        for fold in ("fit","test"):
            if tr=="ZL+IT":
                good={key(e) for e in sets["IT"][fold]}
                data=[e for e in sets["ZL"][fold] if key(e) in good]
                alpha="ZL"
            else:
                data=sets[tr][fold]
                alpha=tr
            clean=[e for e in data if e.previous!=marks(alpha)[0]*e.q+e.x.base and len(e.x.base)>=3]
            stats,cases=collision(data,alpha)
            stats["no_repeat_long"]=collision(clean,alpha)[0]
            stats["sheets"]=len(set(e.sheet for e in data))
            result[tr][fold]=stats
            if cases:
                write_csv(out/(tr+"-"+fold+".csv"),cases)
            if tr=="ZL+IT" and fold=="test":
                for tr2 in ("ZL","IT"):
                    forecasts=qpred(sets[tr2]["fit"],data)
                    rows=qscore(forecasts,data,tr2)
                    stats[tr2]=dict(score=qi(rows),exact=exact(rows))
            print(tr,fold,len(data),stats["repeated_cells"],stats["contradictions"],
                  stats["no_repeat_long"]["contradictions"],stats["min_mistakes"])
    dump(out/"collisions.json",result)
    samples(folder,out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    a=p.parse_args()
    run(a.external,a.out)
