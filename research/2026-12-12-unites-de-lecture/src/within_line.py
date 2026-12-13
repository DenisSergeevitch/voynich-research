"""Within-line diagnostics on lines previously excluded as a whole."""
from __future__ import annotations
from collections import Counter,defaultdict
from fractions import Fraction as F
from itertools import chain,product
from pathlib import Path
import argparse,json
import numpy as np
from study import HOME,read,dump,save,folder
from contexts import (inventory,registry,consensus,alternative,project,simulations,timm,prefix,
                      isq,family,read_pin,PREVIOUS,generator_module)
from decompose import exact_flips
from corpus import printable
from material import blocks

N=1999
SEED=814200
RULES=("interior","length","half","final")
def common():
    base=consensus("B")
    fixed=registry(inventory(base))
    a=consensus("A")
    keep={l.loc for l in chain(*base)}
    table={"B":base,"A":a,"Timm":timm()}
    for tr in ("ZL","IT"):
        orig=blocks(tr)
        for label,select in (("out",False),("in",True)):
            table[tr+"_"+label]=tuple([l for l in seq if l.group=="B"and (l.loc in keep)==select] for seq in orig)
    assert {l.loc for l in chain(*table["ZL_out"])}.isdisjoint(keep)
    return fixed,table

def pairs(parts,table,scope):
    for l in chain(*parts):
        by=defaultdict(lambda:([],[]))
        for i,w in enumerate(l.words):
            if not (w in table and l.pair(i-1)and l.pair(i)):continue
            stem,_,other=table[w]
            if other!=scope:continue
            by[stem][int(w!=stem)].append(i)
        for s,(a,b)in by.items():
            for i,j in product(a,b):
                u,v=l.words[i+1],l.words[j+1]
                yield dict(sheet=l.sheet,page=l.page,hand=l.hand,section=l.section,locus=l.loc,stem=s,
                      width=len(l.words),base_slot=i+1,added_slot=j+1,overlap=int(abs(i-j)<=1),
                      triplet_overlap=int(abs(i-j)<=2),at_edge=int(max(i,j)+2==len(l.words)),
                      base=printable(l.words[i],"ZL"),added=printable(l.words[j],"ZL"),
                      right0=printable(u,"ZL"),right1=printable(v,"ZL"),
                      q=int(isq(v))-int(isq(u)),frame=int(family(v))-int(family(u)),
                      o=int(v.startswith("o"))-int(u.startswith("o")),
                      first=1 if j<i else -1,
                      # Remove the target q before measuring the visible length.
                      longer=(len(v.removeprefix("q"))-len(u.removeprefix("q"))),
                      same_tail=int(prefix(v)==prefix(u)))

def line_score(rows,field):
    d=defaultdict(lambda:defaultdict(lambda:defaultdict(list)))
    for r in rows:d[r["sheet"]][r["locus"]][r["stem"]].append(r[field])
    def avg(t):
        t=list(t);return sum(t,F(0))/len(t)
    by={s:avg(avg(avg(u)for u in v.values())for v in lines.values())for s,lines in d.items()}
    return by

def report(rows,field="q",flips=True):
    by=line_score(rows,field)
    act=[r for r in rows if r[field]]
    plus=sum(r[field]>0 for r in act)
    pos=sum(u>0 for u in by.values());neg=sum(u<0 for u in by.values())
    return dict(pairs=len(rows),lines=len({r["locus"]for r in rows}),strata=len({(r["locus"],r["stem"])for r in rows}),
        positions=len({(r["locus"],r[c])for r in rows for c in ("base_slot","added_slot")}),
        sheets=len(by),informative=pos+neg,pos=pos,neg=neg,plus=plus,minus=len(act)-plus,
        tie=len(rows)-len(act),first_right=sum(r[field]*r["first"]>0 for r in act),
        longer_right=sum(r[field]*r["longer"]>0 for r in act),longer_tie=sum(not r["longer"] for r in act),
        effect=float(sum(by.values())/len(by))if by else None,
        flip=exact_flips(list(by.values()))if flips else None)

def analyse(rows):
    for kind,sub in (("all",rows),("nonoverlap",[r for r in rows if not r["overlap"]]),
              ("triplets",[r for r in rows if not r["triplet_overlap"]]),
              ("not_final",[r for r in rows if not r["at_edge"]]),
              ("clean",[r for r in rows if not(r["at_edge"]or r["overlap"])]),
              ("e_first",[r for r in rows if r["first"]>0]),("e_after",[r for r in rows if r["first"]<0])):
        for f in ("q","frame","o")if kind=="all"else ("q",):
            yield dict(kind=kind,field=f,**report(sub,f))

def pools(l,rule):
    # End positions, unclear fields and both sides of gaps remain fixed.
    by=defaultdict(list)
    block=0
    for i,w in enumerate(l.words):
        if not l.pair(i-1):block+=1
        if not(l.pair(i-1) and l.pair(i)):continue
        extra={"interior":0,"length":len(w),"half":2*i>=len(l.words),"final":w[-1]}[rule]
        by[block,extra].append(i)
    return list(by.values())

