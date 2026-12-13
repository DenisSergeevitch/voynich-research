"""Eligibility for comparisons within plant pages. No text strings are read."""
from __future__ import annotations
import argparse,csv,json
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
from gap_whole import group,HERE
from labels import save,dump

def load(file):
    with file.open()as f:return list(csv.DictReader(f))

STYLES=("both","both_any_side","whole","whole_any_side","first")
ORGS="RFTO"
def align(plans):
    first={t["blind"]:t for t in load(HERE/"coupes1.csv")}
    second=load(HERE/"coupes2.csv")
    panels=group(plans)
    assert len(second)==len(panels)
    rows=[]
    for j,((pg,positions),wide) in enumerate(zip(panels,second,strict=True),1):
        assert wide["card"]==f"G{j:02}"
        for k,(v,b)in enumerate(zip(positions,wide["from_top"],strict=True),1):
            a=first[v["blind"]]
            assert a["organ"] in "RFTOXMV" and b in "RFTOXMV"
            leak=int(bool(int(a["leak"])) or str(k)in wide["leak"].split())
            rows.append(dict(**v,card=wide["card"],within=k,first=a["organ"],whole=b,leak=leak,
                             both=b if b==a["organ"] else "?"))
    assert len(rows)==len(first)==len(set(t["blind"]for t in rows))==349
    return rows

def usable(rows,style):
    assert style in STYLES
    label=style.split("_")[0]
    return [dict(**t,organ=t[label])for t in rows if not t["leak"]and
           (int(t["borders"])==2 or style.endswith("_any_side"))and t[label] in ORGS]
def within(data,organs,dy=None):
    pairs=[]
    for a,b in combinations(data,2):
        if a["page"]!=b["page"] or {a["organ"],b["organ"]}!=set(organs):continue
        delta=abs(int(a["y"])-int(b["y"]))
        # 0.1 of the physical height, rounded to 370 native pixels.
        if dy is not None and delta>dy:continue
        pairs.append(dict(page=a["page"],sheet=a["sheet"],distance=delta,u=a["blind"],v=b["blind"]))
    return sorted(pairs,key=lambda v:(v["distance"],v["page"],v["u"],v["v"]))
def assess(rows):
    stats=[];contrasts=[];pairs=[]
    for style in STYLES:
        data=usable(rows,style)
        for label in ORGS:
            group=[v for v in data if v["organ"]==label]
            stats.append(dict(style=style,organ=label,n=len(group),
                panels=len({t["page"]for t in group}),sheets=len({t["sheet"]for t in group})))
        for c in ["RF","FT"]:
            for m in [None,370,180]:
                comp=within(data,c,m)
                contrasts.append(dict(style=style,test=c,limit=m or "any",n=len(comp),panels=len({p["page"]for p in comp}),
                                   sheets=len({p["sheet"]for p in comp})))
                if m is None:pairs.extend(dict(style=style,test=c,**p)for p in comp)
    return stats,contrasts,pairs

def run(plans,out):
    rows=align(plans);stats,contrasts,pairs=assess(rows)
    out.mkdir(parents=True)
    save(out/"scores.csv",rows)
    save(out/"support.csv",stats)
    save(out/"contrasts.csv",contrasts)
    save(out/"pairs.csv",pairs)
    d=dict(n=len(rows),leak=sum(v["leak"]for v in rows),
           first=dict(Counter(v["first"]for v in rows)),whole=dict(Counter(v["whole"]for v in rows)),
           both=dict(Counter(v["both"]for v in rows)))
    dump(out/"stats.json",d)
    print(json.dumps(d))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plans",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.plans,a.out)
