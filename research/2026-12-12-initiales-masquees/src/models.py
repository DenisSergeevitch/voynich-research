"""Pure predictors. They see training lines and masked query fields only."""
from __future__ import annotations
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
import math
import numpy as np
from corpus import Line

P1 = ("pos", "len", "full")
P2 = ("freq", "end", "keep", "strip", "replace", "start")
UNKNOWN = "?"
KNOWN_MARKS = {"P":"ptkf", "L":"dys"}


@dataclass(frozen=True, slots=True)
class InitialQ:
    role: str
    group: str
    hand: str
    section: str
    opener: bool
    tail: str


@dataclass(frozen=True, slots=True)
class ContextQ:
    role: str
    group: str
    hand: str
    section: str
    word: str


def initial_q(l: Line):
    return InitialQ(l.role, l.group, l.hand, l.section, l.opener, l.first[1:])


def context_q(l: Line):
    return ContextQ(l.role, l.group, l.hand, l.section, l.first)


def strata(q):
    g, h, s, t = q.group, q.hand, q.section, q.tail
    n = min(8, len(t) + 1)
    return ((), ("G",g), ("GH",g,h), ("GHI",g,h,s), ("GHIO",g,h,s,q.opener),
            ("N",n), ("GN",g,n), ("C",t[0]), ("CC",t[:2]), ("T",t), ("GC",g,t[0]))


class InitialModel:
    def __init__(self, fit, alphabet):
        self.symbols = tuple(sorted(set(alphabet)))
        self.index = {s:i for i,s in enumerate(self.symbols)}
        self.counts = {}
        self.uniform = np.full(len(self.symbols), 1/len(self.symbols), dtype=np.float64)
        self.cache = {}
        for l in fit:
            if not l.target:
                continue
            j = self.index[l.first[0]]
            for key in strata(initial_q(l)):
                k = (l.role, key)
                if k not in self.counts:
                    self.counts[k] = np.zeros(len(self.symbols),dtype=np.float64)
                self.counts[k][j] += 1.
        self.sums = {k:float(v.sum()) for k,v in self.counts.items()}

    def update(self, role, key, prior, mass):
        a = (role,key)
        if a not in self.counts:
            return prior
        return (self.counts[a] + mass*prior) / (self.sums[a]+mass)

    def predict(self, q: InitialQ):
        if q in self.cache:
            return self.cache[q]
        ks = strata(q)
        pos = self.uniform
        for k,m in zip(ks[:5],(5,30,30,30,25)):
            pos = self.update(q.role,k,pos,m)
        mid = self.update(q.role,ks[5],pos,50)
        mid = self.update(q.role,ks[6],mid,25)
        size = 0.55*mid + 0.45*pos
        full = 0.2*size
        for k,m,w in zip(ks[7:],(15,12,6,15),(0.33,0.20,0.14,0.13)):
            full += w*self.update(q.role,k,size,m)
        out = (pos, size, full)
        self.cache[q] = out
        return out

    def point(self, v):
        return self.symbols[int(v.argmax())]

    def novel(self,q):
        return int((q.role, ("T", q.tail)) not in self.counts)


class Base:
    """Finite output alphabet of known groups plus one pooled unknown outcome."""
    def __init__(self, vocab, successors):
        if not successors:
            raise ValueError("No complete adjacent pairs")
        self.unk = min(0.3,max(0.02, sum(v==1 for v in successors.values())/sum(successors.values())))
        z = sum(successors.values()) + .05*len(vocab)
        self.p = {w:(1-self.unk)*(successors[w]+.05)/z for w in sorted(vocab)}
        self.best = max(self.p,key=self.p.get)
        self.p[UNKNOWN] = self.unk

    def prob(self,w):
        return self.p.get(w,self.unk)


class Row:
    """A sparse empirical update, with exact top known answer by induction."""
    __slots__ = ("back","row","a","b","best","unk")
    def __init__(self,back,row,mass):
        self.back, self.row = back,row
        n = sum(row.values())
        self.a, self.b = 1/(n+mass), mass/(n+mass)
        self.unk = self.b * back.unk
        # A known candidate outside row can only win if back.best does too.
        best = back.best
        val = self.prob(best)
        for w in row:
            if w == best:
                continue
            p = self.prob(w)
            if p>val or (p==val and w<best):
                best,val = w,p
        self.best = best

    def prob(self,w):
        return self.a * self.row.get(w,0) + self.b * self.back.prob(w)


def update(back,row,mass):
    return Row(back,row,mass) if row else back


