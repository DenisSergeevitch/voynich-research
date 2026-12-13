"""Exploratory analysis of the confounding of layout and detail in f68r2."""
from math import hypot,comb
from statistics import median
from itertools import product
from fractions import Fraction
from collections import defaultdict,Counter
from pathlib import Path
import csv,argparse,random
from labels import HERE,save
from stars import contents

def probability(groups):
    values={0:1};null=Fraction(0);total=1
    for n,l,c in groups:
        options={k:comb(l,k)*comb(n-l,c-k)for k in range(max(0,c+l-n),min(c,l)+1)}
        assert sum(options.values())==comb(n,c)
        new=Counter()
        for i,x in values.items():
            for j,y in options.items():
                new[i+j]+=x*y
        values=new;total*=comb(n,c);null+=Fraction(c*l,n)
    assert sum(values.values())==total
    assert sum(k*w for k,w in values.items())==total*null
    return values,total,null
def compare(data,off,question):
    blocks=defaultdict(list)
    for a in data:
        if a["ring"]=="" and question=="omit":continue
        c=int(a["ring"])if a["ring"]!=""else 1-a["label"]
        blocks[int((a["size"]+off)//25)if off is not None else 0].append((a["label"],c))
    strata=[];obs=0;details=[]
    for j,aa in sorted(blocks.items()):
        n=len(aa);l,c=map(sum,zip(*aa));hit=sum(x*y for x,y in aa)
        obs+=hit;strata.append((n,l,c))
        details.append(dict(band=j,n=n,legends=l,centres=c,observed=hit,mixed_label=int(0<l<n),
                            variable=int(0<l<n and 0<c<n)))
    values,total,null=probability(strata)
    p=Fraction(sum(q for k,q in values.items()if k>=obs),total)
    return dict(labelled=sum(l for n,l,c in strata),n=sum(n for n,l,c in strata),centres=sum(c for n,l,c in strata),
                match=obs,expected=round(float(null),7),p_exact=str(p),tail=round(float(p),8),
                shared_strata=sum(t["mixed_label"]for t in details),
                shared_cases=sum(t["mixed_label"]*t["n"]for t in details),
                free_strata=sum(t["variable"]for t in details),
                free_cases=sum(t["variable"]*t["n"]for t in details)),details
def auc(data):
    yes,no=([a for a in data if a["label"]==k]for k in (1,0))
    def score(left,right,kind):
        def adjust(t):
            if kind==0:return 0
            return 20 if kind==2 and t["uncertainty"] else 10
        d=left["size"]-right["size"]-adjust(left)-adjust(right)
        return (d>0)+0.5*(d==0)
    def stats(kind):return sum(score(a,b,kind) for a,b in product(yes,no))
    pairs=len(yes)*len(no)
    return dict(labelled=len(yes),unlabelled=len(no),med1=median(a["size"]for a in yes),
              med0=median(a["size"]for a in no),pairs=pairs,correct=stats(0),fraction=stats(0)/pairs,
              pessimistic10=stats(1)/pairs,pessimistic20=stats(2)/pairs,
              min1=min(a["size"]for a in yes),max0=max(a["size"]for a in no))
def run(src,out):
    with (src/"drawings.csv").open()as f:
        rows=sorted((r for r in csv.DictReader(f)if r["page"]=="f68r2"),key=lambda t:t["id"])
    assert len(rows)==59
    random.Random(681734).shuffle(rows)
    data=[]
    for item,r in zip(contents("etoiles-mesures.csv"),rows,strict=True):
        assert item["id"]==r["id"]
        a,b,c,d=(int(item[t])for t in ("left","right","top","bottom"))
        data.append(dict(**item,width=a+b,height=c+d,size=(a+b+c+d)/2,
                    distance=round(hypot(int(r["x"])-3510,int(r["y"])-1763),4),
                    ring=r["ring"],label=int(bool(r["locus"])),locus=r["locus"],status=r["attachment"]))
    measures=[];centres=[];details=[]
    for limit in (None,850,800):
        scope=str(limit or "all")
        selected=[r for r in data if not limit or r["distance"]<limit]
        measures.append(dict(scope=scope,**auc(selected)))
        for off in (None,0,12.5):
            for missing in ("omit","adverse"):
                key=dict(scope=scope,offset=off if off is not None else "",unknown=missing)
                vals,parts=compare(selected,off,missing)
                centres.append(dict(**key,**vals))
                for part in parts:details.append(dict(**key,**part))
    out.mkdir(parents=True)
    for name,ls in (("measurements",data),("sizes",measures),("centres",centres),("strata",details)):
        save(out/(name+".csv"),ls)
    print(measures)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=HERE/"etoiles")
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args();run(args.source,args.out)
