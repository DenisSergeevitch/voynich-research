"""Post-selection diagnostics. No new test set or spoken interpretation."""
from __future__ import annotations
from collections import Counter,defaultdict
from fractions import Fraction as F
from math import comb,lcm
from transcribe import predict
from pathlib import Path
import argparse
import numpy as np
from study import HOME,save,dump,folder,load_rows
from contexts import consensus,build,registry,inventory,only_groups,prefix,isq,family
from single_e import strata
from corpus import printable

def q(r):return isq(r["post"])
def frame(r):return family(r["post"])
def qo(r):return r["post"].startswith("qo")
def o(r):return r["post"].startswith("o")

def exact_flips(means):
    if not means or len(means)>20:return None
    denom=lcm(*(x.denominator for x in means))
    v=[int(x*denom)for x in means]
    total=sum(v)
    if max(map(abs,v))*len(v)<2**62:
        u=np.zeros(1,dtype=np.int64)
        for x in v:u=np.r_[u+x,u-x]
        return int((u>=total).sum())/len(u)
    u=[0]
    for x in v:u=[y+z for y in u for z in (x,-x)]
    return sum(y>=total for y in u)/len(u)

def contrast(g,fn,label,scope,tags):
    if not g:return
    sums=Counter()
    gross=Counter()
    poly=[1];denom=1;blocks=defaultdict(list)
    for k,t in g.items():
        cells=Counter((r["added"],int(fn(r)))for r in t)
        gross.update(cells)
        n=len(t);a=cells[1,1]+cells[1,0];b=n-a
        hit=cells[1,1]+cells[0,1]
        delta=F(cells[1,1],a)-F(cells[0,1],b)
        blocks[k[0]].append(delta)
        # Convolve the exact numerator polynomials. Include deterministic strata.
        prob=[comb(hit,j)*comb(n-hit,a-j)for j in range(min(a,hit)+1)]
        nxt=[0]*(len(poly)+len(prob)-1)
        for i,v in enumerate(poly):
            for j,w in enumerate(prob):nxt[i+j]+=v*w
        poly=nxt;denom*=comb(n,a)
        sums["plus"]+=cells[1,1]*cells[0,0]
        sums["minus"]+=cells[1,0]*cells[0,1]
        sums["pairs"]+=a*b
        sums["informs"]+=0<hit<n
        sums["positive"]+=delta>0
        sums["negative"]+=delta<0
        if tags is not None:
            tags.append(dict(scope=scope,label=label,sheet=k[0],page=k[2],hand=k[3],stem=k[4],
                  condition=" ".join(str(u)for u in k[5:]).strip(),n=n,added=a,
                  qadded=cells[1,1],qbase=cells[0,1],delta=float(delta),
                  positions=" ".join(r["locus"]+"#"+str(r["slot"])for r in t),
                  pas=" ".join(r["eva"]+"."+printable(r["post"],"ZL")for r in t)))
    assert sum(poly)==denom
    obs=gross[1,1]
    pred=F(sum(i*v for i,v in enumerate(poly)),denom)
    p=F(sum(poly[obs:]),denom)
    lo=F(sum(poly[:obs+1]),denom)
    sheets=[sum(u)/len(u)for u in blocks.values()]
    n0=gross[0,0]+gross[0,1];n1=gross[1,0]+gross[1,1]
    return dict(scope=scope,label=label,n=n0+n1,with_e=n1,without_e=n0,hit_with=obs,
          hit_without=gross[0,1],strata=len(g),informative=sums["informs"],positive=sums["positive"],
          negative=sums["negative"],sheets=len(blocks),sheets_positive=sum(d>0 for d in sheets),
          sheets_negative=sum(d<0 for d in sheets),faces=len({k[2]for k in g}),
          families=len({k[4]for k in g}),pairs=sums["pairs"],plus=sums["plus"],minus=sums["minus"],
          pair_delta=(sums["plus"]-sums["minus"])/sums["pairs"],
          raw_delta=obs/n1-gross[0,1]/n0,mean_delta=float(sum(sheets)/len(sheets)),
          sign_upper=exact_flips(sheets),sign_lower=exact_flips([-d for d in sheets]),
          cond_expect=float(pred),cond_upper=float(p),cond_lower=float(lo))

def refinements(g):
    return {
      "overall":g,
      "same_line":only_groups(g,lambda r:r["locus"]),
      "same_half":only_groups(g,lambda r:r["half"]),
      "same_slot":only_groups(g,lambda r:r["slot"]),
      "same_remaining":only_groups(g,lambda r:r["width"]-r["slot"]),
      "same_last_state":only_groups(g,lambda r:r["width"]-r["slot"]==1),
      "no_next_end":only_groups(g,keep=lambda r:r["width"]-r["slot"]>1),
      "away_both_edges":only_groups(g,keep=lambda r:2<r["slot"]<r["width"]-1),
      "same_width":only_groups(g,lambda r:r["width"]),
      "same_role":only_groups(g,lambda r:r["role"]),
      "next_single_e":only_groups(g,lambda r:"e"in r["post"]),
      "no_adjacent_repeat":only_groups(g,keep=lambda r:r["units"]not in (r["prev"],r["post"])),
      "no_similar_word":only_groups(g,keep=lambda r:r["stem"]not in (
                      r["prev"].replace("e",""),r["post"].replace("e",""))),
      "no_shared_strip":only_groups(g,keep=lambda r:r["stem"].removeprefix("q") not in (
             r["prev"].replace("e","").removeprefix("q"),r["post"].replace("e","").removeprefix("q"))),
      "isolated":only_groups(g,keep=lambda r:r["isolated"]),
      "prefix":only_groups(g,keep=frame),
      "prefix_one":only_groups(g,lambda r:prefix(r["post"])[1:2],frame),
      "prefix_full":only_groups(g,lambda r:prefix(r["post"]),frame),
      "previous_q":only_groups(g,lambda r:isq(r["prev"])),
      "previous_final":only_groups(g,lambda r:r["prev"][-1:]),
      "left":g,
      "before2":only_groups(g,keep=lambda r:r["before2"]),
      "after2":only_groups(g,keep=lambda r:r["after2"])}

