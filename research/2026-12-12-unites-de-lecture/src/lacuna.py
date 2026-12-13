"""Lower bounds on lexical exceptions, plus three single-page counterexamples."""
from __future__ import annotations
import argparse,subprocess
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from study import HOME,EXTERNAL,EXTRA,REPO,load_rows,read,dump,save,folder,compile_cpp
from panel7 import FIX,ALPH,TEST,read_pool,key,info
from inventories import prepare
from certificate import SIX,PANEL
from corpus import printable,FNS
from oval_rule import terms

GROUPS=("lCedy","Ceol","qokol")
PAGES=("f66r","f76v","f107v")
APPEAR=("qokeCy","okeCdy")

def costs(values,rev,pool):
    table=key(values)
    assert all(table.values())
    return {w:s for w in PANEL if (s:=info(w,table,rev))not in pool}

def shortfalls(rows,pool):
    result=[];seen=set()
    for r in rows:
        way=int(r["reverse"]);example=r["values"]
        z=costs(example,way,pool)
        assert (way,example,r["mode"])not in seen
        seen.add((way,example,r["mode"]))
        if r["mode"]=="known":assert FIX not in z and len(set(z.values()))<=1
        elif r["mode"]=="unknown":assert FIX in z and len(set(z.values()))==1
        elif r["mode"]=="two":assert FIX in z and "qokedy"not in z and len(z)<=2
        elif r["mode"]=="both":assert set(z)=={FIX,"qokedy"}
        else:raise ValueError("Invalid mode")
        t=key(example)
        result.append(dict(**r,groups=len(z),words=len(set(z.values())),units=" ".join(z),
                  add=" ".join(z.values()),distinct=len({info(w,t,way)for w in PANEL})))
    return result

def pair_forms(table,rev,pool,forms=GROUPS):
    sets={}
    for g in forms:
        a,b=terms(g,table,"l")
        if rev:a,b=b[::-1],a[::-1]
        # Values in this output are actual letter strings in reading
        # order; unlike coded keys they need not be reversed again.
        catalog=set()
        for s in pool:
            if len(s)<len(a)+len(b)or not s.startswith(a)or not s.endswith(b):continue
            catalog.add(s[len(a):len(s)-len(b)])
        sets[g]=catalog
    return sets

def probes(root,pool):
    cases=[c for c in read(root/"36-concurrence/cases.json")if c["family"]=="two"]
    out=[];examples=[]
    for r in cases:
        t=key(r["example"]);rev=r["reverse"]
        z=pair_forms(t,rev,pool)
        for n in range(1,len(z)+1):
            for g in combinations(z,n):
                v=set.intersection(*(z[w]for w in g))
                out.append(dict(id=r["id"],forms=" ".join(g),values=len(v),null=int(""in v),
                           choices=" ".join(s or "-"for s in sorted(v))if len(v)<40 else ""))
                if n>=2:
                    for s in sorted(v):
                        t1=t|{"l":s[::-1]if rev else s}
                        filled={k:info(k,t1,rev)for k in GROUPS}
                        assert {w for w,x in filled.items()if x in pool}>=set(g)
                        examples.append(dict(id=r["id"],forms=" ".join(g),extension=s,**filled))
    return out,examples

