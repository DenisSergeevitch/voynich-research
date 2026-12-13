"""Follow every fixed seven-unit table through disjoint additions of evidence."""
from __future__ import annotations
import argparse,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from study import HOME,folder,save,dump,load_rows,read,compile_cpp,fingerprint
from strong import all_b
from deletions import PANEL,structural
from panel7 import ALPH,info,key,read_pool
from inventories import export,series,prepare
from coverage import corpus
from siena import books,block,IDS
from proofs import shortest,bits

def design(tmp):
    d={w:p for w,p in all_b().items()if set(w)<=set(ALPH)}
    assert {w for w,v in d.items() if len(w)>1 and len(v)>=10}==set(PANEL)
    more=sorted(set(d)-set(PANEL),key=lambda w:(len(w)==1,-len(d[w]),w))
    order=PANEL+more
    assert len(order)==173 and len(more)==145
    tests={}
    for single in (False,True):
        for n in range(10,0,-1):
            name=("any"if single else"multi")+str(n)
            tests[name]=[w for w in order if len(d[w])>=n and(single or len(w)>1)]
    for col in ("sheet","hand","part"):
        tests[col]=PANEL+[w for w in more if len(w)>1 and len({v[col]for v in d[w]})>=2]
    assert tests["multi10"]==PANEL and tests["any1"]==order
    with (tmp/"design.txt").open("x")as f:
        print(len(order),len(tests),*tests,file=f)
        for w in order:print(w,"".join(str(int(w in s))for s in tests.values()),file=f)
    return d,order,tests

def datasets(tmp,root):
    voc=corpus(root)
    pool=voc["union","large"]
    evidence=voc["union","Dante"]
    part=block(books(),IDS)
    assert fingerprint(sorted(pool|part))==load_rows(root/"38-sienne/bounds.csv")[-1]["sha256"]
    for source,lex,cor in (("old",pool,evidence),("new",pool|part,evidence|part)):
        with (tmp/(source+".seen")).open("x")as f:
            for word in sorted(cor):print(word,file=f)
        yield source,lex,cor

def raw(tmp,root,shared):
    files={"old":shared or prepare(tmp,root)}
    files["new"]=export(tmp/"expanded.txt",read_pool(files["old"],root)|block(books(),IDS),series(root)[0])
    start=compile_cpp("verification7",tmp)
    checker=compile_cpp("survivors",tmp)
    empty=tmp/"empty.txt";empty.touch(exist_ok=False)
    for name,path in files.items():
        subprocess.run([start,path,"0","-5",empty,tmp/(name+"-summary.csv"),tmp/(name+".csv")],check=True)
    return files,checker

def compute(tmp,files,checker,source):
    subprocess.run([checker,files[source],tmp/(source+".seen"),tmp/"design.txt",
                    tmp/(source+".csv"),tmp/(source+"-hist.csv"),tmp/(source+"-high.csv"),
                    tmp/(source+"-sheet.csv")],check=True)

def count(h):return sum(x["count"]for x in h)
def main_features(q,fields):
    return {k:int(v)if k in fields else v for k,v in q.items()}

def verify(tmp,root,setname,pool,cor,tests):
    h=load_rows(tmp/(setname+"-hist.csv"))
    fields={"reverse","mask","panel","distinct","letters","corpus","count"}
    counts=Counter();masks=Counter()
    for row in h:
        r=main_features(row,fields);row.update(r)
        t=key(r["example"])
        assert sum(1<<j for j,c in enumerate(ALPH)if not t[c])==r["mask"]
        words=[info(w,t,r["reverse"])for w in tests[r["scope"]]]
        assert len(set(words[:28]))==r["panel"]and len(set(words))==r["distinct"]and set(words)<=pool
        assert len(set("".join(t.values())))==r["letters"]and int(set(words)<=cor)==r["corpus"]
        assert r["count"]>0
        if r["scope"]=="multi10":
            counts[r["reverse"],r["mask"],r["panel"],r["letters"]]+=r["count"]
            masks[r["reverse"],r["mask"]]+=r["count"]
    if setname=="old":
        previous=load_rows(root/"35-effacements/detail.csv")
        assert {tuple(int(r[c])for c in ("reverse","empty_bits","distinct","letters")):int(r["n"])for r in previous}==counts
    assert {(int(r["reverse"]),int(r["empty_bits"])):int(r["n"])for r in
            load_rows(tmp/(setname+"-summary.csv"))}==masks
    return h

