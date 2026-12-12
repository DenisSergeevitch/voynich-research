"""Calibrate against hidden plaintext without selecting keys on held-out performance."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import tempfile
from collections import defaultdict
from corpus import EXTERNAL,dump,write_csv,load_corpus,HOME,digest
from constraints import build
from hidden import (plan,streams,cases,hide,subset,sizes,geometry,negative,sha,FAMILIES,SCRIPTS)
from search import (lm_build,recover,reference_spacing,segment,score_text,readout,SETTINGS,apply)

LANGS=("latin","italien")
METHODS=("one","two")


def setup(folder):
    ref,texts=streams(folder)
    data,audit=plan(ref,texts)
    if audit!=json.loads((HOME/"resultats/17-passages/passages.json").read_text()):
        raise ValueError("Passages differ from locked file")
    corpora,res,*_=load_corpus(folder)
    return ref,data,corpora,res


def evaluation(exe,model,lp,spacer,versions,truth,settings):
    training,test=versions
    selected={}
    for method in METHODS:
        selected[method]=recover(exe,model,lp,training,method,settings)
    scores={}
    for method in METHODS:
        key,optimization=selected[method]
        r=readout(test,method,key,lp,spacer if truth else None,truth)
        if truth:
            exact=[a=="".join(b) for a,b in zip(apply(test,method,key),truth)]
            r["accuracy"]["full_lines_letters"]=sum(exact)
        scores[method]=dict(**optimization,**r)
    return scores


def compact(v):
    row={k:v[k] for k in ("id","lang","source","group","script","kind")}
    for m in METHODS:
        entry=v["result"][m]
        r=entry.get("accuracy",{})
        row.update({m+"_bits":entry["score"]["bits"],m+"_gain":entry["order_gain"],
                    m+"_missing":entry["missing_letters"],m+"_letters":r.get("accuracy",""),
                    m+"_f1":r.get("f1",""),m+"_words":r.get("word_accuracy","")})
    row["advantage_two"]=row["one_bits"]-row["two_bits"]
    return row


def collect(data,corpora,res,mode):
    for meta in cases(mode):
        tag,source,g,tr,seed=meta
        fit,_=subset(corpora[tr],res,g)
        for kind in FAMILIES:
            versions,truth,info=hide(data,meta,sizes(fit),kind)
            for lang in (LANGS if kind=="two" else (source,)):
                name=f"{tag}-{tr}-{kind}-{lang}"
                yield dict(id=name,source=source,lang=lang,group=g,script=tr,kind=kind,
                          inputs=info),versions,truth
    for g in "AB":
        for tr in SCRIPTS:
            versions=negative(corpora["ZL"],res,tr,g)
            info=dict(seed=1212980,fit=geometry(versions[0]),test=geometry(versions[1]))
            for lang in LANGS:
                yield dict(id=f"copy-{g}-{tr}-{lang}",source="copy",lang=lang,group=g,script=tr,
                           kind="copy",inputs=info),versions,None


def run(folder,out,mode,settings=SETTINGS):
    if out.exists():
        raise FileExistsError("Use a new directory")
    ref,data,corpora,res=setup(folder)
    out.mkdir(parents=True)
    examples=list(collect(data,corpora,res,mode))
    summary=[]
    oracles={}
    models={}
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"key_search")
        for lang in LANGS:
            model=Path(tmp)/lang
            lp,h=lm_build(ref[lang],model)
            models[lang]=h
            spacer=reference_spacing(ref[lang])
            for info,versions,truth in examples:
                if info["lang"]!=lang:
                    continue
                if truth and info["source"]==lang:
                    token=info["inputs"]["clear_test"]
                    if token not in oracles:
                        pred=segment(["".join(ws) for ws in truth],spacer)
                        oracles[token]=dict(label=info["inputs"]["name"],script=info["script"],
                                            accuracy=score_text(pred,truth))
                result=evaluation(exe,model,lp,spacer,versions,truth,settings)
                item=dict(**info,result=result)
                dump(out/"key_records"/(info["id"]+".json"),item)
                row=compact(item)
                summary.append(row)
                def fmt(x):
                    return "" if x=="" else f"{x:.3f}"
                print(info["id"],*(fmt(row[k]) for k in ("one_bits","two_bits","two_gain",
                      "one_letters","two_letters","two_f1","two_words")),flush=True)
    write_csv(out/"controls.csv",summary)
    dump(out/"spacing-oracle.json",oracles)
    dump(out/"snapshot.json",dict(mode=mode,models=models,settings=settings,orders=5,
            runs=len(summary),source_sha256={q:digest(Path(__file__).with_name(q).read_bytes())
                for q in ("key_controls.py","search.py","key_search.cpp","hidden.py","boundary.py","clear.py")}))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--mode",choices=["pilot","final"],required=True)
    a=ap.parse_args()
    run(a.external,a.out,a.mode)
