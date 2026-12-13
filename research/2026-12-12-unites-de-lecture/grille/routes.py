"""Detect a fixed line-wise rectangular transposition, blind to plaintext and substitution."""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"src"))
from study import PRIOR, REPO, EXTERNAL, fingerprint
from clear import LETTRES, tech
from material import blocks, clean
from corpus import read_pin, to_units

PLANS = ("ZL-A", "ZL-B", "IT-A", "IT-B")
SOURCES = {
    "latin:celsus": "dd334f4fc6a9a19ec065e6e0a27483878b86bb21c6d84ee62b4dcbef48885d2b",
    "italien:59047": "651e41da2c465d6227ff8013c26c82e9433f4978b78e359e98e8b46655584f51",
}
SPLIT = "95ca26b3da049277cfca7414cc985ad8c755b6e26a99fd1f0bf9ec4b5c9b5f12"
ROUTES = ("plain",) + tuple(d+str(w) for w in range(2,13) for d in "FI")
THRESHOLD = .10
SEED = 121309


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def dump(p, obj):
    with p.open("x") as f:
        json.dump(obj,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")


def write(p, data):
    with p.open("x", newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(data[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(data)


@lru_cache(maxsize=None)
def perm(n,rule):
    """Forward rule F reads successive columns, I undoes that readout."""
    if rule=="plain":
        return tuple(range(n))
    w=int(rule[1:])
    idx=tuple(i for c in range(w) for i in range(c,n,w))
    return idx if rule[0]=="F" else tuple(idx.index(i) for i in range(n))


def inverse(rule):
    return ("I" if rule[0]=="F" else "F")+rule[1:] if rule!="plain" else rule


def check():
    n=0
    assert perm(8,"F3")== (0,3,6,1,4,7,2,5)
    for length in range(1,121):
        for key in ROUTES:
            p=perm(length,key)
            assert tuple(p[i] for i in perm(length,inverse(key))) == tuple(range(length))
            n+=1
    # A second arithmetic implementation on short rows and an unknown symbol.
    a=tuple(map(tuple,("abcdefg","ccdaac","habcab")))
    b=tuple(map(tuple,("aaaflcc","qaad","ebea")))
    pat=[tuple(map(len,g)) for g in (a,b)]
    for rule in ROUTES:
        fit,hold=(["".join(x[i] for i in perm(len(x),inverse(rule))) for x in g] for g in (a,b))
        ref="".join(fit)
        unk=set("".join(hold))-set(ref)
        hold=["".join("?" if x in unk else x for x in s)for s in hold]
        def bas(x):
            return (ref.count(x)+.5)/(len(ref)+.5*(len(set(ref))+1))
        from math import log2
        transitions=[(x,y)for row in fit for x,y in zip(row,row[1:])]
        validators=[]
        for rows in (fit,hold):
            obs=[]
            for s in rows:
                for x,y in zip(s,s[1:]):
                    m=sum(k==x for k,_ in transitions)
                    v=(transitions.count((x,y))+10*bas(y))/(m+10)
                    obs.append(log2(v/bas(y)))
            validators.append(sum(obs)/len(obs))
        layout=Layout(*pat)
        scores=layout.evaluate(np.array(list("abcdefgccdaachabcab")),
                               np.array(list("aaaflccqaadebea")), (rule,))
        assert np.max(np.abs(np.array(validators)-scores[rule]))<1e-12
    return dict(permutation_checks=n,direct_checks=len(ROUTES))


@lru_cache(maxsize=6)
def indices(sizes):
    base=np.cumsum((0,)+sizes[:-1])
    i=np.arange(sum(sizes),dtype=np.int32)
    pairs=np.delete(i,np.cumsum(sizes)-1)
    ans={}
    for rule in ROUTES:
        u=np.fromiter((int(offset)+j for offset,n in zip(base,sizes)
                       for j in perm(n,rule)), dtype=np.int32,count=len(i))
        ans[rule]=u
    return ans,pairs


@dataclass
class Layout:
    train: tuple
    test: tuple

    def __post_init__(self):
        self.shapes=(tuple(self.train),tuple(self.test))
        self.idx=tuple(indices(s) for s in self.shapes)

    def apply(self,values,key):
        return tuple(x[look[key]] for x,(look,_) in zip(values,self.idx,strict=True))

    def evaluate(self,fit,test,rules=ROUTES):
        """Use the full training marginal also for the unknown token."""
        assert len(fit)==sum(self.train) and len(test)==sum(self.test)
        fit_keys, a = np.unique(fit,return_inverse=True)
        positions=np.searchsorted(fit_keys,test)
        hit=fit_keys[np.minimum(positions,len(fit_keys)-1)]==test
        b=np.where(hit,positions,len(fit_keys))
        size=len(fit_keys)+1
        base=np.bincount(a,minlength=size)+.5
        base=base/base.sum()
        result={}
        for rule in rules:
            pair_counts=[]
            for values,(lookup,left) in zip((a,b),self.idx,strict=True):
                s=values[lookup[inverse(rule)]]
                links=(s[:-1]*size+s[1:])[left]
                counts=np.bincount(links,minlength=size*size).reshape(size,size)
                pair_counts.append(counts)
            fit_count=pair_counts[0]
            model=(fit_count+10*base)/(fit_count.sum(1)[:,None]+10)
            gain=np.log2(model/base)
            result[rule]=tuple(float((c*gain).sum()/c.sum()) for c in pair_counts)
        return result


def sample(plan):
    tr,g=plan.split("-")
    assert file_hash(PRIOR/"01-inventaire/split.json")==SPLIT
    inputs=tuple([r for r in rows if r.group==g and clean(r) and sum(map(len,r.words))>=16]
                 for rows in blocks(tr))
    assert not set(r.sheet for r in inputs[0]) & set(r.sheet for r in inputs[1])
    return inputs


def lengths(lines):
    return tuple(sum(map(len,r.words)) for r in lines)


def values(lines):
    return np.array(list("".join("".join(r.words) for r in lines)))


def books():
    texts=tech(EXTERNAL)
    assert set(texts)==set(SOURCES)
    for name,x in texts.items():
        if fingerprint(x)!=SOURCES[name]:
            raise ValueError("Changed book: "+name)
    return {name:np.array(list("".join(x))) for name,x in texts.items()}


def sample_cipher(texts, width, rng):
    """No repeated symbol between letters. Extra symbols for frequent letters only."""
    n=len(LETTRES)
    assert n<=width<=2*n
    shuffled=list(range(width))
    rng.shuffle(shuffled)
    counts=dict(zip(*np.unique(texts[0], return_counts=True)))
    ranked=sorted(LETTRES,key=lambda a:(-counts.get(a,0),a))
    tables={a:shuffled[i::n] for i,a in enumerate(ranked)}
    key={k:a for a,z in tables.items() for k in z}
    assert len(key)==width
    observed=[]
    for text in texts:
        x=np.array([rng.choice(tables[a]) for a in text])
        assert all(key[k]==a for k,a in zip(x,text))
        observed.append(x)
    return observed


def markov(values, lengths_by_set, rng):
    """Estimate an unsmoothed order-two process within the training lines only."""
    fit=values[0].tolist()
    from collections import defaultdict
    d=defaultdict(list)
    first=[]
    u=0
    for n in lengths_by_set[0]:
        row=fit[u:u+n]
        u+=n
        first.append(row[:2])
        for a,b,c in zip(row,row[1:],row[2:]):
            d[a,b].append(c)
    assert u==len(fit)
    ans=[]
    for sizes in lengths_by_set:
        current=[]
        for n in sizes:
            line=list(rng.choice(first))
            for _ in range(2,n):
                options=d.get(tuple(line[-2:]))
                line.append(rng.choice(options or fit))
            current.extend(line)
        ans.append(np.array(current))
    return ans


def shuffled(values,lengths_by_set,rng):
    ans=[]
    for text,sizes in zip(values,lengths_by_set):
        x=text.copy()
        u=0
        for n in sizes:
            rng.shuffle(x[u:u+n])
            u+=n
        assert u==len(text)
        ans.append(x)
    return ans


def decide(results,allowed=ROUTES):
    best=max(allowed,key=lambda k:results[k][0])
    gain=results[best][1]-results["plain"][1]
    return dict(selected=best,train=round(results[best][0],10),test=round(results[best][1],10),
                delta=round(gain,10),positive=bool(gain>=THRESHOLD and best!="plain"))


def timm():
    inp=read_pin(REPO/"voynich_phase6/data/timm_generated_text.txt").decode("utf-8")
    text=[line for line in inp.splitlines() if line.strip() and not line.startswith("#")]
    lines=["".join(to_units(w,"ZL") for w in line.split()) for line in text]
    assert len(lines)==1200
    groups=tuple([v for i,v in enumerate(lines) if ((i//29)%3==0)==held and len(v)>=16]
                 for held in (False,True))
    design=Layout(*(tuple(map(len,g)) for g in groups))
    data=[np.array(list("".join(g)))for g in groups]
    scores=design.evaluate(*data)
    return dict(fit=len(groups[0]),test_rows=len(groups[1]),**decide(scores))


def calibration(out):
    proofs=check()
    negative=timm()
    texts=books()
    offset=10000
    results=[]
    passages=[]
    gates=[]
    for plan_idx,name in enumerate(PLANS):
        sets=sample(name)
        design=Layout(*(lengths(g)for g in sets))
        sizes=tuple(sum(g)for g in design.shapes)
        alphabet=len(np.unique(values(sets[0])))
        rows=[]
        for book_idx,(book,letters) in enumerate(texts.items()):
            for case in range(3):
                start=offset+case*sum(sizes)
                clear=(letters[start:start+sizes[0]],letters[start+sizes[0]:start+sum(sizes)])
                assert tuple(map(len,clear))==sizes
                passages.append(dict(plan=name,book=book,case=case,first=start,train=sizes[0],test=sizes[1],
                        digest=sha256("".join(np.concatenate(clear)).encode()).hexdigest()))
                seed=SEED+plan_idx*10000+book_idx*1000+case*100
                width=len(LETTRES) if case==0 else alphabet
                for j,rule in enumerate(ROUTES):
                    rng=Random(seed+j)
                    enc=sample_cipher(clear,width,rng)
                    if rule=="plain":
                        samples=[("plain",enc),("shuffled",shuffled(enc,design.shapes,rng)),
                                 ("markov",markov(enc,design.shapes,rng))]
                    else:
                        y=design.apply(enc,rule)
                        assert all(np.array_equal(u,v)for u,v in zip(enc,design.apply(y,inverse(rule))))
                        samples=[(rule,y)]
                    for truth,pair in samples:
                        stats=design.evaluate(*pair)
                        result=decide(stats)
                        correct=(result["positive"] and result["selected"]==truth) if truth in ROUTES[1:] else not result["positive"]
                        rows.append(dict(plan=name,book=book,case=case,width=width,seed=seed+j,
                                         truth=truth,**result,passed=correct))
        wrong=sum(not r["passed"] for r in rows if r["truth"] not in ROUTES[1:])
        for key in ROUTES[1:]:
            c={b:sum(r["passed"]for r in rows if r["truth"]==key and r["book"]==b) for b in texts}
            gates.append(dict(plan=name,rule=key,latin=c["latin:celsus"],italian=c["italien:59047"],
                       total=sum(c.values()),wrong_controls=wrong,admit=bool(min(c.values())>=2 and sum(c.values())>=5
                                                          and not wrong and not negative["positive"])))
        offset+=3*sum(sizes)
        results.extend(rows)
        print(name, "positive recoveries",sum(r["passed"] for r in rows if r["truth"] in ROUTES[1:]),
              "of 132, negative mistakes",wrong,flush=True)
    assert len(passages)==24 and len(results)==600 and len(gates)==88
    for b in texts:
        seq=[v for v in passages if v["book"]==b]
        assert seq[0]["first"]==10000
        assert all(j["first"]==i["first"]+i["train"]+i["test"] for i,j in zip(seq,seq[1:]))
    out.mkdir(exist_ok=False,parents=True)
    write(out/"messages.csv",passages)
    write(out/"recovery.csv",results)
    write(out/"gates.csv",gates)
    dump(out/"checks.json",dict(timm=negative,tests=proofs,threshold=THRESHOLD,
                         procedure=file_hash(Path(__file__)),plan=file_hash(HERE/"PLAN.md"),
                         split=SPLIT,seed=SEED,books=SOURCES))


def transfer(controls,out):
    info=json.loads((controls/"checks.json").read_text())
    if info["procedure"]!=file_hash(Path(__file__)) or info["plan"]!=file_hash(HERE/"PLAN.md"):
        raise ValueError("Frozen procedure has changed")
    with (controls/"gates.csv").open() as f:
        gates=list(csv.DictReader(f))
    states,summary,trace=[],[],[]
    for name in PLANS:
        reachable=[r["rule"] for r in gates if r["admit"]=="True" and r["plan"]==name]
        if not reachable:
            continue
        rows=sample(name)
        design=Layout(*(lengths(g)for g in rows))
        scores=design.evaluate(*map(values,rows),rules=["plain"]+reachable)
        picked=decide(scores,["plain"]+reachable)
        summary.append(dict(plan=name,admitted=len(reachable),fit_signs=sum(design.train),
                            test_signs=sum(design.test),**picked))
        for part,ls in zip(("fit","test"),rows):
            trace.extend(dict(plan=name,part=part,locus=r.loc,sheet=r.sheet,n=sum(map(len,r.words))) for r in ls)
        for k,(a,b) in scores.items():
            states.append(dict(plan=name,rule=k,fit=round(a,10),test=round(b,10),
                               delta_fit=round(a-scores["plain"][0],10),delta_test=round(b-scores["plain"][1],10)))
        print(summary[-1],flush=True)
    if not states:
        raise ValueError("Calibration did not authorize any grid")
    out.mkdir(exist_ok=False,parents=True)
    write(out/"summary.csv",summary)
    write(out/"all.csv",states)
    write(out/"loci.csv",trace)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--controls",type=Path,help="Use the saved calibration, otherwise calibrate only.")
    a=p.parse_args()
    if a.controls:
        transfer(a.controls,a.out)
    else:
        calibration(a.out)
