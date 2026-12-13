"""Test for externally attested joins across drawings. This cannot name a plant."""
from __future__ import annotations
import csv,hashlib,json,re,argparse
from collections import Counter,defaultdict
from pathlib import Path
from fractions import Fraction
from random import Random
from math import comb
from functools import lru_cache
from labels import HERE,marker,dump,save
from successor import tokens,raw_data

LATIN=HERE.parents[1]/"2026-11-18-opcheor-paralleles/latin/corpus.json"
HASH="c251598bbab3f9f93de40a72d4e039c17f52ce079dd95e86c7322f9a2283893b"
SEED=4821189
FILTERS=("main","same_face","remove_s","edge_signs","once","other_sheets","image_checked")
def words(word):return marker(word,"group")

def getlines():
    data,pages=raw_data()
    d=[];hits=defaultdict(set);panels=set();hs=set()
    for page,p in pages.items():
        if p.get("I")=="H":hs.add(p["Q"]+p["B"])
    for loc,z in data["ZL"].items():
        a=data["IT"].get(loc,{})
        if z["kind"]!="P0"or a.get("kind")!="P0":continue
        w,cut=tokens(z["raw"],"strict");v,t=tokens(a["raw"],"strict")
        if len(w)!=len(v) or cut!=t:continue
        pg=z["page"];p=pages[pg];sheet=p["Q"]+p["B"]
        fields=[u if u==b else ""for u,b in zip(w,v,strict=True)]
        for x in fields:
            if x:hits[x].add(sheet)
        if p.get("I")!="H":continue
        zc=re.findall(r"<([~-])>",z["raw"]);ac=re.findall(r"<([~-])>",a["raw"])
        assert len(zc)==len(ac)==len(cut)
        breaks={i:u+b for i,u,b in zip(cut,zc,ac,strict=True)}
        d.append((dict(locus=loc,page=pg,sheet=sheet,hand=p.get("H","?"),lang=p.get("L","?")),fields,breaks))
    ext={w:s-hs for w,s in hits.items() if s-hs}
    return d,hits,ext,hs

def pairs(positions):
    lines,hits,ext,hs=getlines()
    with positions.open()as f:
        verified={v["key"]for v in csv.DictReader(f) if not int(v["leak"])and v["both"]in "RTFO"}
    counts=Counter();rows=[];single=[]
    for info,fields,cuts in lines:
        for j,x in enumerate(fields):
            if not x:continue
            label="before" if j+1 in cuts else "last"if j+1==len(fields)else "after"if j in cuts else "first"if j==0 else "middle"
            single.append(dict(**info,word=x,slot=j+1,label=label,n=len(words(x))))
        for i,(a,b) in enumerate(zip(fields,fields[1:]),1):
            treated=i in cuts
            kind="gap"if treated else "space"
            counts[kind+"_all"]+=1
            if treated and cuts[i]!="--":
                counts[kind+"_uncertain"]+=1;continue
            if not treated and (i+1 in cuts or i-1 in cuts):
                counts[kind+"_touching_other_break"]+=1;continue
            if not a or not b:
                counts[kind+"_unreadable"]+=1;continue
            u,v=words(a),words(b)
            if words(a+b)!=u+v:
                counts[kind+"_changed_boundary"]+=1;continue
            counts[kind+"_kept"]+=1
            src=ext.get(a+b,set());ids=hits.get(a+b,set())-{info["sheet"]}
            key=info["locus"]+"#"+str(i)
            rows.append(dict(**info,key=key,gap=int(treated),image=int(key in verified),
                first=int(i==1),last=int(i+1==len(fields)),slot=i,left=a,right=b,left_n=len(u),right_n=len(v),
                left_last=u[-1],right_first=v[0],joined=a+b,outside=len(src),exact=int(len(src)>=2),
                any_ext=int(bool(src)),elsewhere=int(len(ids)>=2),external_sheets=" ".join(sorted(src))))
    assert not hs&set.union(*ext.values())
    return rows,single,ext,dict(counts=counts,lines=len(lines),sheets_H=len(hs),
          ref_sheets=len(set.union(*ext.values())),ref_types=len(ext),ref_two=sum(len(s)>=2 for s in ext.values()))

