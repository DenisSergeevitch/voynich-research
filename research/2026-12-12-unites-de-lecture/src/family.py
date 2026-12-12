"""Exact non-empty extension of the 34-group survivor keys to all frequent groups."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
import argparse,subprocess,shutil
from study import HOME,compile_cpp,load_rows,save,folder,dump,fingerprint
from inventories import prepare,series
from grid import SIGNS,render
from oval_rule import terms,Index,special

def nonempty(templates,ix):
    return ix.intersect(sorted(templates,key=lambda t:-max(len(t[0]),len(t[-1]))))-{""}

def add(symbol,t,ws,ix):
    return nonempty([terms(w,t,symbol)for w in ws if set(w)-set(t)=={symbol}],ix)

def plain(key,choices,ws):
    return {w:render(w,key|choices) for w in ws if set(w)<=set(key)|set(choices)}

def suffixes(u,v):
    for j in range(1,min(len(u),len(v))):
        if u[-j]!=v[-j]:break
        yield u[:-j],v[:-j],u[-j:]

def check_frame(ws):
    # The order of these tests fixes exactly which unknowns may interact.
    alpha=set(SIGNS+"Cl")
    assert set("".join(ws))==alpha|set("SKTarIins")
    parts=Counter("".join(sorted(set(w)-alpha)) for w in ws)
    assert parts==Counter({"":34,"S":6,"K":2,"T":1,"a":6,"r":1,"ar":6,"Ian":7,
              "ain":5,"Ians":1,"Ianr":1,"ains":1}),parts
    for w in ws:
        if "I"in w or "i"in w or "n"in w:
            assert w.endswith(("aIn","ain"))and w.count("n")==1
            assert set(w[:-3])-alpha<=set("rs")

def partial(t,ws,ix):
    # Each of the two fixed suffixes a+i+n and a+I+n has a set of
    # possible tails. They must have a common non-empty final factor.
    # The single leading s and r occurrences then connect the sets.
    other={};h={}
    for u in "SKTar":
        opts=add(u,t,ws,ix)
        other[u]=opts;h["independent_"+u]=len(opts)
    rates=Counter()
    example=None;count=0;projections=set();a_list=[]
    for a in sorted(other["a"]):
        k=t|{"a":a}
        rhs=nonempty([terms(w,k,"r")for w in ws if set(w)-set(k)=={"r"}],ix)
        f={sym:nonempty([terms(w,k,sym)for w in ws if w.endswith(sym)
              and set(w[:-2])<=set(k)],ix)for sym in ("in","In")}
        # A step with no suffix constraint would be unbounded.
        one={u for u in f["in"]if len(u)>=2}
        two={v for v in f["In"]if len(v)>=2}
        rates["ar"]+=len(rhs)
        rates["ai"]+=len(one)
        rates["aI"]+=len(two)
        aj=0;ap=0;avs=0
        prev={}
        for v in sorted(two):
            r0={r for r in rhs if r+a+v in ix.pool}
            rates["arI"]+=len(r0)
            if not r0:continue
            for u in sorted(one):
                cuts=list(suffixes(u,v))
                if not cuts:continue
                ap+=1
                rates["arIin"]+=len(cuts)*len(r0)
                indices=(a+u,a+v)
                if indices not in prev:
                    prev[indices]=nonempty([("",q)for q in indices],ix)
                possible=prev[indices]
                if not possible:continue
                avs+=1
                aj+=len(possible)*len(cuts)*len(r0)
                projections.update((a,u,v,r,s)for r in r0 for s in possible)
                if example is None:
                    i,b,n=cuts[0]
                    example={"a":a,"i":i,"I":b,"n":n,"s":min(possible),"r":min(r0)}
        count+=aj
        a_list.append(dict(A=a,ar=len(rhs),ai=len(one),aI=len(two),common=ap,with_s=avs,full=aj))
    shape=1
    for u in "SKT":shape*=len(other[u])
    n=shape*count
    if n:
        example.update({u:min(other[u])for u in "SKT"})
        assert all(render(w,t|example)in ix.pool for w in ws)
    else:example=None
    return dict(**h,**{i:rates[i]for i in ("ar","ai","aI","arI","arIin")},
               combined=count,identities=len(projections),valid=n,example=example),a_list,other,projections

def extend(tmp,out,root):
    r0=root/"27-frequents"
    words={r["units"]:r for r in load_rows(r0/"queries.csv")}
    check_frame(words)
    floor=set(SIGNS+"Cl")
    base=[w for w in words if set(w)<=floor]
    assert len(base)==34
    data=load_rows(tmp/"fq.csv")
    keys=load_rows(tmp/"ok.csv")
    summary=Counter()
    for r in data:
        summary.update({k:int(x) for k,x in r.items()if k not in ("tag","reverse")})
    panel,ct,spread=series(root)
    fixed=[w for w in words if set(w)<=set(SIGNS)]
    exact=sum(1<<panel.index(w)for w in fixed)
    prior=Counter()
    for r in load_rows(root/"25-ecarts/profiles.csv"):
        if not int(r["failed"])&(exact|65535):prior[r["reverse"],r["tag"]]+=int(r["n"])
    assert all(int(r["full_16"])==prior.pop((r["reverse"],r["tag"]),0)for r in data)and not prior
    assert len(fixed)==17
    pool=set((tmp/"lexicon.txt").read_text().splitlines()[48:])
    assert fingerprint(sorted(pool))==load_rows(root/"22-flexions/inventory.csv")[-1]["sha256"]
    progress=[];rows=[];verified=[];terms0=[];parties={};surveys={}
    for rev in sorted({int(x["reverse"])for x in keys}):
        ix=Index((s[::-1]if rev else s)for s in pool)
        for row in keys:
            if int(row["reverse"])!=rev:continue
            k=dict(zip(SIGNS,row["key"].split("."),strict=True))|{c:row[c]for c in "Cl"}
            assert all(k.values())and all(render(w,k)in ix.pool for w in base)
            heading=dict(key=fingerprint([rev,k]),reverse=rev)
            a,b,c,projections=partial(k,words,ix)
            example=a.pop("example")
            if example is not None:
                surveys[heading["key"]]=example
                parties[heading["key"]]=dict(factors={u:sorted(c[u])for u in "SKT"},
                             choices=sorted(projections))
            h=heading|k
            progress.append(h|a)
            rows.extend(heading|r for r in b)
            expanded=k|(example or {})
            for w in words:
                if not set(w)<=set(expanded):continue
                s=render(w,expanded)
                s=s[::-1]if rev else s
                assert s in pool
                terms0.append(heading|dict(units=w,example=int(w not in base),word=s))
            verified.append(dict(**heading,options=a["valid"],same_code=len(set(k.values())),
                  direct=int(not rev),lexicon=len({render(w,k)for w in base}),
                  total_distinct=len({render(w,expanded)for w in words})if example else None))
        del ix
    assert len({(row["key"],row["reverse"])for row in verified})==len(keys)
    assert len({(r["reverse"],r["key"])for r in keys})==summary["joint"]
    out=folder(out)
    shutil.copyfile(tmp/"ok.csv",out/"joint.csv");shutil.copyfile(tmp/"fq.csv",out/"stages.csv")
    save(out/"extensions.csv",progress);save(out/"families.csv",rows);save(out/"identity.csv",verified)
    save(out/"terms.csv",terms0)
    dump(out/"examples.json",surveys);dump(out/"products.json",parties)
    terms={"core":fixed,"large":base,"total":list(words)}
    observed={label:dict(groups=vals,occurrences=sum(int(words[w]["positions"])for w in vals),
                   min_sheets=min(int(words[w]["sheets"])for w in vals),
                   min_hand2=min(int(words[w]["hand_2"])for w in vals),
                   min_hand3=min(int(words[w]["hand_3"])for w in vals),
                   min_fit=min(int(words[w]["fit"])for w in vals),
                   min_test=min(int(words[w]["test"])for w in vals))for label,vals in terms.items()}
    count=dict(summary=summary,scope=observed,full=sum(r["options"]for r in verified),passed=len(surveys))
    dump(out/"result.json",count)
    print(dict(summary),count["full"],len(surveys),flush=True)
    return count

def run(tmp,out,root=HOME/"resultats",shared=None):
    if shared is None:path=prepare(tmp,root)
    else:path=Path(shutil.copyfile(shared,tmp/"lexicon.txt"))
    exe=compile_cpp("frequent",tmp)
    subprocess.run([exe,path,tmp/"fq.csv",tmp/"ok.csv"],check=True)
    return extend(tmp,out,root)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out)
