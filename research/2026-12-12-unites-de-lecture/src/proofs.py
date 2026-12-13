"""Exact checks of missing types and minimal additional tests over a frozen alphabet."""
from __future__ import annotations
import argparse,subprocess,shutil
from functools import lru_cache
from pathlib import Path
from collections import Counter,defaultdict
from study import HOME,compile_cpp,read,save,load_rows,folder,dump,fingerprint
from inventories import series,prepare
from grid import render,SIGNS
from flexions import bits,classify
G=(1<<16)-1
P=(1<<25)-1
R=(1<<34)-1
A=(1<<45)-1
X=A-G
TAGS={"any":lambda t:True,"bars":lambda t:not t&1,"loops":lambda t:not t&2,
      "different":lambda t:not t&3,"twice":lambda t:t&4,"twice_bars":lambda t:t&4 and not t&1}

def smallest_clauses(sets):
    minimal=[]
    for m in sorted(set(sets),key=lambda i:(i.bit_count(),i)):
        if not any(m&k==k for k in minimal):minimal.append(m)
    return tuple(minimal)

def shortest(sets):
    """Return *all* cardinality-minimal hitting sets, never a greedily chosen list."""
    @lru_cache(maxsize=None)
    def best(clauses):
        if not clauses:return (0,)
        if not clauses[0]:return ()
        out=set();width=1000
        for j in bits(clauses[0]):
            covers=1<<j
            rest=tuple(s for s in clauses if not s&covers)
            for p in best(rest):
                v=p|covers
                n=v.bit_count()
                if n<width:width=n;out.clear()
                if n==width:out.add(v)
        return tuple(sorted(out))
    return best(smallest_clauses(sets))

def parse(tmp,root):
    codes,count,spread=series(root)
    prof=load_rows(tmp/"raw.csv")
    passes=load_rows(tmp/"pass.csv")
    with open(tmp/"lexicon.txt")as f:
        assert next(f).strip()==SIGNS
        assert list(codes)==[next(f).strip()for i in range(int(next(f)))]
        size=int(next(f));pool=set(f.read().splitlines())
        expected=load_rows(root/"22-flexions/inventory.csv")[-1]
        assert len(pool)==size and fingerprint(sorted(pool))==expected["sha256"]
    def check(r):
        way=int(r["reverse"]);mask=int(r["failed"])
        key=dict(zip(SIGNS,r["example"].split("."),strict=True))
        assert way in (0,1)and all(key.values())and (mask&G).bit_count()<=1 and mask&~A==0
        rendered=[render(w,key)[::-1]if way else render(w,key)for w in codes]
        status=sum(1<<j for j,w in enumerate(rendered)if w not in pool)
        assert mask==status
        tag=int(key["k"]==key["t"])+2*int(key["e"]==key["E"])+4*int(key["e"]*2==key["E"])
        return way,mask,key,tag
    sample={};groups=[]
    for r in prof:
        way,m,k,t=check(r);n=int(r["n"])
        assert t==int(r["tag"])and n>0 and (way,t,m)not in sample
        groups.append((way,t,m,n))
        sample[way,t,m]=r["example"]
    obtained={}
    for r in passes:
        way,m,k,t=check(r)
        h=way,fingerprint(k)
        assert h not in obtained and (way,t,m)in sample and not m&P
        obtained[h]={codes[j]for j in bits(m&R)}
    wanted={(int(r["reverse"]),r["key"]):set(r["miss"].split())for r in
        load_rows(root/"22-flexions/survivors.csv")if r["language"]=="union" and r["level"]=="large"}
    assert obtained==wanted
    for r in load_rows(root/"22-flexions/summary.csv"):
        if r["language"]!="union"or r["level"]!="large"or r["direction"]=="both":continue
        tag=["four","same_bar","same_loop","both"]
        way=int(r["direction"]=="reverse")
        axes=r["axis"]
        if axes not in tag:continue
        hits=Counter()
        for a,t,m,n in groups:
            if a!=way or t%4!=tag.index(axes):continue
            for mark in (G,P,R):
                if not m&mark:hits[mark]+=n
        assert [hits[m]for m in (G,P,R)]==[int(r[k])for k in ("grid","all25","reads_more")]
    return codes,count,spread,groups,sample

def barriers(sets,limits,codes,count,spread):
    for label,ok in limits.items():
        reduced=smallest_clauses(m&ok for m in sets)
        best=shortest(reduced)
        if not best:
            assert not reduced[0]
            yield label,0,0,0,0,0,0,0
            continue
        def rank(m):
            ws=sorted(codes[j] for j in bits(m))
            return (-min(count[w]for w in ws),-min(spread[w]for w in ws),-sum(count[w]for w in ws),ws)
        for i,m in enumerate(sorted(best,key=rank),1):
            assert not m&~ok and all(m&mask for mask in reduced)
            assert all(any(m&mask==1<<j for mask in reduced)for j in bits(m))
            freq,span,n,_=rank(m)
            yield label,i,len(best),m,m.bit_count(),-freq,-span,-n

