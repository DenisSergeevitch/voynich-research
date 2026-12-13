"""Coverage of ALIM verse and prose by the old frozen spelling inventories."""
from __future__ import annotations
import argparse,subprocess
from collections import Counter
from pathlib import Path
from study import HOME,load_rows,folder,fingerprint,save,dump,compile_cpp
from siena import books,block,MAIN,IDS
from lexicons import vocabulary
from certificate import readings,SIX,evaluate
from inventories import export,series

def corpus(root):
    d,_,_=vocabulary(root)
    labels=("original","split","UD","UniMorph")
    inventories={}
    for lang in ("latin","union"):
        pool=set()
        for met in labels:
            pool=pool|d[met,lang]
            if met=="original":continue
            level={"split":"double","UD":"Dante","UniMorph":"large"}[met]
            r=next(x for x in load_rows(root/"22-flexions/inventory.csv") if
                    x["level"]==level and x["language"]==lang)
            assert fingerprint(sorted(pool))==r["sha256"]
            inventories[lang,level]=pool
    return inventories

def rates(sets,vocab):
    results=[];absent=[]
    for code in (*sets,"four"):
        ids=IDS if code=="four"else (code,)
        for conv in ("words","split"):
            items=Counter(w for j in ids for w in sets[j][conv])
            start={}
            for j in ids:
                for k,a,b in sets[j]["records"]:
                    for i,w in enumerate(a if conv=="words"else b,1):start.setdefault(w,(j,k,i))
            for (lang,level),pool in vocab.items():
                missing={w for w in items if w not in pool}
                for n in (1,2,3,5,10,15,20):
                    use={k:v for k,v in items.items() if v>=n}
                    lost=[w for w in use if w in missing]
                    results.append(dict(code=code,convention=conv,language=lang,level=level,minimum=n,
                        forms=len(use),total=sum(use.values()),oov_forms=len(lost),
                        oov_total=sum(use[w] for w in lost),
                        most_frequent=" ".join(sorted(lost,key=lambda w:(-use[w],w))[:6])))
                if lang=="union"and level=="large":
                    for w in sorted(missing,key=lambda w:(-items[w],w)):
                        if items[w]<2:continue
                        j,k,i=start[w]
                        absent.append(dict(code=code,convention=conv,form=w,n=items[w],
                                       first_code=j,segment=k,position=i))
    return results,absent

def check(exe,tmp,sets,pool,root):
    rows=[]
    expected=load_rows(root/"38-sienne/bounds.csv")
    for name,ids in (("three",MAIN),("four",IDS)):
        words=block(sets,ids)|pool
        f=export(tmp/(name+".txt"),words,series(root)[0])
        dest=tmp/(name+".csv")
        subprocess.run([exe,f,dest,tmp/(name+"-counts.csv")],check=True)
        observed=load_rows(dest)
        for rev in (0,1):
            given=[tuple(r["values"].split(".")[:-1]) for r in observed if int(r["reverse"])==rev]
            known=set(readings({s[::-1]for s in words}if rev else words))
            assert len(set(given))==len(given)and set(given)==known
            passed={v for v in known if not evaluate(v,rev,SIX,words)[1]}
            assert {tuple(r["values"].split(".")[:-1])for r in observed if int(r["reverse"])==rev and int(r["anchor"])}==passed
            r=next(r for r in expected if r["level"]==name and int(r["reverse"])==rev)
            assert fingerprint(sorted(words))==r["sha256"]and len(given)==int(r["five"])and len(passed)==int(r["six"])
            rows.append(dict(level=name,reverse=rev,matches=len(known),complete=len(passed),
                             table_sha256=fingerprint(sorted(known)),iso=int(set(given)==known)))
    return rows

def run(tmp,out,root=HOME/"resultats"):
    sets=books()
    pool=corpus(root)
    stats,missing=rates(sets,pool)
    checks=check(compile_cpp("five",tmp),tmp,sets,pool["union","large"],root)
    out=folder(out)
    save(out/"oov.csv",stats);save(out/"absent.csv",missing);save(out/"checks.csv",checks)
    print("coverage",[(r["code"],r["forms"],r["oov_forms"])for r in stats if r["language"]=="union"
         and r["level"]=="large" and r["minimum"]==10 and r["convention"]=="split"],flush=True)
    return stats

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--tmp",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out)
