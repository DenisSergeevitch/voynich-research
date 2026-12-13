"""Full empty-value sensitivity and extension of the one-null candidates."""
from __future__ import annotations
import argparse, itertools, subprocess
from collections import Counter, defaultdict
from pathlib import Path
from study import HOME, compile_cpp, dump, folder, load_rows, save
from inventories import prepare
from grid import render
from oval_rule import Index, terms
from panel7 import ALPH, FIX, TEST, info, key, read_pool
from strong import all_b

PANEL=[FIX]+TEST
NEW="ltES"
def removed(mask):
    return "".join(c for i,c in enumerate(ALPH)if mask>>i&1)

def structural(mask):
    omit=removed(mask)
    groups=defaultdict(list)
    for w in PANEL:
        groups["".join(c for c in w if c not in omit)].append(w)
    merges=[g for g in groups.values()if len(g)>1]
    return dict(empty_bits=mask,omit=omit,n=len(omit),empty_words=" ".join(groups.get("",[])),
                structural_max=len(groups) if ""not in groups else 0,
                equalities=" ".join("=".join(g)for g in merges))

def column(values):
    return ".".join(s or "-" for s in values)

def extend(lex, idx, few):
    data=[];kept=[];order=[]
    for rev in (0,1):
        ix=Index(w[::-1]if rev else w for w in lex)
        for r in few:
            if int(r["reverse"])!=rev:continue
            base=key(r["example"])
            assert list(base)==list(ALPH)
            assert sum(not val for val in base.values())==1
            assert all(render(w,base)in ix.pool for w in PANEL)
            top=[w for w in idx if len(w)>1 and len(idx[w])>=10 and set(w)<=set(ALPH+NEW)]
            assert set(w for w in top if set(w)<=set(ALPH))==set(PANEL)
            for n in (10,9,8,7,6,5,4,3,2,1):
                terms0=sorted(w for w in idx if len(w)>1 and len(idx[w])>=n and set(w)<=set(ALPH+NEW))
                known=sorted(w for w in terms0 if set(w)<=set(ALPH))
                prior_fail=[w for w in known if render(w,base)not in ix.pool]
                if n==10:
                    choices={}
                    for u in NEW:
                        single=[w for w in terms0 if set(w)-set(ALPH)=={u}]
                        pattern=[terms(w,base,u)for w in single]
                        values=sorted(ix.intersect(sorted(pattern,key=lambda t:-max(len(t[0]),len(t[-1])))))
                        choices[u]=values
                        order.append(dict(example=r["example"],reverse=rev,unit=u,
                                          forms=len(single),allow_empty=int(""in values),
                                          count=len(values),domain=column(values)))
                    possible=list(itertools.product(*(choices[c]for c in NEW)))
                combos=[(v,base|dict(zip(NEW,v))) for v in possible]
                pass_all=[] if prior_fail else [
                    (v,k) for v,k in combos if all(render(w,k)in ix.pool for w in terms0)]
                possible=[v for v,k in pass_all]
                strict=[(v,k) for v,k in pass_all if all(v)]
                data.append(dict(reverse=rev,example=r["example"],threshold=n,forms=len(terms0),
                       positions=sum(len(idx[w])for w in terms0),known_fail=" ".join(prior_fail),
                       additional_nulls=len(pass_all)-len(strict),one_null=len(strict),
                       literal_double=sum(k["E"]==2*k["e"]for v,k in strict),
                       literal_with_extra=sum(k["E"]==2*k["e"]for v,k in pass_all),
                       max_distinct=max((len({render(w,k)for w in terms0})for v,k in strict),default=0)))
                for v,k in pass_all:
                    kept.append(dict(reverse=rev,example=r["example"],threshold=n,extra=column(v),
                                     one_null=int(all(v)),literal_double=int(k["E"]==2*k["e"]),
                                     distinct=len({render(w,k)for w in terms0})))
        del ix
    return data,kept,order

