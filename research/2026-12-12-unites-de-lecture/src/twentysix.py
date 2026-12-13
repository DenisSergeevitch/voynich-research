"""Complete fixed-table counts by separating the only shared suffix constraint."""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
from itertools import product
from math import prod
from pathlib import Path
from study import HOME,dump,folder,save,load_rows,fingerprint
from null_limits import mapping,ALPHA,CASES
from oval_rule import Index,terms
from panel7 import read_pool,info
from grid import render
from remainders import select,visible
from inventories import prepare
from strong import all_b
from siena import books,block,IDS

CENTRAL="arsp"
CORE=ALPHA+CENTRAL
ISOLATED="mfTPF"
SHARED="iIJnK"
ALL=CORE+ISOLATED+SHARED
COUPLED="CKaIn"
def partition(idx,sc):
    allowed=set("".join(idx))
    ws=select(idx,sc,allowed)
    outside=defaultdict(list)
    tiers=defaultdict(list)
    for w in ws:
        a=set(w)-set(ALPHA)
        b=a-set(CENTRAL)
        if not b:
            if len(a)>1:tiers["cross"].append(w)
            elif a:tiers[next(iter(a))].append(w)
            else:tiers["base"].append(w)
            tiers["core"].append(w)
        else:
            code="".join(sorted(b))
            if code=="IKn":
                assert w==COUPLED
            else:
                assert code in (list(ISOLATED)+["i","I","in","In","Jn","n","K"])
                assert w.count(code)==1 and all(w.count(z)==1 for z in code)
            outside[code].append(w)
    assert outside["IKn"]==[COUPLED] and outside["n"]==["qokan"]
    assert set("".join(ws))==set(ALL) and len(ALL)==26
    assert len(ws)==len(tiers["core"])+sum(map(len,outside.values()))
    return ws,dict(tiers),dict(outside)

def shells(words,code,t):
    return tuple(sorted({terms(w,t,code)for w in words},
               key=lambda v:(-max(len(v[0]),len(v[-1])),-sum(map(len,v)),v)))

def suffix_matches(heads,joined):
    valid=set(heads)
    out=defaultdict(list)
    for s in joined:
        for cut in range(len(s)+1):
            if s[:cut]in valid:out[s[cut:]].append(s[:cut])
    return dict(out)

class Domains:
    def __init__(self,ix):
        self.ix=ix
        self.dom={}
        self.pairs={}
        self.ends={}
        self.linked={}
        self.box={}
    def get(self,v):
        if v not in self.dom:
            values=self.ix.intersect(v)
            self.dom[v]=tuple(sorted(values))
        return self.dom[v]
    def suffix(self,head,combined):
        k=(head,combined)
        if k not in self.pairs:self.pairs[k]=suffix_matches(self.get(head),self.get(combined))
        return self.pairs[k]
    def endings(self,h,n):
        if (h,n)not in self.ends:
            arr=self.get(h)
            self.ends[h,n]=tuple(x[:-len(n)]for x in arr if x.endswith(n)) if n else arr
        return self.ends[h,n]
    def k_join(self,h,l,r):
        if (h,l,r)not in self.linked:
            self.linked[h,l,r]=tuple(x for x in self.get(h) if l+x+r in self.ix.pool)
        return self.linked[h,l,r]
    def escaped(self,h):
        if h not in self.box:
            values=self.get(h)
            self.box[h]=min(len(h),len({x.join(shape)for shape in h for x in values[:1]}))
        return self.box[h]

def suffix_groups(db,h,t):
    left=db.suffix(h["i"],h["in"]);right=db.suffix(h["I"],h["In"])
    for n in sorted(left.keys()&right.keys()):
        if not all(n.join(v)in db.ix.pool for v in h["n"]):continue
        js=db.endings(h["Jn"],n)
        if not js:continue
        for cap in right[n]:
            ks=db.k_join(h["K"],t["C"],t["a"]+cap+n)
            if ks:yield n,cap,left[n],js,ks

