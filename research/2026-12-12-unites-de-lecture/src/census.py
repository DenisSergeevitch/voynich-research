"""Retain every full seven-unit reading, with arbitrary silence, in the larger inventory."""
from __future__ import annotations
from pathlib import Path
from collections import Counter,defaultdict
import argparse,subprocess
from study import HOME,compile_cpp,save,folder,load_rows,read,dump,fingerprint
from more_letters import sets
from panel7 import ALPH,info,key
from deletions import PANEL
from budgets import data

def launch(tmp,filename,panel):
    exe=compile_cpp("verification7",tmp)
    scan=compile_cpp("census",tmp)
    empty=tmp/"empty";empty.touch(exist_ok=False)
    extra=tmp/"extra"
    a=[w for w,c in panel.items()if c[1]and not c[0]]
    b=[w for w,c in panel.items()if not c[1]]
    assert len(a)==57 and len(b)==85
    with extra.open("x")as f:print(len(a+b),len(a),*a,*b,file=f)
    full=tmp/"all.csv";counts=tmp/"counts.csv"
    subprocess.run([exe,filename,"0","-5",empty,counts,full],check=True)
    kept=tmp/"kept.csv";hist=tmp/"hist.csv"
    subprocess.run([scan,filename,extra,full,kept,hist],check=True)
    by={(r["reverse"],r["empty_bits"]):int(r["n"])for r in load_rows(counts)}
    stats=load_rows(hist)
    assert by=={(r["reverse"],r["mask"]):int(r["n"])for r in stats if r["scope"]=="28"}
    strict=[]
    with full.open()as f:
        assert next(f).strip()=="reverse,empty_bits,mask,values"
        for s in f:
            if s.startswith(("0,0,","1,0,")):strict.append((s[0],s.strip().split(",")[3]))
    print("accepted",len(strict),sum(by.values()),flush=True)
    return sorted(load_rows(kept),key=lambda r:(r["reverse"],r["values"])),stats,strict

def run(tmp,out,root=HOME/"resultats",source=None):
    ws=data()
    rows,stats,strict=launch(tmp,source/"expanded.txt",ws)
    independent=[(r["reverse"],r["values"]+".-")for r in load_rows(root/"77-deux-faces/tables.csv")
            if r["inventory"]=="expanded"and r["panel"]=="six"and r["frequent_miss"]=="0"]
    assert sorted(strict)==sorted(independent)and len(strict)==11
    pools=sets(source,root)
    base=pools["plus"]-{"ferare"}
    pool=pools["expanded"]
    expected={(r["reverse"],r["values"])for r in load_rows(root/"40-extension/witnesses.csv")if r["inventory"]=="new"}
    assert len(expected)==278
    active=set();results=[];profiles=[];winners=[]
    strict1={(r["reverse"],r["values"])for r in load_rows(root/"78-exceptions/tables.csv")
         if r["inventory"]=="expanded"and r["sheet_miss"]=="0"}
    fixed1=set()
    for j,r in enumerate(rows,1):
        rev=int(r["reverse"]);t=key(r["values"])
        assert sum((1<<i)for i,u in enumerate(ALPH)if not t[u])==int(r["mask"])
        y={w:info(w,t,rev)for w in ws}
        strict_out={y[w]for w in ws if ws[w][1]}
        assert strict_out<=pool
        assert int(r["passes_all"])==int(set(y.values())<=pool)
        z=(r["reverse"],r["values"])
        assert z not in active
        active.add(z)
        if strict_out<=base:expected.remove(z)
        if int(r["mask"]).bit_count()==1:
            assert z in strict1
            fixed1.add(z)
        results.append(dict(id=j,**r,previous=int(strict_out<=base),added=len(strict_out-base),
                 nulls=int(r["mask"]).bit_count(),panel=len({y[w]for w in PANEL}),distinct=len(strict_out),
                 letters="".join(sorted(set("".join(t.values())))),all_types=len(set(y.values())),
                 missed=sum(w not in pool for w in y.values()),lost=sum(ws[w][2]for w in ws if y[w]not in pool)))
    assert not expected and len(fixed1)==54
    for scope in (28,85,170):
        for rev in ("0","1","both"):
            subset=[r for r in stats if r["scope"]==str(scope)and rev in (r["reverse"],"both")]
            valid=[r for r in results if rev in (r["reverse"],"both")and (scope!=170 or r["passes_all"]=="1")]
            n=sum(int(r["n"])for r in subset)
            if scope!=28:assert len(valid)==n
            profiles.append(dict(scope=scope,reverse=rev,n=n,masks=len({r["mask"]for r in subset}),
                 min_nulls=min((int(r["mask"]).bit_count()for r in subset),default=""),
                 max_distinct="" if scope==28 else max((r["distinct"if scope==85 else"all_types"]for r in valid),default="")))
    out=folder(out)
    save(out/"keys.csv",results)
    save(out/"hist.csv",stats)
    save(out/"summary.csv",profiles)
    print(profiles,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(folder(a.tmp),a.out,source=a.source)
