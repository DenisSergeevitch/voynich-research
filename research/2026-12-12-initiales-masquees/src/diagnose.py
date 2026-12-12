"""After-test diagnostics of first-glyph dependence and grouped robustness."""
from __future__ import annotations
import argparse
import math
from pathlib import Path
from collections import Counter, defaultdict
from dataclasses import replace
import numpy as np
from corpus import EXTERNAL, alphabet, load_corpus, dump, write_csv, printable, Line
from models import InitialModel, initial_q, strata, InitialQ
from evaluate import combined, make_predictions, require_disjoint, summary, mean


def details(fit,test,tr):
    im=InitialModel(fit,alphabet(tr))
    ordinary=[replace(l,role="L",opener=False,words=(w,"*"))
              for l in fit for w in l.interiors() if len(w)>1]
    interior=InitialModel(ordinary,alphabet(tr))
    out=[]
    for l in test:
        if not l.target:
            continue
        q=initial_q(l)
        parts=strata(q)
        pos,base,full=im.predict(q)
        first=im.update(q.role,parts[7],base,15)
        both=im.update(q.role,parts[10],first,15)
        internal=interior.predict(replace(q,opener=False,role="L"))[2]
        d=dict(locus=l.loc,role=l.role,group=l.group,hand=l.hand,section=l.section,
               sheet=l.sheet,folio=l.folio,novel=im.novel(q),visible=printable(q.tail,tr),
               visible_first=printable(q.tail[0],tr),target=printable(l.first[0],tr))
        for k,v in (("pos",pos),("len",base),("first",first),("both",both),
                    ("full",full),("interior",internal)):
            d[k]=printable(im.point(v),tr)
            d[k+"_hit"]=int(d[k]==d["target"])
            d[k+"_bits"]=-math.log2(v[im.index[l.first[0]]])
        out.append(d)
    return out


def report(rows):
    def stats(a):
        if not a:
            return {"n":0}
        return dict(n=len(a),
            hits={k:sum(r[k+"_hit"] for r in a) for k in ("pos","len","first","both","full","interior")},
            bits={k:mean([r[k+"_bits"] for r in a]) for k in ("pos","len","first","both","full","interior")},
            hits_gain=sum(r["full_hit"]-r["len_hit"] for r in a),
            bits_gain=mean([r["len_bits"]-r["full_bits"] for r in a]),
            distinct=len(set(r["target"]+r["visible"] for r in a)))
    totals={}
    for role in ["P","L"]:
        subset=[x for x in rows if x["role"]==role]
        cells={"all":subset, "no_f23":[x for x in subset if x["folio"]!="f23"],
               "o":[x for x in subset if x["visible_first"]=="o"],
               "non_o":[x for x in subset if x["visible_first"]!="o"],
               "unseen_non_o":[x for x in subset if x["visible_first"]!="o" and x["novel"]],
               "unseen":[x for x in subset if x["novel"]]}
        for k in ("target","visible_first","full"):
            for v in sorted(set(x[k] for x in subset)):
                cells[k+"_"+v]=[x for x in subset if x[k]==v]
        totals[role]={k:stats(v) for k,v in cells.items()}
    return totals


def cross_quire(lines,tr):
    items = [[],[]]
    by = {}
    for q in sorted(set(l.sheet[0] for l in lines)):
        fit=[l for l in lines if l.sheet[0]!=q]
        test=[l for l in lines if l.sheet[0]==q]
        if not any(l.target for l in test):
            continue
        raw=make_predictions(fit,test,tr)
        by[q]=combined(raw,tr!="GC")
        for k in (0,1):
            items[k].extend(raw[k])
    if len(items[0])!=sum(l.target for l in lines):
        raise ValueError("Incomplete cross-validation")
    overall=combined(items,tr!="GC")
    return dict(by_quire=by,all=overall)


def main(folder,out):
    if out.exists():
        raise FileExistsError("Fresh output required")
    out.mkdir(parents=True)
    corpora,reserve,_,_=load_corpus(folder)
    summ,full={},{}
    for tr in ("ZL","IT","GC"):
        train=[l for l in corpora[tr] if l.sheet not in reserve]
        test=[l for l in corpora[tr] if l.sheet in reserve]
        require_disjoint(train,test)
        rows=details(train,test,tr)
        write_csv(out/(tr+"-initials.csv"),rows)
        summ[tr]=report(rows)
        full[tr]=cross_quire(corpora[tr],tr)
        print(tr, "ablation",summ[tr]["L"]["all"]["hits"],"cross-validated",
              [(k,v["n"],round(v["bits_gain"],3),v["hits_gain"]) for k,v in full[tr]["all"].items()],flush=True)
    dump(out/"ablation.json",summ)
    dump(out/"cross-quire.json",full)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    main(args.external,args.out)
