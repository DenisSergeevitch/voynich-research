"""Spacing from character streams. Predictor interfaces cannot see test boundaries."""
from __future__ import annotations
from collections import Counter, defaultdict
from itertools import accumulate, pairwise
from dataclasses import dataclass
import math

MAXLEN=20
LENGTHS=[float("-inf")]+[-3.8+(n-1)*math.log(3.8)-math.lgamma(n) for n in range(1,MAXLEN+1)]


def clean(l):
    return not l.breaks and all(l.words) and sum(map(len,l.words))>=2


def cutpoints(words):
    return tuple(accumulate(map(len,words)))[:-1]


def split_at(s,points):
    return tuple(s[a:b] for a,b in pairwise((0,*points,len(s))))


@dataclass(frozen=True,slots=True)
class Guess:
    cuts: tuple[int,...]
    first_p: float|None


def logit(x):
    return math.log(x)-math.log1p(-x)


def clip(x,edge=2.):
    return min(edge,max(-edge,x))


class Pairs:
    def __init__(self,lines):
        y,n=Counter(),Counter()
        for ws in lines:
            s="".join(ws)
            y.update(s[i-1:i+1] for i in cutpoints(ws))
            n.update(s[i:i+2] for i in range(len(s)-1))
        if not n:
            raise ValueError("No intervals")
        self.p=(sum(y.values())/sum(n.values()))
        if self.p in (0.,1.):
            self.p=(sum(y.values())+.5)/(sum(n.values())+1)
        self.prob={k:(y[k]+2*self.p)/(c+2) for k,c in n.items()}
        self.bonus={k:.28*clip(logit(p)-logit(self.p),3.5) for k,p in self.prob.items()}

    def predict(self,s):
        return Guess(tuple(i for i in range(1,len(s)) if self.prob.get(s[i-1:i+1],self.p)>.5),None)


class WordModel:
    def __init__(self,words,alphabet):
        if not words:
            raise ValueError("No training words")
        self.mle={w:.74*n/len(words) for w,n in Counter(words).items() if len(w)<=MAXLEN}
        self.size=len(alphabet)
        if len(set(alphabet))!=self.size or set("^$")&set(alphabet):
            raise ValueError("Invalid alphabet")
        self.all=Counter()
        self.one=defaultdict(Counter)
        self.two=defaultdict(Counter)
        for w in words:
            if not w:
                raise ValueError("Empty training group")
            seq="^^"+w+"$"
            for i,x in enumerate(seq[2:],2):
                self.all[x]+=1
                self.one[seq[i-1]][x]+=1
                self.two[seq[i-2:i]][x]+=1
        z=sum(self.all.values())+.5*(len(alphabet)+1)
        self.start={}
        self.inside={}
        self.cache={}
        for k in alphabet+"^":
            count=self.one[k]
            den=sum(count.values())+12
            for u in alphabet+"$":
                p=(self.all[u]+.5)/z
                self.inside[k+u]=(count[u]+12*p)/den
        for t,ct in self.two.items():
            den=sum(ct.values())+6
            for a in alphabet+"$":
                self.cache[t+a]=(ct[a]+6*self.inside[t[-1]+a])/den
        non_end=1-self.cache["^^$"]
        for u in alphabet:
            self.start[u]=self.cache["^^"+u]/non_end

    def transition(self,key):
        val=self.cache.get(key)
        if val is None:
            val=self.inside[key[1:]]
            self.cache[key]=val
        return val

    def probability(self,w):
        p=.26*self.start[w[0]]
        txt="^"+w+"$"
        for i in range(2,len(txt)):
            p*=self.transition(txt[i-2:i+1])
        return p+self.mle.get(w,0.)

    def precompute(self,s):
        z="^"+s+"$"
        start=[.26*self.start[u] for u in s]
        e1=[self.transition("^"+u+"$") for u in s]
        sec=[self.transition("^"+s[i:i+2]) for i in range(len(s)-1)]
        mid=[self.transition(z[j-1:j+2]) for j in range(1,len(s))]
        last=[self.transition(s[j-1:j+1]+"$") for j in range(1,len(s))]
        return start,e1,sec,mid,last