def run_panels(arr,scope,detail):
    main=strata(arr,scope)
    sets=refinements(main)
    pos=strata(arr,"placement"+("_outside" if scope=="outside"else ""))
    for e in ("drawing","line"):
        sets[e]=only_groups(pos,keep=lambda r:r[e])
    sets["right_only"]=only_groups(pos,keep=lambda r:r["post"])
    sets["initial"]=only_groups(pos,keep=lambda r:r["post"]and r["slot"]==1)
    sets["after2_all"]=only_groups(pos,keep=lambda r:r["after2"])
    sets["line_final"]=pos
    for field in ("sheet","hand","section","stem","part"):
        for u in sorted({r[field]for t in main.values()for r in t}):
            sets[field+"_"+u]=only_groups(main,keep=lambda r:r[field]==u)
            if field=="stem":sets["exclude_"+u]=only_groups(main,keep=lambda r:r[field]!=u)
    for name,fn in (("final",lambda r:r["stem"][-1]),("count",lambda r:str(len(r["stem"]))),
                    ("eva_count",lambda r:str(len(printable(r["stem"],"ZL"))))):
        for u in sorted({fn(r)for t in main.values()for r in t}):
            sets[name+"_"+u]=only_groups(main,keep=lambda r:fn(r)==u)
    for c in "doykCKTa":
        sets["before_"+c]=only_groups(main,keep=lambda r:not r["added"]or "e"+c in r["units"])
    metrics=[]
    for label,group in sets.items():
        if label in ("before2","after2","left","line","drawing","after2_all"):
            field={"left":"prev","after2_all":"after2"}.get(label,label)
            fn=lambda r:isq(r[field])
        elif label=="line_final":fn=lambda r:r["slot"]==r["width"]
        else:fn=q
        if group:
            metrics.append(contrast(group,fn,label,scope,detail if label in
                          ("overall","same_line","prefix","prefix_one","prefix_full")else None))
        if label in ("overall","same_line","same_half","same_remaining","same_width","no_next_end",
                     "away_both_edges","right_only","isolated","next_single_e")or label.startswith(("part_","hand_")):
            for sub,x in (("frame",frame),("qo",qo),("o",o),("q_not_o",lambda r:q(r)and not qo(r))):
                if group:metrics.append(contrast(group,x,label+"."+sub,scope,None))
            per=only_groups(group,keep=frame)
            if per:metrics.append(contrast(per,q,label+".prefix",scope,None))
    return metrics

def passages(root,main):
    key={r["input"]:r["eva"]for r in load_rows(root/"11-restitution/symbols.csv")
         if r["source"]=="GC"and r["target"]=="eva" and r["assigned"]=="1"}
    d={(r["locus"],int(r["slot"])):r for r in load_rows(root/"31-reperes/positions.csv")}
    rows=[]
    for name in ("same_line","prefix_full"):
        for k,t in refinements(main)[name].items():
            for r in t:
                locus=r["locus"];j=r["slot"]
                x,y=d[locus,j],d[locus,j+1]
                assert x["eva"]==r["eva"]and y["eva"]==printable(r["post"],"ZL")
                record=dict(match=name,locus=locus,slot=j,page=r["page"],sheet=r["sheet"],hand=r["hand"],
                       stem=r["stem"],first=x["eva"],second=y["eva"],added=r["added"],q=int(q(r)),
                       x0=x["x0"],x1=y["x1"],y0=min(int(x["y0"]),int(y["y0"])),
                       y1=max(int(x["y1"]),int(y["y1"])))
                record["GC_raw"]=x["GC"]+"."+y["GC"]
                for tr in ("GC","CD","FG"):
                    a,b=(predict(u[tr],key)if tr=="GC"else u[tr]for u in (x,y))
                    record[tr]=a+"."+b
                    record[tr+"_same"]=int(a==x["eva"]and b==y["eva"])
                rows.append(record)
    return rows

def run(dest,root=HOME/"resultats"):
    parts=consensus("B")
    arr=build(parts,registry(inventory(parts)))
    detail=[];metrics=[]
    for scope in ("primary","outside"):
        metrics.extend(run_panels(arr,scope,detail))
    pairs=passages(root,strata(arr,"primary"))
    refs={r["label"]:r for r in metrics if r["scope"]=="primary"}
    assert abs(refs["overall"]["mean_delta"]-.2064207753808594)<1e-12
    assert refs["overall"]["hit_with"]==112 and refs["overall"]["hit_without"]==38
    assert len([r for r in pairs if r["match"]=="prefix_full"])==8
    out=folder(dest)
    save(out/"conditional.csv",metrics)
    save(out/"strata.csv",detail)
    save(out/"pairs.csv",pairs)
    return refs

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out)["overall"])
