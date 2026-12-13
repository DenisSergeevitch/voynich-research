"""Cross-check the count and maximum from the surviving seven signs in C++."""
from __future__ import annotations
from pathlib import Path
import argparse,subprocess
from collections import Counter
from study import HOME,save,folder,load_rows,compile_cpp,dump,fingerprint
from panel7 import read_pool
from inventories import prepare,series,export
from siena import block,books,IDS
from strong import all_b

SEVEN="qokCedy"
ORDER=SEVEN+"ERltSarspmTfPFiIJnK"
CASES=("sheet","multi2","any2")

def groups(idx,mode):
    kept=[w for w,v in idx.items()if (len(w)>1 or mode=="any2")and
         (len(v)>=2 if mode!="sheet"else len({x["sheet"]for x in v})>=2)]
    assert set("".join(kept))==set(ORDER)
    return sorted(kept)

def design(tmp,root,name,idx,lex):
    path=tmp/(name+".in")
    origin=load_rows(root/"43-residus/keys.csv")
    samples=load_rows(root/"54-plafond/summary.csv")
    expected=load_rows(root/"53-alphabet/summary.csv")
    ref={};winners=[]
    with path.open("x")as f:
        for rev in (0,1):
            for sc in CASES:
                ws=groups(idx,sc)
                def ok(r):
                    return r["inventory"]==name and r["reverse"]==str(rev)and r["scope"]==sc
                chosen=[r for r in origin if ok(r)]
                win,=(r for r in samples if ok(r))
                prev,=(r for r in expected if ok(r))
                ref[sc,rev]=prev
                print(rev,sc,len(ws),len(chosen),win["maximum"],file=f)
                print(*ws,file=f)
                for r in chosen:
                    v=r["example"].split(".")
                    assert v[-1]=="-"and len(v)==8
                    print(*v[:-1],file=f)
                t=dict(zip(SEVEN+"ERltSarspmfTPFiIJnK",win["sample"].split("."),strict=True))
                print(*(t[u]for u in ORDER),file=f)
                outputs=Counter()
                for w in ws:
                    u="".join(t[c]for c in w).replace("-","")
                    if rev:u=u[::-1]
                    assert u in lex
                    outputs[u]+=len(idx[w])
                assert len(outputs)==int(win["maximum"])
                winners.append(dict(inventory=name,scope=sc,reverse=rev,types=len(ws),
                            mass=sum(outputs.values()),distinct=len(outputs),peak=max(outputs.values()),
                            outputs=fingerprint(sorted(outputs.items()))))
    return path,ref,winners

def run(tmp,out,root=HOME/"resultats",shared=None):
    start=shared or prepare(tmp,root)
    lex=read_pool(start,root)
    larger=lex|block(books(),IDS)
    end=export(tmp/"alim.txt",larger,series(root)[0])
    idx=all_b()
    exe=compile_cpp("cross26",tmp)
    results=[];all_winners=[]
    for name,pool,src in (("old",lex,start),("new",larger,end)):
        data,ref,winners=design(tmp,root,name,idx,pool)
        dest=tmp/(name+".csv")
        subprocess.run([exe,src,data,dest],check=True)
        previous=load_rows(root/"44-douze/attempts.csv")
        for row in load_rows(dest):
            k=row["scope"],int(row["reverse"])
            base=ref[k]
            for field,orig in (("twelve","start"),("sixteen","core"),("bases","bases"),
                     ("extended","extendible"),("total","total"),("literal_i","literal_i"),
                     ("literal_e","literal_e"),("both","both")):
                if base[orig]!=row[field]:raise ArithmeticError((name,k,field,base[orig],row[field]))
            results.append(dict(inventory=name,**row))
        assert len(results)%6==0
        for r in previous:
            if r["inventory"]!=name:continue
            part=[v for v in results if v["inventory"]==name and v["scope"]==r["scope"]]
            assert sum(int(v["seven"])for v in part)==int(r["base"])
            assert sum(int(v["twelve"])for v in part)==int(r["kept"])
        all_winners+=winners
    assert len(results)==len(all_winners)==12
    folder(out)
    save(out/"counts.csv",results)
    save(out/"witnesses.csv",all_winners)
    return results
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