def analyse(tmp,out,root,pool):
    cells=load_rows(tmp/"rows.csv")
    counts=load_rows(tmp/"summary.csv")
    limits=[structural(i)for i in range(128)]
    seen=set();totals=Counter();profile=Counter();examples={}
    for row in cells:
        rev,m,g,a,n=(int(row[z])for z in ("reverse","empty_bits","distinct","letters","n"))
        assert (rev,m,g,a)not in seen
        seen.add((rev,m,g,a))
        t=key(row["example"])
        assert "".join(u for u,x in t.items()if not x)==removed(m)
        words={info(w,t,rev) for w in PANEL}
        assert words<=pool and len(words)==g and g<=limits[m]["structural_max"]
        assert len(set("".join(t.values())))==a and n>0
        totals[rev,m]+=n
        profile[m.bit_count(),g,a]+=n
        by=(m.bit_count(),g)
        examples[by]=min(examples.get(by,(rev,row["example"])),(rev,row["example"]))
    assert {(int(r["reverse"]),int(r["empty_bits"])):int(r["n"])for r in counts}==dict(totals)
    assert all(int(r["mask"])==0 for r in counts)
    assert all(not a["n"] or a["structural_max"]<len(PANEL)for a in limits)
    few=[r for r in cells if int(r["empty_bits"]).bit_count()==1]
    old=load_rows(root/"32-sept/one-null.csv")
    expected={(r["reverse"],r["example"])for r in old if not int(r["mask"])}
    assert {(r["reverse"],r["example"])for r in few}==expected
    assert sum(int(r["n"]) for r in few)==len(expected)==6
    summary=[];obs=[]
    for row in limits:
        m=row["empty_bits"]
        related=[z for z in cells if int(z["empty_bits"])==m]
        row.update(forward=totals[0,m],backward=totals[1,m],best=max((int(z["distinct"])for z in related),default=0))
    for i in range(8):
        chosen=[a for a in limits if a["n"]==i]
        total=[sum(a[c] for a in chosen)for c in ("forward","backward")]
        g=max(a["best"] for a in chosen)
        way,ex=examples.get((i,g),("",""))
        summary.append(dict(omissions=i,choices=len(chosen),possible=sum(bool(r["structural_max"])for r in chosen),
            formal_limit=max(a["structural_max"]for a in chosen),successful=sum(bool(a["best"])for a in chosen),
            forward=total[0],backward=total[1],total=sum(total),max_distinct=g,
            at_max=sum(n for (q,b,a),n in profile.items()if q==i and b==g),
            reverse=way,example=ex))
        if ex:
            k=key(ex)
            for w in PANEL:obs.append(dict(omissions=i,reverse=way,example=ex,units=w,word=info(w,k,way)))
    assert sum(r["total"]for r in summary)==sum(profile.values())
    idx=all_b()
    extra,full,domains=extend(pool,idx,few)
    out=folder(out)
    save(out/"detail.csv",cells)
    save(out/"summary.csv",summary)
    save(out/"masks.csv",limits)
    save(out/"examples.csv",obs)
    save(out/"extension.csv",extra)
    save(out/"domains.csv",domains)
    if full:save(out/"extended_tables.csv",full)
    print([(r["omissions"],r["total"],r["max_distinct"])for r in summary],flush=True)
    print("10-frequency extensions",[r["one_null"]for r in extra if r["threshold"]==10],flush=True)
    return summary

def run(tmp,out,root=HOME/"resultats",shared=None):
    lexfile=shared or prepare(tmp,root)
    pool=read_pool(lexfile,root)
    exe=compile_cpp("verification7",tmp)
    empty=tmp/"empty.txt"
    empty.touch(exist_ok=False)
    subprocess.run([exe,lexfile,"0","-4",empty,tmp/"summary.csv",tmp/"rows.csv"],check=True)
    return analyse(tmp,out,root,pool)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
