"""Locked initial and neighbor tasks on a new internal sheet allocation."""
from __future__ import annotations
import argparse
from collections import Counter
from pathlib import Path
import json
import math
from corpus import alphabet, load_corpus, EXTERNAL, digest, dump, write_csv, printable
from evaluate import combined, make_predictions, summary, inspect_decisions
from models import Normalizer


def training_diagnostic(fit,tr):
    key = lambda b: digest(("MS408-initial-v1|" + b).encode())
    sheets = sorted({l.sheet for l in fit}, key=key)
    keep = set(sheets[:len(sheets)*3//4])
    out = {}
    for role in ("both","P","L"):
        subset = [l for l in fit if role=="both" or l.role==role]
        norm = Normalizer([l for l in subset if l.sheet in keep],
                          [l for l in subset if l.sheet not in keep],alphabet(tr))
        out[role] = dict(fit=norm.fit,check=norm.check,purity=norm.purity,
                         decision=norm.kind,mapping=norm.mapping)
    return out


def diagnostic(r1,r2):
    out = {}
    for task,rows in enumerate((r1,r2),1):
        for role in ("P","L"):
            target = [r for r in rows if r["role"]==role and (task==1 or r["designated"])]
            q = {}
            for by in ("group","hand","section","opener","novel"):
                q[by] = {str(k):summary([r for r in target if r[by]==k],task)
                         for k in sorted(set(r[by] for r in target))}
            if task==2:
                q["by_initial"] = {k:summary([r for r in target if r["word"][0]==k],task)
                                    for k in sorted(set(r["word"][0] for r in target))}
            out[f"P{task}_{role}"]=q
    return out


def agreement(a,b):
    byloc = {l.loc:l for l in b}
    r1,r2=set(),set()
    for l in a:
        other = byloc.get(l.loc)
        if not other or not l.target or not other.target:
            continue
        if l.role==other.role and l.first==other.first:
            r1.add(l.loc)
            if l.pair(0) and other.pair(0) and l.words[1]==other.words[1]:
                r2.add(l.loc)
    return r1,r2


def run(folder,out):
    if out.exists():
        raise FileExistsError("Choose a fresh directory")
    corpora, reserve, counts, mapping = load_corpus(folder)
    out.mkdir(parents=True)
    common = agreement(corpora["ZL"],corpora["IT"])
    result,extra,sens,shared,norm = {},{},{},{},{}
    for tr,lines in corpora.items():
        fit=[l for l in lines if l.sheet not in reserve]
        test=[l for l in lines if l.sheet in reserve]
        if tr in ("ZL","IT","GC"):
            norm[tr]=training_diagnostic(fit,tr)
        raw = make_predictions(fit,test,tr,out/tr)
        marked = tr!="GC"
        result[tr] = combined(raw,marked,True)
        extra[tr] = combined(raw,False,False)
        if tr in ("ZL","IT"):
            shared[tr] = combined([[r for r in a if r["locus"] in mask]
                                   for a,mask in zip(raw[:2],common)],True,True)
            dump(out/tr/"strata.json",diagnostic(*raw[:2]))
    for policy in ("split","join"):
        alt, reserve2, _, _ = load_corpus(folder,policy)
        if reserve!=reserve2:
            raise ValueError("Fold mismatch after sensitivity change")
        sens[policy] = {}
        for tr in ("ZL","IT","GC"):
            fit=[l for l in alt[tr] if l.sheet not in reserve]
            test=[l for l in alt[tr] if l.sheet in reserve]
            sens[policy][tr] = combined(make_predictions(fit,test,tr),tr!="GC",False)
    dump(out/"statistical-gates.json",inspect_decisions(result))
    dump(out/"summary.json",result)
    dump(out/"all-initials.json",extra)
    dump(out/"same-loci.json",shared)
    dump(out/"space-variants.json",sens)
    dump(out/"normalizer-train-only.json",norm)
    for tr,t in result.items():
        for k,d in sorted(t.items()):
            print(tr,k,d["n"],round(d["bits_gain"],4),d["hits_gain"],round(d["p"],6))
    print("Statistical gate",inspect_decisions(result))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    run(args.external,args.out)