def path(table,n,posterior=True):
    """Backward max-product and sum-product except for the common full-line normalizer."""
    if n==0:
        raise ValueError("Empty stream")
    best=[0.]*(n+1)
    post=[0.]*(n+1)
    stop=[0]*n
    for i in range(n-1,-1,-1):
        row=table[i]
        opts=[u+best[j] for j,u in enumerate(row,i+1)]
        best[i]=max(opts)
        stop[i]=i+1+opts.index(best[i])
        if posterior:
            v=[u+post[j] for j,u in enumerate(row,i+1)]
            m=max(v)
            post[i]=m+math.log(sum(math.exp(x-m) for x in v))
    j=stop[0]
    first=math.exp(table[0][j-1]+post[j]-post[0]) if posterior else None
    cuts=[]
    while j<n:
        cuts.append(j)
        j=stop[j]
    return Guess(tuple(cuts),min(1.,first) if posterior else None)


class Guided:
    def __init__(self,lines,alphabet):
        self.pairs=Pairs(lines)
        self.first=WordModel([ws[0] for ws in lines],alphabet)
        self.middle=WordModel([w for ws in lines for w in ws[1:]] or [ws[0] for ws in lines],alphabet)
        freq=Counter(len(ws[0]) for ws in lines)
        self.mode=min(freq,key=lambda t:(-freq[t],t))

    def table(self,s):
        n=len(s)
        costs=[0.]+[self.pairs.bonus.get(s[j-1:j+1],0.) for j in range(1,n)]+[0.]
        start,e1,sec,mid,end=self.middle.precompute(s)
        # mid[j-1] is P(s[j] | previous two, including '^' for j=1)
        # end[j-1] is P($ | s[j-1:j+1])
        table=[[math.log(self.first.probability(s[:j]))+costs[j]
                 for j in range(1,min(n,MAXLEN)+1)]]
        mle=self.middle.mle
        for i in range(1,n):
            p=start[i]
            row=[math.log(mle.get(s[i],0.)+p*e1[i])+costs[i+1]]
            if i+1<n:
                p*=sec[i]
                row.append(math.log(mle.get(s[i:i+2],0.)+p*end[i])+costs[i+2])
                for j in range(i+2,min(i+MAXLEN,n)):
                    p*=mid[j-1]
                    row.append(math.log(mle.get(s[i:j+1],0.)+p*end[j-1])+costs[j+1])
            table.append(row)
        return table

    def predict(self,s):
        return path(self.table(s),len(s))


class Unspaced:
    def __init__(self,strings,abc):
        self.terms=[]
        for w in (1,2):
            samples=[s for s in strings if len(s)>=2*w]
            if not samples:
                continue
            pair=Counter(s[i-w:i+w] for s in samples for i in range(w,len(s)-w+1))
            left,right=Counter(),Counter()
            for k,n in pair.items():
                left[k[:w]]+=n
                right[k[w:]]+=n
            begin=Counter(s[:w] for s in samples)
            end=Counter(s[-w:] for s in samples)
            self.terms.append((w,sum(pair.values()),len(samples),pair,left,right,begin,end))
        # Only the raw strings are supplied, including for the fit of the guided re-estimator.
        self.refit=Guided([split_at(s,self.first_pass(s).cuts) for s in strings],abc)

    def bonuses(self,s):
        scores=[0.]*(len(s)+1)
        for w,n,m,pair,left,right,begin,end in self.terms:
            for j in range(w,len(s)-w+1):
                l,r=s[j-w:j],s[j:j+w]
                a,b=left[l],right[r]
                e=max(.5,a*b/n)
                # Independence as a neutral point, three extra co-occurrences at that rate.
                ratio=clip(math.log((e+3)/(pair[l+r]+3)))
                def enrich(c,f):
                    p=max(.5,f)/n
                    return clip(math.log((c/p+200)/(m+200)))
                scores[j]+=(.9*ratio+.5*(enrich(end[l],a)+enrich(begin[r],b)))/w
        return scores

    def first_pass(self,s):
        cost=self.bonuses(s)
        table=[[LENGTHS[j-i]+cost[j] for j in range(i+1,min(i+MAXLEN,len(s))+1)]
                for i in range(len(s))]
        return path(table,len(s),posterior=False)

    def predict(self,s):
        return self.refit.predict(s)
