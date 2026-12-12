"""Fresh controls. The evaluator sees the operation. The learner receives Line objects."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from collections import Counter
from dataclasses import replace
from pathlib import Path
import random
import string
import sys

from corpus import Line, EXTERNAL, BOOKS, book_words, dump, write_csv
from models import Normalizer
from evaluate import make_predictions, combined, seal_objects, require_disjoint

FAMS = ("unchanged","prefix","conditioned","replacement","mixed","random","reordered","copy")
EXACT = {"unchanged":"identity","prefix":"prefix","conditioned":"prefix","replacement":"replacement"}
ALPHA = string.ascii_lowercase


def permutation(r,avoid=None):
    while True:
        trial = "".join(r.sample(ALPHA,26))
        if not avoid or all(a!=b for a,b in zip(avoid,trial)):
            return trial


def wrap(words, layout):
    if layout=="fixed":
        return [words[i:i+8] for i in range(0,len(words),8)]
    if layout!="width":
        raise ValueError(layout)
    lines, buf, n = [], [], 0
    for w in words:
        if buf and n + len(w) + 1 > 42:
            lines.append(buf)
            buf,n=[],0
        n += len(w) + int(bool(buf))
        buf.append(w)
    if buf:
        lines.append(buf)
    return lines


def copier(n,r):
    """Non-linguistic imitation, using no text except the requested sample size."""
    def fresh():
        return r.choice(["","a","b","ci","te","p"]) + r.choice(
            ["ba","co","ta","gre","nu","olo","r","re","tte","l","k","mo"]) + r.choice(
            ["","a","o","e","ten","ri","roo","si","nen","x"])
    lex = [fresh() for _ in range(300)]
    out = []
    for i in range(n):
        u = r.random()
        if i and u<.53:
            w = out[-r.randint(1,min(i,70))]
        else:
            w = r.choice(lex) if u<.85 else fresh()
        if r.random()<.33:
            w = w[:r.randint(1,len(w))]+r.choice(["i","r","ne","s",""])
        out.append(w)
    return out


def prepare(words,layout,family,seed):
    r = random.Random(seed)
    plain = list(words)
    if family=="copy":
        plain = copier(len(words),r)
    if family=="reordered":
        r.shuffle(plain)
    base = permutation(r)
    repl = permutation(r,ALPHA)
    other = permutation(r,repl)
    prefix = r.sample(ALPHA,4)
    by_initial = {c:r.choice(prefix) for c in ALPHA}
    keys = dict(base=base,replacement=repl,other=other,marks=prefix,conditioned=by_initial,seed=seed)
    enc = str.maketrans(ALPHA,base)
    groups = wrap(plain,layout)
    obs, truth = [], {}
    for j,text in enumerate(groups):
        loc = "t"+str(j)
        ws = [w.translate(enc) for w in text]
        w = ws[0]
        truth[loc] = (w,text[0])
        if family in ("prefix","copy","reordered"):
            ws[0] = r.choices(prefix,[52,25,15,8])[0]+w
        elif family=="conditioned":
            ws[0] = by_initial[w[0]]+w
        elif family in ("replacement","mixed"):
            key = other if family=="mixed" and r.random()<.25 else repl
            ws[0] = key[ALPHA.index(w[0])] + w[1:]
        elif family=="random":
            ws[0] = r.choice(ALPHA)+w[1:]
        elif family!="unchanged":
            raise ValueError(family)
        obs.append(Line(loc, "b%04d"%(j//36),"p%04d"%(j//18),"A","1","T",
                        "P" if j%6==0 else "L", j%18==0,tuple(ws)))
    n = math.ceil(len(obs)/36)
    one, two = math.floor(n*.60)*36, math.floor(n*.75)*36
    fit,witness,test = obs[:one],obs[one:two],obs[two:]
    require_disjoint(fit,witness)
    require_disjoint(fit+witness,test)
    return fit,witness,test,keys,truth


def outputs(norm,lines):
    return [(l.loc,norm.output(l.first)) for l in lines if l.target]


def error_counts(announced,truth,keys):
    dec = str.maketrans(keys["base"],ALPHA)
    made = [(loc,w) for loc,w in announced if w is not None]
    exact = sum(w==truth[loc][0] for loc,w in made)
    if exact!=sum(w.translate(dec)==truth[loc][1] for loc,w in made):
        raise AssertionError("Inconsistent evaluator")
    return dict(n=len(announced),made=len(made),correct=exact,errors=len(made)-exact,
                precision=(exact/len(made)) if made else None,coverage=len(made)/max(1,len(announced)))


def joined(lines):
    return [replace(l,words=(l.words[0]+l.words[1],)+l.words[2:])
            if int(l.loc[1:])%5==0 and len(l.words)>1 else l for l in lines]


def one(words,layout,family,seed):
    fit,watch,test,keys,truth=prepare(words,layout,family,seed)
    norm = Normalizer(fit,watch)
    predicted = outputs(norm,test)
    sha = seal_objects(predicted)
    actual = error_counts(predicted,truth,keys)
    success = bool(norm.kind==EXACT.get(family) and actual["coverage"]>=.25
                   and (actual["precision"] or 0)>=.95)
    challenge = Normalizer(joined(fit),joined(watch))
    corrupted = joined(test)
    est = outputs(challenge,corrupted)
    damaged = {l.loc for l,q in zip(test,corrupted) if l.first!=q.first}
    stress = error_counts(est,truth,keys)
    stress["kind"] = challenge.kind
    stress["corrupted"] = len(damaged)
    stress["corrupted_only"] = error_counts([p for p in est if p[0] in damaged],truth,keys)
    # P1 and P2 are fitted independently from the normalizer. The witness is
    # available for normalizer checks only; both score models fit on fit alone.
    predictions = make_predictions(fit,test,"plain")
    pred_stats = combined(predictions,only_marked=False)
    return (dict(decision=norm.kind,good=success if family in EXACT else None,
                 fit_lines=len(fit),watch_lines=len(watch),test_lines=len(test),
                 mapping=norm.mapping,purity=norm.purity,fit=norm.fit,witness=norm.check,
                 normal=actual,stress=stress,prediction=pred_stats,
                 hashes={**predictions[-1],"normal":sha}),keys,predicted)


def summarize(cases):
    final = {}
    for fam in FAMS:
        subset=[v for v in cases if v["family"]==fam]
        if not subset:
            continue
        metrics = {}
        for test in ("normal","stress"):
            totals = {k:sum(v[test][k] for v in subset) for k in ("n","made","correct","errors")}
            totals["precision"] = totals["correct"]/totals["made"] if totals["made"] else None
            totals["coverage"] = totals["made"]/totals["n"]
            if test=="stress":
                totals["damaged"] = sum(v[test]["corrupted"] for v in subset)
                totals["damaged_attempts"] = sum(v[test]["corrupted_only"]["made"] for v in subset)
                totals["damaged_errors"] = sum(v[test]["corrupted_only"]["errors"] for v in subset)
            metrics[test] = totals
        p = {}
        for k in ("P1_P","P1_L","P2_P","P2_L"):
            values = [v["prediction"][k] for v in subset]
            den = sum(d["n"] for d in values)
            p[k] = dict(n=den, gain=sum(d["bits_gain"]*d["n"] for d in values)/den,
                        hits_gain=sum(d["hits_gain"] for d in values),
                        above_margin=sum(d["bits_gain"]>.05 for d in values),
                        exact_gained=sum(d["hits_gain"]>0 for d in values))
        final[fam] = dict(cases=len(subset),decisions=dict(Counter(v["decision"] for v in subset)),
                          good=sum(v["good"] for v in subset) if fam in EXACT else None,
                          stress_decisions=dict(Counter(v["stress"]["kind"] for v in subset)),
                          prediction=p,**metrics)
    if all(k in final and final[k]["cases"]==16 for k in FAMS):
        no_unstable = all(final[k]["decisions"].get("abstain",0)==16 for k in ("mixed","random"))
        gate = {}
        for f in EXACT:
            v = final[f]
            gate[f] = bool(no_unstable and v["good"]>=14 and
                           (v["normal"]["precision"] or 0.)>=.95 and v["normal"]["coverage"]>=.25)
        final["gate"] = dict(no_unstable_accepted=no_unstable,families=gate,
                     prefix_all=all(gate[f] for f in ("unchanged","prefix","conditioned")),
                     replacement_with_identity=gate["unchanged"] and gate["replacement"])
    return final


def run(folder,out):
    if out.exists():
        raise FileExistsError(f"Use a fresh location, {out} already exists")
    out.mkdir(parents=True)
    cases, keylog, points = [], {}, []
    condition = 0
    for book in BOOKS:
        all_words = book_words(folder,book)
        for first in (1000,21000):
            words = all_words[first:first+18000]
            if len(words)!=18000:
                raise ValueError("Insufficient known words")
            for layout in ("fixed","width"):
                for j,fam in enumerate(FAMS):
                    seed = 1212000+100*condition+j
                    val,key,ann = one(words,layout,fam,seed)
                    name = f"C{condition:02d}-{fam}"
                    cases.append(dict(id=name,book=book,offset=first,layout=layout,family=fam,**val))
                    keylog[name] = key
                    # No whole source passages redistributed. Predictions and truth can be regenerated.
                    points.append(dict(id=name,normal=val["hashes"]["normal"],
                                       initial_points=val["hashes"]["initial_points"],
                                       context_points=val["hashes"]["context_points"]))
                condition+=1
                print(f"{condition}/16 control blocks",flush=True)
    dump(out/"keys.json",keylog)
    dump(out/"cases.json",cases)
    write_csv(out/"forecast-hashes.csv",points)
    final = summarize(cases)
    dump(out/"summary.json",final)
    print("Calibration gates",final["gate"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    run(args.external,args.out)
