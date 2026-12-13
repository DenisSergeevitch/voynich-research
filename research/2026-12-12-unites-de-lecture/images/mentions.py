"""Do labels occur on their own page? Conditioning on class, hand and length."""
from __future__ import annotations
import argparse,csv,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from labels import family,marker,eligible,save,dump
from successor import corpus,TRAIN,STYLES
SEED=13122026
LEVEL=.05/6
PANELS=dict(B={"Ln","Lt"},P={"Lf","Lc"},A={"Ls"})

def unit(r):
    return dict(locus=r["locus"],page=r["page"],sheet=r["bifolio"],section=r["section"],
              kind=r["kind"],hand=r["hand"],n=len(marker(r["word"],"group")),word=r["word"])
def alternatives(word,allow):
    return [word,"q"+word] if allow and word.startswith("o") else [word]
def group(r,exact):
    size=r["n"] if exact else 4 if r["n"]<=4 else 6 if r["n"]<=6 else 7
    return (r["section"],r["hand"],r["kind"],size)
def blocks(rows,exact):
    index=defaultdict(list)
    for r in rows:index[group(r,exact)].append(r)
    return [v for _,v in sorted(index.items())if len({r["sheet"] for r in v})>=2]
def matrix(seq,words,allow):
    # Row i is a page slot, column j is a candidate label. Do not count two mentions twice.
    pages={r["page"]:r["sheet"]for r in seq}
    sheets=defaultdict(list)
    for page,sheet in pages.items():sheets[sheet].append(page)
    assert len(sheets)>=2
    options=[alternatives(r["word"],allow)for r in seq]
    hits={p:np.array([int(any(t in words[p] for t in allowed))for allowed in options],np.int64)
          for p in pages}
    means={s:np.mean([hits[p]for p in pp],axis=0)for s,pp in sheets.items()}
    contra={s:np.mean([vec for other,vec in means.items()if other!=s],axis=0)for s in sheets}
    here=np.stack([hits[r["page"]]for r in seq])
    diff=here-np.stack([contra[r["sheet"]]for r in seq])
    return here,diff
def estimate(rows,words,allow,exact,seed=SEED,n=9999):
    rng=np.random.default_rng(seed)
    kept=[];stats=[];a=np.zeros(n+1,dtype=np.int64);b=np.zeros(n+1)
    expectation=0.
    for seq in blocks(rows,exact):
        hit,diff=matrix(seq,words,allow)
        m=len(seq)
        index=np.arange(m,dtype=np.int64)[None,:]
        draws=np.repeat(index,n+1,axis=0)
        draws[1:,:]=rng.permuted(draws[1:,:],axis=1)
        assert np.all(np.sort(draws[:10],axis=1)==index)
        score=hit[index,draws].sum(1);adv=diff[index,draws].sum(1)
        a+=score;b+=adv
        ec=int(hit.sum())/m
        expectation+=ec
        stats.append(dict(stratum="_".join(map(str,group(seq[0],exact))),n=m,sheets=len({r["sheet"]for r in seq}),
                        pages=len({r["page"]for r in seq}),found=int(score[0]),expected=ec,
                        p=float((score>=score[0]).mean()),external_delta=float(adv[0])))
        kept.extend(dict(**r,hit=int(hit[i,i]),contrast=float(diff[i,i]))for i,r in enumerate(seq))
    hosts={r["sheet"]for r in kept};filled={r["sheet"]for r in kept if r["hit"]}
    assert a[0]==sum(r["hit"]for r in kept)
    assert math.isclose(sum(r["contrast"] for r in kept),float(b[0]),abs_tol=1e-9)
    p=float((a>=a[0]).mean()) if kept else None
    result=dict(eligible=len(kept),panels=len({r["page"] for r in kept}),sheets=len(hosts),
              active_sheets=len(filled),n_strata=len(stats),hits=int(a[0]),expected=expectation,
              p=p,delta=float(b[0]),delta_p=float((b>=b[0]-1e-10).mean()) if kept else None,
              pass_one=len(hosts)>=3 and p is not None and p<=LEVEL,
              support=" ".join(sorted(hosts)),hit_loci=" ".join(r["locus"]for r in kept if r["hit"]))
    return result,kept,stats,Counter(map(int,a[1:]))

