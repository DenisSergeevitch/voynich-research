"""Training-only optimization, deterministic application, scoring and spacing."""
from __future__ import annotations
from pathlib import Path
import subprocess
import itertools
import random
import math
import numpy as np
from clear import LETTRES
from modele_langue import construire
from corpus import digest
from boundary import Guided,cutpoints,path,split_at
from hidden import sha,token_stream

A=len(LETTRES)
INDEX={k:j for j,k in enumerate(LETTRES)}
SETTINGS=dict(starts=3,penalty=2.,sweeps=(52,48,36,28))
SOLVER_SEED=7862931


def lm_build(ref,path):
    docs=["".join(words) for _,words in sorted(ref.items())]
    uni,lp5=construire(docs)
    counts=[np.zeros(A**k,dtype=np.int64) for k in (2,3,4)]
    for t in docs:
        seq=np.fromiter((INDEX[x] for x in t),dtype=np.int64,count=len(t))
        v=seq
        for k in range(2,5):
            v=v[:-1]*A+seq[k-1:]
            counts[k-2]+=np.bincount(v,minlength=A**k)
    p=uni
    with Path(path).open("xb") as f:
        p.astype("<f8").tofile(f)
        for k,hist in enumerate(counts,2):
            tab=hist.reshape(-1,A)
            n=tab.sum(axis=1,keepdims=True)
            prior=np.tile(p.reshape(-1,A),(A,1))
            p=np.where(n>0,(np.maximum(tab-.75,0)+.75*(tab>0).sum(1,keepdims=True)*prior)/np.maximum(n,1),prior)
            if np.max(abs(p.sum(1)-1.))>1e-9:
                raise ArithmeticError("Improper language model")
            np.log2(p).astype("<f4").tofile(f)
        lp5.astype("<f4").tofile(f)
    return lp5,digest(Path(path).read_bytes())


def reference_spacing(ref):
    rows=[ws[i:i+12] for _,ws in sorted(ref.items()) for i in range(0,len(ws),12)]
    return Guided(rows,LETTRES)


def as_ids(lines,method):
    tags=token_stream(lines,method)
    alphabet=sorted(set(itertools.chain.from_iterable(tags)))
    lookup={k:i for i,k in enumerate(alphabet)}
    data="\n".join(" ".join(str(lookup[k]) for k in line) for line in tags)+"\n"
    return alphabet,data


def apply(rows,method,key):
    return ["".join(key.get(k,"?") for k in line) for line in token_stream(rows,method)]


def logscore(strings,lp):
    total=n=unknown=0
    for s in strings:
        v=code=0
        for i,x in enumerate(s):
            if x=="?":
                code=v=0
            else:
                v+=1
                code=(code%(A**4))*A+INDEX[x]
            if i>=4:
                n+=1
                if v>=5:
                    total+=float(lp[code])
                else:
                    unknown+=1
                    total-=12
    if not n:
        raise ValueError("Too few windows")
    return dict(bits=-total/n,n=n,missing=unknown,raw=total)


def recover(exe,model,lp,train,method,settings=SETTINGS):
    alphabet,data=as_ids(train,method)
    raw=subprocess.check_output([str(exe),str(model),str(SOLVER_SEED),str(settings["starts"]),
             str(settings["penalty"]),*map(str,settings["sweeps"])],input=data,text=True)
    starts=[]
    for row in raw.splitlines():
        r,n,score,obj,*code=row.split()
        if len(code)!=len(alphabet):
            raise ValueError("Bad codebook")
        key={a:LETTRES[int(k)] for a,k in zip(alphabet,code)}
        check=logscore(apply(train,method,key),lp)
        if check["n"]!=int(n) or abs(float(score)-check["raw"])>1e-5:
            raise ValueError("Wrong score from solver")
        starts.append(dict(seed_index=int(r),training_bits=check["bits"],objective=float(obj),
                     key=key,sha256=sha(key)))
    if len(starts)!=settings["starts"]:
        raise ValueError("Missing solution")
    winner=max(starts,key=lambda r:r["objective"])
    return winner["key"],dict(optimization=starts,winner=winner["seed_index"],solver_seed=SOLVER_SEED,
          training_sha256=digest(data.encode()),alphabet=alphabet,method=method,settings=settings)


def segment(strings,spacer):
    out=[]
    for s in strings:
        # A '?' is held as its own piece and never inferred from language.
        words=[]
        for i,x in enumerate(s.split("?")):
            if i:
                words.append("?")
            if x:
                words.extend(split_at(x,path(spacer.table(x),len(x),posterior=False).cuts))
        out.append(tuple(words))
    return out


def score_text(prediction,answer):
    if len(prediction)!=len(answer):
        raise ValueError("Line count mismatch")
    hits=n=complete=exact=words=proposed=bound=corr=total=0
    for guess,gold in zip(prediction,answer):
        x,y="".join(guess),"".join(gold)
        if len(x)!=len(y):
            raise ValueError("Letter lengths changed")
        hits+=sum(a==b for a,b in zip(x,y))
        n+=len(y)
        complete+=int(tuple(guess)==tuple(gold))
        words+=len(gold)
        proposed+=len(guess)
        guesswords=set(zip(itertools.accumulate(map(len,guess)),guess))
        exact+=sum((j,w) in guesswords for j,w in zip(itertools.accumulate(map(len,gold)),gold))
        p,q=set(cutpoints(guess)),set(cutpoints(gold))
        bound+=len(p)
        total+=len(q)
        corr+=len(p&q)
    return dict(letters=n,correct=hits,accuracy=hits/n,all_characters=(hits==n),
                boundaries=total,guessed=bound,common=corr,precision=corr/max(1,bound),
                recall=corr/max(1,total),f1=2*corr/max(1,bound+total),
                words=words,proposed_words=proposed,exact_words=exact,word_accuracy=exact/words,
                full_lines=complete,lines=len(answer),all_exact=complete==len(answer))


def shuffled(strings,seed):
    rng=random.Random(seed)
    result=[]
    for x in strings:
        v=list(x)
        rng.shuffle(v)
        result.append("".join(v))
    return result


def readout(test,method,key,lp,spacer,truth=None):
    strings=apply(test,method,key)
    scored=logscore(strings,lp)
    decoys=[logscore(shuffled(strings,16470+k),lp)["bits"] for k in range(5)]
    result=dict(score=scored,order_gain=sum(decoys)/len(decoys)-scored["bits"],shuffled=decoys,
             missing_letters=sum(s.count("?") for s in strings),letters=sum(map(len,strings)),
             clear_sha256=sha(strings))
    if spacer is not None:
        res=segment(strings,spacer)
        result["word_sha256"]=sha(res)
        if truth is not None:
            result["accuracy"]=score_text(res,truth)
    return result