class ContextModel:
    def __init__(self,fit):
        self.vocab = set()
        self.internal = defaultdict(Counter)
        self.initials = defaultdict(Counter)
        self.matched = defaultdict(Counter)
        self.pairs = defaultdict(Counter)
        self.rows = {}
        for l in fit:
            g,h,s = l.group,l.hand,l.section
            for w in l.words:
                if w:
                    self.vocab.add(w)
            for w in l.interiors():
                self.internal[g][w] += 1
                self.initials[g,w[1:]][w[0]] += 1
                if len(w) >= 2:
                    self.matched[g,h,s,len(w)][w] += 1
            for i,w in enumerate(l.words[:-1]):
                if not l.pair(i):
                    continue
                y = l.words[i+1]
                for tag in ((), ("g",g), ("cell",g,h,s)):
                    self.pairs[tag][y] += 1
                if i==0:
                    self.pairs["s",l.role,g,w][y] += 1
                else:
                    self.pairs["i",g,w][y] += 1
                    self.pairs["end",g,w[-1]][y] += 1
        self.base = Base(self.vocab,self.pairs[()])
        self.matched_count = {}
        for key,c in self.matched.items():
            lex = self.internal[key[0]]
            self.matched_count[key] = (sum(n for w,n in c.items() if w[1:] in lex),sum(c.values()))

    def row(self,parent,key,mass):
        # Parent object belongs to this model. All per-query rows reference permanent cached priors.
        k = (parent, key, mass)
        if k not in self.rows:
            self.rows[k] = update(parent,self.pairs.get(key),mass)
        return self.rows[k]

    def replace(self,g,w):
        rivals = self.initials.get((g,w[1:]))
        if not rivals:
            return w
        return min(rivals,key=lambda x:(-rivals[x],x)) + w[1:]

    def predict(self,q:ContextQ):
        g,h,s,w = q.group,q.hand,q.section,q.word
        grp = self.row(self.base,("g",g),450)
        freq = self.row(grp,("cell",g,h,s),300)
        end = self.row(freq,("end",g,w[-1]),200)
        keep = self.row(end,("i",g,w),30)
        strip = self.row(end,("i",g,w[1:]),30)
        repl = self.row(end,("i",g,self.replace(g,w)),30)
        start = self.row(end,("s",q.role,g,w),30)
        return (freq,end,keep,strip,repl,start)

    def features(self,q):
        g,w = q.group,q.word
        a,b = self.matched_count.get((g,q.hand,q.section,len(w)),(0,0))
        lex = self.internal.get(g,{})
        return dict(att_whole=int(w in lex),att_rest=int(w[1:] in lex),
                    rep=self.replace(g,w),matched_hits=a,matched_n=b,
                    train_whole=lex.get(w,0),train_rest=lex.get(w[1:],0),
                    pairs_whole=sum(self.pairs.get(("i",g,w),{}).values()),
                    pairs_rest=sum(self.pairs.get(("i",g,w[1:]),{}).values()))


class Normalizer:
    """The calibration-only learner sees line positions and encrypted groups."""
    def __init__(self,fit,witness,alphabet="abcdefghijklmnopqrstuvwxyz"):
        self.alphabet = alphabet
        self.interior = Counter(w for l in fit for w in l.interiors())
        self.total = sum(self.interior.values())
        self.heads = defaultdict(set)
        self.graph = defaultdict(Counter)
        for w,n in self.interior.items():
            self.heads[w[1:]].add(w[0])
            for a,b in zip("^"+w,w+"$"):
                self.graph[a][b] += n
        self.cache = {}
        self.fit = self.evidence(fit)
        self.check = self.evidence(witness)
        self.mapping = {}
        self.kind = "abstain"
        self.purity = {}
        self.choose()

    def prior(self,w):
        if w not in self.cache:
            p = 1.
            for a,b in zip("^"+w,w+"$"):
                row = self.graph[a]
                p *= (row[b]+.1)/(sum(row.values())+.1*(len(self.alphabet)+1))
            self.cache[w] = .85*self.interior[w]/self.total+.15*p
        return self.cache[w]

    def evidence(self,lines):
        inc = exc = n = 0
        ratio = 0.
        votes = defaultdict(Counter)
        for l in lines:
            if not l.target:
                continue
            x,z = l.first[0],l.first[1:]
            n += 1
            tails = self.heads.get(z,set())
            inc += (z in self.interior and not tails)
            exc += (bool(tails) and z not in self.interior)
            ratio += math.log2(self.prior(z)/sum(self.prior(c+z) for c in self.alphabet))
            if len(z)>=2 and len(tails)==1:
                c = next(iter(tails))
                if self.interior[c+z]>=2:
                    votes[x][c] += 1
        return dict(n=n, inc=inc, exc=exc, support_bits=round(ratio/max(n,1),6),votes=dict(votes))

    def choose(self):
        def prefix(a):
            return a["n"]>0 and a["inc"]/a["n"]>=.26 and (a["inc"]-a["exc"])/a["n"]>=.15
        if prefix(self.fit) and prefix(self.check):
            self.kind = "prefix"
            return
        fv = self.fit["votes"]
        cv = self.check["votes"]
        modal = {x:min(c,key=lambda y:(-c[y],y)) for x,c in fv.items() if sum(c.values())>=4}
        votes = sum(sum(fv[x].values()) for x in modal)
        ok = sum(fv[x][y] for x,y in modal.items())
        check = sum(sum(cv.get(x,{}).values()) for x in modal)
        valid = sum(cv.get(x,{}).get(y,0) for x,y in modal.items())
        self.purity = dict(fit=votes, fit_ok=ok, witness=check, witness_ok=valid)
        if votes<35 or check<10 or ok/votes<.95 or valid/check<.90:
            return
        keep = {x:y for x,y in modal.items() if fv[x][y]/sum(fv[x].values())>=.95}
        if len(keep)<4 or len(set(keep.values()))<len(keep):
            return
        self.mapping = keep
        self.kind = "identity" if all(x==y for x,y in keep.items()) else "replacement"

    def output(self,w):
        if self.kind=="prefix":
            return w[1:]
        if self.kind=="identity":
            return w
        if self.kind=="replacement" and w[0] in self.mapping:
            return self.mapping[w[0]] + w[1:]
        return None
