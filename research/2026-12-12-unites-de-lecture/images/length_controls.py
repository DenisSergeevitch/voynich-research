"""Control length after simulations showed that an apparent reference can be spurious."""
from predict import *
from itertools import product
import csv

def options(plan):
    pairs=[]
    for indices in plan.lens.values():
        n=sum(plan.y[indices])
        if 0<n<len(indices):pairs.append((indices,n))
    count=math.prod(math.comb(len(x),n) for x,n in pairs)
    return count,pairs

def exhaustive(plan):
    n,pairs=options(plan)
    if n>100000:return None
    rows=np.repeat(plan.y[None,:],n,axis=0)
    for indices,_ in pairs:rows[:,indices]=0
    for i,selection in enumerate(product(*(combinations(indices,n)for indices,n in pairs))):
        for subset in selection:rows[i,list(subset)]=1
    assert sum(np.array_equal(row,plan.y)for row in rows)==1
    return rows

def validate(plan,y):
    for ii in plan.lens.values():
        assert np.all(y[:,ii].sum(1)==plan.y[ii].sum())
def controls(layouts):
    rng=np.random.default_rng(SEED);other=np.random.default_rng(621214);mix=np.random.default_rng(321112)
    stats=[]
    for name,plan in layouts.items():
        plan.samples(rng,199) # replay exactly the calibration inputs
        for category in (0,.25,.5,1,"panel","reshuffle","flat_panel"):
            results=[]; options_seen=[]
            for k in range(200):
                design=plan
                if category in ("reshuffle","flat_panel"):
                    sizes=np.full(len(plan.rows),6,dtype=int)
                    if category=="reshuffle":
                        for ii in plan.indices.values():sizes[ii]=mix.permutation(plan.sizes[ii])
                    design=Layout([dict(r,n=int(v)) for r,v in zip(plan.rows,sizes,strict=True)])
                    seq=simulation(design,0 if category=="reshuffle" else "panel",mix)
                    assert list(map(len,seq))==sizes.tolist()
                    y=design.samples(mix,199)
                else:
                    seq=simulation(plan,category,rng);y=plan.samples(rng,199)
                # Draw the original sequence of random numbers in every cell to
                # preserve the original non-diagnostic simulations exactly.
                yp=plan.samples(other,199,True)
                if design is not plan:
                    yp=design.samples(np.random.default_rng([621215,k,int(category=="flat_panel"),len(plan.rows)]),199,True)
                validate(design,yp)
                options_seen.append(options(design)[0])
                kernel=similarity(seq)
                full,leaf=design.evaluate(y,kernel)
                checked,_=design.evaluate(yp,kernel)
                matched=design.evaluate(yp,kernel,True)
                if category=="flat_panel":
                    assert len(design.lens)==len(design.indices)
                    assert matched is not None and np.array_equal(checked,matched[0])
                assert abs(full[0]-checked[0])<TOL
                results.append((float(full[0]),perm_p(full),perm_p(checked),
                       perm_p(matched[0])if matched is not None else None,
                       all(v[0]>.5+TOL for v in leaf.values()) and
                       matched is not None and matched[0][0]>.5+TOL))
            stats.append(dict(plan=name,signal=category,n=len(results),permutations=199,
                  mean=round(float(np.mean([v[0] for v in results])),7),
                  passing_p=sum(v[1]<=.05/3 for v in results),
                  passing_conditional=sum(v[2]<=.05/3 for v in results),
                  passing_same=sum(v[3] is not None and v[3]<=.05/3 for v in results),
                  both_and_direction=sum(v[1]<=.05/3 and v[2]<=.05/3 and v[4] for v in results),
                  permutations_available=(options_seen[0] if min(options_seen)==max(options_seen) else ""),
                  permutations_min=min(options_seen),permutations_max=max(options_seen),eligible=plan.sheets>=3))
            print(stats[-1],flush=True)
    return stats
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--plans",type=Path,default=HERE/"plan/plans.json")
    p.add_argument("--calibration",type=Path,default=HERE/"calibration")
    a=p.parse_args()
    prev={(r["plan"],r["signal"]):r for r in csv.DictReader((a.calibration/"power.csv").open())}
    stats=controls(fixed(a.plans))
    for v in stats:
        if v["signal"]in ("reshuffle","flat_panel"):continue
        old=prev[v["plan"],str(v["signal"])]
        assert abs(float(old["mean"])-v["mean"])<1e-9 and int(old["passing_p"])==v["passing_p"]
    a.out.mkdir(parents=True)
    save(a.out/"length.csv",stats)
