"""Cross-bifolio ranking with within-panel randomisation. All training recomputed."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
import argparse,math,json,hashlib
import numpy as np
from labels import HERE,marker,dump,save
SEED=211213
TOL=1e-10
ALPHA=list("aoedsiylrnhtkp")
def array(data,k):return np.array([r[k] for r in data])
def similarity(words,no_exact=False):
    n=len(words);total=np.zeros((n,n))
    for width in (1,2,3):
        feats=[set(w[j:j+width] for j in range(len(w)-width+1)) for w in words]
        inv={s:k for k,s in enumerate(sorted(set().union(*feats)))}
        x=np.zeros((n,len(inv)))
        for i,f in enumerate(feats):
            for item in f:x[i,inv[item]]=1
        sizes=x.sum(1)
        den=sizes[:,None]+sizes[None,:]
        total+=2*(x@x.T)/np.maximum(den,1)
    if no_exact:
        for i,a in enumerate(words):
            total[i,[j for j,b in enumerate(words) if a==b]]=0
    return total/3

class Layout:
    def __init__(self,rows):
        self.rows=rows
        self.y=array(rows,"first").astype(int)
        self.pages=array(rows,"page");self.leaves=array(rows,"sheet")
        self.sizes=array(rows,"n")
        self.indices={p:np.flatnonzero(self.pages==p) for p in sorted(set(self.pages))}
        self.counts=Counter()
        self.bp={}
        for p,ii in self.indices.items():
            s=set(self.leaves[ii])
            assert len(s)==1 and set(self.y[ii])=={0,1}
            self.bp[p]=next(iter(s));self.counts[self.bp[p]]+=1
        self.sheets=len(self.counts)
        if self.sheets<2:raise ValueError("No other physical sheet")
        self.lens=defaultdict(list)
        for j,v in enumerate(rows):self.lens[v["page"],v["n"]].append(j)
        self.i,self.j=np.array([pair for ii in self.indices.values() for pair in combinations(ii,2)]).T
        self.normal=np.zeros((2,len(rows)),dtype=np.float64)
        self.weights={};self.spans={}
        start=0
        for p,ii in self.indices.items():
            s=self.bp[p];k=int(sum(self.y[ii]));other=len(ii)-k
            self.normal[0,ii]=-1/(other*self.counts[s]*(self.sheets-1))
            self.normal[1,ii]=1/(k*self.counts[s]*(self.sheets-1))
            self.weights[p]=1/(self.sheets*self.counts[s])
            self.spans[p]=slice(start,start+math.comb(len(ii),2))
            start+=math.comb(len(ii),2)
        self.weights_array=np.array([self.weights[p]for p in self.indices])
        assert abs(sum(self.weights.values())-1)<1e-10
        self.different=(self.leaves[:,None]!=self.leaves[None,:])

    def samples(self,rng,n,within_length=False):
        y=np.repeat(self.y[None,:],n+1,axis=0)
        for ii in (self.lens if within_length else self.indices).values():
            if len(ii)<2:continue
            y[1:,ii]=self.y[ii][np.argsort(rng.random((n,len(ii))),axis=1)]
        for ii in self.indices.values():assert np.all(y[:,ii].sum(1)==self.y[ii].sum())
        return y
    def evaluate(self,y,kernel,matched=False,detail=False):
        # Each training column gets +1/n1 or -1/n0, normalised first by
        # panels of that sheet and then by number of other training sheets.
        signed=y*(self.normal[1]-self.normal[0])+self.normal[0]
        score=signed@(kernel*self.different).T
        target=y[:,self.i]-y[:,self.j]
        if matched:target[:,self.sizes[self.i]!=self.sizes[self.j]]=0
        gain=(score[:,self.i]-score[:,self.j])*target
        hit=np.where(gain>TOL,1.,np.where(gain<-TOL,0.,.5))
        useful=target!=0
        if matched and not useful.any():return None
        bypage={};report=[];pairs=[]
        for page in self.indices:
            ij=self.spans[page]
            denom=useful[:,ij].sum(1)
            if not denom[0]:
                assert not denom.any()
                continue
            assert np.all(denom==denom[0])
            values=(hit[:,ij]*useful[:,ij]).sum(1)/denom
            bypage[page]=values
            if not detail:continue
            cnt=Counter(hit[0,ij][useful[0,ij]])
            report.append(dict(sheet=self.bp[page],panel=page,correct=cnt[1.],incorrect=cnt[0.],ties=cnt[.5],
                      auc=float(values[0]),null=float(np.mean(values[1:])) if len(values)>1 else None))
            for k in range(ij.start,ij.stop):
                if not useful[0,k]:continue
                a,b=self.i[k],self.j[k]
                if target[0,k]<0:a,b=b,a
                xa,xb=self.rows[a],self.rows[b]
                pairs.append(dict(sheet=self.bp[page],panel=page,first=xa["locus"],word_1=xa["word"],
                   second=xb["locus"],word_2=xb["word"],n1=xa["n"],n2=xb["n"],
                   score_1=round(float(score[0,a]),12),score_2=round(float(score[0,b]),12),value=float(hit[0,k])))
        leaf={s:np.mean([v for p,v in bypage.items() if self.bp[p]==s],axis=0)
              for s in sorted(set(self.bp[p] for p in bypage))}
        total=np.mean(list(leaf.values()),axis=0)
        if not detail:return total,leaf
        return total,leaf,report,pairs,score[0]

def slow(rows,seq,y,no_exact=False):
    page=defaultdict(list)
    for k,r in enumerate(rows):page[r["page"]].append(k)
    scores=[]
    for i,row in enumerate(rows):
        keep=defaultdict(list)
        for p,units in page.items():
            if row["sheet"]==rows[units[0]]["sheet"]:continue
            counts=defaultdict(list)
            for j in units:
                a,b=seq[i],seq[j];s=0
                for m in (1,2,3):
                    sa={a[r:r+m] for r in range(len(a)+1-m)}
                    sb={b[r:r+m] for r in range(len(b)+1-m)}
                    den=len(sa)+len(sb)
                    if den:s+=2*len(sa&sb)/den/3
                if no_exact and a==b:s=0
                counts[y[j]].append(s)
            keep[rows[units[0]]["sheet"]].append(float(np.mean(counts[1])-np.mean(counts[0])))
        scores.append(float(np.mean([np.mean(t) for t in keep.values()])))
    scores=np.array(scores);by=defaultdict(list)
    for p,ii in page.items():
        vals=[]
        for i in ii:
            for j in ii:
                if y[i]==1 and y[j]==0:
                    v=scores[i]-scores[j];vals.append(1 if v>TOL else .5 if v>=-TOL else 0)
        by[rows[ii[0]]["sheet"]].append(float(np.mean(vals)))
    return float(np.mean([np.mean(t)for t in by.values()])),scores

def simulation(plan,category,rng):
    # Embedded symbols absent from the background. A strong positive control.
    pseudo=[]
    for k,unit in enumerate(plan.rows):
        panel=category=="panel"
        size=max(1 if category==0 else 3,unit["n"])
        a=[ALPHA[i] for i in rng.integers(len(ALPHA),size=size)]
        if panel or rng.random()<category:
            marker=("p"+unit["page"] if panel else ("A" if plan.y[k] else "B"))
            j=rng.integers(size-2)
            a[j:j+3]=[marker+str(i) for i in range(3)]
        pseudo.append(tuple(a))
    return pseudo
def perm_p(scores):
    return float((1+np.count_nonzero(scores[1:]>=scores[0]-TOL))/len(scores))
def calibrate(layouts,seed=SEED):
    stats=[];rng=np.random.default_rng(seed)
    for name,plan in layouts.items():
        y=plan.samples(rng,199)
        constant=[("x","b","c","y")]*len(plan.rows)
        z=plan.evaluate(y,similarity(constant))[0]
        assert np.all(z==.5) and perm_p(z)==1
        keyed=[("m",str(v),"U"+str(v),"W"+str(v),"n") for v in plan.y]
        assert plan.evaluate(y,similarity(keyed))[0][0]==1
        for category in (0,.25,.50,1,"panel"):
            results=[]
            for k in range(200):
                seq=simulation(plan,category,rng);y=plan.samples(rng,199)
                overall,leaf=plan.evaluate(y,similarity(seq))
                if k==0:
                    for a in (0,12):
                        it,_=slow(plan.rows,seq,y[a])
                        assert abs(it-overall[a])<TOL
                ok=all(v[0]>.5+TOL for v in leaf.values())
                results.append((float(overall[0]),perm_p(overall),ok))
            stats.append(dict(plan=name,signal=category,n=len(results),permutations=199,
               mean=round(float(np.mean([v[0] for v in results])),7),
               median=round(float(np.median([v[0] for v in results])),7),
               passing_p=sum(v[1]<=.05/3 for v in results),
               passing_p_all_sheets=sum(v[1]<=.05/3 and v[2] for v in results),
               eligible=len(plan.counts)>=3))
            print(stats[-1],flush=True)
    return stats

def two_class_proof():
    # A separate, new case with noninformative random flanks.
    rng=np.random.default_rng(SEED+1);rows=[];seq=[]
    for j in range(5):
        for k in range(16):
            y=int(k%2)
            rows.append(dict(locus=f"R{j}.{k}",page=f"P{j}",sheet=f"S{j}",first=y,n=5))
            seq.append((f"p{rng.integers(100000)}",str(y),"u"+str(y),"v"+str(y),f"s{rng.integers(100000)}"))
    plan=Layout(rows)
    a,b=plan.evaluate(plan.samples(rng,999),similarity(seq))
    assert a[0]==1 and perm_p(a)<=.01
    return dict(examples=len(rows),sheets=len(b),score=float(a[0]),p=perm_p(a),tests=999)

def fixed(path):
    q=json.loads(path.read_text())
    return {name:Layout(x["records"]) for name,x in sorted(q.items()) if x["testable"]}

def calibrate_all(path,out):
    plans=fixed(path)
    control=two_class_proof()
    stats=calibrate(plans)
    out.mkdir(parents=True)
    save(out/"power.csv",stats)
    dump(out/"controls.json",dict(numpy=np.__version__,positive=control,identical={"score":.5,"p":1.0},
         seed=SEED,plans_sha=hashlib.sha256(path.read_bytes()).hexdigest(),
         method_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--plans",type=Path,default=HERE/"plan/plans.json")
    a=p.parse_args();calibrate_all(a.plans,a.out)
