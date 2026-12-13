"""Transfer seven signs, with one silent value or a single compound in both orders."""
from __future__ import annotations
from pathlib import Path
from collections import Counter,defaultdict
import argparse,re,subprocess
from study import HOME,folder,save,dump,load_rows,compile_cpp
from local_proof import FIX,read_pool,prepare,block,books,IDS,info,series,export,PAGES,questions
from competing import positions
from budgets import data

EXPECT=set("Cdy Co Coky Vd Vdy Vo Vody Vokey Vy dVdy okCd okCo okVy okedy qody qokVdy qokVy qokedy qokey yVdy yVy".split())
def merge(w,model):
    # leftmost nonoverlapping match, once. Only the compound model needs
    # priority when CeC or eCe occur outside the two training pages.
    return re.sub("Ce|eC","V",w)if model==2 else w

def collections(root):
    local,locations=questions(root)
    common=set().union([FIX],*local)
    assert {merge(w,2)for w in common}==EXPECT
    assert len(common)==22
    assert all("CeC"not in w and "eCe"not in w for w in common)
    _,pos=positions(root)
    part=[r for r in pos if len(r["units"])>1]
    group=data()
    study={"two_pages":Counter(r["units"]for r in locations),
           "full_pages":Counter(r["units"]for r in part if r["page"]in PAGES),
           "other_B":Counter(r["units"]for r in part if r["group"]=="B"and r["page"]not in PAGES),
           "other_B_repeated":Counter(r["units"]for r in part if r["group"]=="B"and r["page"]not in PAGES and group[r["units"]][1]),
           "other_B_new":Counter(r["units"]for r in part if r["group"]=="B"and r["page"]not in PAGES and r["units"]not in common),
           "A":Counter(r["units"]for r in part if r["group"]=="A")}
    assert sum(study["two_pages"].values())==58 and set(study["two_pages"])==common
    return study

def parse(s):
    v=dict(zip(FIX+"V",(z.replace("-","")for z in s.split(".")),strict=True))
    return v

def run(tmp,out,root=HOME/"resultats",shared=None):
    datasets=collections(root)
    path=shared or prepare(tmp,root)
    base=read_pool(path,root)
    pools={"old":base,"new":base|block(books(),IDS)}
    paths={"old":path,"new":export(tmp/"large.txt",pools["new"],series(root)[0])}
    exe=compile_cpp("joint",tmp)
    total=[];profile=[];summary=[];candidates=[]
    terms=sorted(set().union(*datasets.values()))
    for tag,pool in pools.items():
        dest=tmp/(tag+".csv")
        subprocess.run([exe,paths[tag],dest],check=True)
        rows=load_rows(dest)
        assert len(set((r["model"],r["reverse"],r["values"])for r in rows))==len(rows)
        models=Counter()
        for n,a in enumerate(rows,1):
            kind=int(a["model"]);rev=int(a["reverse"])
            models[kind,rev]+=1
            tab=parse(a["values"])
            assert {k for k,v in tab.items()if not v}==({"C"},{"e"},set())[kind]
            if kind!=2:assert tab["V"]==tab["C"]+tab["e"]
            values={w:info(merge(w,kind),tab,rev)for w in terms}
            assert all(values[w] in pool for w in datasets["two_pages"])
            candidates.append(dict(inventory=tag,id=n,**a,letters="".join(sorted(set("".join(tab.values())))),
                   classical=int(tab["V"]==tab["C"]+tab["e"]==tab["e"]+tab["C"]),
                   fixed="|".join(values[w]for w in "okedy qokCedy Cedy qokedy".split())))
            for scope,words in datasets.items():
                ct=Counter()
                for w,f in words.items():ct[values[w]]+=f
                summary.append(dict(inventory=tag,id=n,model=kind,reverse=rev,scope=scope,
                        types=len(words),n=words.total(),distinct=len(ct),top=max(ct.values()),
                        misses=sum(values[w]not in pool for w in words),
                        lost=sum(v for w,v in words.items()if values[w]not in pool),empty=ct[""]))
            if len(rows)<3000:
                for w in terms:
                    profile.append(dict(inventory=tag,id=n,units=w,as_read=merge(w,kind),output=values[w],
                                   known=int(values[w]in pool),**{k:v[w]for k,v in datasets.items()}))
        for m in range(3):
            for r in range(2):
                total.append(dict(inventory=tag,model=m,reverse=r,n=models[m,r]))
        print(tag,models,len(rows),flush=True)
    out=folder(out)
    save(out/"counts.csv",total)
    for p,t in (("predictions",profile),("keys",candidates),("summary",summary)):
        save(out/(p+".csv"),t,columns=list(t[0])if t else ["inventory","id"])
    dump(out/"sets.json",{k:dict(sorted(g.items()))for k,g in datasets.items()})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
