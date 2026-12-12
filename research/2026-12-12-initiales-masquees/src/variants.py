"""Compare sealed ZL proposals with a separate transcription. No manuscript is corrected."""
from __future__ import annotations
import argparse,csv,json
from collections import Counter
from pathlib import Path
from corpus import EXTERNAL,dump,write_csv,printable,to_units,digest
from uncertain import EXTRA,damaged,other_rows,seal_objects,raw_slots,MIN_SCORE


def load_rows(path):
    with (path/"proposals.csv").open() as f:
        records=list(csv.DictReader(f))
    for r in records:
        for k in ("slot","source_line","before_o","propose"):
            r[k]=int(r[k])
        for k in ("position_score","interior_score","model_score"):
            r[k]=float(r[k])
    meta=json.loads((path/"commitment.json").read_text())
    if len(records)!=meta["count"] or seal_objects(records)!=meta["sha256"] or meta["cutoff"]!=MIN_SCORE:
        raise ValueError("Altered forecasts")
    return records


def comparison(before,after):
    if len(before)!=len(after):
        raise ValueError("Row count changed")
    changed=0
    maxerror=0
    rows=[]
    for a,b in zip(before,after):
        if a==b:
            continue
        changed+=1
        for k,x in a.items():
            if x==b[k]:
                continue
            if not k.endswith("_score"):
                raise ValueError("Forecast changed")
            maxerror=max(maxerror,abs(x-b[k]))
            rows.append(dict(locus=a["locus"],slot=a["slot"],key=k,old=x,new=b[k]))
    return dict(n=len(before),changed_rows=changed,max_abs=maxerror,changes=rows)


def locate(l,j,before,after,target):
    strict=[]
    relaxed=[]
    flags=Counter()
    for i,w in enumerate(target.words):
        if not w:
            continue
        word=printable(w,"IT")
        if not word.startswith(before) or not word.endswith(after) or len(word)<len(before)+len(after):
            continue
        inside=word[len(before):len(word)-len(after)]
        basic=dict(IT_slot=i+1,IT_word=word,value=inside,units=len(to_units(inside,"IT") or ""))
        same=(j==i and len(l.words)==len(target.words))
        if same:
            relaxed.append(basic)
        if (j==0)!=(i==0) or (j+1==len(l.words))!=(i+1==len(target.words)):
            continue
        flags["edge"]+=1
        # The contested ZL field is missing by design. A complete PAIR would reject all cases.
        left=(j>0 and j not in l.breaks and target.pair(i-1) and l.words[j-1]==target.words[i-1])
        right=(j+1<len(l.words) and j+1 not in l.breaks and target.pair(i) and l.words[j+1]==target.words[i+1])
        if left or right:
            strict.append(dict(**basic,left=int(left),right=int(right),same_rank=int(same)))
    if len(strict)==1:
        status="aligned"
    elif len(strict)>1:
        status="multiple"
    elif flags["edge"]:
        status="no_anchor"
    else:
        status="no_frame"
    return status,strict[0] if status=="aligned" else None,relaxed[0] if relaxed else None


def summarize(rows):
    out=dict(n=len(rows),status=Counter(r["status"] for r in rows),proposed=sum(r["propose"] for r in rows))
    for scope,field in (("strict","IT_value"),("rank","rank_value")):
        stats={}
        for tag,condition in [("all",lambda r:True),("high",lambda r:r["propose"]),
           ("blank",lambda r:r["blank"]),("bracket",lambda r:not r["blank"]),
           ("bracket_known_both",lambda r:"?" not in r["variant"]),
           ("one_unit",lambda r:r["IT_units"]==1 if scope=="strict" else r["rank_units"]==1)]:
            z=[r for r in rows if r[field] is not None and condition(r)]
            bracket=[r for r in z if not r["blank"]]
            stats[tag]=dict(n=len(z),hits=sum(r["model"]==r[field] for r in z),
                position=sum(r["position"]==r[field] for r in z),
                interior=sum(r["interior"]==r[field] for r in z),
                bracket=len(bracket),first_option=sum(r["choice"]==r[field] for r in bracket),
                bracket_model=sum(r["model"]==r[field] for r in bracket),
                in_options=sum(r[field] in r["variant"].strip("[]").split(":") for r in bracket),
                wins=sum(r["choice"]!=r[field] and r["model"]==r[field] for r in bracket),
                losses=sum(r["choice"]==r[field] and r["model"]!=r[field] for r in bracket))
        out[scope]=stats
    return out


def run(folder,initial,locked,out):
    if out.exists():
        raise FileExistsError("Use a fresh directory")
    rows=load_rows(locked)
    out.mkdir(parents=True)
    dump(out/"rounding.json",comparison(load_rows(initial),rows))
    ls,labels=other_rows("IT",folder,("P0",*EXTRA))
    allit={l.loc:l for l in ls}
    aligned=[]
    for guess,(l,j,kind,no,before,after,variant) in zip(rows,damaged(folder),strict=True):
        if (guess["locus"],guess["slot"],guess["layout"],guess["prefix"],guess["suffix"])!=(l.loc,j+1,kind,before,after):
            raise ValueError("Mismatched forecast")
        target=allit.get(l.loc)
        status="absent"
        v=w=None
        if target is not None and labels[l.loc][0]==kind:
            status,v,w=locate(l,j,before,after,target)
        v=v or {}
        w=w or {}
        word=before+variant+after
        options=variant.strip("[]").split(":")
        score=dict(**guess,blank=int(variant=="?"),variant=variant,choice=options[0],ZL_word=word,
                 listed=int(guess["model"] in options),status=status,IT_line=labels.get(l.loc,(None,None))[1],
                 IT_slot=v.get("IT_slot"),IT_word=v.get("IT_word"),IT_value=v.get("value"),
                 IT_units=v.get("units"),left=v.get("left"),right=v.get("right"),same_rank=v.get("same_rank"),
                 rank_value=w.get("value"),rank_units=w.get("units"))
        score["hit"]=None if status!="aligned" else int(score["model"]==score["IT_value"])
        score["both_anchors"]=int(bool(v.get("left") and v.get("right")))
        aligned.append(score)
    write_csv(out/"comparison.csv",aligned)
    report={}
    for kind in ("all","before_o","line","initial","inside","final","blanks","only_P0","both_anchors","both_confirmed","before_o_initial"):
        subset=[r for r in aligned if kind=="all" or r["category"]==kind or
          (kind=="before_o" and r["before_o"]) or (kind=="only_P0" and r["layout"]=="P0") or
          (kind=="both_anchors" and r["both_anchors"]) or (kind=="blanks" and r["blank"]) or
          (kind=="before_o_initial" and r["before_o"] and r["category"]=="initial") or
          (kind=="both_confirmed" and r["same_rank"] and r["both_anchors"])]
        report[kind]=summarize(subset)
        s=report[kind]["strict"]
        print(kind,len(subset),*(s[k][q] for k in ("all","high") for q in ("n","hits")),
               s["bracket"]["bracket"],s["bracket"]["first_option"],s["bracket"]["bracket_model"])
    dump(out/"summary.json",report)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--initial",type=Path,required=True)
    p.add_argument("--locked",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.external,a.initial,a.locked,a.out)
