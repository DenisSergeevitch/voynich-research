"""Check aligned lengths, then recover string values from a few complete cribs."""
from __future__ import annotations
from collections import Counter
from itertools import accumulate
import argparse,json
from pathlib import Path
from study import HOME,read,dump
from line_rank import columns,matrix,certificate,shortest,P

class Incompatible(Exception):pass

def design(signs):
    if not signs or any(not isinstance(s,str) or not s for s in signs):
        raise ValueError("Only nonempty source lines are accepted")
    alpha=columns(signs)
    a=matrix(signs,alpha)
    base,null=certificate(a,len(alpha),shortest(signs,range(len(signs))))
    if null:raise Incompatible("insufficient rank")
    new=set(alpha);see=[]
    while new:
        i=min(base,key=lambda j:(-len(new&set(signs[j])),len(signs[j]),j))
        if not new&set(signs[i]):raise ValueError("Rank certificate inconsistent")
        see.append(i);new-=set(signs[i])
    return dict(symbols=alpha,base=base,anchors=see)

def linear(rows,target,mod=P):
    a=[list(r)+[t] for r,t in zip(rows,target,strict=True)]
    n=len(a)
    if not n or not all(len(row)==n+1 for row in a):raise ValueError("square matrix expected")
    for j in range(n):
        k=next((i for i in range(j,n) if a[i][j]%mod),None)
        if k is None:raise Incompatible("insufficient rank")
        a[j],a[k]=a[k],a[j]
        f=pow(a[j][j],-1,mod)
        for s in range(j,n+1):a[j][s]=a[j][s]*f%mod
        for i in range(n):
            if i!=j and a[i][j]:
                x=a[i][j]
                for s in range(j,n+1):a[i][s]=(a[i][s]-x*a[j][s])%mod
    return [row[-1] for row in a]

def sizes_of(signs,lengths):
    alpha=columns(signs)
    if len(signs)!=len(alpha) or len(signs)!=len(lengths):raise ValueError("need one length per basis row")
    if any(type(n)!=int or n<0 for n in lengths):raise ValueError("lengths must be nonnegative integers")
    counts=matrix(signs,alpha)
    solved=linear(counts,lengths)
    if not all(0<=v<=3 for v in solved):raise Incompatible("out of range")
    if [sum(c*v for c,v in zip(r,solved,strict=True)) for r in counts]!=lengths:
        raise Incompatible("integer equations")
    return dict(zip(alpha,solved,strict=True))

def recover(anchors,sizes):
    code={}
    for edge,plain in anchors:
        i=0
        for c in edge:
            if c not in sizes:raise Incompatible("unseen signs")
            n=sizes[c]
            v=plain[i:i+n]
            if len(v)!=n or code.setdefault(c,v)!=v:raise Incompatible("conflicting letters")
            i+=n
        if len(plain)!=i:raise Incompatible("wrong crib width")
    if set(code)!=set(sizes):raise Incompatible("incomplete coverage")
    return code

def reveal(cipher,values):
    try:
        return ["".join(values[u] for u in s) for s in cipher]
    except KeyError:
        raise Incompatible("unseen signs") from None

def check_lengths(signs,expected,sizes):
    try:
        if [sum(sizes[u] for u in s) for s in signs]!=expected:raise Incompatible("length disagreement")
    except KeyError:
        raise Incompatible("unseen signs") from None

def verify(base,lengths,anchors,checks,answers,test):
    if not checks or not answers or not test:raise ValueError("need independent checks and transfer")
    values=sizes_of(base,lengths)
    check_lengths(checks,[len(s) for s in answers],values)
    code=recover(anchors,values)
    if reveal(checks,code)!=answers:raise Incompatible("letter disagreement")
    return dict(sizes=values,key=code,output=reveal(test,code))

def assess(data):
    try:
        if type(data) is not dict or "fit" not in data:raise Incompatible("missing fit")
        signs=data["fit"]
        # This public entry point accepts aligned, complete ground truth
        # only. In particular never count an editorial '?' as a letter.
        for name in ("fit","check","test","anchors","check_plain"):
            if name not in data:continue
            line_set=data[name]
            if type(line_set)is not list or not line_set:raise Incompatible("missing lines")
            clear=name in ("anchors","check_plain")
            for s in line_set:
                if not isinstance(s,str)or (not clear and not s)or any(c.isspace()or c in "?*[]<>"for c in s):
                    raise Incompatible("incomplete line")
                if clear and any(not c.isalpha() for c in s):raise Incompatible("invalid clear letters")
        if "anchors"in data and not all(z in data for z in ("lengths","check","check_plain","test")):
            raise Incompatible("missing independent checks")
        d=design(signs)
        if "lengths" not in data:return dict(state="design",**d)
        source=[signs[i] for i in d["base"]]
        lengths=data["lengths"]
        if (type(lengths) is not list or len(lengths)!=len(source) or
            any(type(n)!=int or n<0 for n in lengths)):raise Incompatible("invalid lengths")
        values=sizes_of(source,lengths)
        if "anchors" not in data:return dict(state="widths_only",sizes=values,**d)
        if len(data["anchors"])!=len(d["anchors"]):raise Incompatible("wrong number of cribs")
        anchors=list(zip((signs[i] for i in d["anchors"]),data["anchors"],strict=True))
        q=verify(source,lengths,anchors,data["check"],data["check_plain"],data["test"])
        return dict(state="conditional",**q)
    except Incompatible as ex:
        return dict(state="abstain",reason=str(ex))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    result=assess(read(a.data))
    if a.out:dump(a.out,result)
    else:print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
