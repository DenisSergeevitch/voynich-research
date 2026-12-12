"""Measure Q on the predetermined split or on fixed message-free negative controls."""
from __future__ import annotations
import argparse
from pathlib import Path
from statistics import median
from corpus import Line, ROOT, EXTERNAL,load_corpus,dump,read_pin,to_units
from simulate import sim_data,generator_module
from qdata import extract,prepare,take,marks,align
from qleft import qpred,qscore,qi,exact,summarize
from qright import forward


def runone(fit,test,tr,out=None,seed=1212722):
    if out is not None:
        out.mkdir()
    predictions=qpred(fit,test,out)
    rows=qscore(predictions,test,tr,out)
    result=summarize(rows,out is not None)
    result["right"]=forward(fit,test,tr,out,reps=4999 if out else 499,seed=seed)
    if out is not None:
        dump(out/"results.json",result)
    return result,rows


def align_rows(rsets):
    """Show same location in both or all scripts, not asserted to be spatial identity."""
    keyed={k:{r["locus"]:r for r in v if r["slot"]==2 and r["kind"]=="direct"}
            for k,v in rsets.items()}
    ans={}
    for pair in (("ZL","IT"),("ZL","GC"),("ZL","IT","GC")):
        overlap=sorted(set.intersection(*(set(keyed[k]) for k in pair)))
        same=[loc for loc in overlap if len({(keyed[k][loc]["prev_y"],keyed[k][loc]["q"])
                        for k in pair})==1]
        ans["-".join(pair)]=dict(overlap=len(overlap),same_marker_and_previous=len(same),
             by_reading={k:qi([keyed[k][loc] for loc in overlap]) for k in pair},
             where_agree={k:qi([keyed[k][loc] for loc in same]) for k in pair})
    return ans


def manuscript(folder,out):
    data,counts=prepare(folder)
    results,rows={},{}
    for tr,(fit,test) in data.items():
        result,rows[tr]=runone(fit,test,tr,out/tr)
        results[tr]=result
        print(tr,simple(result),flush=True)
    a,b=results["ZL"],results["IT"]
    gates=dict(q_predict=a["left"] and b["direct"]["bits_gain"]>0,
           q_and_matching=a["both"] and b["direct"]["bits_gain"]>0 and b["exact"]["difference"]>0,
           forward={k:a["right"]["signal"][k] and b["right"]["effects"][k]["gain"]>0
                    for k in ("first","last")})
    dump(out/"decision.json",gates)
    dump(out/"aligned.json",align_rows(rows))
    dump(out/"test-alignment.json",{tr:align(data["ZL"][1],data[tr][1],"ZL",tr) for tr in ("IT","GC")})
    print(gates)


def simple(v):
    a=v["direct"]
    return dict(n=a["n"],gain=a["bits_gain"],hits=a["hits_gain"],
           difference=v["exact"]["difference"],page=v["page"]["difference"],
           forward=[v["right"]["effects"][k]["gain"] for k in ("first","last")],
           perm=v["right"]["conditional"]["holm"])


def timm():
    raw=read_pin(ROOT/"voynich_phase6"/"data"/"timm_generated_text.txt").decode()
    text=[row.split() for row in raw.splitlines() if row.strip() and not row.startswith("#")]
    lines=[]
    for i,row in enumerate(text):
        page="t"+str(i//29)
        lines.append(Line(f"{page}.{i%29+1}",page,page,"T","?","?","L",i%29==0,
                          tuple(to_units(w,"ZL") for w in row)))
    fit=[l for l in lines if int(l.page[1:])%3]
    test=[l for l in lines if not int(l.page[1:])%3]
    return runone(extract(fit,"ZL")[0],extract(test,"ZL")[0],"ZL")[0]


def simulate(folder,out):
    corpora,reserve,_,_=load_corpus(folder)
    fit=[l for l in corpora["ZL"] if l.sheet not in reserve]
    test=[l for l in corpora["ZL"] if l.sheet in reserve]
    gen=generator_module()
    records=[]
    for seed in range(1212700,1212720):
        a,b,_=sim_data(fit,test,seed,gen)
        report=runone(extract(a,"ZL")[0],extract(b,"ZL")[0],"ZL",seed=seed)[0]
        records.append(dict(seed=seed,**report))
        if seed%5==4:
            print(seed,flush=True)
    dump(out/"replicates.json",records)
    tv=timm()
    dump(out/"Timm.json",tv)
    print("Timm",simple(tv))
    sx=[simple(r) for r in records]
    summ={}
    for k in ("n","gain","hits","difference","page"):
        ar=[s[k] for s in sx]
        summ[k]=[min(ar),median(ar),max(ar)]
    summ["above_both"]=sum(r["both"] for r in records)
    summ["above_one"]=sum(r["left"] for r in records)
    summ["right"]={k:sum(r["right"]["signal"][k] for r in records) for k in ("first","last")}
    dump(out/"summary.json",summ)
    print(summ)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--external",default=EXTERNAL,type=Path)
    p.add_argument("--simulate",action="store_true")
    args=p.parse_args()
    if args.out.exists():
        raise FileExistsError("Fresh output required")
    args.out.mkdir(parents=True)
    (simulate if args.simulate else manuscript)(args.external,args.out)
