"""Blind recovery of marker dependencies with paired channels and fresh draws."""
from __future__ import annotations
import math
import json
import random
import argparse
from collections import Counter
from pathlib import Path
from dataclasses import replace
from statistics import median
from corpus import dump,write_csv
from qdata import Left,Event,marks,take
from qleft import qpred,qscore,primary,qi
from qright import forward
from evaluate import seal_objects

SIZES=((5521,4428,96,374,8,26),(3236,2540,62,321,14,22))
NAMES=("independent","base","left","right","mixture","reset")
SET="abcdefghijklmnp"
END="abcdefgh"


def encode(i):
    return "o"+chr(97+i//20)+chr(97+i%20)


def draw(seed,part,scale):
    dr=random.Random(seed*10+part)
    n,t,d,l,p,k=SIZES[part]
    n,t,d,l,p=(math.ceil(z/scale) for z in (n,t,d,l,p))
    prefix=("A","B")[part]
    words=range(180)
    ranks=dr.choices(words,weights=[1/(i+1) for i in words],k=n+d+l+p)
    events={name:[] for name in NAMES}
    for i,idx in enumerate(ranks):
        s=dr.randrange(k)
        page=prefix+str(s)
        group="AB"[s%2]
        hand,section=(("1","H"),("2","B"))[(s//2)%2]
        kind="direct" if i<n else "drawing" if i<n+d else "turn" if i<n+d+l else "paragraph"
        end=dr.randrange(2)
        previous="day" if end else "dal"
        nextclass=dr.randrange(2)
        following=dr.choice(SET[:7] if nextclass else SET[7:])+dr.choice(END)
        last=(i>=t and dr.random()<.6)
        role="P" if kind=="paragraph" or (kind!="turn" and dr.random()<.18) else "L"
        visible=Left(group,hand,section,role,last,encode(idx),previous[-1])
        loc=f"{page}.{i}"
        e=Event(loc,1 if kind in ("direct","drawing") else 0,page,page,page,kind,
                previous,visible,0,following if i<t else None,loc)
        coin=dr.random()
        flip=dr.random()<.02
        lp=.15+.7*end
        rp=.15+.7*nextclass
        ps=(.5,.15+.7*(idx%2),lp,rp,(lp+rp)/2,lp if kind=="direct" else .5)
        for name,prob in zip(NAMES,ps):
            events[name].append(replace(e,q=int((coin<prob)!=flip)))
    return events


def trial(fit,test,seed):
    scores=qscore(qpred(fit,test),test)
    d=primary([r for r in scores if r["kind"]=="direct"])
    f=forward(fit,test,"ZL",reps=499,seed=seed)
    row=dict(n=d["direct"]["n"],triplets=f["effects"]["first"]["n"],left=int(d["left"]),
        both=int(d["both"]),gain=d["direct"]["bits_gain"],hit_gain=d["direct"]["hits_gain"],
        p_left=d["holm"]["predict"],exact=d["exact"]["difference"],exact_p=d["holm"]["exact"],
        heldout_truth_hash=seal_objects([(e.loc,e.q,e.following) for e in test]))
    for k in ("first","last"):
        row[k]=int(f["signal"][k])
        row[k+"_gain"]=f["effects"][k]["gain"]
        row[k+"_p"]=f["conditional"]["holm"][k]
        row[k+"_effective"]=f["conditional"]["tests"][k]["n_varying"]
    for k in ("drawing","turn","paragraph"):
        g=qi([r for r in scores if r["kind"]==k])
        row[k+"_gain"]=g["bits_gain"]
        row[k+"_n"]=g["n"]
    return row


def report(rows):
    result={}
    for scale in (1,10):
        for name in NAMES:
            v=[r for r in rows if r["scale"]==scale and r["channel"]==name]
            if len(v)!=16:
                raise ValueError("Incomplete simulations")
            fields=("left","both","first","last")
            a={k:sum(r[k] for r in v) for k in fields}
            a.update({k:median([r[k] for r in v]) for k in
                      ("gain","hit_gain","exact","first_gain","last_gain","drawing_gain","turn_gain","first_effective")})
            a["positive_drawing"]=sum(r["drawing_gain"]>0 for r in v)
            a["positive_turn"]=sum(r["turn_gain"]>0 for r in v)
            result[str(scale)+"_"+name]=a
    return result


def main(out):
    if out.exists():
        raise FileExistsError("Fresh folder only")
    out.mkdir(parents=True)
    rows=[]
    for scale,first in ((1,1212800),(10,1212850)):
        for seed in range(first,first+16):
            fit,test=(draw(seed,part,scale) for part in (0,1))
            for name in NAMES:
                rows.append(dict(channel=name,seed=seed,scale=scale,**trial(fit[name],test[name],seed)))
            if seed%4==3:
                print("processed",len(rows),flush=True)
    res=report(rows)
    write_csv(out/"controls.csv",rows)
    dump(out/"diagnosis.json",res)
    for k,v in res.items():
        print(k,*(v[s] for s in ("left","both","first","last","positive_drawing","positive_turn")))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    main(p.parse_args().out)