def strata(rows,scenario="main"):
    base="sheet hand lang left_n right_n first last".split()
    if scenario=="same_face":base.append("page")
    if scenario=="edge_signs":base+=["left_last","right_first"]
    groups=defaultdict(lambda:[[],[]])
    for i,r in enumerate(rows):
        if scenario=="remove_s" and r["left"]=="s":continue
        if scenario=="image_checked"and r["gap"]and not r["image"]:continue
        groups[tuple(r[k]for k in base)][r["gap"]].append(i)
    return sorted((k[0],a,b)for k,(a,b)in groups.items()if a and b)

def subsets(seq):
    z=[0]
    for a in seq:z.extend(x+a for x in z[:])
    return z
def tail(seq):
    # Exact integer-arithmetic count of sign patterns >= observed.
    from bisect import bisect_right
    from math import lcm
    seq=[Fraction(v)for v in seq if v]
    d=lcm(*[v.denominator for v in seq])
    vals=[int(v*d)for v in seq];threshold=-sum(v for v in vals if v<0)
    absolute=sorted(map(abs,vals));m=len(seq)//2
    a=subsets(absolute[:m]);b=sorted(subsets(absolute[m:]))
    n=sum(bisect_right(b,threshold-s)for s in a if s<=threshold)
    return Fraction(n,2**len(seq))

def evaluate(groups,values):
    by=defaultdict(lambda:Fraction(0));obs=treated=controls=0
    for sheet,cases,gaps in groups:
        a=sum(values[i] for i in gaps);b=sum(values[i]for i in cases)
        expected=Fraction((a+b)*len(gaps),len(cases)+len(gaps))
        by[sheet]+=a-expected
        obs+=a;treated+=len(gaps);controls+=len(cases)
    total=sum(by.values());v=[x for x in by.values() if x];p=tail(v)
    table=dict(groups=len(groups),n=treated,controls=controls,actual=obs,
        expected=float(obs-total),surplus=float(total),sheets=len(by),active=len(v),
        positive=sum(x>0 for x in v),p=float(p),ratio=str(p),loo_min=float(total-max(by.values(),default=0)),
        support=int(len(v)>=8),passes=int(len(v)>=8 and p<=Fraction(1,100)))
    return table,by

def macer():
    b=LATIN.read_bytes()
    assert hashlib.sha256(b).hexdigest()==HASH
    def fold(i):return i%4==0
    units=list(json.loads(b).values());vocab=defaultdict(set);known=[];test=0
    for i,s in enumerate(units):
        if fold(i):test+=1;known+=s
        else:
            for w in s:vocab[w].add(i)
    rng=Random(SEED)
    calibration=[]
    for mode in ("once","twice"):
        minimum=1+(mode=="twice")
        # One genuine random internal cut per eligible word, plus all ordinary pairs.
        split=[(w[:j],w[j:]) for w in known if len(w)>=3 for j in (rng.randrange(1,len(w)),)]
        spaces=[(x,y)for i,s in enumerate(units)if fold(i)for x,y in zip(s,s[1:])]
        for kind,items in (("true_cut",split),("ordinary_space",spaces)):
            hit=sum(len(vocab.get(x+y,()))>=minimum for x,y in items)
            calibration.append(dict(held_notes=test,training=len(units)-test,rule=mode,kind=kind,n=len(items),
                                    found=hit,recovery=hit/len(items)))
    return calibration

