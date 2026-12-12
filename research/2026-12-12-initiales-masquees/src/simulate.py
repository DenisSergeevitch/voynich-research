"""Predict message-free controls with the same scoring code. No modification of upstream files."""
from __future__ import annotations
import argparse
from collections import Counter
from dataclasses import replace
import json
import sys
from pathlib import Path
import statistics
from itertools import groupby
from corpus import (EXTERNAL, PREVIOUS, ROOT, read_pin, dump, load_corpus, printable,
                    to_units, Line, describe)
from evaluate import combined, make_predictions, seal_objects, summary, require_disjoint

def generator_module():
    read_pin(PREVIOUS/"fabriquer4.py")
    sys.path.insert(0,str(PREVIOUS))
    import fabriquer4 as gen
    return gen


def learn_training(lines,order):
    count=Counter(printable(w,"ZL") for l in lines for w in l.words if w)
    ordinary=Counter(printable(w[0],"ZL") for l in lines for w in l.interiors())
    no=sum(ordinary.values())
    marks={}
    for name,role in (("debut","L"),("paragraphe","P")):
        init=Counter(printable(l.first[0],"ZL") for l in lines
                     if l.role==role and len(l.words)>1 and l.first)
        n=sum(init.values())
        marks[name]={s:v/n-ordinary[s]/no for s,v in init.items() if v/n-ordinary[s]/no>.01}
    return count.most_common(order),marks


def masked_template(lines):
    # A fixed mask and slot geometry. No observed tokens are passed to the generator.
    return [replace(l,words=tuple(None if w is None else "*" for w in l.words)) for l in lines]


def generate(gen,template,res,marks,settings,seed):
    page_lines=[list(group) for page,group in groupby(template,key=lambda l:l.page)]
    layout=[[(len(l.words),l.role=="P") for l in group]for group in page_lines]
    gen.F3.CHAINE.clear()
    gen.F3.CHAINE.update(gen.F3.apprendre(res))
    blocks=gen.fabriquer(layout,res,settings,marks,seed)
    out=[]
    for src,block in zip(page_lines,blocks,strict=True):
        for l,ws in zip(src,block,strict=True):
            new=tuple(to_units(w,"ZL") if mask else None for w,mask in zip(ws,l.words,strict=True))
            if any((v is None)!=(u is None) for v,u in zip(new,l.words)):
                raise ValueError("Mismatched synthetic legibility")
            out.append(replace(l,words=new))
    if len(template)!=len(out):
        raise ValueError("Mismatched layout")
    return out


def sim_data(train,test,seed,gen=None):
    gen=gen or generator_module()
    require_disjoint(train,test)
    settings=json.loads(read_pin(PREVIOUS/"REGLAGES6_A.json"))
    index={}
    info={}
    for gno,g in enumerate(("A","B")):
        tr=[l for l in train if l.group==g]
        te=[l for l in test if l.group==g]
        res,marks=learn_training(tr,settings["reserve"])
        info[g]=dict(train_lexicon_hash=seal_objects(res),first_mark_weights=marks,
                     train_lines=len(tr),test_lines=len(te))
        for off,part in ((0,tr),(100,te)):
            for line in generate(gen,masked_template(part),res,marks,settings,seed+1000*gno+off):
                index[line.loc]=line
    return [index[l.loc] for l in train],[index[l.loc] for l in test],info


def timm():
    """A supplementary line-only run. There are no paragraph annotations in this file."""
    data=read_pin(ROOT/"voynich_phase6"/"data"/"timm_generated_text.txt").decode()
    text=[row.split() for row in data.splitlines() if row.strip() and not row.startswith("#")]
    lines=[]
    for i,row in enumerate(text):
        page="t"+str(i//29)
        lines.append(Line(f"t-{i}",page,page,"T","?","?","L",i%29==0,
                          tuple(to_units(w,"ZL") for w in row)))
    fit=[l for l in lines if int(l.page[1:])%3]
    test=[l for l in lines if not int(l.page[1:])%3]
    raw=make_predictions(fit,test,"ZL")
    return dict(n=len(lines),layout="29 lines as recorded. P and L not specified. All pooled.",
                initial=summary(raw[0],1),next_all=summary(raw[1],2),
                next_dys=summary([r for r in raw[1] if r["designated"]],2))


def aggregate(items):
    def triple(x):
        return [min(x),statistics.median(x),max(x)]
    out={}
    for key in sorted(items[0]["metrics"]):
        rs=[r["metrics"][key] for r in items]
        alt,base=("full","len") if key.startswith("P1") else ("strip","keep")
        out[key] = dict(n=triple([x["n"] for x in rs]), gain=triple([x["bits_gain"] for x in rs]),
            delta_accuracy=triple([x["hits_gain"]/x["n"] for x in rs]),
            acc_model=triple([x["hits"][alt]/x["n"] for x in rs]),
            acc_base=triple([x["hits"][base]/x["n"] for x in rs]),
            positive=sum(x["bits_gain"]>0 for x in rs))
    return out


def run(folder,out):
    if out.exists():
        raise FileExistsError("Select a fresh directory")
    out.mkdir(parents=True)
    gen=generator_module()
    corpora, reserve,_,_=load_corpus(folder)
    fit=[l for l in corpora["ZL"] if l.sheet not in reserve]
    test=[l for l in corpora["ZL"] if l.sheet in reserve]
    records=[]
    for seed in range(1212600,1212620):
        f,t,info=sim_data(fit,test,seed,gen)
        raw=make_predictions(f,t,"ZL")
        records.append(dict(seed=seed,metrics=combined(raw),unrestricted=combined(raw,False),
                            hashes=raw[2],train=describe(f),test=describe(t)))
        if seed%5==4:print(len(records),"of 20",flush=True)
    dump(out/"generator-inputs.json",info)
    dump(out/"replicates.json",records)
    dump(out/"Timm.json",timm())
    result=aggregate(records)
    dump(out/"summary.json",result)
    for k,v in result.items():
        print(k,[round(x,4) for x in v["gain"]],[round(x,4) for x in v["delta_accuracy"]])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    run(args.external,args.out)