def fake():
    # All pseudowords have 5 signs and start with o. Two labels per face.
    alpha="iersuyv"
    rows=[]
    for i in range(16):
        w="o"+alpha[i//7]+"t"+alpha[i%7]+"r"
        rows.append(dict(locus=str(i),section="H",kind="F"+str(i%2),hand="1",sheet=str(i//4),
                   page=str(i//2),word=w,n=len(marker(w,"group"))))
    return rows
def calibrate(out):
    report=[];rows=fake()
    assert len(rows)==len({r["word"] for r in rows}) and {r["n"] for r in rows}=={5}
    def story(table,case,allow):
        ans,_,_,_=estimate(rows,table,allow,True)
        report.append(dict(case=case,allow=allow,**ans))
        return ans
    for case in ("local","prefix","global","class_only","other_side"):
        table=defaultdict(set)
        for r in rows:
            x=r["word"]
            for u in rows:
                page=u["page"]
                if case in ("local","prefix") and page==r["page"]:table[page].add(("q" if case=="prefix"else "")+x)
                if case=="global" or case=="class_only" and r["kind"]=="F1":table[page].add(x)
                if case=="other_side" and u["sheet"]==r["sheet"]and r["page"]!=page:table[page].add(x)
        a=story(table,case,False);b=story(table,case,True)
        if case=="local":
            assert a==b and a["hits"]==len(rows) and a["pass_one"] and a["delta"]==len(rows)
        if case=="prefix":assert a["hits"]==0 and a["p"]==1 and b["pass_one"]
        if case in ("global","class_only","other_side"):
            assert a==b and a["p"]==1 and a["delta"]==0
    assert not blocks([r for r in rows if r["sheet"]=="0"],False)
    # Two targets, two sheets. Same local match on both, exactly two assignments.
    short=[rows[0],rows[4]]
    yes,gap=matrix(short,{r["page"]:{r["word"]}for r in short},False)
    assert yes.tolist()==[[1,0],[0,1]] and gap.tolist()==[[1,-1],[-1,1]]
    # Condition on a fixed nonuniform lexicon, randomise admissibly.
    rng=np.random.default_rng(SEED+1)
    probs=[0,.1,.2,.4,.5,.7,.9,.05]
    table={str(i):{r["word"]for r in rows if rng.random()<x}for i,x in enumerate(probs)}
    n=500;hits=0;ts=[]
    for _ in range(n):
        shuffled=[]
        for seq in blocks(rows,True):
            shuffled.extend(dict(r,word=seq[j]["word"])for r,j in zip(seq,rng.permutation(len(seq)),strict=True))
        item=estimate(shuffled,table,True,True,int(rng.integers(1,2**32)),999)[0]
        hits+=item["pass_one"];ts.append(item["p"])
    assert hits<=.03*n
    out.mkdir(parents=True)
    save(out/"positive.csv",report)
    dump(out/"negative.json",dict(n=n,permutations=999,detected=hits,threshold=LEVEL,
                                  p05=float(np.quantile(ts,.05)),p50=float(np.median(ts))))
    print([(q["case"],q["allow"],q["hits"],q["p"])for q in report],n,hits)

def run(out,calibration):
    import json
    calib=json.loads((calibration/"negative.json").read_text())
    assert calib["n"]==500 and calib["detected"]<=15
    base=[unit(r)for r in eligible(family(),"joined")if r["kind"] in PANELS.get(r["section"],set())]
    totals=[];strata=[];hist=[];ledger=[]
    for style in STYLES:
        data,_=corpus("both",style)
        pool=defaultdict(lambda:defaultdict(list))
        for r in data:
            pool[r["page"]][r["word"]].append(r["locus"]+"#"+str(r["slot"]))
        for sec in ("B","P","A"):
            for exclude in ((False,True)if sec=="B"else(False,)):
                rows=[r for r in base if r["section"]==sec and not(exclude and r["sheet"]in TRAIN)]
                valid=[r for r in rows if pool[r["page"]]]
                for allow in (False,True):
                    ident=dict(style=style,section=sec,exclude=int(exclude),prefix=int(allow))
                    codes={}
                    qualify=True
                    for exact in (False,True):
                        result,kept,cells,freq=estimate(valid,pool,allow,exact)
                        qualify=qualify and result["pass_one"]
                        key="length" if exact else "bin"
                        totals.append(dict(**ident,group=key,labels=len(rows),with_prose=len(valid),**result))
                        strata.extend(dict(**ident,group=key,**cell)for cell in cells)
                        hist.extend(dict(**ident,group=key,hits=n,count=c)for n,c in sorted(freq.items()))
                        codes[key]={r["locus"] for r in kept}
                    for item in totals[-2:]:item["pass_both"]=qualify
                    counts=Counter()
                    for r in rows:
                        w=r["word"];words=pool[r["page"]]
                        locations={t:words.get(t,[])for t in alternatives(w,allow)}
                        hit=any(locations.values())
                        counts["local"]+=int(hit)
                        for key in ("length","bin"):counts[key]+=int(hit and r["locus"]in codes[key])
                        ledger.append(dict(**ident,**{k:v for k,v in r.items()if k!="section"},usable=int(bool(words)),
                             in_bin=int(r["locus"]in codes["bin"]),in_length=int(r["locus"]in codes["length"]),
                             hit=int(hit),same=" ".join(locations[w]),prefixed=" ".join(locations.get("q"+w,()))))
                    for row in totals[-2:]:
                        row["before_strata"]=counts["local"]
                        assert row["hits"]==counts[row["group"]]
                        if style=="strict":
                            print(sec,int(exclude),int(allow),row["group"],len(rows),len(valid),counts["local"],
                                  row["eligible"],row["sheets"],row["hits"],round(row["expected"],3),
                                  row["p"],row["delta_p"],row["hit_loci"])
    out.mkdir(parents=True)
    for key,ls in (("results",totals),("strata",strata),("hist",hist),("ledger",ledger)):save(out/(key+".csv"),ls)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--calibration",type=Path)
    a=p.parse_args()
    if a.calibration:run(a.out,a.calibration)
    else:calibrate(a.out)
