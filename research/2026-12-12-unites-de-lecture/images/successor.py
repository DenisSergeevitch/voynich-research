"""One test of the next group, after two selected examples. No decipherment."""
from __future__ import annotations
import argparse,re,json
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction
from math import comb
from functools import lru_cache
from labels import parse,marker,save,dump

TRAIN={"M2","M4"}
STEMS=("okchdy","otchdy","olchdy")
PREDICTION="qokedy"
STYLES=("strict","separate","join")
VIEWS=("both","ZL","IT")
def tokens(raw,style):
    text=re.sub(r"<![^>]*>|<@[^>]*>|<%>|<\$>","",raw)
    text=text.translate(str.maketrans("","","{}!"))
    if style=="separate":text=text.replace(",",".")
    elif style=="join":text=text.replace(",","")
    else:assert style=="strict"
    parts=re.split(r"(<[~-]>|\.)",text)
    cuts=tuple(i for i,w in enumerate(parts[1::2],1) if w!=".")
    return [w if re.fullmatch(r"[a-z]+",w) else "" for w in parts[::2]],cuts

@lru_cache(None)
def raw_data():
    a,pages=parse("ZL");b,_=parse("IT")
    return {"ZL":a,"IT":b},pages
def corpus(view="both",style="strict"):
    files,pages=raw_data()
    uses=["ZL","IT"]if view=="both"else[view]
    stats=Counter()
    rows=[]
    for loc in dict.fromkeys(k for source in uses for k in files[source]):
        fields=[files[v].get(loc,{}) for v in uses]
        if not all(a.get("kind")=="P0" for a in fields):continue
        stats["lines"]+=1
        page=fields[0]["page"];p=pages[page]
        data=[tokens(a["raw"],style) for a in fields]
        if len(set((len(w),gap)for w,gap in data))>1:
            stats["counts_or_breaks"]+=1
            continue
        words=[col[0]if len(set(col))==1 else ""for col in zip(*(r[0]for r in data),strict=True)]
        gap=data[0][1]
        stats["retained_lines"]+=1
        for i,w in enumerate(words):
            if not w:stats["word_unknown"]+=1;continue
            nextword="" if i+1==len(words) or i+1 in gap else words[i+1]
            place="initial" if i==0 else "restart"if i in gap else "inside"
            right="end" if i+1==len(words) else "before_drawing" if i+1 in gap else "known" if nextword else "uncertain"
            stats["words"]+=1
            stats["right_"+right]+=1
            line=dict(page=page,sheet=p["Q"]+p["B"],section=p["I"],hand=p.get("H","?"),
                      locus=loc,slot=i+1,place=place,right=right,word=w,following=nextword,
                      n=len(marker(w,"group")),seen=int(p["Q"]+p["B"] in TRAIN),hit=int(nextword==PREDICTION))
            rows.append(line)
    return rows,dict(stats)

def tail(strata):
    pmf={0:Fraction(1)}
    for d in strata:
        n,k,m=d["n"],d["yes"],d["draw"]
        p={u:Fraction(comb(k,u)*comb(n-k,m-u),comb(n,m))for u in range(max(0,m+k-n),min(k,m)+1)}
        q=defaultdict(Fraction)
        for a,w in pmf.items():
            for b,v in p.items():q[a+b]+=w*v
        pmf=dict(q)
    assert sum(pmf.values())==1
    obs=sum(q["success"]for q in strata)
    z=sum(v for k,v in pmf.items()if k>=obs)
    return dict(hits=obs,targets=sum(d["draw"]for d in strata),p=float(z),exact=str(z),
               expectation=float(sum(k*v for k,v in pmf.items())),variable_support=len(pmf)-1)
def selected(w,stem):
    return w in (stem,"q"+stem)
