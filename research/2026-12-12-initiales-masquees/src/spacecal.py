"""Fresh literary and message-free controls with no test spaces or counts."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
from itertools import pairwise
import argparse
import json
from corpus import EXTERNAL,dump,write_csv
from boundary import Guided,Unspaced,cutpoints,split_at
from models import Normalizer
from calibration import ALPHA,FAMS,EXACT,prepare
from evaluate import require_disjoint,seal_objects
from extra_books import segments


MODS=("pair","guided","blind","blind0")


def calls(guide,blind,stream):
    return dict(pair=guide.pairs.predict(stream),guided=guide.predict(stream),
                blind=blind.predict(stream),blind0=blind.first_pass(stream))


def pack(guess):
    return {k:{"cuts":x.cuts,"confidence":x.first_p} for k,x in guess.items()}


def measure(gold,forecasts):
    n=len(gold)
    if not n:
        return {"n":0}
    if set(gold)!=set(forecasts):
        raise ValueError("Forecasts must be complete")
    a,b,c,first,whole=0,0,0,0,0
    intervals=0
    for k,words in gold.items():
        q=forecasts[k]
        true=cutpoints(words)
        stop=q.cuts[0] if q.cuts else sum(map(len,words))
        first+=int(stop==len(words[0]))
        whole+=int(q.cuts==true)
        a+=len(set(true)&set(q.cuts))
        b+=len(q.cuts)
        c+=len(true)
        intervals+=sum(map(len,words))-1
    return dict(n=n,intervals=intervals,first=first,whole=whole,tp=a,fp=b-a,fn=c-a,
            precision=a/b if b else None,recall=a/c if c else None,f1=2*a/(b+c) if b+c else None)


def score_models(gold,forecasts,mode):
    res={m:measure(gold,{loc:f[m] for loc,f in forecasts.items()}) for m in MODS}
    res["mode"]=dict(n=len(gold),length=mode,
        first=sum(min(sum(map(len,w)),mode)==len(w[0]) for w in gold.values()))
    return res


def passes(rec):
    return bool(rec["n"] and rec["first"]/rec["n"]>=.75 and (rec["f1"] or 0)>=.8)


def trial(words,layout,family,seed):
    train,watch,test,key,truth=prepare(words,layout,family,seed)
    model=Guided([l.words for l in train],ALPHA)
    unguided=Unspaced(["".join(l.words) for l in train],ALPHA)
    norm=Normalizer(train,watch)
    forecasts={}
    outputs={}
    for l in test:
        stream="".join(l.words)
        gs=calls(model,unguided,stream)
        forecasts[l.loc]=gs
        guessed=gs["guided"]
        w=split_at(stream,guessed.cuts)[0]
        outputs[l.loc]=(norm.output(w) if guessed.first_p>=.97 and len(w)>=2 else None)
    sealed=seal_objects([(loc,pack(gs),outputs[loc]) for loc,gs in forecasts.items()])
    # Only the evaluator uses the concealed key or boundaries.
    metrics=score_models({l.loc:l.words for l in test},forecasts,model.mode)
    eligible=[l for l in test if len(l.first)>=2]
    sub=[(l.loc,outputs[l.loc]) for l in eligible if outputs[l.loc] is not None]
    decoder=str.maketrans(key["base"],ALPHA)
    correct=sum(x==truth[loc][0] for loc,x in sub)
    if correct!=sum(x.translate(decoder)==truth[loc][1] for loc,x in sub):
        raise AssertionError("Evaluation disagreement")
    precision=correct/len(sub) if sub else None
    coverage=len(sub)/len(eligible)
    good=(family in EXACT and norm.kind==EXACT[family] and (precision or 0)>=.95 and coverage>=.25)
    operation=dict(kind=norm.kind,eligible=len(eligible),output=len(sub),correct=correct,
       excluded_one_char_outputs=sum(outputs[l.loc] is not None and len(l.first)==1 for l in test),
       eligible_surface_singletons=sum(len(l.first)==1 for l in test),
       errors=len(sub)-correct,coverage=coverage,precision=precision,passed=good)
    return dict(family=family,layout=layout,seed=seed,n_fit=len(train),n_check=len(watch),n_test=len(test),
           performance=metrics,operation=operation,sha256=sealed),key


def aggregate(ms):
    if not ms:
        raise ValueError("No runs")
    n=sum(r["n"] for r in ms)
    f=sum(r["first"] for r in ms)
    result=dict(n=n,first=f,first_rate=f/n)
    if "tp" not in ms[0]:
        return result
    a,b,c=(sum(r[k] for r in ms) for k in ("tp","fp","fn"))
    total=sum(r["whole"] for r in ms)
    result.update(whole=total,whole_rate=total/n,tp=a,fp=b,fn=c,
             precision=a/(a+b) if a+b else None,recall=a/(a+c) if a+c else None,
             f1=2*a/(2*a+b+c) if 2*a+b+c else None,
             success=sum(passes(r) for r in ms),
             full_success=sum(passes(r) and r["whole"]/r["n"]>=.9 for r in ms))
    return result


def report(data):
    res={}
    for family in FAMS:
        rs=[r for r in data if r["family"]==family]
        if len(rs)!=16:
            raise ValueError("Incomplete controls")
        ops=[r["operation"] for r in rs]
        op={k:sum(r[k] for r in ops) for k in (
             "eligible","output","correct","errors","passed","excluded_one_char_outputs")}
        op.update(accepted=sum(r["kind"]!="abstain" for r in ops),
             kinds=dict(Counter(r["kind"] for r in ops)),
             prec=op["correct"]/op["output"] if op["output"] else None,cov=op["output"]/op["eligible"])
        res[family]=dict(controls=len(rs),operation=op,
              **{m:aggregate([r["performance"][m] for r in rs]) for m in (*MODS,"mode")})
    return res


def main(folder,out):
    if out.exists():
        raise FileExistsError("Select a fresh run folder")
    out.mkdir(parents=True)
    cases,keys=[],[]
    for i,(book,start,v) in enumerate(segments(folder)):
        for j,layout in enumerate(("fixed","width")):
            for fi,family in enumerate(FAMS):
                seed=1213000+100*(i*2+j)+fi
                result,key=trial(v,layout,family,seed)
                cases.append(dict(book=book,start=start,**result))
                keys.append(key)
            print("cases",len(cases),flush=True)
    dump(out/"controls.json",cases)
    dump(out/"evaluator-keys.json",keys)
    results=report(cases)
    dump(out/"summary.json",results)
    for fam,v in results.items():
        print(fam,v["guided"]["success"],v["blind"]["success"],v["operation"]["passed"],
              v["operation"]["kinds"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    args=p.parse_args()
    main(args.external,args.out)
