"""Independent Python set joins to verify frequent-form constraints and transfer."""
from __future__ import annotations
from collections import defaultdict,Counter
from itertools import chain,product
from bisect import bisect_left
import argparse,math
from study import HOME,save,read,dump,load_rows,folder,fingerprint
from grid import SIGNS,render
from strong import all_b
from panel7 import read_pool
from inventories import large

CORE=SIGNS+"Cl"
FIELDS="arIins"
EXTRA="SKT"
ALPH=CORE+FIELDS+EXTRA

def prefix_suffix(lex):
    prefix=defaultdict(list);suffix=defaultdict(list)
    for s in sorted(lex):
        for h in range(1,len(s)-1):
            t=s[h:]
            if t not in lex:continue
            p=s[:h]
            if len(t)>=3:prefix[t].append(p)
            if h>=3:suffix[p].append(t)
    return prefix,suffix

def cores(lex,pre):
    # Reverse index the dictionary from shorter alternatives. Do not consult
    # the C++ factorization by q. D,Y and A=O+bar lead; Q is a set intersection.
    fragments=defaultdict(lambda:defaultdict(lambda:[set(),set(),set()]))
    for tail,starts in pre.items():
        if len(tail)<5:continue
        for last in range(3,len(tail)-1):
            dy=tail[last:]
            if dy not in lex:continue
            for z in range(2,last):
                a=tail[:z];v=tail[z:last]
                for h in range(1,len(dy)):
                    y=dy[h:]
                    prefix=pre.get(a+y)
                    if not prefix:continue
                    options=set(prefix).intersection(starts)
                    if not options:continue
                    short=a+v+y
                    # qokey is required even when okey is absent. The
                    # reverse index contains only tails that exist alone.
                    has=short in lex
                    for q in options:
                        one,two,both=fragments[q,dy[:h],y,a[0]][a]
                        one.add(v)
                        if has:two.add(v)
                        if q+short in lex:both.add(v)
    for (q,d,y,lead),pairs in sorted(fragments.items()):
        for a,(_,left,kq)in pairs.items():
            if not (left&kq):continue
            for b,(ok,right,_)in pairs.items():
                if not right:continue
                loop=ok&kq
                double=left&right&kq
                if not loop or not double:continue
                for end in range(1,min(len(a),len(b))):
                    if a[:end]!=b[:end]:break
                    for e,u in product(sorted(loop),sorted(double)):
                        yield q,a[:end],a[end:],b[end:],e,u,d,y

def verify_core(lex,rev,observed,root):
    pre,suffix=prefix_suffix(lex)
    h=Counter();consistent={}
    conds={"C":[w for w in observed if set(w)-set(SIGNS)=={"C"}and w!="Ceody"],
           "l":[w for w in observed if set(w)-set(SIGNS)=={"l"}],
           "Cl":[w for w in observed if set(w)-set(SIGNS)=={"l","C"}]}
    assert list(map(len,conds.values()))==[7,5,4]
    cache={};lc={}
    for v in cores(lex,pre):
        q,o,k,t,e,E,d,y=v
        h["grid"]+=1
        # Both independent probes qokCdy and qokol have a second mandatory
        # full form as suffix. Use that shared prefix for both lookups.
        prefix=q+o+k;dy=d+y
        forms=suffix.get(prefix)
        if not forms:continue
        if (prefix,dy)not in cache:
            cache[prefix,dy]=[s[:-len(dy)] for s in forms if len(s)>len(dy)and s.endswith(dy)]
        if (prefix,o) not in lc:
            lc[prefix,o]=[s[len(o):]for s in forms if len(s)>len(o)and s.startswith(o)]
        poss=cache[prefix,dy];poss2=lc[prefix,o]
        c=[x for x in poss if x+e+k+y in lex and x+e+dy in lex and x+e+y in lex and
                                     x+E+dy in lex and x+E+y in lex]
        l=[x for x in poss2 if o+x+k+E+dy in lex and d+o+x in lex and q+o+x in lex]
        h["ch"]+=bool(c);h["l"]+=bool(l)
        strict=any(x+e+o+dy in lex for x in c)
        h["strict_ch"]+=strict
        h["both"]+=bool(c and l)
        if not c or not l:continue
        a=False;strict_a=False
        for b,x in product(c,l):
            key=dict(zip(CORE,v+(b,x),strict=True))
            if any(render(w,key)not in lex for w in conds["Cl"]):continue
            if any(render(w,key)not in lex for w in observed if w!="Ceody"):raise ArithmeticError(key)
            sig=fingerprint([rev,key])
            if sig in consistent:raise ArithmeticError("Duplicate split")
            consistent[sig]=key
            a=True;strict_a|=render("Ceody",key)in lex
        h["joint"]+=a
        h["strict_joint"]+=strict_a
    numbers=load_rows(root/"28-familles/stages.csv")
    for k in ("grid","ch","l","strict_ch","both","joint","strict_joint"):
        n=sum(int(r[k])for r in numbers if int(r["reverse"])==rev)
        if h[k]!=n:raise ArithmeticError((k,h[k],n))
    expect={r["key"]:{u:r[u]for u in CORE}for r in load_rows(root/"28-familles/extensions.csv")if int(r["reverse"])==rev}
    if consistent!=expect:raise ArithmeticError("Different actual tables")
    return dict(reverse=rev,**{k:h[k]for k in ("grid","ch","l","strict_ch","both","joint","strict_joint")}),consistent