def chance(rows,condition):
    cells=defaultdict(list)
    for r in rows:
        if not r["word"].endswith("dy") or r["right"]!="known":continue
        if condition=="q_length"and r["n"]not in (5,6):continue
        cell=(r["page"],r["place"],int(r["word"].startswith("q"))if condition!="basic"else "*")
        cells[cell].append(r)
    table=[]
    for (page,place,q),group in sorted(cells.items()):
        draw=[x for x in group if selected(x["word"],STEMS[0])]
        if not draw:continue
        table.append(dict(page=page,place=place,q=q,n=len(group),yes=sum(r["hit"]for r in group),
             draw=len(draw),success=sum(r["hit"]for r in draw),sheet=group[0]["sheet"],
             words=" ".join(r["word"]+":"+r["following"] for r in group)))
    return table,tail(table)

def test():
    assert tokens("<%>s.{ch}y<->okchdy.qokedy,or<$>","strict")==(["s","chy","okchdy",""],(2,))
    assert tokens("a.oke,[o:a]r<~>sh.ol","join")==(["a","","sh","ol"],(2,))
    assert tail([dict(n=6,yes=2,draw=2,success=2)])["exact"]=="1/15"
    assert tail([dict(n=6,yes=2,draw=2,success=2),dict(n=4,yes=1,draw=1,success=1)])["exact"]=="1/60"
    assert tail([])["exact"]=="1"
    good=[dict(page="f1r",sheet="A1",place="inside",right="known",word=w,following=x,
               n=len(marker(w,"group")),hit=int(x==PREDICTION))for w,x in
          (("okchdy",PREDICTION),("okedy","sal"),("qokedy",PREDICTION),("chdy","ol"))]
    assert [chance(good,k)[1]["exact"] for k in ("basic","q","q_length")]==["1/2","1/3","1/2"]
def run(out):
    test()
    hits=[];meta={};summary=[];sub=[];ledger=[]
    studies=dict(discovery=lambda r:r["seen"],other_baths=lambda r:not r["seen"]and r["section"]=="B",
                 other_sections=lambda r:not r["seen"]and r["section"]!="B",outside=lambda r:not r["seen"])
    for style in STYLES:
        for view in VIEWS:
            rows,notes=corpus(view,style)
            meta[style+"_"+view]=notes
            for r in rows:
                for stem in STEMS:
                    if selected(r["word"],stem):
                        hits.append(dict(style=style,view=view,stem=stem,**r))
            for key,criterion in studies.items():
                scope=[r for r in rows if criterion(r)]
                focus=[r for r in scope if selected(r["word"],STEMS[0])]
                with_next=[r for r in focus if r["following"]]
                yes=[r for r in with_next if r["hit"]]
                ident=dict(style=style,view=view,scope=key)
                valid=[r for r in scope if r["following"]]
                summary.append(dict(**ident,positions=len(focus),targets=len(with_next),success=len(yes),
                           sheets=len({r["sheet"]for r in with_next}),success_sheets=len({r["sheet"] for r in yes}),
                           successors=" ".join(r["following"]for r in with_next),available=len(valid),
                           common=sum(r["hit"] for r in valid)))
                for k in ("basic","q","q_length"):
                    cells,exact=chance(scope,k)
                    assert len(with_next)==exact["targets"]and len(yes)==exact["hits"]
                    sub.append(dict(**ident,condition=k,**exact))
                    ledger.extend(dict(**ident,condition=k,**c)for c in cells)
    primary=[v for v in summary if v["style"]=="strict" and v["view"]=="both"]
    a,b,c,d=primary
    assert {"f83v.11","f78r.15"}<={r["locus"]for r in hits if r["style"]=="separate"and r["view"]=="both"and r["stem"]==STEMS[0]and r["hit"]}
    assert (a["positions"]>=1 and b["targets"]+c["targets"]==d["targets"])
    keep=d["success_sheets"]>=3 and b["success_sheets"]>=2 and all(
        q["p"]<=.01 for q in sub if q["style"]=="strict"and q["view"]=="both"and q["scope"]=="outside")
    out.mkdir(parents=True)
    for name,data in (("all",hits),("summary",summary),("chance",sub),("cells",ledger)):
        save(out/(name+".csv"),data)
    dump(out/"audit.json",dict(corpus=meta,retained=keep))
    print(primary,keep)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