def joined(groups):
    n_all=n_literal=0
    pick=None;simple=None;min_null=6
    for n,cap,low,high,ks in groups:
        n_all+=len(ks)*len(low)*len(high)
        if cap in ("",) or (len(cap)%2==0 and cap[:len(cap)//2]*2==cap):
            stem=cap[:len(cap)//2]
            if stem in low and stem*3 in high:
                n_literal+=len(ks)
                if not simple:simple=dict(zip(SHARED,[stem,cap,stem*3,n,ks[0]],strict=True))
        choose=[next((v for v in arr if v),"")for arr in (low,high,ks)]
        tup=(choose[0],cap,choose[1],n,choose[2])
        weight=sum(not x for x in tup)
        if weight<min_null:
            pick=dict(zip(SHARED,tup,strict=True));min_null=weight
    return n_all,n_literal,pick,simple

def combine(db,words,tiers,outer,idx,pool,rev,t):
    groups={u:shells(q,u,t)for u,q in outer.items()if u!="IKn"}
    n_all,n_lit,joined_example,litex=joined(suffix_groups(db,groups,t))
    if not n_all:return None
    options={u:db.get(groups[u])for u in ISOLATED}
    alone=prod(map(len,options.values()))
    if not alone:return None
    vals={u:next((v for v in vs if v),"")for u,vs in options.items()}
    literal=t["E"]==t["e"]*2 and t["R"]==t["e"]*3
    sample=t|vals|joined_example
    core=Counter()
    values=Counter()
    for w in words:
        value=info(w,sample,rev)
        if value not in pool:raise ArithmeticError((w,t,sample))
        values[value]+=len(idx[w])
        if not set(w)-set(CORE):core[value]+=len(idx[w])
    if litex:
        simple=t|vals|litex
        assert all(info(w,simple,rev)in pool for w in words)
        assert simple["I"]==simple["i"]*2 and simple["J"]==simple["i"]*3
    # Each value of a variable sequence between the same known literal pieces
    # returns the same string. Treat the single cross-word as one extra type.
    bound=len(core)+1+sum(map(len,groups.values()))
    assert len(values)<=bound
    assert sum(core.values())==sum(len(idx[w])for w in tiers["core"])
    return dict(free=alone,linked=n_all,linked_literal=n_lit,
         total=n_all*alone,literal_i=n_lit*alone,literal_e=int(literal)*n_all*alone,
         both=int(literal)*n_lit*alone,**{"n_"+u:len(v)for u,v in options.items()},
         min_nulls=sum(not v for v in sample.values()),core_outputs=len(core),core_peak=max(core.values()),
         bound=bound,sample_outputs=len(values),sample_peak=max(values.values()),
         sample=visible(sample.values()),sample_literal_i=visible(simple.values())if litex else "",
         sample_hash=fingerprint(sorted(values.items())),i_mass=sum(v for w,v in values.items()if set(w)=={"i"}))

def extend(db,layout,idx,pool,rev,t):
    words,tiers,outer=layout
    assert all(info(w,t,rev)in pool for w in tiers["base"])
    options=[db.get(shells(tiers[u],u,t))for u in CENTRAL]
    counts=Counter(before=prod(map(len,options)),core=0,extendible=0)
    chosen=[]
    for a in product(*options):
        u=t|dict(zip(CENTRAL,a,strict=True))
        if not all(render(w,u)in db.ix.pool for w in tiers["cross"]):continue
        counts["core"]+=1
        c=combine(db,words,tiers,outer,idx,pool,rev,u)
        if c is None:continue
        chosen.append(dict(core=visible(u.values()),**c))
        counts["extendible"]+=1
    return counts,chosen

def report(src,scope,layout,idx,rows,attempts):
    words,tiers,outer=layout
    results=[]
    for direction in (0,1,"both"):
        data=[r for r in rows if direction=="both"or direction==r["reverse"]]
        attempts_here=[r for r in attempts if direction=="both"or direction==r["reverse"]]
        def high(code):return max((r[code]for r in data),default=None)
        def low(code):return min((r[code]for r in data),default=None)
        results.append(dict(inventory=src,scope=scope,reverse=direction,forms=len(words),
               positions=sum(len(idx[w])for w in words),core_types=len(tiers["core"]),
               core_mass=sum(len(idx[w])for w in tiers["core"]),start=len(attempts_here),
               core=sum(r["core"]for r in attempts_here),bases=len({r["parent"]for r in data}),
               extendible=len(data),max16=high("core_outputs"),min_peak16=low("core_peak"),
               max_witness=high("sample_outputs"),max_possible=high("bound"),min_nulls=low("min_nulls"),
               **{k:sum(r[k]for r in data)for k in ("total","literal_i","literal_e","both")}))
    print(results[-1],flush=True)
    return results

def run(tmp,out,root=HOME/"resultats",shared=None):
    old=read_pool(shared or prepare(tmp,root),root)
    extra=block(books(),IDS)
    idx=all_b();summaries=[];steps=[];all_rows=[];plans={}
    for sc in CASES:
        layout=partition(idx,sc)
        plans[sc]=dict(words=layout[0],core=layout[1],remaining=layout[2])
    for src,pool in (("old",old),("new",old|extra)):
        book=defaultdict(list);attempts=defaultdict(list)
        for rev in (0,1):
            db=Domains(Index(w[::-1]if rev else w for w in pool))
            for sc in CASES:
                layout=partition(idx,sc)
                for n,(direction,t)in enumerate(mapping(root,src,sc,ALPHA),1):
                    if direction!=rev:continue
                    tag=dict(inventory=src,scope=sc,reverse=rev,parent=n)
                    q,valid=extend(db,layout,idx,pool,rev,t)
                    attempts[sc].append(dict(**tag,base=visible(t.values()),**q))
                    book[sc].extend(dict(**tag,**r)for r in valid)
                print(src,rev,sc,len(book[sc]),len(db.dom),flush=True)
            del db
        for sc in CASES:
            summaries.extend(report(src,sc,partition(idx,sc),idx,book[sc],attempts[sc]))
            steps.extend(attempts[sc]);all_rows.extend(book[sc])
    folder(out)
    save(out/"summary.csv",summaries)
    save(out/"attempts.csv",steps)
    save(out/"branches.csv",all_rows)
    dump(out/"sets.json",dict(ordered_units=ALL,plans=plans))
    return summaries

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