class Direct:
    # Length-unrestricted factor enumeration. Open slots have a known
    # adjacent string. Enumerate extensions via ordered dictionary ranges.
    def __init__(self,lex):
        self.lex=lex
        self.f=sorted(lex);self.b=sorted(w[::-1]for w in lex)
    def endings(self,p):
        assert p
        i=bisect_left(self.f,p)
        while i<len(self.f) and self.f[i].startswith(p):
            w=self.f[i];i+=1
            if len(w)>len(p):yield w[len(p):]
    def beginnings(self,t):
        assert t
        p=t[::-1]
        i=bisect_left(self.b,p)
        while i<len(self.b) and self.b[i].startswith(p):
            w=self.b[i];i+=1
            if len(w)>len(t):yield w[len(t):][::-1]
    def gap(self,p,t):
        if len(p)>=len(t):
            for candidate in self.endings(p):
                if not t:yield candidate
                elif len(candidate)>len(t)and candidate.endswith(t):yield candidate[:-len(t)]
        else:
            for candidate in self.beginnings(t):
                if len(candidate)>len(p)and candidate.startswith(p):yield candidate[len(p):]

def remainder(tab,ix,allwords):
    # Factor the 71 conditions in a different order. In particular take
    # both trailing letter runs by splitting plain endings directly.
    opts={};lex=ix.lex
    h=tab.__getitem__
    for letter,w in zip("SKT",("Seol","CeKy","CTy")):
        p,t=w.split(letter)
        candidates=ix.gap(render(p,tab),render(t,tab))
        test=[v for v in allwords if letter in v]
        opts[letter]={s for s in candidates if all(render(v,tab|{letter:s})in lex for v in test)}
    def relevant(keys):
        return [w for w in allwords if set(w)<=set(CORE+keys)and set(w)&set(keys)]
    acheck=relevant("a");rs=relevant("ar")
    prefix=render("qok",tab)
    mids={}
    aa=[a for a in ix.gap(prefix,h("l")) if all(render(w,tab|{"a":a})in lex for w in acheck)]
    for a in aa:
        k=tab|{"a":a}
        rr=[v for v in ix.endings(prefix+a)if all(render(w,k|{"r":v})in lex for w in rs)]
        possible=defaultdict(lambda:defaultdict(set))
        for ending in ix.endings(prefix+a):
            if len(ending)<2:continue
            for p in "iI":
                # Enumerate the shared n explicitly, including repeated tails.
                for m in range(1,len(ending)):
                    front,n=ending[:m],ending[m:]
                    test=k|{p:front,"n":n}
                    if all(render(w,test)in lex for w in relevant("a"+p+"n")):
                        possible[n][p].add(front)
        for n,blocks in possible.items():
            if not blocks.get("i")or not blocks.get("I"):continue
            for v,e in product(blocks["i"],blocks["I"]):
                new=k|{"i":v,"I":e,"n":n}
                signed=[r for r in rr if r+a+e+n in lex]
                if not signed:continue
                if (a,v,e,n)not in mids:
                    add=[s for s in ix.beginnings(a+e+n)if s+a+v+n in lex]
                    mids[a,v,e,n]=[(r,s)for r in signed for s in add]
    full=[dict(a=a,i=v,I=e,n=n,r=r,s=s)for (a,v,e,n),values in mids.items()for r,s in values]
    assert all(all(render(w,tab|h)in lex for w in allwords if set(w)<=set(CORE+FIELDS))for h in full)
    return opts,full

def compare(rest,letters,raw):
    projections=set()
    for h in rest:
        projections.add((h["a"],h["i"]+h["n"],h["I"]+h["n"],h["r"],h["s"]))
    if not raw:
        assert not rest or not all(letters.values())
    else:
        assert {c:sorted(l)for c,l in letters.items()}==raw["factors"]
        assert sorted(projections)==list(map(tuple,raw["choices"]))
    return len(projections)