def summarise(tmp,root,out):
    codes,count,spread,groups,sample=parse(tmp,root)
    freq=lambda m:sum(count[codes[i]]for i in bits(m))
    words=lambda m:" ".join(codes[j]for j in bits(m))
    def choose(p):return sum(1<<j for j,w in enumerate(codes)if j>=16 and p(w))
    critical={"qokeody","qokEody"}
    limits={"all":X,"multi":choose(lambda w:len(w)>1),
            "internal":choose(lambda w:len(w)>1 and w[0]!="y"),
            "no_pair":choose(lambda w:w not in critical),
            "common":choose(lambda w:count[w]>=10),
            "no_double":choose(lambda w:"E"not in w),
            "no_rare_prefix":choose(lambda w:w not in critical and not w.startswith("y")and len(w)>1)}
    totals=[];minimum=[];witness=[];eliminations=[];dist=[]
    for mode,accept in TAGS.items():
        hist=[row for row in groups if accept(row[1])]
        for condition in ("complete","one_missing","combined"):
            work=[r for r in hist if condition=="combined"or bool(r[2]&G)==(condition=="one_missing")]
            if not work:continue
            masses=Counter()
            for a,t,m,n in work:masses[m]+=n
            best=min(map(int.bit_count,masses));bestf=min(map(freq,masses))
            head=dict(mode=mode,base=condition)
            totals.append(dict(**head,tables=sum(masses.values()),fewest=best,
                n_fewest=sum(n for m,n in masses.items()if m.bit_count()==best),
                fewest_occurrences=bestf,n_fewest_occ=sum(n for m,n in masses.items()if freq(m)==bestf),
                survives_1=sum(n for m,n in masses.items()if m.bit_count()<=1),
                survives_2=sum(n for m,n in masses.items()if m.bit_count()<=2),
                best_if_25=min((m.bit_count()for m in masses if not m&P),default=None),
                best_if_34=min((m.bit_count()for m in masses if not m&R),default=None)))
            if condition=="combined":continue
            dist.extend(dict(**head,miss=j,n=sum(n for m,n in masses.items()if m.bit_count()==j))
                        for j in sorted(set(map(int.bit_count,masses))))
            for a,t,m,n in work:
                if m.bit_count()==best or freq(m)==bestf:
                    witness.append(dict(**head,reverse=a,tag=t,n=n,failed=m,errors=m.bit_count(),
                                    occurrences=freq(m),words=words(m),example=sample[a,t,m]))
            if condition!="complete":continue
            minimal=smallest_clauses(masses)
            for k,i,number,mask,d,f,s,n in barriers(minimal,limits,codes,count,spread):
                minimum.append(dict(mode=mode,subset=k,rank=i,number=number,mask=mask,size=d,
                        min_freq=f,min_sheets=s,freq=n,required=words(mask)))
                if i!=1:continue
                for j in bits(mask):
                    choices=[r for r in work if r[2]&mask==1<<j]
                    a,t,m,_=min(choices,key=lambda r:(r[2].bit_count(),freq(r[2]),r[:3]))
                    eliminations.append(dict(mode=mode,subset=k,drop=codes[j],n=sum(x[3]for x in choices),
                        reverse=a,tag=t,failed=m,example=sample[a,t,m]))
    out=folder(out)
    save(out/"summary.csv",totals);save(out/"distances.csv",dist)
    save(out/"closest.csv",witness);save(out/"minimal.csv",minimum);save(out/"relax.csv",eliminations)
    dump(out/"panel.json",dict(forms=codes,frequencies=count,sheets=spread,
                              masks=limits,profiles=len(groups),verified=len(sample)))
    shutil.copyfile(tmp/"pass.csv",out/"pass.csv")
    # Sorted example representatives can vary by hashing library only if the
    # traversal varies. The traversal here sorts each L before expansion.
    shutil.copyfile(tmp/"raw.csv",out/"profiles.csv")
    print(totals[:3],minimum[0],flush=True)
    return totals

def run(tmp,out,root=HOME/"resultats",lex=None):
    if lex is None:lex=prepare(tmp,root)
    elif lex.parent!=tmp:shutil.copyfile(lex,tmp/"lexicon.txt")
    exe=compile_cpp("near",tmp)
    mask=sum(1<<j for j,w in enumerate(series(root)[0])if "eod"in w or "Eod"in w)
    subprocess.run([exe,lex,tmp/"raw.csv",tmp/"pass.csv",str(mask),tmp/"frags.csv"],check=True)
    return summarise(tmp,root,out)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out)
