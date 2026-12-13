"""Rebuild e contrasts on masked, generated and alternative readings."""
from __future__ import annotations
from collections import Counter,defaultdict
from dataclasses import replace
from itertools import chain
from pathlib import Path
import argparse,json
import numpy as np
from study import HOME,REPO,save,dump,folder,fingerprint,load_rows
from corpus import Line,to_units,printable,read_pin,PREVIOUS
from material import blocks
from simulate import generator_module,masked_template,learn_training,generate
from transcribe import predict,segment
from witnesses import parse
from single_e import registry,strata,matrix,score,cases

def consensus(group):
    it={l.loc:l for l in chain(*blocks("IT"))}
    def trim(seq):
        for l in seq:
            if l.group!=group:continue
            v=it.get(l.loc)
            if not v or v.breaks!=l.breaks or len(v.words)!=len(l.words):continue
            yield replace(l,words=tuple(x if x==y else None for x,y in zip(l.words,v.words,strict=True)))
    return tuple(list(trim(part))for part in blocks("ZL"))

def alternative(root,tr,group="B"):
    if tr in ("ZL","IT"):return tuple([l for l in seq if l.group==group]for seq in blocks(tr))
    table={r["input"]:r["eva"]for r in load_rows(root/"11-restitution/symbols.csv")
       if r["source"]==tr and r["target"]=="eva" and r["assigned"]=="1"}
    db={l.loc:l for l in chain(*blocks("GC"))}if tr=="GC"else parse(tr)
    def translated(part):
        for l in part:
            if l.group!=group:continue
            v=db.get(l.loc)
            if not v or (tr!="GC"and v.cat!="P0"):continue
            fields=v.words if tr=="GC"else v.slots
            if v.breaks!=l.breaks or len(l.words)!=len(fields):continue
            words=tuple(to_units(predict(segment(w,tr),table),"ZL")if w else None for w in fields)
            yield replace(l,words=words)
    return tuple(list(translated(part))for part in blocks("ZL"))

def inventory(parts):
    idx=defaultdict(list)
    for l in chain(*parts):
        for t in l.words:
            if t:idx[t].append(dict(sheet=l.sheet))
    return idx

def build(parts,table):
    out=[]
    for part,lines in zip(("fit","test"),parts,strict=True):
        for i,l in enumerate(lines):
            width=len(l.words)
            for j,w in enumerate(l.words):
                if w not in table:continue
                stem,variants,other=table[w]
                def neighbor(off):
                    dest=j+off
                    if not all(l.pair(k)for k in range(min(j,dest),max(j,dest))):return ""
                    return l.words[dest]
                p=neighbor(-1);n=neighbor(1);p2=neighbor(-2);n2=neighbor(2)
                after=(l.words[j+1]if j+1<width and j+1 in l.breaks else "")or ""
                between=""
                if j==width-1 and i+1<len(lines):
                    nxt=lines[i+1]
                    if nxt.page==l.page and nxt.role=="L"and nxt.words and nxt.hand==l.hand:
                        # Require consecutive numeric IVTFF labels, to avoid jumping over omitted lines.
                        prev=l.loc.split(".")[-1];post=nxt.loc.split(".")[-1]
                        if prev.isdigit()and post.isdigit()and int(post)==int(prev)+1:
                            between=nxt.words[0]or ""
                place="alone"if width==1 else "initial"if j==0 else "final"if j==width-1 else "internal"
                row=dict(locus=l.loc,page=l.page,sheet=l.sheet,section=l.section,hand=l.hand,
                   part=part,slot=j+1,width=width,half=int(2*j>=width),place=place,
                   units=w,eva=printable(w,"ZL"),stem=stem,variants=variants,outside=other,
                   added=int(w!=stem),boundary=int(w.startswith("e")or w.endswith("e")),
                   isolated=int(not any(x in table and table[x][2]==other for x in (p,n))),prev=p,post=n,
                   before2=p2,after2=n2,drawing=after,line=between,role=l.role)
                out.append(row)
    return out

def compare(a,b):
    assert len(a)==len(b)
    for x,y in zip(a,b,strict=True):
        assert all(y[k]==v for k,v in x.items())

def only_groups(g,key=None,keep=lambda r:True):
    by=defaultdict(list)
    for k,rows in g.items():
        for r in rows:
            if keep(r):by[k+((key(r),)if key else ())].append(r)
    return {k:v for k,v in sorted(by.items())if len({r["added"]for r in v})==2}

def prefix(w):return w[1:]if w.startswith("qo")else w
def isq(w):return w.startswith("q")
def family(w):return w.startswith(("qo","o"))

