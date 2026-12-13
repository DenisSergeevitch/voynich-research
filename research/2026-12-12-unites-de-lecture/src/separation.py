"""Sensitivity to the treatment of punctuation in additions. No renewed fitting."""
from __future__ import annotations
import argparse
from pathlib import Path
from collections import Counter,defaultdict
from study import HOME,save,folder,load_rows,read,dump

def run(out,root=HOME/"resultats"):
    master=load_rows(root/"77-deux-faces/tables.csv")
    memberships=read(root/"77-deux-faces/panels.json")
    rows=load_rows(root/"80-graphies/lineage.csv")
    data=load_rows(root/"80-graphies/words.csv")
    words={r["word"]:r for r in data if not int(r["prior"])}
    pool={k:set()for k in ("prior","two_files","standard","expanded","split","both","two_split","all_four")}
    for w,r in words.items():
        a=int(r["standard_files"]);b=int(r["split_files"])
        for key,test in (("standard",a),("split",b),("expanded",a+b),("both",a and b),
             ("two_files",a>=2),("two_split",b>=2),("all_four",a>=2 and b>=2)):
            if test:pool[key].add(w)
    check={(r["panel"],r["scope"],r["lexicon"]):r for r in load_rows(root/"80-graphies/counts.csv")}
    res=[];kept=[]
    for label in ("six","nine","joint0","joint1","joint2","previous"):
        eligible=[r for r in rows if (r["old"]=="1"if label=="previous"else r["panel"]==label)]
        first=label if label in ("six","nine")else "two_pages"
        for scope in ("six","nine","frequent","two_pages","full_pages","sheet","all"):
            if not set(memberships[first])<=set(memberships[scope]):continue
            for method,valid in pool.items():
                solutions=[]
                for r in eligible:
                    if r[scope]=="-":continue
                    needed=set(r[scope].split())
                    assert needed<=pool["expanded"]
                    if needed<=valid:solutions.append(master[int(r["id"])-1])
                    if (scope in ("six","frequent")or (label=="previous" and scope=="full_pages"))and method=="split":
                        kept.append(dict(id=r["id"],set=label,scope=scope,values=r["values"],
                          reverse=r["reverse"],needs=r[scope],missing=" ".join(sorted(needed-valid))))
                top=max((int(r[scope+"_distinct"])for r in solutions),default="")
                rec=dict(panel=label,scope=scope,method=method,n=len(solutions),distinct=top,
                      minimum_other_B=min((int(r["other_B_lost"])for r in solutions),default=""),
                      only_roman=sum(set(r["letters"])<=set("iuxlcdm")for r in solutions))
                if (label,scope,method)in check:
                    prev=check[label,scope,method]
                    assert rec["n"]==int(prev["solutions"])and str(top)==prev["distinct_max"]
                res.append(rec)
    out=folder(out)
    save(out/"sensitivity.csv",res)
    save(out/"cases.csv",kept)
    print([(r["panel"],r["scope"],r["n"])for r in res if r["method"]=="split"],flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