def details(root):
    table=load_rows(root/"31-reperes/positions.csv")
    found=defaultdict(set)
    for r in table:
        if r["units"]in GROUPS:found[r["page"]].add(r["units"])
    pages=sorted(p for p,z in found.items()if z==set(GROUPS))
    assert pages==sorted(PAGES)
    chosen=[r for r in table if r["units"]in APPEAR or (r["page"]in PAGES and r["units"]in GROUPS)]
    assert Counter(r["units"]for r in chosen)==Counter(lCedy=4,Ceol=4,qokol=4,okeCdy=3,qokeCy=6)
    assert all(r["method"]=="original"and r["IT"]==r["ZL"]==r["eva"] for r in chosen)
    ids={x["locus"]for x in chosen}
    paths={tr:(EXTERNAL if tr=="GC"else REPO/"voynich_20261028/data")/FNS[tr]for tr in ("IT","ZL","GC")}
    paths.update({name:EXTRA/(name+"2a-n.txt")for name in ("CD","FG")})
    raw=[]
    for k,path in paths.items():
        for idx,line in enumerate(path.read_bytes().decode("latin1").splitlines(),1):
            locus=line.partition(",")[0].removeprefix("<")
            if locus not in ids:continue
            raw.append(dict(transcription=k,locus=locus,file=path.name,line=idx,text=line.rstrip()))
    for tr in ("ZL","IT"):
        assert {r["locus"]for r in raw if r["transcription"]==tr}==ids
    scope=[]
    for w in list(GROUPS)+list(APPEAR):
        rows=[r for r in table if r["units"]==w]
        seen=[r for r in chosen if r["units"]==w]
        scope.append(dict(group=printable(w,"ZL"),positions=len(rows),checked=len(seen),
                     pages=len(set(r["page"]for r in rows)),sheets=len(set(r["sheet"]for r in rows)),
                     fit=sum(r["part"]=="fit"for r in rows),test=sum(r["part"]=="test"for r in rows),
                     **{"hand"+k:sum(r["hand"]==k for r in rows)for k in "235"},
                     **{k:sum(r[k]==r["eva"]for r in rows)for k in ("CD","FG")}))
    return chosen,raw,scope

def analyse(tmp,out,root,pool):
    assert PANEL==[FIX]+TEST and set(SIX[1:]).isdisjoint([FIX,"qokedy"])
    other=[w for w in TEST if not Counter(w)<Counter(FIX)]
    assert set(other)=={"ykedy","dCedy","okeody"}
    possible=load_rows(tmp/"matches.csv")
    distinct=load_rows(tmp/"counts.csv")
    assert len(distinct)==2 and all(sum(r["mode"]==mode and r["reverse"]==a["reverse"]for r in possible)
               ==int(a[mode])for mode in ("known","two","unknown") for a in distinct)
    five=load_rows(root/"32-sept/five.csv")
    # If both qokchedy and qokedy are absent, the other five are compulsory.
    both=[]
    for x in five:
        z=costs(x["values"],int(x["reverse"]),pool)
        assert not set(z)&set(SIX[1:])and FIX in z
        if set(z)=={FIX,"qokedy"}:both.append(dict(reverse=x["reverse"],mode="both",values=x["values"]))
    proof=shortfalls(possible+both,pool)
    assert min(int(x["mask"]).bit_count()for x in load_rows(root/"32-sept/confirm.csv"))==3
    assert not any(p["mode"]in ("known","unknown")for p in proof)
    assert len(proof)==1 and proof[0]["groups"]==proof[0]["words"]==2
    alternative=costs("i.i.i.i.i.i.i.-",0,pool)
    assert len(alternative)==6 and len(set(alternative.values()))==2
    checks,references=probes(root,pool)
    assert all(r["values"]==0 for r in checks if len(r["forms"].split())==3)
    landmarks,sources,scope=details(root)
    dest=folder(out)
    save(dest/"bounds.csv",distinct)
    save(dest/"only.csv",proof)
    save(dest/"extension.csv",checks)
    save(dest/"pair_examples.csv",references)
    save(dest/"sites.csv",landmarks)
    save(dest/"pool.csv",scope)
    save(dest/"transcripts.csv",sources)
    dump(dest/"results.json",dict(two_missing_source=proof,number_without_both=len(both),
          shortest_known_cost=3,not_shorter_by_multiplicity=other,checked_both=len(five),
          min_missing_output=2,also_two=alternative,all_present=PAGES))
    print(proof,flush=True)
    return proof

def run(tmp,out,root=HOME/"resultats",shared=None):
    pool=shared or prepare(tmp,root)
    exe=compile_cpp("hole",tmp)
    subprocess.run([exe,pool,tmp/"matches.csv",tmp/"counts.csv"],check=True)
    return analyse(tmp,out,root,read_pool(pool,root))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
