"""Consecutive equality as a necessary condition for a fixed one-word decoder."""
from __future__ import annotations
import argparse
import json
import statistics
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path
import itertools
import random
import numpy as np
from corpus import ROOT,EXTERNAL,IVT,FNS,Line,digest,read_pin,printable,load_corpus,dump,write_csv
from models import KNOWN_MARKS
from panel import verify,targets,files,G,R
from simulate import sim_data,generator_module

verify()
if digest((R/"repetition.py").read_bytes())!="e6d84139011275d4bf8f1faf6eb46cf73e05134ebf8bdaa6fdba2f9a6c8c85f7":
    raise ValueError("Historical script changed")
sys.path.insert(0,str(G))
sys.path.insert(0,str(R))
import repetition as hist


def restore(paths):
    ref=json.loads((R/"RESULTATS.json").read_text())
    reports={}
    for k,p in paths.items():
        reports[k]=hist.rapports(hist.texte(p))
    old={}
    for tr in ("ZL","IT"):
        pages=hist.lire_ivtff(IVT/FNS[tr])
        for g in ("A","B"):
            part=[[w for l in pg["lignes"] for w in l] for pg in pages if pg["langue"]==g]
            old[tr+"_"+g]=hist.rapports(hist.tronquer(part))
            old[tr+"_"+g+"_entier"]=hist.rapports(part)
    # Preserve the published Timm calculation here only, with its comment lines.
    sample=read_pin(ROOT/"voynich_phase6/data/timm_generated_text.txt").decode()
    text=[s.split() for s in sample.splitlines() if s.strip()]
    timm=hist.rapports(hist.tronquer([[w for l in text[i:i+30] for w in l] for i in range(0,len(text),30)]))
    same=dict(panel=reports==ref["panel"],manuscript=old==ref["voynich"],timm=timm==ref["generateur"]["timm"])
    return dict(same=same,panel=reports,manuscript=old,timm=timm)


def double_count(ws):
    return sum(a==b for a,b in pairwise(ws))


def windows(values,n):
    a=np.array(values,dtype=np.int32)
    if n<=0 or len(a)<n:
        raise ValueError("Not enough consecutive pairs "+str((n,len(a))))
    acc=np.cumsum(np.r_[np.int64(0),a])
    v=acc[n:]-acc[:-n]
    return dict(n=n,first=int(v[0]),minimum=int(v.min()),median=float(np.median(v)),maximum=int(v.max()),
                maximizing_index=int(v.argmax()),count=len(v))


def read_text(p):
    return [w for w in map(hist.normaliser,p.read_text(encoding="utf8",errors="ignore").split()) if w][400:]


def one_text(k,p,n,sizes):
    ws=read_text(p)
    values=np.fromiter((a==b for a,b in pairwise(ws)),dtype=np.int32)
    n0=np.arange(1,9000)
    paged=values[:8999][n0%150!=0]
    if len(paged)!=8940:
        raise ValueError("Original panel too short")
    overall=windows(values,n)
    add={name:dict(paged=int(paged[:n2].sum()),continuous=windows(values,n2))
            for name,n2 in sizes.items() if 0<n2<=8940}
    return dict(book=k,n=n,admissible=len(values),paged=int(paged[:n].sum()),continuous=overall,extra=add)


def modified(w,j,role,mode,tr):
    if mode in ("initial","both") and j==0 and len(w)>=2 and w[0] in KNOWN_MARKS[role] and tr!="GC":
        w=w[1:]
    if mode in ("marker","both") and w.startswith("4o" if tr=="GC" else "qo"):
        w=w[1:]
    return w


def rawpairs(lines,tr,group=None):
    for l in lines:
        if group and l.group!=group:
            continue
        for j in range(len(l.words)-1):
            if not l.pair(j):
                continue
            a,b=l.words[j:j+2]
            flags={}
            for mode in (("marker",) if tr=="GC" else ("marker","initial","both")):
                flags[mode]=int(modified(a,j,l.role,mode,tr)==modified(b,j+1,l.role,mode,tr))
            if a==b and not flags["marker"]:
                raise AssertionError("A fixed whole-token transformation cannot remove an identical pair")
            yield dict(locus=l.loc,sheet=l.sheet,group=l.group,slot=j+1,role=l.role,
                 hand=l.hand,section=l.section,page=l.page,first=printable(a,tr),second=printable(b,tr),
                 identical=int(a==b),**flags)


