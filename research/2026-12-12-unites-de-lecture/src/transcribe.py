"""Cross-read graphic systems. Inputs are editorial readings, never plain language."""
from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass,replace
from collections import Counter,defaultdict
from itertools import chain
from pathlib import Path
import argparse,random,re
import numpy as np
from study import HOME,EXTERNAL,load_rows,read,save,dump,folder,fingerprint
from material import blocks,clean
from witnesses import parse,trace,MAP
from corpus import printable
from line_rank import columns,matrix,certificate

# Historical digraphs represented by private, non-ASCII internal IDs.
FSG={"HZ":"α","DZ":"β","PZ":"γ","FZ":"δ"}
BACK={v:k for k,v in FSG.items()}
REGIMES=("CD","FG-single","FG","GC")
TARGETS=("eva","units")
SEED=289440
FOCUS={"q":"q","ee":"E","ii":"I","ch":"C","sh":"S","e":"e"}

@dataclass(frozen=True)
class Event:
    locus:str
    slot:int
    sheet:str
    group:str
    hand:str
    src:str
    dest:str
    strict:int
    archived:int
    adjacent:int

def segment(word,tr):
    if tr=="FG":
        for k,v in FSG.items():word=word.replace(k,v)
    return word

def readable(x,tr):
    return "".join(BACK.get(s,s) for s in x) if tr=="FG" else x

def projected(s,k):
    return printable(s,"ZL") if k=="units" else s

def target(r,t):
    return r.dest if t=="units" else printable(r.dest,"ZL")


def aligned(tr,a,b,it,aux,archive,doubts):
    record=Counter();datasets=defaultdict(list)
    for kind,part in (("fit",a),("test",b)):
        for l in part:
            record[kind+"_lines"]+=1
            v=it.get(l.loc);o=aux.get(l.loc)
            if not v or not o or (tr!="GC" and o.cat!="P0"):continue
            record[kind+"_covered"]+=1
            frame=o.words if tr=="GC" else o.slots
            if len(l.words)!=len(v.words) or len(frame)!=len(l.words):continue
            record[kind+"_same_n"]+=1
            if v.breaks!=l.breaks or o.breaks!=l.breaks:continue
            record[kind+"_frame"]+=1
            strict=int(clean(l) and clean(v) and l.words==v.words and (tr!="GC" or clean(o)))
            for j,(x,y,z) in enumerate(zip(l.words,v.words,frame,strict=True)):
                record[kind+"_positions"]+=1
                if not z or not re.fullmatch("[a-zA-Z0-9]+",z):continue
                record[kind+"_source"]+=1
                uncertain=kind=="test" and (l.loc,j+1) in doubts
                if not (uncertain or (x and x==y)):continue
                other=(o.loc in archive) if tr!="GC" else False
                # To localize uncertain slots do not require the target itself to be readable.
                anchor=int(any(0<=k<len(l.words) and max(j,k) not in l.breaks and
                   l.words[k] and l.words[k]==v.words[k] for k in (j-1,j+1)))
                r=Event(l.loc,j+1,l.sheet,l.group,l.hand,segment(z,tr),y or "",strict,int(other),anchor)
                datasets["uncertain" if uncertain else kind].append(r)
                record[kind+("_doubts" if uncertain else "_agreed")]+=1
    return datasets,record

def population(reg):
    a,b=blocks("ZL")
    it={l.loc:l for l in chain(*blocks("IT"))}
    gc={l.loc:l for l in chain(*blocks("GC"))}
    old={n:parse(n) for n in MAP}
    archived={n:trace(n,o)[0] for n,o in old.items()}
    doubts={(r["locus"],int(r["slot"])):r for r in load_rows(reg/"readings.csv") if r["layout"]=="P0"}
    test_sheets=set(l.sheet for l in b)
    pending={k:r for k,r in doubts.items() if r["sheet"] in test_sheets}
    data={};counts={}
    for tr in REGIMES:
        key=tr.split("-")[0]
        ref=old[key] if key in old else gc
        data[tr],counts[tr]=aligned(tr,a,b,it,ref,archived.get(key,{}),pending)
        assert set(v.sheet for v in data[tr]["fit"]).isdisjoint(v.sheet for v in data[tr]["test"])
    return data,counts,pending

def modal(z):
    return min(z,key=lambda x:(-z[x],x))