def mean(g,fn):
    by=defaultdict(list)
    for k,t in g.items():
        cols=[[float(fn(r))for r in t if r["added"]==a]for a in (0,1)]
        by[k[0]].append(sum(cols[1])/len(cols[1])-sum(cols[0])/len(cols[0]))
    if not by:return None
    return sum(sum(v)/len(v)for v in by.values())/len(by)

def contrast(g):
    n=sum(map(len,g.values()))
    ss=len({k[0]for k in g})
    h=only_groups(g,keep=lambda r:family(r["post"]))
    halves=only_groups(g,lambda r:r["half"])
    return dict(n=n,strata=len(g),sheets=ss,stat=float(score(matrix(g,"primary"))[0])if ss>=2 else None,
           q=mean(g,lambda r:isq(r["post"])),frame=mean(g,lambda r:family(r["post"])),
           qo_n=sum(map(len,h.values())),qo_sheets=len({k[0]for k in h}),
           prefix=mean(h,lambda r:isq(r["post"])),
           half_n=sum(map(len,halves.values())),half=mean(halves,lambda r:isq(r["post"])),
           left=mean(g,lambda r:isq(r["prev"])))

def anchored(arr):
    return {k:v for k,v in strata(arr,"primary").items()if all(not r["boundary"]for r in v)}

def simulations(parts,settings,gen,seed):
    tr,te=parts
    res,marks=learn_training(tr,settings["reserve"])
    return tuple(generate(gen,masked_template(side),res,marks,settings,seed+1000+off)
                     for off,side in ((0,tr),(100,te)))

def project(source,mask):
    def block(seq,target):
        data={l.loc:l for l in seq}
        for l in target:
            x=data[l.loc]
            assert x.sheet==l.sheet and x.breaks==l.breaks
            yield replace(l,words=tuple(t if w else None for t,w in zip(x.words,l.words,strict=True)))
    return tuple(list(block(a,b))for a,b in zip(source,mask,strict=True))

def timm():
    raw=read_pin(REPO/"voynich_phase6/data/timm_generated_text.txt").decode()
    lines=[row.split()for row in raw.splitlines()if row.strip() and not row.startswith("#")]
    assert len(lines)==1200
    out=[[],[]]
    for i,t in enumerate(lines):
        page=i//29
        sh=page//4
        l=Line("t"+str(page)+"."+str(i+1),"t"+str(sh),"t"+str(page),"B","-","-","L",
               i%29==0,tuple(to_units(w,"ZL")for w in t))
        out[int(sh%3==0)].append(l)
    return tuple(out)

def records(parts,fixed,source):
    idx=inventory(parts)
    sign=fingerprint([[l.loc,l.words]for l in chain(*parts)])
    for label,tab in (("own",registry(idx)),("fixed",fixed)):
        arr=build(parts,tab)
        for what in ("primary","outside"):
            g=strata(arr,what)
            row=contrast(g)
            yield dict(source=source,registry=label,scope=what,positions=sum(map(len,idx.values())),
                       words=len(idx),variants=len(tab),sha256=sign,**row)

def summarize(arr,sim):
    answer=[]
    for r in arr:
        if r["source"]!="B":continue
        for m in ("n","sheets","stat","q","frame","qo_n","prefix","half","left"):
            t=[x[m]for x in sim if x["registry"]==r["registry"]and x["scope"]==r["scope"]and x[m]is not None]
            answer.append(dict(registry=r["registry"],scope=r["scope"],metric=m,real=r[m],n=len(t),
                    at_least=sum(u>=r[m]-1e-12 for u in t),low=min(t),q025=float(np.quantile(t,.025)),
                    median=float(np.median(t)),q975=float(np.quantile(t,.975)),high=max(t)))
    return answer

def run(dest,root=HOME/"resultats"):
    base=consensus("B");fixed=registry(inventory(base))
    arr=build(base,fixed)
    compare(cases(),arr)
    fit=alternative(root,"ZL")
    sim=[];data=[]
    for k,parts in [("B",base),("A",consensus("A")),("Timm",timm())]+[
          (tr,alternative(root,tr))for tr in ("ZL","IT","GC","CD","FG")]:
        data.extend(records(parts,fixed,k))
    gen=generator_module()
    settings=json.loads(read_pin(PREVIOUS/"REGLAGES6_A.json"))
    for seed in range(1312700,1312800):
        parts=project(simulations(fit,settings,gen,seed),base)
        sim.extend(records(parts,fixed,seed))
        if seed%20==0:print("copy",seed,flush=True)
    assert all(r["positions"]==10732 for r in sim)
    out=folder(dest)
    save(out/"readings.csv",data)
    save(out/"copy.csv",sim)
    save(out/"positions.csv",arr)
    report=summarize(data,sim)
    save(out/"envelope.csv",report)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
