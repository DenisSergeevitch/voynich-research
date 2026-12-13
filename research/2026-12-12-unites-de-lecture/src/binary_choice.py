"""Exact cost of an arbitrary assignment at the free occurrences. No search cutoff."""
from __future__ import annotations
import argparse
from pathlib import Path
from collections import Counter,defaultdict
from itertools import product
from bisect import bisect_left
from study import HOME,read,load_rows,folder,save,dump
from more_letters import sets
from panel7 import ALPH,key,info
from grid import render
from without_y import Flexible

def decompose(s,mask):
    if len(mask)==1:
        if s==mask[0]:yield ()
        return
    p,t=mask[0],mask[-1]
    if len(s)<len(p)+len(t)or not s.startswith(p)or not s.endswith(t):return
    x=s[len(p):len(s)-len(t)]
    if len(mask)==2:yield (x,);return
    if len(mask)!=3:raise ValueError("at most two variable units allowed")
    middle=mask[1]
    for i in range(len(x)-len(middle)+1):
        if x.startswith(middle,i):
            yield x[:i],x[i+len(middle):]

def assemble(pattern,values):
    assert len(pattern)==len(values)+1
    return pattern[0]+"".join(x+y for x,y in zip(values,pattern[1:],strict=True))

class Index(Flexible):
    def __init__(self,pool,rev):
        super().__init__(pool,rev)
        self.domain={}
    def entries(self,pat):
        if len(pat)==1:
            j=bisect_left(self.a,pat[0])
            if j<len(self.a)and self.a[j]==pat[0]:yield ()
            return
        a,b=pat[0],pat[-1][::-1]
        spans=[(bisect_left(v,p),bisect_left(v,p+"{"))for v,p in ((self.a,a),(self.b,b))]
        rev=int(spans[0][1]-spans[0][0]>spans[1][1]-spans[1][0])
        words=self.b if rev else self.a
        for j in range(*spans[rev]):
            w=words[j][::-1]if rev else words[j]
            yield from decompose(w,pat)
    def options(self,pat):
        if pat not in self.domain:self.domain[pat]=list(self.entries(pat))
        return self.domain[pat]

def minimum(clauses):
    """A clause consists of alternative sets of values, any of which suffices."""
    if any(not x for x in clauses):return None,[]
    # Identical occurrences are interchangeable. A pair containing a valid
    # singleton is redundant for minimizing the support.
    constraints=[]
    for c in clauses:
        if () in c:continue
        singleton={q[0]for q in c if len(q)==1 or (len(q)==2 and q[0]==q[1])}
        pairs={tuple(sorted(q))for q in c if len(q)==2 and not singleton.intersection(q)}
        options=tuple([(v,)for v in sorted(singleton)]+sorted(pairs))
        if options:constraints.append(options)
    constraints.sort(key=len)
    visits=0
    def bounded(size,all_solutions):
        saved=set();seen=set()
        def go(selected):
            nonlocal visits
            if selected in seen:return False
            seen.add(selected);visits+=1
            cost=len(selected)
            for clause in constraints:
                if not any(all(x in selected for x in choice)for choice in clause):break
            else:saved.add(tuple(sorted(selected)));return True
            if cost>=size:return False
            for item in clause:
                next_set=selected.union(item)
                if len(next_set)<=size and go(next_set) and not all_solutions:return True
            return False
        go(frozenset())
        return sorted(saved)
    for size in range(2*len(constraints)+1):
        best=bounded(size,size<=2)
        if best:
            assert all(len(q)==size for q in best)
            return size,best
    raise AssertionError("no feasible assignment")

def matching(choices):
    # Truncation at the number of left vertices preserves maximum matching.
    right={}
    def path(w,seen):
        for bit in choices[w]:
            if bit in seen:continue
            seen.add(bit)
            if bit not in right or path(right[bit],seen):
                right[bit]=w;return True
        return False
    for w in sorted(choices,key=lambda z:(len(choices[z]),z)):
        path(w,set())
    left={v:k for k,v in right.items()}
    assert len(left)==len(right)and all(v in choices[w]for w,v in left.items())
    # Construct and check a vertex cover of identical size.
    L=set(choices)-set(left);R=set()
    stack=sorted(L)
    while stack:
        w=stack.pop()
        for x in choices[w]:
            if left.get(w)==x or x in R:continue
            assert x in right
            R.add(x)
            if right[x] not in L:L.add(right[x]);stack.append(right[x])
    assert len(choices)-len(L)+len(R)==len(left)
    assert all(w not in L or set(arr)<=R for w,arr in choices.items())
    return left

