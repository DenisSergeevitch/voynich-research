"""All compatible Cartesian extensions, with cross-constraints applied exactly."""
from __future__ import annotations
import argparse,itertools
from collections import Counter,defaultdict
from math import prod
from pathlib import Path
from study import HOME,folder,dump,read,save,load_rows,fingerprint
from panel7 import ALPH,key,info,read_pool
from deletions import PANEL
from grid import render
from siena import books,block,IDS
from inventories import prepare
from oval_rule import terms,Index
from strong import all_b
from remainders import select,visible,NEW,ROMAN

CASES=("sheet","multi2","any2")
ALPHA=ALPH+NEW
def inputs(root,source):
    candidates=load_rows(root/"43-residus/keys.csv")
    kept=[r for r in candidates if r["inventory"]==source and r["scope"]in CASES]
    choices={(r["scope"],int(r["id"]),r["unit"]):r for r in load_rows(root/"43-residus/extensions.csv")
             if r["inventory"]==source}
    return kept,choices

def group(idx,sc,alpha):
    ws=select(idx,sc,set(alpha))
    solo={u:[w for w in ws if set(w)-set(ALPH)=={u}]for u in alpha[len(ALPH):]}
    rest=[w for w in ws if len(set(w)-set(ALPH))>=2]
    return ws,solo,rest

def get_domains(t,solo,ix,cache):
    domains={}
    for u,words in solo.items():
        shapes=tuple(sorted({terms(w,t,u)for w in words},key=lambda v:(-max(len(v[0]),len(v[-1])),-sum(map(len,v)),v)))
        if shapes not in cache:cache[shapes]=tuple(sorted(ix.intersect(shapes)))
        domains[u]=cache[shapes]
    return domains

def sweep(root,idx,source,pool):
    given,checks=inputs(root,source)
    subsets={sc:group(idx,sc,ALPHA)for sc in CASES}
    records=[];solutions=[];tallies=[];examples=[];fails=[]
    for rev in (0,1):
        ix=Index(w[::-1]if rev else w for w in pool)
        cache={}
        for r in given:
            if int(r["reverse"])!=rev:continue
            sc=r["scope"];n=int(r["id"]);t=key(r["example"])
            ws,solo,remaining=subsets[sc]
            domains=get_domains(t,solo,ix,cache)
            for u,values in domains.items():
                previous=checks[sc,n,u]
                assert int(previous["n"])==len(values)and int(previous["empty"])==int(""in values)
            record=dict(inventory=source,scope=sc,id=n,reverse=rev,example=r["example"],
                        proposed=prod(map(len,domains.values())),ok=0,no_extra_null=0,
                        literal=0,literal_nonempty=0)
            contradictions=Counter()
            for vs in itertools.product(*(domains[u]for u in NEW)):
                new=t|dict(zip(NEW,vs,strict=True))
                bad=next((w for w in remaining if render(w,new)not in ix.pool),None)
                if bad:
                    contradictions[bad]+=1
                    continue
                words=[info(w,new,rev)for w in ws]
                types=set(words)
                assert types<=pool and ""not in types
                rep=new["E"]==new["e"]*2 and new["R"]==new["e"]*3
                n0=sum(not v for v in new.values())
                letters=set("".join(new.values()))
                record["ok"]+=1
                record["no_extra_null"]+=int(all(vs))
                record["literal"]+=int(rep)
                record["literal_nonempty"]+=int(rep and bool(new["e"]))
                out=dict(inventory=source,scope=sc,id=n,reverse=rev,original=r["example"],extras=visible(vs),
                    table=visible(new.values()),sha256=fingerprint(words),n=len(types),nulls=n0,letters=len(letters),
                    roman=int(letters<=ROMAN),empty="".join(u for u,v in new.items()if not v),
                    ee=int(new["E"]==new["e"]*2),eee=int(new["R"]==new["e"]*3),
                    literal=int(rep),read_e=int(bool(new["e"])),extra_nonempty=int(all(vs)),
                    has_four=int("iiii"in types),has_five=int("iiiii"in types))
                solutions.append(out)
            assert sum(contradictions.values())+record["ok"]==record["proposed"]
            fails.extend(dict(inventory=source,scope=sc,id=n,first=w,n=count)for w,count in sorted(contradictions.items()))
            records.append(record)
        del ix
    for sc in CASES:
        ws,solo,rest=subsets[sc]
        chosen=[r for r in records if r["scope"]==sc]
        valid=[r for r in solutions if r["scope"]==sc]
        assert sum(r["ok"]for r in chosen)==len(valid)
        common=dict(inventory=source,scope=sc,forms=len(ws),positions=sum(len(idx[w])for w in ws),
             cross=len(rest),base=len(chosen),input=sum(r["proposed"]for r in chosen),kept=len(valid),
             distinct=len({r["sha256"]for r in valid}),base_kept=len({r["id"]for r in valid}),
             max_output=max((r["n"]for r in valid),default=0),min_nulls=min((r["nulls"] for r in valid),default=None),
             non_roman=sum(not r["roman"]for r in valid))
        for name in ("literal","ee","eee","read_e","extra_nonempty","has_four","has_five"):
            common[name]=sum(r[name]for r in valid)
        tallies.append(common)
        if valid:
            best=min(valid,key=lambda r:(-r["n"],r["nulls"],-r["letters"],r["reverse"],r["table"]))
            t=dict(zip(ALPHA,[v.replace("-","")for v in best["table"].split(".")],strict=True))
            for w in ws:
                r=idx[w][0]
                examples.append(dict(inventory=source,scope=sc,reverse=best["reverse"],values=best["table"],
                     group=w,eva=r["eva"],positions=len(idx[w]),first=r["locus"],slot=r["slot"],
                     prediction=info(w,t,best["reverse"])))
        print(common,flush=True)
    return dict(tables=solutions,cross=records,attempts=tallies,examples=examples,first=fails)

def run(tmp,out,root=HOME/"resultats",shared=None):
    old=read_pool(shared or prepare(tmp,root),root)
    enlarged=old|block(books(),IDS)
    idx=all_b();outputs=defaultdict(list)
    for name,pool in (("old",old),("new",enlarged)):
        for label,rows in sweep(root,idx,name,pool).items():
            outputs[label].extend(rows)
    folder(out)
    for name,rows in outputs.items():
        if rows:save(out/(name+".csv"),rows)
    dump(out/"sets.json",{sc:group(idx,sc,ALPHA)[0]for sc in CASES})
    return outputs
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
