"""Locked criteria from 07-validation.md. Keep admission blind to the answer."""
from __future__ import annotations
from pathlib import Path
from collections import Counter
from itertools import product
import argparse,tempfile
from study import HOME,read,dump,folder,save,load_rows
from solver import Setting,assignment_stats,best
from trials import batch
from controls import POS,LANGS,LENGTH

FIXED=Setting(starts=7)

def close_keys(res,n):
    cost=res["runs"][res["winner"]]["total"]
    return [r["key"] for r in res["runs"] if r["total"]<=cost+.005*n]

def admit(res,train_size,test):
    # Test symbols are needed for weighting disagreements, never their clear readings.
    near=close_keys(res,train_size)
    stability=assignment_stats(test,best(res),near)
    q=res["quality"]
    assert q["n"]==stability["n"] and q["missing"]==stability["positions_absent"]
    checks={"cost":q["C"]<=3.50,"gain":q["G"]>=4.0,"whole":q["U"]>=3.8,
            "KL":q["frequency_kl"]<=.06,"missing":100*q["missing"]<=q["n"],
            "windows":q["windows"]-q["unknown_windows"]>=1000,"lines":not q["empty_lines"],
            "stability":100*stability["positions_vary"]<=q["n"]}
    return dict(admitted=all(checks.values()),failed=" ".join(k for k,v in checks.items() if not v),
                near=len(near),solutions=stability["distinct"],varying=stability["positions_vary"])

def correct(a):
    d=a["by_symbol"]
    ntri=sum(x["frequency"] for x in d if len(x["predicted"] or "")==3)
    no_fake_triple=bool(a["true_triple"]) or not ntri
    return dict(chain=a["unit_accuracy"]>=.95 and a["edit_similarity"]>=.95,
        role=a["true_null"]==a["exact_null"]==a["called_null"] and
             100*a["exact_expand"]>=95*max(a["true_expand"],a["called_expand"]) and
             100*a["exact_triple"]>=95*a["true_triple"] and no_fake_triple,
        words=a["spacing"]["word_recall"]>=.80 and a["spacing"]["boundary_F1"]>=.90,
        wrong_types=sum(x["predicted"]!=x["wanted"] for x in d),wrong=a["n"]-a["right"])

def decisions(trials,cases,destination):
    out=folder(destination)
    items=[]
    for x in sorted(cases,key=lambda c:c.tag):
        r=read(trials/"runs"/(x.tag+".json"))
        if r["sample"]!=x.header() or r["result"]["settings"]!=vars(FIXED):
            raise ValueError(x.tag)
        verdict=admit(r["result"],sum(map(len,x.fit)),x.test)
        check=correct(r["accuracy"]) if x.positive else dict.fromkeys(("chain","role","words","wrong_types","wrong"),"")
        items.append(dict(id=x.tag,lang=x.lang,size=x.size,kind=x.kind,positive=x.positive,**verdict,**check))
    save(out/"decisions.csv",items)
    gates={}
    for lg,size in product(LANGS,LENGTH):
        g=[r for r in items if (r["lang"],r["size"])==(lg,size)]
        p=[x for x in g if x["positive"]]
        n=[x for x in g if not x["positive"]]
        assert Counter(x["kind"] for x in p)==Counter(dict.fromkeys(POS,4))
        assert Counter(x["kind"] for x in n)==Counter(alt=4,scramble=4,foreign=4,copy=2,timm=1)
        fail=[x["id"] for x in p if not x["admitted"]]
        fp=[x["id"] for x in n if x["admitted"]]
        bad={k:[x["id"] for x in p if not x[k]] for k in ("chain","role","words")}
        ok=not fail and not fp and not bad["chain"]
        gates[lg+"-"+size]=dict(chain=ok,role=ok and not bad["role"],words=ok and not bad["words"],
                           rejected=fail,false_positives=fp,errors=bad,positives=len(p),negatives=len(n))
    dump(out/"gates.json",gates)
    return gates

def validate(tmp,out,decision,manifest,jobs=2):
    from controls import samples
    batch(tmp,out,"final",FIXED,(),manifest,jobs)
    return decisions(out,samples("final",manifest)[2],decision)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--decision",type=Path,required=True)
    p.add_argument("--manifest",type=Path,default=HOME/"resultats/02-materiel")
    p.add_argument("--jobs",type=int,choices=(1,2,3,4),default=2)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="ms408-final-") as td:
        print(validate(Path(td),args.out,args.decision,args.manifest,args.jobs))
