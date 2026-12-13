"""Inventory only. Matched-panel support is insufficient for the planned tests."""
from __future__ import annotations
import argparse,csv
from collections import Counter,defaultdict
from pathlib import Path
from gap_eligibility import STYLES,ORGS,load,usable,assess
from gap_geometry import inventory
from labels import save,dump,marker,pieces
from successor import raw_data
def join(tables):
    files,pages=raw_data()
    data,_=inventory()
    rows=[]
    for row in load(tables/"scores.csv"):
        w=data[row["key"]]
        assert all(str(v)==row[k]for k,v in w.items()if k not in ("left","right"))
        joined=dict(**row,left=w["left"],right=w["right"])
        joined["leak"]=int(joined["leak"])
        for ed in ("ZL","IT"):
            item=files[ed][w["locus"]]
            joined[ed+"_line"]=item["line"];joined[ed+"_raw"]=item["raw"]
        rows.append(joined)
    return rows

def samples(data,subtype,side):
    groups={g:set()for g in ORGS}
    support=defaultdict(set)
    for row in data:
        g=row["organ"]
        terms={row[k]for k in ("left","right") if side in ("any",k)and row[k]}
        if not terms:continue
        groups[g].add(row["sheet"])
        for word in sorted(terms):
            if subtype=="word":support[g,word].add(row["sheet"])
            else:
                for el in pieces(marker(word,"group")):
                    if len(el)>=2:support[g,"·".join(el)].add(row["sheet"])
    return groups,support

def statistics(rows):
    overview=[];repeated=[]
    for style in STYLES:
        subset=usable(rows,style)
        for kind in ("word","piece"):
            for side in ("any","left","right"):
                groups,support=samples(subset,kind,side)
                for g,units in groups.items():
                    sel=sorted(((-len(occ),word)for (org,word),occ in support.items()if org==g))
                    top=-sel[0][0]if sel else 0
                    ref=dict(style=style,organ=g,kind=kind,side=side,sheets=len(units))
                    overview.append(dict(**ref,terms=len(sel),maximum=top,
                            winners=" ".join(w for n,w in sel if -n==top),half=sum(-n*2>=len(units)for n,w in sel),
                            half_and_four=sum(-n*2>=len(units)and -n>=4 for n,w in sel)))
                    for n,w in sel:
                        if -n<2 and g not in "RF":continue
                        repeated.append(dict(**ref,form=w,n=-n,where=" ".join(sorted(support[g,w])),
                           **{j:len(support.get((j,w),set())) for j in ORGS}))
    return overview,repeated

def run(tables,out):
    rows=join(tables)
    for v in assess(rows)[1]:
        assert v["limit"]=="any" or v["sheets"]<5
    overview,repeated=statistics(rows)
    out.mkdir(parents=True)
    save(out/"all.csv",rows)
    save(out/"summary.csv",overview)
    save(out/"details.csv",repeated)
    save(out/"feet.csv",[v for v in rows if "R"in(v["first"],v["whole"])])
    save(out/"blades.csv",[v for v in rows if "F"in(v["first"],v["whole"])])
    dump(out/"decision.json",dict(test="not run",why="Too few matched bifolios",min_sheets=5,
        use="Exploratory. Count a form at most once per bifolio, organ, view and side."))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tables",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.tables,a.out)
