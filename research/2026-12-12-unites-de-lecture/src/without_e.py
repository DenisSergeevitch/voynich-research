"""Conditional impossibility when e alone has unlimited independent expansions."""
from __future__ import annotations
import argparse,subprocess
from pathlib import Path
from study import HOME,save,load_rows,dump,compile_cpp,folder
from budgets import data,info,key
from grid import render
from inventories import export,prepare,series
from panel7 import read_pool
from siena import block,books,IDS
from without_y import report,contains,Flexible

def run(tmp,out,root=HOME/"resultats",shared=None):
    source=shared or prepare(tmp,root)
    old=read_pool(source,root);pools={"old":old,"new":old|block(books(),IDS)}
    refs={"old":source,"new":export(tmp/"large.txt",pools["new"],series(root)[0])}
    exe=compile_cpp("without_e",tmp)
    marks=data()
    fixed=[w for w,r in marks.items()if "e"not in w and r[1]]
    assert len(fixed)==33
    path=tmp/"base"
    path.write_text("\n".join(fixed)+"\n",encoding="ascii")
    groups={"extra":{w:r[2]for w,r in marks.items()if "e"not in w and not r[1]},
            "single":{w:r[1]for w,r in marks.items()if w.count("e")==1 and r[1]},
            "all_e":{w:r[1]for w,r in marks.items()if "e"in w and r[1]},
            "all_e_rare":{w:r[2]for w,r in marks.items()if "e"in w and not r[1]}}
    detail=[];results=[];summaries=[];tests=[];hits=[];examples=[];catalog={}
    for src,lex in pools.items():
        dest=tmp/(src+".csv")
        subprocess.run([exe,refs[src],path,dest],check=True)
        ks=load_rows(dest)
        tags={(int(r["reverse"]),r["values"])for r in ks}
        assert len(tags)==len(ks)and ks
        catalog[src]=tags
        codes={s:[]for s in groups}
        for rev in (0,1):
            if not any(r["reverse"]==str(rev)for r in ks):continue
            idx=Flexible(lex,rev)
            for i,r in enumerate(ks,1):
                if int(r["reverse"])!=rev:continue
                t=key(r["values"])
                assert not t["e"]and all(t[c]for c in "qokCdy")
                vals=[info(w,t,rev)for w in fixed]
                assert set(vals)<=lex
                detail.append(dict(inventory=src,id=i,reverse=rev,values=r["values"],
                    outputs=" ".join(vals),distinct=len(set(vals)),letters="".join(sorted(set("".join(vals)))) ))
                for name,amount in groups.items():
                    failed=0
                    for j,w in enumerate(amount):
                        pieces=tuple(render(z,t)for z in w.split("e"))
                        if len(pieces)==1:output=pieces[0]if info(w,t,rev) in lex else ""
                        else:output=idx.lookup(pieces)
                        if output:
                            assert contains(output,pieces)
                            assert (output[::-1]if rev else output)in lex
                        else:failed|=1<<j
                        if name!="single":
                            examples.append(dict(inventory=src,id=i,scope=name,units=w,pattern="*".join(pieces),
                               example=output[::-1]if rev else output,success=int(bool(output))))
                    assert len(codes[name])==i-1
                    codes[name].append(failed)
        for name,amount in groups.items():
            total,minimal,cnt,lines=report(src,ks,name,amount,codes[name])
            summaries.append(total);results.extend(lines);tests.extend(minimal);hits.extend(cnt)
            print(total,flush=True)
    assert catalog["old"]<=catalog["new"]
    out=folder(out)
    for name,rows in (("keys",detail),("members",results),("counts",hits),("conflicts",tests),
                      ("summary",summaries),("outputs",examples)):
        if rows:save(out/(name+".csv"),rows)
    dump(out/"design.json",dict(base=fixed,groups=groups))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
