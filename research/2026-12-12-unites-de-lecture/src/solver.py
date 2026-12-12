"""Pilot variable-output search and fixed-key quality checks. No reference answers."""
from __future__ import annotations
import itertools,statistics,subprocess,math
from collections import Counter
from dataclasses import dataclass,asdict
from pathlib import Path
import numpy as np
from study import PRIOR,compile_cpp,digest,read,fingerprint
from clear import LETTRES
from search import lm_build,logscore,shuffled
from controls import apply,EXPAND

@dataclass(frozen=True)
class Setting:
    seed:int=7862931
    starts:int=3
    null_cost:float=4.15
    extra_credit:float=1.75
    type_cost:float=7.
    empty_sweeps:int=11
    expanded_sweeps:int=8

PILOT=Setting()
A=len(LETTRES)
DIGIT={k:v for v,k in enumerate(LETTRES)}

class Language:
    def __init__(self,tmp,lang,ref,vocab):
        self.path=Path(tmp)/lang
        self.vocab=Path(tmp)/(lang+".values")
        self.values=list(LETTRES)+[""]+list(itertools.chain.from_iterable(vocab[k] for k in EXPAND))
        assert len(self.values)==len(set(self.values))==59
        self.vocab.write_text("".join(" ".join(str(DIGIT[c]) for c in v)+"\n"
                                     for v in self.values if len(v)>1))
        if not self.path.exists():
            lm_build(ref,self.path)
        self.hash=digest(self.path.read_bytes())
        if self.hash!=read(PRIOR/"19-cles/snapshot.json")["models"][lang]:
            raise ValueError("Unexpected language model")
        self.prior=np.fromfile(self.path,dtype="<f8",count=A)
        self.tables=[None,np.log2(self.prior)]
        offset=A*8
        for k in (2,3,4,5):
            self.tables.append(np.fromfile(self.path,dtype="<f4",count=A**k,offset=offset))
            offset+=A**k*4
        self.lp=self.tables[5]

def encode_ids(lines):
    alphabet=sorted(set("".join(lines)))
    ix={a:i for i,a in enumerate(alphabet)}
    return alphabet,"\n".join(" ".join(str(ix[a]) for a in s) for s in lines)+"\n"

def score_by_line(z,lang):
    """Sum on decoded sequence, including the first four symbols, unlike transfer C."""
    cost=0.
    for s in z:
        index=0
        for j,x in enumerate(s):
            index=(index%(A**4))*A+DIGIT[x]
            cost-=float(lang.tables[min(j+1,5)][index])
    return cost

def kl2(s,lang):
    d=Counter(s)
    n=sum(d.values())
    return sum(size*math.log2(size/(n*lang.prior[DIGIT[c]])) for c,size in d.items() if size)

def amounts(lines,key):
    cnt=Counter("".join(lines))
    dist=Counter()
    for u,n in cnt.items():
        dist[len(key[u]) if u in key else -1]+=n
    return dict(n=sum(dist.values()),missing=dist[-1],empty=dist[0],letters=dist[1],two=dist[2],
                three=dist[3],extra=dist[2]+2*dist[3],zero_types=sum(key.get(s)==""
                 for s in cnt),long_types=sum(len(key.get(s,"?"))>1 for s in cnt))

def penalty(lines,key,lang,st):
    counts=amounts(lines,key)
    special=sum(len(x)!=1 for x in key.values())
    return (2*kl2("".join(apply(lines,key)),lang)+counts["empty"]*st.null_cost
            -counts["extra"]*st.extra_credit+st.type_cost*special)

def solve(exe,lang,train,st=PILOT,check=False,options=()):
    ids,data=encode_ids(train)
    args=[str(exe),str(lang.path),str(lang.vocab)]+[str(v) for v in
          (st.seed,st.starts,st.null_cost,st.extra_credit,st.type_cost,st.empty_sweeps,
           st.expanded_sweeps,int(check),*options)]
    proc=subprocess.run(args,text=True,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if proc.returncode:raise RuntimeError((proc.returncode,proc.stderr))
    trials=[]
    for line in proc.stdout.splitlines():
        nth,stage,cost,raw,pen,*ix=line.split()
        key=dict(zip(ids,(lang.values[int(m)] for m in ix),strict=True))
        pred=apply(train,key)
        score=score_by_line(pred,lang)
        test=penalty(train,key,lang,st)
        if abs(score-float(raw))>1e-5 or abs(test-float(pen))>1e-5 or abs(score+test-float(cost))>1e-5:
            raise ArithmeticError(("rescore",score,raw,test,pen,cost))
        stat=amounts(train,key)
        if stat["missing"] or stat["empty"]>.20*stat["n"] or stat["extra"]>.22*stat["n"]:
            raise ArithmeticError(stat)
        trials.append(dict(start=int(nth),stage=stage,key=key,total=float(cost),cost=score,
                     penalty=float(test),fit_hash=fingerprint(pred),stats=stat))
    if len(trials)!=3*st.starts or [v["stage"] for v in trials]!=["base","empty","expanded"]*st.starts:
        raise ValueError("Missing start")
    winner=min(range(len(trials)),key=lambda j:(trials[j]["total"],j))
    return dict(training_hash=digest(data.encode()),settings=asdict(st),runs=trials,winner=winner,
                lm=lang.hash,entries=len(ids))

def quality(test,key,lang):
    pred=apply(test,key)
    n=amounts(test,key)
    z=logscore(pred,lang.lp)
    ss=[logscore(shuffled(pred,16470+k),lang.lp)["bits"] for k in range(5)]
    cs=[logscore(apply(shuffled(test,21730+k),key),lang.lp)["bits"] for k in range(5)]
    known="".join(pred).replace("?","")
    stat=dict(**n,C=z["bits"],G=statistics.fmean(ss)-z["bits"],U=statistics.fmean(cs)-z["bits"],
         shuf_letters=ss,shuf_units=cs,frequency_kl=float(kl2(known,lang)/max(1,len(known))),
         known=len(known),windows=z["n"],unknown_windows=z["missing"],hash=fingerprint(pred),
         empty_lines=pred.count(""))
    return stat

def alternatives(res):
    return [row for row in res["runs"] if row["stage"]=="expanded"]

def best(res):
    return res["runs"][res["winner"]]["key"]

def assignment_stats(lines,k,alt):
    n=Counter("".join(lines))
    return dict(distinct=len(set(fingerprint(x) for x in alt)),n=sum(n.values()),
          positions_vary=sum(v for s,v in n.items() if len({x.get(s) for x in alt})>1),
          positions_absent=sum(v for s,v in n.items() if s not in k),
          types_vary=sorted(s for s in n if len({x.get(s) for x in alt})>1))

def application(exe,lang,train,test,st=PILOT,options=()):
    res=solve(exe,lang,train,st,options=options)
    k=best(res)
    z=quality(test,k,lang)
    res["quality"]=z
    res["stability"]=assignment_stats(test,k,[a["key"] for a in alternatives(res)])
    res["initial_quality"]=quality(test,min((a for a in res["runs"] if a["stage"]=="base"),
                                           key=lambda a:a["total"])["key"],lang)
    return res