def account(rows):
    if not rows:
        return dict(n=0)
    equal=[r for r in rows if r["identical"]]
    pos={(r["locus"],r["slot"]) for r in equal}
    tripled=sum((k,i+1) in pos for k,i in pos)
    ans=dict(n=len(rows),doubles=len(equal),triples=tripled,
        distinct_repeated=len(set(r["first"] for r in equal)),
        sheets_with_repeats=len(set(r["sheet"] for r in equal)),
        coincident_start=sum(r["slot"]==1 for r in equal),
        noninitial_multiple_characters=sum(r["slot"]>1 and len(r["first"])>1 for r in equal),
        n_noninitial=sum(r["slot"]>1 for r in rows))
    for k in ("marker","initial","both"):
        if k in rows[0]:
            ans[k]=dict(observed=sum(r[k] for r in rows),
                removed=sum(not r[k] for r in equal),
                created=sum(r[k] and not r["identical"] for r in rows))
    return ans


def aligned(data):
    a,b,c=({l.loc:l for l in data[tr] if not l.breaks and all(l.words)} for tr in ("ZL","IT","GC"))
    both=[l for loc,l in a.items() if loc in b and l.words==b[loc].words]
    pairs=list(rawpairs(both,"ZL"))
    subset=[e for e in pairs if e["identical"]]
    same_len=[l for loc,l in a.items() if loc in b and loc in c and
             len(l.words)==len(b[loc].words)==len(c[loc].words)]
    agree=[]
    agree_lines=[]
    n=0
    for l in same_len:
        k=l.loc
        count=0
        for i,(s,t) in enumerate(pairwise(l.words)):
            n+=1
            if s==t and b[k].words[i:i+2]==(s,t) and c[k].words[i]==c[k].words[i+1]:
                count+=1
                agree.append(dict(locus=k,sheet=l.sheet,group=l.group,slot=i+1,hand=l.hand,
                  role=l.role,section=l.section,EVA=printable(s,"ZL"),GC=c[k].words[i],
                  whole_line_EVA_agreement=int(l.words==b[k].words),
                  ZL=".".join(printable(x,"ZL") for x in l.words),
                  IT=".".join(printable(x,"IT") for x in b[k].words),
                  v101=".".join(c[k].words)))
        if count:
            agree_lines.append(k)
    pos=set((v["locus"],v["slot"]) for v in agree)
    return dict(double=dict(lines=len(both),**account(pairs)),
        triple=dict(lines=len(same_len),n=n,doubles=len(agree),loci=len(agree_lines),
          triples=sum((k,i+1) in pos for k,i in pos),noninitial=sum(v["slot"]>1 for v in agree),
          both_entire_edition=sum(v["whole_line_EVA_agreement"] for v in agree),
          sheets=len(set(v["sheet"] for v in agree)),frequencies=dict(Counter(v["EVA"] for v in agree)))),subset,agree


def controls():
    # A minimal example: the numerator is unchanged and the denominator shrinks.
    plain="aabab"
    coded="aabcB"
    key={"a":"a","c":"a","b":"b","B":"b"}
    get=lambda x:"".join(key[c] for c in x)
    if get(coded)!=plain:
        raise ValueError("Wrong example")
    demo={k:dict(text=x,**hist.rapports([list(x)])["d1"]) for k,x in (("plain",plain),("split",coded))}
    variable="aaa"
    demo["alternating_rule"]=dict(plain="aba",coded=variable,doubles=double_count(variable))
    checked=0
    rng=random.Random(129911)
    for _ in range(100):
        key={i:rng.randrange(8) for i in range(20)}
        xs=[rng.randrange(20) for i in range(255)]
        ys=[key[i] for i in xs]
        if double_count(xs)>double_count(ys):
            raise ValueError("Bound violated")
        checked+=len(xs)-1
    demo["fixed_artificial_pairs"]=checked
    return demo