def flags(w,j):
    left=w[j-1]if j else "^"
    right=w[j+1]if j+1<len(w)else "$"
    d={"starts_q":w.startswith("q"),"at_start":j==0,"at_end":j==len(w)-1,
       "left_odd":j%2==0,"right_odd":(len(w)-j)%2==1,"length_odd":len(w)%2==1}
    for c in ALPH+"^":d["left_"+c]=c==left
    for c in ALPH+"$":d["right_"+c]=c==right
    for c in ALPH:d["first_"+c]=c==w[0];d["last_"+c]=c==w[-1]
    return d

def rules(values,rev,tab,sign,panel,allwords,pool):
    for cond in (flags("o",0)if len(values)>1 else ["constant"]):
        for way in range(len(values)):
            def choose(w,j):
                if len(values)==1:return values[0]
                return values[int(flags(w,j)[cond])^way]
            preds={}
            for w in list(panel)+[w for w in allwords if w not in panel]:
                v="".join(tab[c]if c!=sign else choose(w,j)for j,c in enumerate(w))
                v=v[::-1]if rev else v
                if w in panel and v not in pool:break
                preds[w]=v
            else:
                counts=Counter()
                for w,f in panel.items():counts[preds[w]]+=f
                lost=[w for w in allwords if preds[w]not in pool]
                yield dict(condition=cond,swap=way,distinct=len(counts),peak=max(counts.values()),
                      top=sorted(counts,key=lambda w:(-counts[w],w))[0],extra=sum(w not in panel for w in allwords),
                      extra_miss=len(lost),extra_lost=sum(allwords[w]for w in lost),failures=" ".join(sorted(lost)))

def example(values,pat,options):
    allowed=set(values)
    return next(v for v in options if allowed.issuperset(v))

def run(tmp,out,root=HOME/"resultats",source=None):
    pool=sets(source,root)["expanded"]
    tables=[r for r in load_rows(root/"78-exceptions/tables.csv")if r["inventory"]=="expanded"and r["sheet_miss"]=="0"]
    panels=read(root/"77-deux-faces/panels.json")
    records=[];solutions=[];witnesses=[];laws=[]
    assert len(tables)==58
    for rev in (0,1):
        index=Index(pool,rev)
        for r in tables:
            if int(r["reverse"])!=rev:continue
            c=r["variable"];tab=key(r["values"])
            for scope in ("sheet","all"):
                if int(r[scope+"_miss"]):continue
                ws=panels[scope]
                patterns={w:tuple(render(z,tab)for z in w.split(c))for w in ws}
                unique=sorted(set(patterns.values()),key=lambda x:(len(x),x))
                full={p:index.options(p)for p in unique}
                assert all(full.values())
                for positive in (0,1):
                    prefix=dict(id=int(r["id"]),variable=c,reverse=rev,scope=scope,positive=positive)
                    opt={p:[s for s in arr if not positive or all(s)]for p,arr in full.items()}
                    constraints=list(opt.values())
                    size,best=minimum(constraints)
                    distinct={}
                    for p,s in opt.items():
                        seen=set();sample=[]
                        for t in s:
                            x=assemble(p,t)
                            if rev:x=x[::-1]
                            assert x in pool
                            if x not in seen:sample.append(x);seen.add(x)
                            if len(sample)>=len(ws):break
                        distinct[p]=sample
                    edges={w:distinct[p]for w,p in patterns.items()}
                    assignment=matching(edges)
                    num_rules=0
                    for n,v in enumerate(best,1):
                        chosen=0
                        if size<=2:
                            for x in rules(v,rev,tab,c,ws,panels["all"],pool):
                                laws.append(dict(**prefix,choice=n,**x));chosen+=1
                        solutions.append(dict(**prefix,choice=n,values=".".join(x or "-"for x in v),rules=chosen))
                        num_rules+=chosen
                    for w,p in patterns.items():
                        a=example(best[0],p,opt[p])if best else ()
                        if best:
                            y=assemble(p,a)
                            if rev:y=y[::-1]
                            assert y in pool
                        witnesses.append(dict(**prefix,units=w,pattern="*".join(p),n=len(opt[p]),
                            assigned=".".join(x or "-"for x in a),output=y if best else "",matching=assignment.get(w,"")))
                    m=dict(**prefix,types=len(ws),fixed_values=r["distinct_signs"],minimum=size,
                         value_sets=len(best),all_minima=int(size is not None and size<=2),
                         rules=num_rules,max_distinct=len(assignment),no_options=sum(not a for a in edges.values()))
                    records.append(m)
                    print(*m.values(),flush=True)
        del index
    out=folder(out)
    save(out/"summary.csv",records)
    save(out/"choices.csv",solutions)
    save(out/"examples.csv",witnesses)
    save(out/"rules.csv",laws,columns=list(laws[0])if laws else ["id"])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,source=a.source)
