"""Exact certificates for the lengths of any deterministic string substitution."""
from __future__ import annotations
from collections import Counter
from functools import reduce
from fractions import Fraction as Q
from itertools import chain
from math import gcd,lcm,isqrt
from pathlib import Path
import argparse
from study import HOME,EXTERNAL,dump,save,folder,read,fingerprint
from material import blocks,group,rows,STRATA
from boundary import clean
from corpus import printable,MULTI
P=1_000_003
assert all(P%i for i in range(2,isqrt(P)+1))

def columns(strings):
    return "".join(sorted(set("".join(strings))))

def matrix(strings,alphabet):
    result=[]
    for line in strings:
        c=Counter(line)
        if set(c)-set(alphabet):raise ValueError("bad alphabet")
        result.append(tuple(c[x] for x in alphabet))
    return result

def pivots(A,order=None,limit=None,mod=P):
    """Indices of independent rows over a prime field in the order examined."""
    base={};pick=[]
    n=len(A[0]) if A else 0
    for i in (order if order is not None else range(len(A))):
        if len(pick)==n or (limit is not None and len(pick)==limit):break
        row=list(A[i])
        for j in range(n):
            y=row[j]%mod
            if not y:continue
            if j not in base:
                inv=pow(y,-1,mod)
                base[j]=tuple(v*inv%mod for v in row)
                pick.append(i)
                break
            u=base[j]
            for k in range(j+1,n):
                row[k]=(row[k]-y*u[k])%mod
            row[j]=0
    return pick

def independent(rows,n):
    """Fraction-free elimination. Return exact independent rows and columns."""
    basis={}
    for i,a in enumerate(rows):
        if len(basis)==n:break
        row=list(a)
        for j in range(n):
            x=row[j]
            if x==0:continue
            if j not in basis:
                basis[j]=i,row
                break
            _,b=basis[j]
            f=gcd(x,b[j]);s,t=x//f,b[j]//f
            for k in range(j+1,n):row[k]=t*row[k]-s*b[k]
            row[j]=0
            h=gcd(*row[j+1:])
            if h>1:row[j+1:]=[v//h for v in row[j+1:]]
    return basis

def integral(q):
    factor=lcm(*(v.denominator for v in q))
    z=[int(v*factor) for v in q]
    scale=gcd(*z)
    return [v//scale for v in z]

def kernel(A,n):
    b=independent(A,n)
    result=[]
    for j in range(n):
        if j in b:continue
        v=[Q(0)]*n
        v[j]=Q(1)
        for k in sorted(b,reverse=True):
            u=b[k][1]
            v[k]=-sum((u[i]*v[i] for i in range(k+1,n)),Q(0))/u[k]
        z=integral(v)
        assert any(z) and all(not sum(x*y for x,y in zip(r,z,strict=True)) for r in A)
        result.append(z)
    return result

def certificate(A,n,order=None):
    selected=pivots(A,order)
    null=kernel(A,n)
    if len(selected)+len(null)!=n:
        raise ArithmeticError("Rank not certified with this prime")
    return selected,null

def shortest(words,loci):
    return sorted(range(len(words)),key=lambda i:(len(words[i]),loci[i],i))

def signed(v,alphabet):
    return {s:x for s,x in zip(alphabet,v,strict=True) if x}

def assess(tag,ls,future,code,collect,holdout):
    ss=rows(ls);ts=rows(future)
    if code=="characters":
        ss=[printable(x,"ZL") for x in ss]
        ts=[printable(x,"ZL") for x in ts]
    alpha=columns(ss);m=len(alpha);n=len(ls)
    A=matrix(ss,alpha)
    selected,ker=certificate(A,m,shortest(ss,[l.loc for l in ls]))
    uniq=[u for i,u in enumerate(alpha) if not any(v[i] for v in ker)]
    def loss(w):
        return sum(x not in uniq for x in w)
    sheets=sorted(set(l.sheet for l in ls))
    removed=[]
    for sheet in sheets:
        rest=[r for l,r in zip(ls,A,strict=True) if l.sheet!=sheet]
        chosen=pivots(rest)
        rank=len(chosen)
        if rank<m and rank+len(kernel(rest,m))!=m:raise ArithmeticError("Uncertified deletion")
        holdout.append(dict(tag=tag,code=code,sheet=sheet,unchanged_rank=int(rank==len(selected)),
           original=m,retained=sum(bool(v) for v in map(max,zip(*rest))) if rest else 0,rank=rank))
        removed.append(rank)
    cols=[dict(locus=ls[i].loc,face=ls[i].page,sheet=ls[i].sheet,
              groups=".".join(printable(w,"ZL") for w in ls[i].words),n=len(ss[i]),units=ss[i]) for i in selected]
    collect[tag+"/"+code]=dict(columns=alpha,minors=cols,null=[signed(v,alpha) for v in ker],
       fixed_if_lengths_known="".join(uniq),matrix_hash=fingerprint(A),loci_hash=fingerprint([v.loc for v in ls]))
    return dict(tag=tag,code=code,lines=n,signs=sum(map(len,ss)),types=m,rank=len(selected),unique=len(uniq),
           base_units=sum(len(ss[i]) for i in selected),sheets=len(sheets),
           drop_preserves=sum(x==len(selected) for x in removed),drop_min=min(removed,default=0),
           fit_unresolved=sum(map(loss,ss)),future=sum(map(len,ts)),new="".join(sorted(set("".join(ts))-set(alpha))),
           unresolved=sum(map(loss,ts)))

def subsets():
    c={k:blocks(k) for k in ("ZL","IT")}
    other={l.loc:l for l in chain(*c["IT"]) if clean(l)}
    def agrees(ls):
        return [l for l in ls if l.loc in other and l.words==other[l.loc].words and clean(l)]
    for tr in ("ZL","IT","shared"):
        a,b=c["ZL" if tr=="shared" else tr]
        for k in STRATA:
            f,t,s=group(a,b,k)
            all_=f+s+t
            if tr=="shared":
                f,t,all_=map(agrees,(f,t,all_))
            yield tr+"-"+k+"-fit",f,t
            yield tr+"-"+k+"-all",all_,[]

def run(destination):
    out=folder(destination)
    certs={};drops=[];totals=[]
    for tag,ls,test in subsets():
        assert ls
        for variant in ("units","characters"):
            totals.append(assess(tag,ls,test,variant,certs,drops))
    save(out/"summary.csv",totals)
    save(out/"drop.csv",drops)
    dump(out/"certificates.json",certs)
    print(len(certs),"instances",sum(x["rank"]==x["types"] for x in totals),"full",len(drops),"deletions")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