def transfer(k,choices,independent,idx,lex,initial):
    # Keep exact lists by interacting variables. Later thresholds can be
    # skipped once the set is provably empty.
    states=[];fail=[]
    count=len(choices)*math.prod(len(v)for v in independent.values())
    if count!=initial:raise ArithmeticError((initial,count))
    k_pairs=[(a,b)for a in sorted(independent["S"])for b in sorted(independent["K"])]
    t=independent["T"]
    pool=[dict(row)for row in choices]
    for freq in range(25,0,-1):
        prev=count
        queries=[w for w,rs in idx.items()if len(rs)==freq and set(w)<=set(ALPH)]if freq<25 else []
        if not count:
            states.append((freq,0,0,0,0,0));continue
        bycore=[w for w in queries if set(w)<=set(CORE)]
        bad=[w for w in bycore if render(w,k)not in lex]
        outside=[w for w in queries if w not in bycore]
        if bad:count=0;fail.extend(bad)
        if count:
            tests=[w for w in outside if set(w)<=set(CORE+FIELDS)]
            sec=[w for w in outside if set(w)<=set(CORE+"SK")]
            third=[w for w in outside if set(w)<=set(CORE+"T")]
            assert set(outside)==set(tests+sec+third),outside
            if tests:pool=[h for h in pool if all(render(w,k|h)in lex for w in tests)]
            if sec:k_pairs=[(a,b)for a,b in k_pairs if all(render(w,k|{"S":a,"K":b})in lex for w in sec)]
            if third:t={x for x in t if all(render(w,k|{"T":x})in lex for w in third)}
            count=len(pool)*len(k_pairs)*len(t)
        projections=len({(r["a"],r["r"],r["s"],r["i"]+r["n"],r["I"]+r["n"])for r in pool})
        states.append((freq,count,projections*len(t)*len(k_pairs)if count else 0,
                       len(pool)if count else 0,len(k_pairs) if count else 0,len(t)if count else 0))
        assert prev>=count
    return states,fail

def run(out,root=HOME/"resultats",pool=None):
    if pool is None:pool=large(root)
    assert fingerprint(sorted(pool))==load_rows(root/"22-flexions/inventory.csv")[-1]["sha256"]
    initial=load_rows(root/"27-frequents/queries.csv")
    words=[r["units"]for r in initial]
    observed=[w for w in words if set(w)<=set(CORE)]
    assert len(words)==71 and len(observed)==34
    idx=all_b()
    valid=read(root/"28-familles/products.json")
    needed={r["key"]:int(r["valid"])for r in load_rows(root/"28-familles/extensions.csv")}
    cross=[];checked=[];traces=[];failures=[]
    for rev in (0,1):
        lex={s[::-1]for s in pool}if rev else pool
        h,tables=verify_core(lex,rev,observed,root)
        print(h,flush=True)
        cross.append(h)
        if not tables:continue
        ix=Direct(lex)
        for sig,k in sorted(tables.items()):
            opts,rest=remainder(k,ix,words)
            n=compare(rest,opts,valid.get(sig))
            checked.append(dict(key=sig,reverse=rev,full=needed[sig],coupled=len(rest),projections=n,
                     **{c:len(v)for c,v in opts.items()}))
            if not needed[sig]:continue
            states,bad=transfer(k,rest,opts,idx,lex,needed[sig])
            for freq,count,views,sets,pairs,t in states:
                traces.append(dict(key=sig,reverse=rev,threshold=freq,tables=count,without_n_split=views,
                                   coupled=sets,sk=pairs,t=t))
            for w in bad:failures.append(dict(key=sig,reverse=rev,units=w,missing=render(w,k)[::-1]if rev else render(w,k)))
    totals=[]
    for floor in range(25,0,-1):
        rows=[r for r in traces if r["threshold"]==floor]
        eligible=[w for w,rs in idx.items()if len(rs)>=floor and set(w)<=set(ALPH)]
        totals.append(dict(frequency=floor,groups=len(eligible),positions=sum(len(idx[w])for w in eligible),
                      new=" ".join(sorted(w for w in eligible if len(idx[w])==floor))if floor<25 else "",
                      tables=sum(r["tables"]for r in rows),families=sum(r["tables"]>0 for r in rows),
                      without_n_split=sum(r["without_n_split"]for r in rows)))
    dest=folder(out)
    save(dest/"independent.csv",cross);save(dest/"coupled.csv",checked);save(dest/"by_key.csv",traces)
    save(dest/"summary.csv",totals)
    if failures:save(dest/"failed.csv",failures)
    return totals

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
