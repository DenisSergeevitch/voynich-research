"""Enumerate local attainable subsets and prove conditional minimal conflicts."""
from __future__ import annotations
from collections import Counter, defaultdict
from pathlib import Path
import argparse, subprocess
from study import HOME,load_rows,save,dump,folder,compile_cpp,fingerprint
from regions import FIX,read_pool,block,books,IDS,key,info,series,prepare,export
from proofs import shortest

PAGES=("f106r","f108r")
KINDS=(0,8,16)

def questions(root):
    docs=load_rows(root/"60-regions/regions.csv")
    pos=load_rows(root/"60-regions/positions.csv")
    sets=[];marks=[]
    for pg in PAGES:
        rows=[r for r in docs if r["scope"]=="page"and r["region"]==pg and r["level"]=="sheet"and r["source"]=="plus"]
        assert len(rows)==2 and rows[0]["terms"]==rows[1]["terms"]and all(r["possible"]=="0" for r in rows)
        terms=sorted(set(rows[0]["terms"].split())-{FIX})
        a=[r for r in pos if r["page"]==pg and r["support"]and r["units"]in terms+[FIX]]
        assert len(a)==int(rows[0]["marks"])and {r["hand"]for r in a}=={"3"}
        assert {r["units"]for r in a}==set(terms+[FIX])
        sets.append(terms);marks.extend(a)
    return sets,marks

def solve(tmp,exe,src,queries,name):
    path=tmp/(name+"-panels.txt")
    with path.open("x")as f:
        for a in queries:print(len(a),*a,file=f)
    dest=tmp/(name+".csv");log=tmp/(name+"-log.csv")
    subprocess.run([exe,src,path,dest,log],check=True)
    return load_rows(dest),load_rows(log)

def subset(panel,mask):
    return [w for j,w in enumerate(panel)if mask>>j&1]

def assess(pool,panels,rows):
    masks=defaultdict(dict)
    for r in rows:
        j=int(r["panel"]);bits=int(r["silent"]);rev=int(r["reverse"])
        terms=panels[j];k=key(r["example"]);mask=int(r["hit"])
        assert sum(1<<i for i,c in enumerate(FIX)if not k[c])==bits
        assert info(FIX,k,rev)in pool
        assert mask==sum(1<<i for i,w in enumerate(terms)if info(w,k,rev)in pool)
        p=masks[j,bits,rev]
        assert mask not in p
        p[mask]=r["example"]
    summaries=[];obstructions=[];gaps=[];examples=[]
    for j,panel in enumerate(panels):
        whole=(1<<len(panel))-1
        for b in KINDS:
            d={rev:masks[j,b,rev]for rev in (0,1)}
            for rev,m in d.items():
                assert m and all(not any(a!=z and a&z==a for z in m)for a in m)
                for mask,k in sorted(m.items()):
                    row=key(k)
                    expr=[info(w,row,rev)for w in [FIX]+panel]
                    examples.append(dict(page=PAGES[j],silent=b,reverse=rev,values=k,mask=mask,
                        ok=mask.bit_count()+1,distinct=len(set(expr)),unknown=" ".join(subset(panel,whole^mask)),
                        matched=" ".join([FIX]+subset(panel,mask)),output=" ".join(expr)))
            by=sorted((rev,k,s)for rev,m in d.items()for k,s in m.items())
            conflicts=shortest([whole^m for rev,m,s in by])
            peak=max(m.bit_count()+1 for _,m,_ in by)
            assert not conflicts if peak==len(panel)+1 else conflicts
            summaries.append(dict(page=PAGES[j],silent=b,full=len(panel)+1,peak=peak,
                forward=len(d[0]),reverse=len(d[1]),minimum=conflicts[0].bit_count()+1 if conflicts else "",
                solutions=len(conflicts),short=" ".join([FIX]+subset(panel,conflicts[0]))if conflicts else ""))
            for m in conflicts:
                assert not any(m&k==m for _,k,_ in by)
                obstructions.append(dict(page=PAGES[j],silent=b,mask=m,size=m.bit_count()+1,
                               terms=" ".join([FIX]+subset(panel,m))))
                for ix,w in enumerate(panel):
                    if m>>ix&1:
                        t=m^(1<<ix)
                        rev,h,v=next((a,f,c)for a,f,c in by if (f&t)==t)
                        val=key(v)
                        assert info(w,val,rev)not in pool
                        gaps.append(dict(page=PAGES[j],silent=b,mask=m,excluded=w,reverse=rev,values=v,
                             output=info(w,val,rev),terms=" ".join([FIX]+subset(panel,t)),
                             attested=" ".join(info(a,val,rev)for a in [FIX]+subset(panel,t))))
    return summaries,obstructions,gaps,examples

def run(tmp,out,root=HOME/"resultats",shared=None):
    panels,positions=questions(root)
    exe=compile_cpp("maximal",tmp)
    path=shared or prepare(tmp,root)
    base=read_pool(path,root)
    sets={"old":base,"new":base|block(books(),IDS)}
    paths={"old":path,"new":export(tmp/"large.txt",sets["new"],series(root)[0])}
    catalog=defaultdict(list)
    for name,lex in sorted(sets.items()):
        print("Running",name,flush=True)
        rows,log=solve(tmp,exe,paths[name],panels,name)
        answer=assess(lex,panels,rows)
        for k,v in zip(("summary","minimal","dropping","maximal","counts"),(*answer,log),strict=True):
            catalog[k].extend(dict(inventory=name,**r)for r in v)
        for r in answer[0]:print(name,r,flush=True)
    out=folder(out)
    dump(out/"terms.json",{pg:[FIX]+panel for pg,panel in zip(PAGES,panels,strict=True)})
    save(out/"positions.csv",positions)
    for k,rows in catalog.items():save(out/(k+".csv"),rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
