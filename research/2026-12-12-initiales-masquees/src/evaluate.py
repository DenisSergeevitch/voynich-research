"""Paired forecasts and scoring. No target values are passed into model.predict."""
from __future__ import annotations
from collections import Counter, defaultdict
from pathlib import Path
from itertools import groupby
import csv
import hashlib
import json
import math
import numpy as np

from corpus import alphabet, dump, write_csv, printable
from models import P1, P2, KNOWN_MARKS, InitialModel, ContextModel, initial_q, context_q

SEED = 512121


def require_disjoint(fit,test):
    if not fit or not test:
        raise ValueError("Empty fold")
    for col in ("sheet","folio","page","loc"):
        if {getattr(l,col) for l in fit} & {getattr(l,col) for l in test}:
            raise ValueError("Shared "+col)


def base_row(l):
    return dict(locus=l.loc,sheet=l.sheet,folio=l.folio,group=l.group,hand=l.hand,
                section=l.section,role=l.role,opener=int(l.opener),length=len(l.first))


def seal_objects(rows):
    h = hashlib.sha256()
    for row in rows:
        h.update(json.dumps(row,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode() + b"\n")
    return h.hexdigest()


def make_predictions(fit, test, tr, directory=None, do_context=True):
    """Commit point forecasts before comparing with hidden fields. P1 run precedes P2."""
    require_disjoint(fit,test)
    if directory is not None:
        directory = Path(directory)
        directory.mkdir(exist_ok=True,parents=True)
    im = InitialModel(fit,alphabet(tr))
    labels = [l for l in test if l.target]
    if not labels:
        raise ValueError("Empty initial test")
    submitted = []
    for l in labels:
        q = initial_q(l)
        p = im.predict(q)
        points = {model:im.point(prob) for model,prob in zip(P1,p)}
        row = base_row(l)
        row.update(tail=q.tail,novel=im.novel(q))
        for m in P1:
            row[m+"_hat"] = points[m]
        submitted.append((row,p))
    a = [row for row,_ in submitted]
    seals = {"initial_points":seal_objects(a)}
    if directory is not None:
        write_csv(directory/"P1-forecasts.csv",a)
        seals["initial_distributions"] = seal_objects(
            [[x.tolist() for x in p] for _,p in submitted])
    if not do_context:
        ctx = []
    else:
        cm = ContextModel(fit)
        ctx = []
        for l in labels:
            if not l.pair(0):
                continue
            q = context_q(l)
            p = cm.predict(q)
            row = base_row(l)
            row.update(word=q.word,designated=int(tr not in ("GC","plain") and q.word[0] in KNOWN_MARKS[q.role]))
            for m,prob in zip(P2,p):
                row[m+"_hat"] = prob.best
            if directory is not None:
                row.update(cm.features(q))
            ctx.append((row,p))
        b = [row for row,p in ctx]
        seals["context_points"] = seal_objects(b)
        if directory is not None:
            write_csv(directory/"P2-forecasts.csv",b)
    if directory is not None:
        dump(directory/"forecast-hashes.json",seals)
    # The true target is deliberately read only here. Each task's fit sees just the training fold.
    refs = {l.loc:l for l in labels}
    if len(refs)!=len(labels):
        raise ValueError("Duplicate test locus")
    r1,r2 = [],[]
    for row,p in submitted:
        y = refs[row["locus"]].first[0]
        r = dict(row,y=y)
        for m,prob in zip(P1,p):
            r[m+"_hit"] = int(r[m+"_hat"]==y)
            r[m+"_bits"] = -math.log2(prob[im.index[y]])
            r[m+"_top_p"] = float(prob.max())
        r1.append(r)
    for row,p in ctx:
        y = refs[row["locus"]].words[1]
        r = dict(row,y=y,novel=int(y not in cm.vocab))
        for m,prob in zip(P2,p):
            r[m+"_hit"] = int(r[m+"_hat"]==y)
            r[m+"_bits"] = -math.log2(prob.prob(y))
            r[m+"_top_p"] = prob.prob(prob.best)
        r2.append(r)
    if directory is not None:
        write_csv(directory/"P1-scores.csv",r1)
        write_csv(directory/"P2-scores.csv",r2)
    return r1,r2,seals


def sign_test(arr):
    """Right tail, exact for at most 22 nonzero paired clusters. Zero differences cancel."""
    a = np.asarray(arr, dtype=float)
    a = a[a != 0]
    if not len(a):
        return 1.
    target = float(a.sum()) - 1e-12 * max(1,float(np.abs(a).sum()))
    if len(a) <= 22:
        # Meet in the middle. Enumeration independent of floating order at threshold.
        def totals(b):
            v = np.array([0.])
            for x in b:
                v = np.concatenate((v+x,v-x))
            return v
        half = len(a)//2
        x,y = totals(a[:half]), np.sort(totals(a[half:]))
        wins = (len(y)-np.searchsorted(y,target-x,side="left")).sum()
        return float(wins/2**len(a))
    rnd = np.random.default_rng(SEED)
    count=1
    for k in range(0,199999,5000):
        signs = rnd.integers(0,2,size=(min(5000,199999-k),len(a)),dtype=np.int8)*2-1
        count += int(((signs*a).sum(axis=1)>=target).sum())
    return count/200000


def holm(pvalues):
    ordered = sorted(pvalues,key=pvalues.get)
    out = {}
    high = 0.
    for i,k in enumerate(ordered):
        high = max(high,min(1.,(len(ordered)-i)*pvalues[k]))
        out[k] = high
    return out


def mean(x):
    return math.fsum(x)/len(x) if len(x) else None


def summary(rows,task,uncertainty=False,contrast=None):
    if not rows:
        return {"n":0}
    methods = P1 if task==1 else P2
    a,b = contrast or (("full","len") if task==1 else ("strip","keep"))
    d = [r[b+"_bits"] - r[a+"_bits"] for r in rows]
    h = [r[a+"_hit"] - r[b+"_hit"] for r in rows]
    paired = defaultdict(lambda:[0,0.,0])
    for i,r in enumerate(rows):
        x = paired[r["sheet"]]
        x[0]+=1
        x[1]+=d[i]
        x[2]+=h[i]
    sheets = sorted(paired)
    v = np.array([paired[k] for k in sheets],dtype=float)
    result = dict(n=len(rows),sheets=len(sheets),
        folios=len(set(r["folio"] for r in rows)),novel=sum(r["novel"] for r in rows),
        informative=int((v[:,1]!=0.).sum()),changed_prob=sum(x!=0. for x in d),
        won_sheets=int((v[:,1]>0).sum()),bits_gain=mean(d),hits_gain=sum(h),
        wins=h.count(1),losses=h.count(-1),
        hits={m:sum(r[m+"_hit"] for r in rows) for m in methods},
        bits={m:mean([r[m+"_bits"] for r in rows]) for m in methods})
    if task==2 and "att_whole" in rows[0]:
        match = [r for r in rows if r["matched_n"]]
        result["lexicon"] = dict(whole=sum(r["att_whole"] for r in rows),
           rest=sum(r["att_rest"] for r in rows), matched_n=len(match),
           matched_rate=mean([r["matched_hits"]/r["matched_n"] for r in match]),
           rest_in_matched=sum(r["att_rest"] for r in match),
           novel_successor=sum(r["novel"] for r in rows),
           with_keep_pairs=sum(r["pairs_whole"]>0 for r in rows),
           with_strip_pairs=sum(r["pairs_rest"]>0 for r in rows))
    if uncertainty:
        result["by_sheet"] = {k:dict(n=x[0],bits_gain=x[1]/x[0],hits_gain=x[2])
                              for k,x in sorted(paired.items())}
        result["p"] = sign_test(v[:,1])
        ids = np.random.default_rng(SEED).integers(0,len(v),size=(9999,len(v)))
        z = v[ids].sum(axis=1)
        result["bits_ci"] = [float(i) for i in np.quantile(z[:,1]/z[:,0],[.025,.975])]
        result["precision_delta_ci"] = [float(i) for i in np.quantile(z[:,2]/z[:,0],[.025,.975])]
        result["drop_quire"] = {q:mean([d[i] for i,r in enumerate(rows) if r["sheet"][0]!=q])
                                 for q in sorted(set(k[0] for k in sheets))}
    return result


def combined(raw, only_marked=True, uncertainty=False):
    return {f"P{task}_{r}":summary(
            [x for x in raw[task-1] if x["role"]==r and
             (task==1 or not only_marked or x["designated"])],task,uncertainty)
           for task in (1,2) for r in ("P","L")}


def inspect_decisions(stats):
    result = {}
    for task in (1,2):
        keys = [f"P{task}_{r}" for r in ("P","L")]
        ps = holm({k:stats["ZL"][k].get("p",1.) for k in keys})
        for k in keys:
            z,it = stats["ZL"][k], stats["IT"][k]
            checks = dict(gain=z.get("bits_gain",-1)>.05,
                          exact_count=z.get("hits_gain",-1)>0 if task==1 else z.get("hits_gain",-1)>=0,
                          enough=z.get("informative",0)>=8,
                          holm=ps[k]<.05,
                          IT_gain=it.get("bits_gain",-1)>0)
            if task==2:
                checks["rivals"] = bool(z["n"]) and all(z["bits"]["strip"]<z["bits"][u]
                                         for u in ("end","start","replace","freq"))
            result[k] = dict(p_holm=ps[k],checks=checks,pass_statistical=all(checks.values()))
    return result
