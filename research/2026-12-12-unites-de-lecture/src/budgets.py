"""Count unmatched positions under fixed nonempty substitution with arbitrary gaps."""
from __future__ import annotations
import argparse,subprocess
from collections import Counter
from pathlib import Path
from study import HOME,compile_cpp,dump,save,folder,fingerprint,load_rows
from strong import all_b
from panel7 import ALPH,TEST,FIX,read_pool,key,info
from inventories import prepare,export,series
from siena import books,block,IDS
from corpus import printable

SCOPE=("frequent","sheet","all")
CAP=(48,145,169)
FILTERS=("any","nonroman","different_values","different_words","both")
def data():
    idx=all_b()
    result={}
    for w,r in sorted(idx.items(),key=lambda kv:(-len(kv[1]),kv[0])):
        if len(w)==1 or not set(w)<=set(ALPH):continue
        on=len({p["sheet"] for p in r})>=2
        result[w]=(len(r) if len(r)>=10 else 0,len(r)if on else 0,len(r))
    assert {w for w,c in result.items()if c[0]}=={FIX,*TEST}
    assert all(n<=m<=k for n,m,k in result.values())
    assert [sum(z)for z in zip(*result.values())]==[1126,1323,1412]
    assert [sum(bool(n)for n in z)for z in zip(*result.values())]==[28,85,170]
    return result

def launch(tmp,exe,source,items,caps,inventory):
    param=tmp/(inventory+".txt")
    with param.open("x") as f:
        print(*caps,file=f)
        for w,c in items.items():print(w,*c,file=f)
    path=tmp/(inventory+"-tables.csv")
    hist=tmp/(inventory+"-stages.csv")
    print("Search",inventory,caps,flush=True)
    subprocess.run([exe,source,param,path,hist],check=True)
    counts=load_rows(hist)
    print("Counts",counts,flush=True)
    return load_rows(path),counts

def assess(example,rev,items,sets):
    t=key(example)
    assert all(t.values())
    letter_set="".join(sorted(set("".join(t.values()))))
    predictions={w:info(w,t,rev) for w in items}
    different=len(set(t.values()))
    roman=int(set(letter_set)<=set("iuxlcdm")) # normalisation V -> u
    out=[]
    for inv,pool in sets.items():
        for j,scope in enumerate(SCOPE):
            use=[w for w,c in items.items()if c[j]]
            miss=[w for w in use if predictions[w]not in pool]
            bad={predictions[w]for w in miss}
            pos=Counter()
            for w in use:pos[predictions[w]]+=items[w][j]
            lost=sum(items[w][j]for w in miss)
            out.append(dict(inventory=inv,scope=scope,reverse=rev,values=example,title=predictions[FIX],
                    units=different,letters=letter_set,roman=roman,types=len(use),positions=sum(pos.values()),
                    different=len(pos),peak=max(pos.values()),missing_types=len(miss),missing_forms=len(bad),
                    lost=lost,admitted=int(lost<=CAP[j]),first=miss[0]if miss else "",
                    missing=" ".join(miss)))
    return out

def eligible(r,mode):
    words=r["different"]==r["types"]
    signs=r["units"]==7
    return {"any":True,"nonroman":not r["roman"],"different_values":signs,
            "different_words":words,"both":words and signs}[mode]

def collate(pool,rows,items):
    records=[];seen=set()
    for inv,answers in rows.items():
        for a in answers:
            d=int(a["reverse"]);v=a["values"]
            checks=assess(v,d,items,{inv:pool[inv]})
            tag=inv,d,v
            assert tag not in seen and any(r["admitted"]for r in checks)
            seen.add(tag)
            assert all(r["lost"]==int(a[r["scope"]]) for r in checks)
            records.extend(checks)
    assert {(d,v) for i,d,v in seen if i=="old"}<={(d,v)for i,d,v in seen if i=="new"}
    return sorted(records,key=lambda r:(r["inventory"],r["scope"],r["lost"],r["reverse"],r["values"]))

def results(records):
    summaries=[];opt=[];front=[]
    for i in ("old","new"):
        for scope,cap in zip(SCOPE,CAP):
            cand=[r for r in records if r["scope"]==scope and r["inventory"]==i and r["admitted"]]
            for way in ("both","0","1"):
                select=[r for r in cand if way=="both"or str(r["reverse"])==way]
                for mode in FILTERS:
                    ok=[r for r in select if eligible(r,mode)]
                    best=min((r["lost"]for r in ok),default=None)
                    pick=[r for r in ok if r["lost"]==best]
                    first=pick[0] if pick else {}
                    summaries.append(dict(inventory=i,scope=scope,way=way,restriction=mode,cap=cap,
                        counted=len(ok),best=best,lower_bound=best if pick else cap+1,optimal=len(pick),
                        max_out=max((r["different"]for r in pick),default=None),
                        min_out=min((r["different"]for r in pick),default=None),
                        different=max((r["different"]for r in ok),default=None),
                        first_reverse=first.get("reverse"),first_table=first.get("values")))
                    if way=="both":
                        opt.extend(dict(restriction=mode,**r)for r in pick)
                high=0
                for n in sorted({r["lost"]for r in select}):
                    level=[r for r in select if r["lost"]==n]
                    D=max(r["different"]for r in level)
                    if D<=high:continue
                    high=D
                    best=[r for r in level if r["different"]==D]
                    b=best[0]
                    front.append(dict(inventory=i,scope=scope,way=way,loss=n,distinct=D,n=len(best),
                                      first_reverse=b["reverse"],first_table=b["values"]))
    return summaries,opt,front

def run(tmp,out,root=HOME/"resultats",shared=None):
    path=shared or prepare(tmp,root)
    pool=read_pool(path,root)
    sets={"old":pool,"new":pool|block(books(),IDS)}
    assert len(sets["new"])==890348
    sources={"old":path,"new":export(tmp/"large.txt",sets["new"],series(root)[0])}
    program=compile_cpp("weighted",tmp)
    items=data()
    answers={};stages=[]
    for inv,src in sources.items():
        raw,counts=launch(tmp,program,src,items,CAP,inv)
        assert sum(int(p["accepted"])for p in counts)==len(raw)
        stages.extend(dict(inventory=inv,**r)for r in counts)
        answers[inv]=raw
    records=collate(sets,answers,items)
    summaries,opt,front=results(records)
    for r in summaries:
        if r["way"]=="both":print(r["inventory"],r["scope"],r["restriction"],r["lower_bound"],
             r["counted"],r["optimal"],r["first_table"],flush=True)
    out=folder(out)
    save(out/"groups.csv",[dict(units=w,eva=printable(w,"ZL"),**dict(zip(SCOPE,c,strict=True)))for w,c in items.items()])
    save(out/"summary.csv",summaries)
    save(out/"optima.csv",opt)
    save(out/"frontier.csv",front)
    save(out/"stages.csv",stages)
    save(out/"tables.csv",records)
    dump(out/"inventory.json",{i:dict(forms=len(s),hash=fingerprint(sorted(s)))for i,s in sets.items()})

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
