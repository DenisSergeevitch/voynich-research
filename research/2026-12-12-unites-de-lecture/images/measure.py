"""Carry out the frozen hidden-panel predictions and report abstentions as such."""
from __future__ import annotations
from predict import *
from length_controls import options,exhaustive,validate
import csv
def evaluate(name,plan,seed=SEED):
    seq=[marker(r["word"],"group") for r in plan.rows]
    assert list(map(len,seq))==[r["n"]for r in plan.rows]
    rng=np.random.default_rng(seed)
    free=plan.samples(rng,9999)
    conditioned=plan.samples(rng,9999,True)
    validate(plan,conditioned)
    exact=exhaustive(plan)
    if exact is not None:validate(plan,exact)
    reports=[];panels=[];ledger=[];readings=[]
    for no_exact in (False,True):
        kernel=similarity(seq,no_exact)
        for variant,perm,matched in (("free",free,False),("length",conditioned,False),("same",conditioned,True)):
            if no_exact and variant!="length":continue
            method="discount_identity" if no_exact else variant
            result=plan.evaluate(perm,kernel,matched,True)
            if result is None:continue
            z,leaf,table,pairs,scores=result
            ident=dict(plan=name,method=method)
            if not matched:
                for t in (0,9,763,4890,9999):
                    check,values=slow(plan.rows,seq,perm[t],no_exact)
                    assert abs(check-z[t])<TOL
                    if t==0:assert np.allclose(values,scores,rtol=0,atol=1e-12)
            if variant=="free":
                for r,d in zip(plan.rows,scores,strict=True):
                    readings.append(dict(plan=name,**r,score=float(d)))
            p=perm_p(z);pe=""
            if variant!="free" and exact is not None:
                population=plan.evaluate(exact,kernel,matched)[0]
                pe=float(np.mean(population>=z[0]-TOL))
                assert abs(pe-p)<.025
            count=Counter(a["value"] for a in pairs)
            levels={k:float(v[0])for k,v in leaf.items()}
            report=dict(**ident,auc=float(z[0]),p=p,p_exact=pe,sheets=len(leaf),
               eligible_support=len(leaf)>=3,panels=len(table),comparisons=len(pairs),
               wins=count[1.],losses=count[0.],draws=count[.5],
               mean_null=float(np.mean(z[1:])),p05=float(np.quantile(z[1:],.05)),
               p95=float(np.quantile(z[1:],.95)),all_above_half=all(v>.5+TOL for v in levels.values()),
               by_sheet=json.dumps(levels,sort_keys=True))
            reports.append(report)
            panels.extend(dict(**ident,**q)for q in table)
            if method!="length":ledger.extend(dict(**ident,**q)for q in pairs)
            print(name,method,len(pairs),report["wins"],report["draws"],round(z[0],5),p,pe,levels,flush=True)
    assert len(reports)>=3
    def hit(row):return (row["p_exact"] if row["p_exact"]!="" else row["p"])<=.05/3
    keep={q["method"]:q for q in reports}
    a=keep["free"];b=keep["length"];c=keep.get("same")
    assert abs(a["auc"]-b["auc"])<TOL
    flags=dict(support=a["eligible_support"],positive=a["all_above_half"],permutations=hit(a),
         conditioned=hit(b),tied_length=bool(c and c["auc"]>.5+TOL))
    status=dict(plan=name,possible_permutations=options(plan)[0],**flags,retained=all(flags.values()))
    return reports,panels,ledger,readings,status

def run(out,base,plans,calibration,length):
    info=json.loads((calibration/"controls.json").read_text())
    assert info["method_sha"]==hashlib.sha256((HERE/"predict.py").read_bytes()).hexdigest()
    assert info["plans_sha"]==hashlib.sha256(plans.read_bytes()).hexdigest()
    assert len(list(csv.DictReader((length/"length.csv").open())))==14
    allplans=json.loads(plans.read_text())
    layouts=fixed(plans)
    report=[];pages=[];pairs=[];rows=[];decisions=[]
    blocked={k:dict(mixed=r["mixed"],sheets=r["sheets"],reason="less than two mixed physical sheets")
          for k,r in allplans.items() if not r["testable"]}
    for name,plan in layouts.items():
        a,b,c,d,e=evaluate(name,plan)
        report+=a;pages+=b;pairs+=c;rows+=d;decisions.append(e)
    out.mkdir(parents=True)
    for k,values in (("results",report),("panels",pages),("pairs",pairs),("predictions",rows),("decision",decisions)):
        save(out/(k+".csv"),values)
    dump(out/"abstain.json",blocked)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--base",type=Path,default=HERE)
    a=p.parse_args()
    run(a.out,a.base,a.base/"plan/plans.json",a.base/"calibration",a.base/"longueur")
