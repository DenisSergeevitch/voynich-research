"""Sheet, page, line and contiguous tests with a qokchedy anchor in B."""
from __future__ import annotations
import argparse, subprocess
from pathlib import Path
from collections import defaultdict
from study import HOME,load_rows,dump,save,folder,compile_cpp,fingerprint
from budgets import data, SCOPE, CAP
from panel7 import FIX,key,info,read_pool, NINE
from inventories import prepare,export,series
from siena import books,block,IDS
from nine import prove,SEQUENCE
from witnesses import parse
from material import blocks
from itertools import chain

def role(r):
    return (r["locus"],int(r["slot"]))

def aligned(root):
    # Require a stable original rank, matching interruption indices, and a
    # matching reading in either Currier or the First Study Group as indicated
    # below by the local CD/FG files. Do not require intact raw originals.
    it={l.loc:l for l in chain(*blocks("ZL"))}
    extra={k:parse(k)for k in ("CD","FG")}
    rows=load_rows(root/"31-reperes/positions.csv")
    for r in rows:
        loc=r["locus"]
        labels=[k for k in extra if r[k]==r["eva"]and it[loc].breaks==extra[k][loc].breaks]
        r["support"]=" ".join(labels)
    return rows

def chosen(rows):
    allrows=[r for r in rows if r["nine"]=="1"and r["sheet"]in ("T2","T3")]
    nine=defaultdict(list)
    for r in allrows:
        if r["hand"]=="3":nine[r["sheet"],r["eva"]].append(r)
    assert len(nine)==18 and all(r["section"]=="S"for r in allrows)
    ex={role(max(v,key=lambda r:(r["eva"]in [r["CD"],r["FG"]],bool(r["GC"]),
             int(r["left_inside"])+int(r["right_inside"]),r["locus"])))for v in nine.values()}
    assert len(ex)==18
    return [dict(r,checked=int(role(r)in ex))for r in allrows]

def scenarios(rows,weights):
    questions=[];specs=[];cells=[]
    def add(name,level,vals):
        for j,pool in enumerate(SCOPE):
            for label in ("ZL_IT","plus"):
                sub=[r for r in vals if weights[r["units"]][j] and (label=="ZL_IT" or r["support"])]
                req=tuple(sorted({r["units"]for r in sub}))
                idx=""
                if FIX in req:
                    if req not in questions:questions.append(req)
                    idx=questions.index(req)
                specs.append(dict(scope=level,region=name,level=pool,source=label,query=idx,
                         marks=len(sub),types=len(req),terms=" ".join(req)))
    anchors=[r for r in rows if r["units"]==FIX]
    points={role(r):r for r in rows if r["units"]in weights}
    for field in ("page","sheet","locus"):
        for w in sorted({r[field]for r in anchors}):
            on=[r for r in points.values()if r[field]==w]
            add(w,field,on)
            if field=="locus":
                for h in (r for r in on if r["units"]==FIX):
                    loc,j=role(h)
                    for k in (-1,1):
                        ix=j;adjacent=[h]
                        while True:
                            now=points.get((loc,ix+k))
                            if now is None or now["right_inside"if k<0 else "left_inside"]!="1":break
                            adjacent.append(now)
                            ix+=k
                        if k<0:start=adjacent[:0:-1]
                        else:full=start+adjacent
                    if len(full)>1:
                        lo,hi=role(full[0])[1],role(full[-1])[1]
                        assert len(full)==hi-lo+1
                        add(loc+"#"+str(lo)+"-"+str(hi),"adjacent",full)
    q=tuple(sorted(NINE))
    assert set(q)==set(SEQUENCE)
    if q not in questions:questions.append(q)
    for i,terms in enumerate(questions):
        cells.append(dict(query=i,n=len(terms),terms=" ".join(terms)))
    return specs,questions,cells,questions.index(q)