def shuffle(parts,table,rule,seed,n=N):
    # For a within-line contrast both central groups must be interior.
    # Every eligible position stays interior, so the denominators and
    # the complete set of eligible families and lines are invariant.
    rng=np.random.default_rng(seed)
    values=defaultdict(list);mobility=Counter();nlines=0
    for l in chain(*parts):
        regs=defaultdict(lambda:([],[]))
        for i,w in enumerate(l.words):
            if not(w in table and l.pair(i-1) and l.pair(i)):continue
            s,_,other=table[w]
            if not other:regs[s][int(w!=s)].append(i)
        regs={s:v for s,v in regs.items() if all(v)}
        if not regs:continue
        nlines+=1
        m=len(l.words)
        pos=np.tile(np.arange(m),(n+1,1))
        for b in pools(l,rule):
            size=len(b)
            if size>1:
                # Inverse permutation. pos[b] = output position of input b.
                pos[1:,b]=np.array(b)[rng.random((n,size)).argsort(axis=1)]
            mobility["n"]+=size;mobility["possible"]+=size*(size>1)
            mobility["exchangeable"]+=size*(len({l.words[i]for i in b})>1)
        after=np.argsort(pos,axis=1)
        valid=np.array([int(bool(w and isq(w)))for w in l.words])
        terms=[]
        for s,(a,b)in regs.items():
            def frequency(js):
                ix=pos[:,js]+1
                orig=np.take_along_axis(after,ix,axis=1)
                return valid[orig].mean(axis=1)
            terms.append(frequency(b)-frequency(a))
        values[l.sheet].append(np.mean(terms,axis=0))
    if not values:return dict(n=0,seed=seed,lines=nlines,sheets=0)
    series=np.mean([np.mean(v,axis=0)for v in values.values()],axis=0)
    null=series[1:]
    return dict(n=n,seed=seed,lines=nlines,sheets=len(values),interior=mobility["n"],
          swappable=mobility["possible"],distinct=mobility["exchangeable"],obs=float(series[0]),
          mean=float(null.mean()),std=float(null.std()),p025=float(np.quantile(null,.025)),
          p975=float(np.quantile(null,.975)),p_upper=float((1+(null>=series[0]-1e-11).sum())/(1+n)))

def copies(root,table,base):
    gen=generator_module()
    fit=alternative(root,"ZL")
    settings=json.loads(read_pin(PREVIOUS/"REGLAGES6_A.json"))
    for seed in range(1312700,1312800):
        generated=project(simulations(fit,settings,gen,seed),base)
        for k,t in (("fixed",table),("own",registry(inventory(generated)))):
            sample=list(pairs(generated,t,0))
            yield dict(seed=seed,registry=k,**report(sample,flips=False))

def run(dest,root=HOME/"resultats"):
    fixed,data=common()
    pairs_all=[];tests=[];perms=[]
    for i,(name,parts)in enumerate(data.items()):
        for outside in (0,1):
            selected=list(pairs(parts,fixed,outside))
            pairs_all.extend(dict(source=name,outside=outside,**r)for r in selected)
            tests.extend(dict(source=name,outside=outside,**v)for v in analyse(selected))
            if not outside and name in ("B","ZL_out","IT_out"):
                for j,rule in enumerate(RULES):
                    res=shuffle(parts,fixed,rule,SEED+10*i+j)
                    assert abs(report(selected)["effect"]-res["obs"])<1e-10
                    perms.append(dict(source=name,rule=rule,**res))
    for outside in (0,1):
        def ids(source):return {r["locus"]for r in pairs_all if r["outside"]==outside and r["source"]==source}
        for source,minus,label in (("IT_out","ZL_out","IT_only_out"),("ZL_in","B","ZL_only_in"),
                                  ("IT_in","B","IT_only_in")):
            skip=ids(minus)
            t=[r for r in pairs_all if r["outside"]==outside and r["source"]==source and r["locus"]not in skip]
            tests.extend(dict(source=label,outside=outside,**v)for v in analyse(t))
    main={r["source"]+"."+r["kind"]:r for r in tests if not r["outside"]and r["field"]=="q"}
    z=main["ZL_out.all"]
    checks=dict(n=z["informative"]>=10,direction=(z["effect"]or 0)>0,p=z["flip"]is not None and z["flip"]<=.05,
        it=(main["IT_out.all"]["effect"]or 0)>0,clean=(main["ZL_out.clean"]["effect"]or 0)>0)
    assert main["B.all"]["plus"]==12 and main["B.all"]["minus"]==0
    sims=list(copies(root,fixed,data["B"]))
    out=folder(dest)
    save(out/"pairs.csv",pairs_all)
    save(out/"tests.csv",tests)
    save(out/"copy.csv",sims)
    save(out/"permutations.csv",perms)
    result=dict(checks=checks,pass_all=all(checks.values()),primary=z,
           lines={k:sum(map(len,v))for k,v in data.items()},
           wording="IT_only_out excludes lines contributing an eligible pair under ZL_out, not whole folios.")
    dump(out/"summary.json",result)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out))