def fit_widths(signs,lens):
    # Collapse rows by multiset. The second score favors short residuals on outliers.
    alpha=columns(signs)
    x=matrix(signs,alpha)
    seen=defaultdict(Counter)
    for a,y in zip(x,lens,strict=True):seen[a][y]+=1
    best_possible=sum(max(v.values()) for v in seen.values())
    sets=list(seen)
    m=np.array(sets,dtype=np.int32)
    choices=np.arange(4,dtype=np.int32)
    high=3*max(map(len,signs))
    cost=np.zeros((len(m),high+1),dtype=np.int64)
    vals=np.arange(high+1)
    primary=1+sum(a+3*len(b) for a,b in zip(lens,signs,strict=True))
    for i,row in enumerate(sets):
        for y,w in seen[row].items():
            cost[i,:]+=w*((vals==y)*primary-np.abs(vals-y))
    cover=[np.flatnonzero(m[:,j])for j in range(len(alpha))]
    rng=random.Random(919012)
    order=list(range(len(alpha)))
    starts=[]
    for run in range(20):
        if run<4:widths=np.full(len(alpha),[1,2,0,3][run],dtype=np.int32)
        else:widths=np.array(rng.choices((0,1,2,3),weights=(1,5,3,1),k=len(alpha)),dtype=np.int32)
        pred=m@widths
        for sweep in range(90):
            any_change=False
            rng.shuffle(order)
            for j in order:
                ii=cover[j]
                v=pred[ii,None]+m[ii,j,None]*(choices-widths[j])
                scores=cost[ii[:,None],v].sum(axis=0)
                winner=int(np.argmax(scores))
                if scores[winner]>scores[widths[j]]:
                    pred[ii]+=m[ii,j]*(winner-widths[j])
                    widths[j]=winner;any_change=True
            if not any_change:break
        hits=sum(seen[row][int(b)] for row,b in zip(sets,pred,strict=True))
        starts.append(dict(hits=hits,cost=int(cost[np.arange(len(m)),pred].sum()),values=list(map(int,widths))))
    top=max(range(len(starts)),key=lambda j:starts[j]["cost"])
    key=dict(zip(alpha,starts[top]["values"],strict=True))
    retained=[w for w,n in zip(signs,lens,strict=True) if sum(key[u] for u in w)==n]
    assert len(retained)==starts[top]["hits"]
    basis,null=certificate(matrix(retained,alpha),len(alpha))
    fixed={a for i,a in enumerate(alpha) if not any(v[i] for v in null)}
    return key,fixed,dict(n=len(signs),types=len(alpha),multisets=len(sets),max_hits=best_possible,
                          fits=len(retained),rank=len(basis),alphabet=alpha,best=top,starts=starts)

def scramble(out):
    rng=random.Random(SEED)
    pools=defaultdict(list)
    for v in out:pools[len(v)].append(v)
    for n in sorted(pools):rng.shuffle(pools[n])
    return [pools[len(v)].pop() for v in out]

def assign(signs,outputs,lengths,fixed):
    table=defaultdict(Counter)
    for s,v in zip(signs,outputs,strict=True):
        if sum(lengths[a] for a in s)!=len(v):continue
        i=0
        for u in s:
            n=lengths[u]
            table[u][v[i:i+n]]+=1;i+=n
    key={u:modal(ct) for u,ct in table.items() if u in fixed}
    return key,table

def predict(s,key):
    return "".join(key.get(u,"?") for u in s)

def train(samples,tr,t):
    signs=[r.src for r in samples]
    y=[target(r,t) for r in samples]
    size,fixed,meta=fit_widths(signs,[len(w) for w in y])
    value,counts=assign(signs,y,size,fixed)
    shuffled,_=assign(signs,scramble(y),size,fixed)
    groups=defaultdict(Counter)
    for u,v in zip(signs,y,strict=True):groups[u][v]+=1
    memory={u:modal(ct) for u,ct in groups.items()}
    return size,value,counts,shuffled,memory,meta