def calibrate(rows,ext):
    groups=strata(rows)
    keys=defaultdict(list)
    for word,refs in sorted(ext.items()):
        u=words(word)
        for i in range(1,len(u)):keys[i,len(u)-i].append((word,int(len(refs)>=2)))
    summary=[];replicates=[];rng=Random(SEED)
    for rate in (0,.1,.25,.5,1):
        passes=elegible=0;injected=detected=unavailable=attempt=trial=0
        for j in range(500):
            values={}
            for sheet,c,g in groups:
                d=c+g
                background=sum(rows[i]["exact"]for i in d)
                for i in d:
                    # Draw an exchangeable response with replacement from this group.
                    values[i]=int(rng.randrange(len(d))<background)
                for i in g:
                    trial+=1
                    if rng.random()>=rate:continue
                    attempt+=1
                    choice=keys.get((rows[i]["left_n"],rows[i]["right_n"]),[])
                    if not choice:unavailable+=1;continue
                    word,found=rng.choice(choice)
                    n=rows[i]["left_n"]
                    left,right="".join(words(word)[:n]),"".join(words(word)[n:])
                    assert left+right==word and words(left)+words(right)==words(word)
                    values[i]=found;injected+=1;detected+=found
            table,_=evaluate(groups,values)
            passes+=table["passes"];elegible+=table["support"]
            replicates.append(dict(rate=rate,trial=j+1,**table))
        summary.append(dict(requested=rate,tests=500,passed=passes,evaluable=elegible,positions=trial,
                   attempts=attempt,injected=injected,found=detected,lack=unavailable))
    return summary,replicates
def descriptors(single):
    result=[]
    pages={v["page"]for v in single if v["label"]=="before"}
    for cat in ("middle","before","after","first","last"):
        use=[v for v in single if v["label"]==cat and v["page"]in pages]
        result.append(dict(label=cat,n=len(use),short=sum(w["n"]<=2 for w in use),
            mean=sum(w["n"]for w in use)/len(use),s=sum(w["word"]=="s"for w in use),
            m=sum(w["word"].endswith("m")for w in use),dam=sum(w["word"]=="dam"for w in use),
            prefix_q=sum(w["word"].startswith("q")for w in use)))
    return result

def run(positions,out,prior):
    rows,single,ext,stats=pairs(positions)
    out.mkdir(parents=True)
    if not prior:
        results,detail=calibrate(rows,ext)
        save(out/"training.csv",results);save(out/"simulations.csv",detail)
        save(out/"latin.csv",macer());dump(out/"inventory.json",stats);return
    with (prior/"training.csv").open()as f:calibration=list(csv.DictReader(f))
    assert len(calibration)==5 and float(calibration[0]["requested"])==0
    assert stats==json.loads((prior/"inventory.json").read_text())
    summary=[];detail=[]
    for scenario in FILTERS:
        groups=strata(rows,scenario)
        endpoint={"once":"any_ext","other_sheets":"elsewhere"}.get(scenario,"exact")
        table,by=evaluate(groups,[r[endpoint]for r in rows])
        summary.append(dict(scenario=scenario,**table))
        detail+= [dict(scenario=scenario,sheet=g,surplus=float(val),exact=str(val))for g,val in sorted(by.items())]
        ids={i for _,t,u in groups for i in t+u}
        for i,r in enumerate(rows):r["used_"+scenario]=int(i in ids)
    save(out/"estimate.csv",summary);save(out/"sheets.csv",detail)
    save(out/"locations.csv",rows);save(out/"tokens.csv",descriptors(single))
    save(out/"candidates.csv",[r for r in rows if r["gap"]])
    yes=int(calibration[0]["passed"])<=15 and summary[0]["passes"]==1 and summary[0]["loo_min"]>0 and all(r["surplus"]>0 for r in summary[1:3])
    dump(out/"decision.json",dict(rule_passes=bool(yes),status="exploratory",lexical_claim=False))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--positions",type=Path,required=True)
    p.add_argument("--calibration",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.positions,a.out,a.calibration)
