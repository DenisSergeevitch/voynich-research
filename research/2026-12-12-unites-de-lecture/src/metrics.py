"""Independent target-side scoring. A mistaken length never rewards a deletion."""
from __future__ import annotations
from collections import Counter
from itertools import accumulate
from study import fingerprint
from controls import apply
from search import segment
from boundary import cutpoints

def edit(a,b):
    if a==b:return 0
    if len(a)>len(b):a,b=b,a
    prev=list(range(len(a)+1))
    for i,x in enumerate(b,1):
        row=[i]
        for j,y in enumerate(a,1):
            row.append(min(prev[j]+1,row[-1]+1,prev[j-1]+int(x!=y)))
        prev=row
    return prev[-1]

def word_score(pred,truth):
    s=Counter()
    for v,w in zip(pred,truth,strict=True):
        x="".join(v);y="".join(w)
        s["word_lines"]+=int(tuple(v)==tuple(w))
        s["lines"]+=1
        found=set(zip(accumulate(map(len,v)),v))
        s["correct_words"]+=sum((j,t) in found for j,t in zip(accumulate(map(len,w)),w))
        s["words"]+=len(w)
        s["output_words"]+=len(v)
        a,b=set(cutpoints(v)),set(cutpoints(w))
        s["boundaries"]+=len(b)
        s["predicted"]+=len(a)
        s["boundary_hits"]+=len(a&b)
    return {**s,"word_recall":s["correct_words"]/max(1,s["words"]),
            "word_F1":2*s["correct_words"]/max(1,s["words"]+s["output_words"]),
            "boundary_F1":2*s["boundary_hits"]/max(1,s["boundaries"]+s["predicted"]),
            "segmented_hash":fingerprint(pred)}

def key_score(cipher,key,truekey,words,spacer=None):
    true=apply(cipher,truekey)
    if true!=["".join(w) for w in words]:raise ValueError("wrong answer")
    pred=apply(cipher,key)
    freq=Counter("".join(cipher))
    confusion=Counter()
    roles=Counter()
    details=[]
    for symbol,n in sorted(freq.items()):
        wanted=truekey[symbol]
        actual=key.get(symbol,None)
        m=len(wanted)
        k=-1 if actual is None else len(actual)
        confusion[f"{m}>{k}"]+=n
        roles["n"]+=n
        roles["right"]+=n*(wanted==actual)
        roles["role"]+=n*(m==k)
        roles["missing"]+=n*(actual is None)
        roles["true_null"]+=n*(m==0)
        roles["called_null"]+=n*(k==0)
        roles["exact_null"]+=n*(k==m==0)
        roles["true_expand"]+=n*(m>1)
        roles["called_expand"]+=n*(k>1)
        roles["exact_expand"]+=n*(m>1 and wanted==actual)
        roles["true_triple"]+=n*(m==3)
        roles["exact_triple"]+=n*(m==3 and wanted==actual)
        details.append(dict(symbol=symbol,wanted=wanted,predicted=actual,frequency=n))
    full=sum(x==y for x,y in zip(pred,true,strict=True))
    edits=sum(edit(x,y) for x,y in zip(pred,true,strict=True))
    letters=sum(map(len,true))
    total=sum(max(len(x),len(y)) for x,y in zip(pred,true,strict=True))
    c={**roles,"unit_accuracy":roles["right"]/roles["n"],"role_accuracy":roles["role"]/roles["n"],
       "letters":letters,"produced":sum(map(len,pred)),"aligned_denominator":total,
       "edit_distance":edits,"edit_similarity":1-edits/total,"CER":edits/letters,
       "exact_lines":full,"lines":len(true),"all_exact":full==len(true),
       "confusion":confusion,"by_symbol":details,
       "unseen_key_entries":sorted(set(truekey)-set(freq))}
    if spacer is not None:
        c["spacing"]=word_score(segment(pred,spacer),words)
    return c

def compact(row):
    m=row["sample"]
    res=row["result"]
    q=res["quality"]
    w=res["runs"][res["winner"]]
    r=dict(id=m["id"],kind=m["kind"],lang=m["lang"],origin=m["origin"],size=m["size"],
           fit=m["fit"]["signs"],test=m["test"]["signs"],winner=w["start"],stage=w["stage"],
           base_C=res["initial_quality"]["C"],base_G=res["initial_quality"]["G"])
    for tag in ("C","G","U","frequency_kl","empty","two","three","missing","zero_types","long_types"):
        r[tag]=q[tag]
    r.update(varying=res["stability"]["positions_vary"])
    a=row.get("accuracy",{})
    for k in ("unit_accuracy","role_accuracy","true_null","called_null","exact_null","true_expand",
              "called_expand","exact_expand","true_triple","exact_triple","edit_distance","edit_similarity",
              "exact_lines","lines","letters","produced","all_exact"):
        r[k]=a.get(k,"")
    for k in ("word_recall","word_F1","boundary_F1","word_lines"):
        r[k]=a.get("spacing",{}).get(k,"")
    return r
