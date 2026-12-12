"""Frequent-form register and sensitivity to removing singletons and low counts."""
from __future__ import annotations
import argparse,sys
from itertools import chain
from collections import Counter,defaultdict
from pathlib import Path
from study import HOME,save,dump,read,load_rows,folder,fingerprint
from inventories import large
from material import blocks
from grid import SIGNS,render
from corpus import printable
from oval_rule import special,terms,Index

def all_b():
    it={l.loc:l for l in chain(*blocks("IT"))}
    index=defaultdict(list)
    for part,seq in zip(("fit","test"),blocks("ZL"),strict=True):
        for l in seq:
            s=it.get(l.loc)
            if not (l.group=="B"and s and s.breaks==l.breaks and len(l.words)==len(s.words)):continue
            for j,(w,y)in enumerate(zip(l.words,s.words,strict=True),1):
                if w and w==y:
                    index[w].append(dict(locus=l.loc,slot=j,page=l.page,sheet=l.sheet,section=l.section,
                           hand=l.hand,part=part,units=w,eva=printable(w,"ZL")))
    assert sum(map(len,index.values()))==10732
    return dict(index)

def register(idx):
    summary=[];pos=[]
    for w in sorted(idx,key=lambda a:(-len(idx[a]),a)):
        vals=idx[w]
        if len(vals)<25:continue
        pos.extend(vals)
        summary.append(dict(units=w,eva=printable(w,"ZL"),positions=len(vals),
                       novel="".join(sorted(set(w)-set(SIGNS))),sheets=len({r["sheet"]for r in vals}),
                       faces=len({r["page"]for r in vals}),lines=len({r["locus"]for r in vals}),
                       parts=" ".join(sorted({r["part"]for r in vals})),
                       sections=" ".join(sorted({r["section"]for r in vals})),
                       **{"hand_"+h:sum(r["hand"]==h for r in vals)for h in ("2","3","5")},
                       **{p:sum(r["part"]==p for r in vals)for p in ("fit","test")}))
    assert len(summary)==71 and len(pos)==4773
    return summary,pos

def binding(t,ix,domains,index,minimum,zero):
    # A star joining l to ch and sh. Fix l, then left/right choices are independent.
    allowed=set(SIGNS+"ClS")
    q=[w for w,v in index.items()if len(v)>=minimum and len(w)>1 and set(w)<=allowed]
    # Includes the base as well, unlike the per-sign sensitivity.
    if any(render(special(w),t)not in ix.pool for w in q if set(w)<=set(SIGNS)):return 0,None,"base"
    choice={}
    for unit in "ClS":
        eq=[w for w in q if set(w)-set(SIGNS)=={unit}]
        if not eq:return None,None,"no_query"
        if any(w not in domains for w in eq):raise ArithmeticError(eq)
        vals=set.intersection(*(domains[w]for w in eq))
        if not zero:vals.discard("")
        if not vals:return 0,None,unit
        choice[unit]=vals
    links={}
    for char in "CS":
        links[char]=[w for w in q if set(w)-set(SIGNS)=={"l",char}]
    assert not any({"C","S"}<=set(w)for w in q)
    total=0;example=None
    for l in sorted(choice["l"]):
        opts={}
        for ch in "CS":
            d=choice[ch]
            for w in links[ch]:
                h=terms(special(w),{**t,"l":l},ch)
                d={v for v in d if v.join(h)in ix.pool}
            opts[ch]=d
            if not d:break
        if opts.get("C")and opts.get("S"):
            total+=len(opts["C"])*len(opts["S"])
            if example is None:example={"l":l,**{ch:min(opts[ch])for ch in "CS"}}
    if example:assert all(render(special(w),{**t,**example})in ix.pool for w in q)
    return total,example,"joint"

def evaluate(t,ix,index,spec):
    record=[];joint=[];domains={}
    # Domains are computed once per distinct condition and table, not per threshold.
    head=dict(key=t["key"],different=t["different"],reverse=t["reverse"])
    extra={w for w,v in index.items()if len(v)>=25 and len(w)>1 and len(set(w)-set(SIGNS))==1 and
                                                    set(w)<=set(SIGNS+"ClS")}
    for unit,pairs in sorted(spec.items()):
        tests={w:terms(special(w),t,unit)for w in set(pairs)|{w for w in extra if unit in w}if len(w)>1}
        by={}
        for w,v in sorted(tests.items()):
            if v not in by:by[v]=ix.domain(v)
            domains[w]=by[v]
        for threshold in (5,10,15,20,25,30,40,50):
            q=[w for w in pairs if len(w)>1 and pairs[w][0]>=threshold]
            if q:
                vals=set.intersection(*(domains[w]for w in q))
                n=len(vals);empty=int(""in vals)
            else:n=empty=None
            record.append(dict(**head,unit=unit,threshold=threshold,groups=len(q),
                     positions=sum(pairs[w][0]for w in q),count=n,nonempty=n-empty if q else None,zero=empty))
    for m in (25,30,40,50):
        for zero in (False,True):
            n,e,why=binding(t,ix,domains,index,m,zero)
            joint.append(dict(**head,threshold=m,zero=int(zero),joint=n,reason=why,
                         C=(e or {}).get("C"),S=(e or {}).get("S"),l=(e or {}).get("l")))
    return record,joint

def run(out,root=HOME/"resultats",pool=None):
    directory=root/"26-ovale";spec=read(directory/"inventory.json")["groups"]
    index=all_b();grouped,positions=register(index)
    if pool is None:pool=large(root)
    assert fingerprint(sorted(pool))==load_rows(root/"22-flexions/inventory.csv")[-1]["sha256"]
    rej=[];links=[]
    for rev in (0,1):
        ix=Index((w[::-1]if rev else w)for w in pool)
        for t in load_rows(directory/"keys.csv"):
            if int(t["reverse"])!=rev:continue
            row,joint=evaluate(t,ix,index,spec)
            rej.extend(row);links.extend(joint)
        del ix
        print("reverse",rev,"entries",len(rej),flush=True)
    dest=folder(out)
    save(dest/"queries.csv",grouped);save(dest/"positions.csv",positions)
    save(dest/"single.csv",rej);save(dest/"joint.csv",links)
    return rej,links

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