def audit(rows,method,tr,t):
    size,values,counts,shuf,mem,meta=method
    gold_counts=Counter();correct=Counter();details=[]
    blocks=defaultdict(Counter)
    for u in rows["test"]:
        expected=printable(u.dest,"ZL")
        a=projected(predict(u.src,values),t)
        b=projected(predict(u.src,shuf),t)
        g=projected(mem.get(u.src,"?"),t)
        unseen=u.src not in mem
        wrong=sum(size.get(s,-100) for s in u.src)!=len(target(u,t))
        for label,flag in [("all",True),("unseen",unseen),("strict",u.strict),("archived",u.archived),
                           ("strict_archive",u.strict and u.archived),("known",not unseen),
                           ("Currier-"+u.group,True),*[(k,s in u.dest) for k,s in FOCUS.items()]]:
            if flag:
                ctr=blocks[label]
                ctr.update(dict(n=1,exact=int(a==expected),shuffled=int(b==expected),memory=int(g==expected),
                         unknown=int("?" in a),length=int(not wrong),seen=int(not unseen)))
        for symbol in u.src:
            gold_counts[symbol]+=1
            correct[symbol]+=int(a==expected)
        details.append(dict(source=tr,target=t,locus=u.locus,slot=u.slot,sheet=u.sheet,raw=readable(u.src,tr),
                      held=expected,guess=a,exact=int(a==expected),shuffled=int(b==expected),
                      memory=int(g==expected),novel=int(unseen),right_length=int(not wrong),
                      archived=u.archived,strict=u.strict))
    table=[]
    for symbol,width in sorted(size.items()):
        raw=readable(symbol,tr)
        ref=MAP.get(tr.split("-")[0],{}).get(raw,None)
        ct=counts[symbol]
        v=values.get(symbol,"?")
        rendered=projected(v,t)
        table.append(dict(source=tr,target=t,input=raw,size=width,assigned=int(symbol in values),
                      value=v,eva=rendered,reference=ref or "",matches=int(ref==rendered) if ref else "",
                      support=sum(ct.values()),votes=ct[v] if v!="?" else 0,
                      runner_up=" ".join(f"{k}:{n}" for k,n in sorted(ct.items(),key=lambda z:(-z[1],z[0]))[:5]),
                      test_positions=gold_counts[symbol],whole_group_right=correct[symbol]))
    return [dict(source=tr,target=t,subset=k,**v)for k,v in sorted(blocks.items())],details,table

def test_doubts(data,values,uncertain):
    votes=defaultdict(dict)
    for tr in ("CD","FG","GC"):
        key=values[tr+"-eva"]
        for u in data[tr]["uncertain"]:
            v=predict(u.src,key)
            votes[u.locus,u.slot][tr]=dict(guess=v,raw=readable(u.src,tr),archive=u.archived,
                  IT=printable(u.dest,"ZL"),adjacent=u.adjacent)
    conditions=Counter()
    out=[]
    for site,old in uncertain.items():
        t=votes[site]
        u={k:v["guess"] for k,v in t.items() if v["guess"] and "?" not in v["guess"]}
        match={v["IT"] for v in t.values() if v["adjacent"] and v["IT"]}
        assert len(match)<=1
        it=next(iter(match),"")
        r={k:old[k] for k in ("locus","slot","group","hand","sheet","ZL_word","rendered","model_score")}
        for tr in ("CD","FG","GC"):
            r[tr+"_source"]=t.get(tr,{}).get("raw","")
            r[tr+"_guess"]=t.get(tr,{}).get("guess","")
        r["archive_two"]=int(all(t.get(k,{}).get("archive",0) for k in ("CD","FG")))
        r["all_three"]=int(len(u)==3)
        r["consensus"]=next(iter(u.values())) if len(u)==3 and len(set(u.values()))==1 else ""
        r["IT_neighbor"]=it
        out.append(r)
    summary=[]
    for key in ["CD_guess","FG_guess","GC_guess","all_three","consensus"]:
        available=[x for x in out if x[key] and "?" not in str(x[key])]
        comparable=[x for x in available if x["IT_neighbor"]]
        summary.append(dict(source=key,population=len(out),available=len(available),it=len(comparable),
               matches="" if key=="all_three" else sum(x[key]==x["IT_neighbor"] for x in comparable),
               previous=sum(x["rendered"]==x["IT_neighbor"] for x in comparable)))
    return out,summary

def run(destination,reg=HOME/"resultats/01-releves"):
    data,counts,pending=population(reg)
    keys={};summaries=[];results=[];tables=[];fit={}
    for tr in REGIMES:
        for t in TARGETS:
            d=data[tr]
            method=train(d["fit"],tr,t)
            keys[tr+"-"+t]=method[1]
            fit[tr+"-"+t]=method[-1]
            items,res,table=audit(d,method,tr,t)
            summaries.extend(items);results.extend(res);tables.extend(table)
            print(tr,t,next(x for x in items if x["subset"]=="all"),flush=True)
    out=folder(destination)
    raw,tests=test_doubts(data,keys,pending)
    dump(out/"fit.json",fit);dump(out/"coverage.json",counts)
    save(out/"scores.csv",summaries);save(out/"groups.csv",results);save(out/"symbols.csv",tables)
    save(out/"uncertain.csv",raw);save(out/"compare.csv",tests)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.out)