def describe(h,d,tests,name):
    by={k:[r for r in h if r["scope"]==k]for k in tests}
    examples=[];report=[];forces=[]
    for k,terms in tests.items():
        structural_max={}
        for m in range(128):
            nul={c for j,c in enumerate(ALPH)if m>>j&1}
            full={"".join(u for u in w if u not in nul)for w in terms}
            structural_max[m]=len(full)if ""not in full else 0
        for rule in ("all","corpus","multi_letter","corpus_multi"):
            def use(r):
                return (r["corpus"]or not rule.startswith("corpus"))and(
                   r["letters"]>=2 or rule not in ("multi_letter","corpus_multi"))
            rows=[r for r in by[k] if use(r)]
            head=dict(inventory=name,scope=k,condition=rule)
            first=dict(**head,n=len(terms),positions=sum(len(d[w])for w in terms),total=count(rows),
                       forward=count(r for r in rows if r["reverse"]==0),
                       masks=len({r["mask"]for r in rows}),formal=max(structural_max.values()))
            if not rows:
                report.append(first)
                continue
            best=max(r["distinct"]for r in rows)
            top=[r for r in rows if r["distinct"]==best]
            q=min(top,key=lambda r:(-r["panel"],r["mask"].bit_count(),-r["letters"],r["reverse"],r["example"]))
            t=key(q["example"]);m=q["mask"]
            assert best<=structural_max[m]
            first.update(best_panel=max(r["panel"]for r in rows),best_total=best,at_best=count(top),
                most_letters=max(r["letters"]for r in rows),fewest_omitted=min(r["mask"].bit_count()for r in rows),
                top_constraint=structural_max[m],top_reverse=q["reverse"],top_example=q["example"],
                top_letters=q["letters"],top_mask=m,top_panel=q["panel"])
            report.append(first)
            if k in ("multi10","multi5","multi3","multi2","multi1","any1","sheet","hand","part"):
                for w in terms:
                    examples.append(dict(**head,reverse=q["reverse"],example=q["example"],units=w,eva=d[w][0]["eva"],
                                       n=len(d[w]),value=info(w,t,q["reverse"])))
            for c in ALPH:
                nm=count(r for r in rows if not r["mask"]>>ALPH.index(c)&1)
                forces.append(dict(**head,unit=c,read=nm,omitted=first["total"]-nm,all=first["total"]))
    return report,examples,forces

def strict(tmp,source,order,pool,idx):
    # All keys with >=17 distinct outputs on the 28 groups were logged, not sampled.
    more=order[28:]
    failures=[];summaries=[]
    for r in load_rows(tmp/(source+"-high.csv")):
        t=key(r["values"]);rev=int(r["reverse"]);g=int(r["panel"])
        assert len({info(w,t,rev)for w in PANEL})==g>=17
        fail=[w for w in more if info(w,t,rev)not in pool]
        assert r["hits"]=="".join("0" if w in fail else "1"for w in more)
        failures.append(dict(inventory=source,reverse=rev,mask=int(r["mask"]),panel=g,example=r["values"],
                            n=len(fail),failed=" ".join(fail)))
    for size in range(17,max(r["panel"]for r in failures)+1):
        keep=[r for r in failures if r["panel"]>=size]
        for bound in (9,5,3,2,1):
            terms=[w for w in more if len(w)>1 and len(idx[w])>=bound]
            missing=[sum(1<<i for i,w in enumerate(terms)if w in set(r["failed"].split()))for r in keep]
            # A single new condition can already be enough. Also expose joint failures.
            one=[w for i,w in enumerate(terms)if all(z>>i&1 for z in missing)]
            two=[] if one or 0 in missing else [
                  w+" "+v for j,w in enumerate(terms)for i,v in enumerate(terms[:j])if all(z>>j&1 or z>>i&1 for z in missing)]
            summaries.append(dict(inventory=source,minimum=size,threshold=bound,tables=len(keep),survive=missing.count(0),
                   single=len(one),killers=" ".join(one),pairs=len(two),first_pair=two[0]if two else ""))
    return failures,summaries

def tables(tmp,out,root,files,checker):
    d,order,tests=design(tmp)
    allrows=defaultdict(list)
    for source,lex,cor in datasets(tmp,root):
        compute(tmp,files,checker,source)
        h=verify(tmp,root,source,lex,cor,tests)
        a,b,c=describe(h,d,tests,source)
        f,g=strict(tmp,source,order,lex,d)
        assert count(r for r in h if r["scope"]=="multi10" and r["panel"]>=17)==len(f)
        for label,rows in (("summary",a),("examples",b),("nulls",c),("high",f),("knockout",g)):
            allrows[label].extend(rows)
        allrows["hist"].extend(dict(inventory=source,**r)for r in h)
        allrows["witnesses"].extend(dict(inventory=source,**r)for r in sorted(
            load_rows(tmp/(source+"-sheet.csv")),key=lambda t:(t["reverse"],t["values"])))
        print(source,[(r["scope"],r["total"],r.get("best_panel"),r.get("best_total"))for r in a if r["condition"]=="all"],flush=True)
    folder(out)
    for name,rows in allrows.items():
        save(out/(name+".csv"),rows,columns=list(dict.fromkeys(k for r in rows for k in r)))
    dump(out/"design.json",dict(tests=tests,order=order))
    return allrows

def run(tmp,out,root=HOME/"resultats",shared=None):
    return tables(tmp,out,root,*raw(tmp,root,shared))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