def sim(lines,reserve,n):
    train=[l for l in lines if l.sheet not in reserve]
    test=[l for l in lines if l.sheet in reserve]
    gen=generator_module()
    reports=[]
    for seed in range(1212700,1212720):
        xs={l.loc:l for part in sim_data(train,test,seed,gen)[:2] for l in part}
        ordered=[xs[x.loc] for x in lines]
        for g in "AB":
            records=list(rawpairs(ordered,"ZL",g))
            reports.append(dict(seed=seed,group=g,total=len(records),**account(records[:n])))
    return reports


def go(folder,out):
    if out.exists():
        raise FileExistsError("A fresh folder is required")
    out.mkdir(parents=True)
    paths=files(folder)
    historical=restore(paths)
    print("reproduced",historical["same"],flush=True)
    dump(out/"historical.json",historical)
    dump(out/"panel-sources.json",targets())
    if not all(historical["same"].values()):
        raise ValueError("Read the historical discrepancies")
    dump(out/"proof-by-example.json",controls())
    data,reserve,_,_=load_corpus(folder)
    rows={tr+"_"+g:list(rawpairs(data[tr],tr,g)) for tr in ("ZL","IT","GC") for g in "AB"}
    n=min(8940,min(len(v) for v in rows.values()))
    matching,d2,d3=aligned(data)
    dump(out/"agreement.json",matching)
    write_csv(out/"both.csv",d2)
    write_csv(out/"three.csv",d3)
    sizes={k:r["n"] for k,r in matching.items()}
    print(n,matching,flush=True)
    manuscripts={}
    for label,ds in rows.items():
        manuscripts[label]=dict(complete=account(ds),fixed=account(ds[:n]),
                  windows_on_eligible_pairs=windows([r["identical"] for r in ds],n))
        write_csv(out/(label+".csv"),[dict(rank=i,in_panel=int(i<=n),**r)
                  for i,r in enumerate(ds,1) if any(r.get(k,0) for k in ("identical","marker","initial","both"))])
    dump(out/"same-exposure.json",manuscripts)
    print({k:[v["complete"]["n"],v["fixed"]["doubles"]] for k,v in manuscripts.items()},flush=True)
    reference=[one_text(k,p,n,sizes) for k,p in sorted(paths.items())]
    dump(out/"panel.json",reference)
    maximum=max(r["paged"] for r in reference)
    highs=sorted([(r["continuous"]["maximum"],r["book"]) for r in reference],reverse=True)
    print(maximum,highs[:3],flush=True)
    sample=read_pin(ROOT/"voynich_phase6/data/timm_generated_text.txt").decode()
    text=[s.split() for s in sample.splitlines() if s.strip() and not s.startswith("#")]
    pairs=[(a,b) for w in text for a,b in pairwise(w)]
    z=min(n,len(pairs))
    timm=dict(total=len(pairs),used=z,doubles=sum(a==b for a,b in pairs[:z]))
    reports=sim(data["ZL"],reserve,n)
    dump(out/"generated.json",dict(timm=timm,replicates=reports))
    result=dict(n=n,paged_max=maximum,window_max=highs[0][0],
        matched={k:v["fixed"]["doubles"] for k,v in manuscripts.items()},
        strong={k:dict(n=d["n"],manuscript=d["doubles"],
              paged_max=max(t["extra"][k]["paged"] for t in reference),
              window_max=max(t["extra"][k]["continuous"]["maximum"] for t in reference))
              for k,d in matching.items() if 0<d["n"]<=8940},
        generated={g:[min(vals),statistics.median(vals),max(vals)] for g in "AB"
                   if (vals:=[t["doubles"] for t in reports if t["group"]==g])},timm=timm)
    print(result,flush=True)
    dump(out/"comparison.json",result)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    a=ap.parse_args()
    go(a.external,a.out)