def resolve(tmp,exe,path,asks,name):
    raw=tmp/(name+".txt")
    with raw.open("x") as f:
        print(len(asks),file=f)
        for s in asks:print(len(s),*s,file=f)
    found=tmp/(name+".csv")
    log=tmp/(name+"-log.csv")
    subprocess.run([exe,path,raw,found,log],check=True)
    return load_rows(found),load_rows(log)

def sensitivity(root,items,rows):
    focus=[r for r in rows if r["units"]=="okeody"and role(r)!=("f55v.2",5)]
    assert len(focus)==9 and len({r["sheet"]for r in focus})==7
    metrics=[]
    for p in load_rows(root/"57-frequences/tables.csv"):
        j=SCOPE.index(p["scope"])
        for mode,loss in ([("drop_case",1),("redo_min10",10)]if j==0 else [("drop_case",1)]):
            miss=int(p["lost"])-loss*int("okeody"in p["missing"].split())
            metrics.append(dict(inventory=p["inventory"],scope=p["scope"],variant=mode,
                    reverse=p["reverse"],values=p["values"],roman=p["roman"],types=int(p["types"])-int(loss==10),
                    marks=int(p["positions"])-loss,misses=miss,other_keys_lower=CAP[j]+1-loss))
    return metrics,focus

def run(tmp,out,root=HOME/"resultats",shared=None):
    rows=aligned(root)
    items=data()
    sel=chosen(rows)
    specs,queries,cells,nine=scenarios(rows,items)
    print("Total",len(queries),"questions",flush=True)
    exe=compile_cpp("regions",tmp)
    path=shared or prepare(tmp,root)
    base=read_pool(path,root)
    sets={"old":base,"new":base|block(books(),IDS)}
    assert len(sets["new"])==890348
    paths={"old":path,"new":export(tmp/"large.txt",sets["new"],series(root)[0])}
    outcomes=[];logs=[];checks=[];predictions=[];areas=[]
    for name,pool in sets.items():
        alt=prove(pool)
        checks.extend(dict(inventory=name,**a)for a in alt)
        answers,log=resolve(tmp,exe,paths[name],queries,name)
        logs.extend(dict(inventory=name,**r)for r in log)
        decisions={}
        for r in answers:
            q=int(r["query"]);rev=int(r["reverse"]);shown=r["witness"]
            assert (q,rev)not in decisions
            decisions[q,rev]=int(bool(shown))
            if q==nine:assert bool(shown)==bool(alt[rev]["n"])
            if shown:
                table=key(shown)
                assert all(table.values())
                for term in queries[q]:
                    word=info(term,table,rev)
                    assert word in pool
                    predictions.append(dict(inventory=name,query=q,reverse=rev,values=shown,units=term,output=word))
            outcomes.append(dict(inventory=name,**r))
        assert len(decisions)==2*len(queries)
        for d in specs:
            q=d["query"];fwd=rev=ok=""
            if q!="":
                fwd,rev=decisions[q,0],decisions[q,1]
                ok=int(bool(fwd or rev))
            areas.append(dict(inventory=name,**d,forward=fwd,reverse=rev,possible=ok))
        print(name,"nine",alt,"impossible questions",sum(not any(decisions[q,v]for v in [0,1])for q in range(len(queries))),flush=True)
    adjusted,focus=sensitivity(root,items,rows)
    out=folder(out)
    for nm,rs in (("regions",areas),("positions",[r for r in rows if r["units"]in items]),
                ("cuts",logs),("witnesses",outcomes),("predictions",predictions),("proof",checks),
                ("questions",cells),("nine",sel),("sensitivity",adjusted),("others",focus)):
        save(out/(nm+".csv"),rs)
    dump(out/"register.json",dict(nine=nine,register_sha256=fingerprint(rows),n=len(cells),
                   order=list(SEQUENCE),anchor=FIX,lexicons={k:len(v) for k,v in sets.items()}))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
