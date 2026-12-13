"""Conditional consequences of covering the tokens that recur on different bifolia."""
from __future__ import annotations
import argparse,itertools
from collections import Counter,defaultdict
from pathlib import Path
from study import HOME,folder,dump,read,save,load_rows,fingerprint
from panel7 import ALPH,key,info,read_pool
from deletions import PANEL
from grid import render
from siena import books,block,IDS
from inventories import prepare
from oval_rule import terms,Index
from strong import all_b
from proofs import shortest,bits

DOMAINS=("sheet","multi2","multi1","any2","any1")
NEW="ERltS"
ROMAN=set("iuxlcdm")
def visible(seq):return ".".join(w if w else "-"for w in seq)
def select(idx,scope,alph):
    def ok(w):
        if not set(w)<=alph:return False
        if not scope.startswith("any") and len(w)<2:return False
        if scope=="sheet":return len({r["sheet"]for r in idx[w]})>=2
        return len(idx[w])>=int(scope[-1])
    return sorted([w for w in idx if ok(w)],key=lambda w:(-len(idx[w]),w))

def cases(root,pool,source,idx):
    design=read(root/"40-extension/design.json")
    hist=Counter()
    for r in load_rows(root/"40-extension/hist.csv"):
        if r["inventory"]==source and r["scope"]in DOMAINS:
            hist[(r["scope"],*(int(r[k])for k in ("reverse","mask","panel","distinct","letters")))]+=int(r["count"])
    selected={k:select(idx,k,set(ALPH))for k in DOMAINS}
    for k,ws in selected.items():
        assert set(ws)==set(design["tests"][k])and set(PANEL)<=set(ws)
        assert set(selected["sheet"])<=set(ws)
    data=[r for r in load_rows(root/"40-extension/witnesses.csv")if r["inventory"]==source]
    keys={};record=[];fits={k:[]for k in selected}
    for num,row in enumerate(data,1):
        t=key(row["values"]);rev=int(row["reverse"])
        mask=sum(1<<i for i,u in enumerate(ALPH)if not t[u])
        assert int(row["mask"])==mask
        out={w:info(w,t,rev)for w in selected["any1"]}
        letters=set("".join(t.values()))
        keys[num]=(rev,t,out)
        for scope,words in selected.items():
            pred=[out[w]for w in words]
            types=set(pred)
            if not types<=pool:continue
            fits[scope].append(num)
            base=len({out[w]for w in PANEL})
            hist[scope,rev,mask,base,len(types),len(letters)]-=1
            record.append(dict(inventory=source,scope=scope,id=num,reverse=rev,example=row["values"],mask=mask,
                 read_order=visible([s[::-1]if rev else s for s in t.values()]),
                 letters="".join(sorted(letters)),n_letters=len(letters),roman=int(letters<=ROMAN),
                 panel=base,n=len(types),prediction=fingerprint(pred),contains_ii=int(any("ii"in w for w in types)),
                 iii=int("iii"in types),iiii=int("iiii"in types),iiiii=int("iiiii"in types),
                 words=" ".join(sorted(types))))
    assert len({(r["values"],r["reverse"])for r in data})==len(data)==len(fits["sheet"])
    assert not any(hist.values()),[(k,n)for k,n in hist.items()if n][:4]
    return selected,keys,fits,record

def consequence(seq,keys,kept,rows):
    flips=[];same=[];summary=[];letters=[]
    for sc,ws in seq.items():
        r=[z for z in rows if z["scope"]==sc]
        ks=kept[sc]
        table=[keys[n][1]for n in ks]
        for a,b in itertools.combinations(ALPH,2):
            flips.append(dict(scope=sc,first=a,second=b,total=len(ks),distinct=sum(k[a]+k[b]!=k[b]+k[a]for k in table),
                  both_active=sum(bool(k[a] and k[b])for k in table),same_value=sum(k[a]==k[b] for k in table)))
        signatures=defaultdict(list)
        for w in ws:
            sig=tuple(keys[n][2][w]for n in ks)
            signatures[sig].append(w)
        for group in signatures.values():
            if len(group)>1:same.append(dict(scope=sc,members=len(group),units=" ".join(group)))
        for u in ALPH:
            pool=Counter(info(u,keys[n][1],keys[n][0])for n in ks)
            for value,count in sorted(pool.items()):
                letters.append(dict(scope=sc,unit=u,value=value,n=count))
        summary.append(dict(scope=sc,n=len(ks),unique=len({x["prediction"]for x in r}),max_output=max(x["n"]for x in r),
           all_roman=sum(x["roman"]for x in r),without_run=sum(not x["contains_ii"]for x in r),
           no3=sum(not x["iii"]for x in r),no4=sum(not x["iiii"]for x in r),no5=sum(not x["iiiii"]for x in r),
           no45=sum(not x["iiii"]and not x["iiiii"]for x in r),
           no345=sum(not(x["iii"]or x["iiii"]or x["iiiii"])for x in r),
           mandatory=" ".join(sorted(set.intersection(*(set(x["words"].split())for x in r)))),
           collisions=sum(len(g)*(len(g)-1)//2 for g in signatures.values()),distinct_signatures=len(signatures)))
    return dict(swaps=flips,forced=same,summary=summary,letters=letters)

def changes(seq,keys,kept,pool,idx):
    new=sorted(set(seq["multi1"])-set(seq["multi2"]))
    out=[];examples=[];failure=[]
    for mode in ("active_e","letters","avoid_4","two_or_more","different_ch"):
        def eligible(i):
            rev,t,words=keys[i]
            letters=set("".join(t.values()))
            return dict(active_e=bool(t["e"]),letters=not letters<=ROMAN,
                       avoid_4="iiii"not in words.values() or all(words[w]!="iiii" for w in seq["multi2"]),
                       two_or_more=len(letters)>=2,different_ch=t["C"]!="i")[mode]
        group=[i for i in kept["multi2"]if eligible(i)]
        bad={i:[w for w in new if keys[i][2][w]not in pool or (mode=="avoid_4"and keys[i][2][w]=="iiii")]for i in group}
        for w in new:
            r=idx[w][0];assert len(idx[w])==1
            kill=[i for i in group if w in bad[i]]
            if kill:
                out.append(dict(mode=mode,n=len(group),units=w,eva=r["eva"],locus=r["locus"],slot=r["slot"],
                        eliminated=len(kill),ids=" ".join(map(str,kill))))
        if mode=="active_e":
            for n in group:
                for w in bad[n]:
                    r=idx[w][0]
                    failure.append(dict(id=n,form=w,eva=r["eva"],locus=r["locus"],slot=r["slot"],
                              prediction=keys[n][2][w],length=len(keys[n][2][w])))
        if mode in ("active_e","letters","avoid_4","different_ch") and group:
            # Enumerate all minimal sets only for these targeted cases, not
            # as proof of a minimum beyond the fixed 89 input requirements.
            misses={sum(1<<new.index(w) for w in lost) for lost in bad.values()}
            if 0 not in misses:
                answers=shortest(misses)
                examples.append(dict(mode=mode,initial=len(group),survive=0,
                   minimum=answers[0].bit_count(),solutions=len(answers),
                   example=" ".join(new[j]for j in bits(answers[0]))))
            else:examples.append(dict(mode=mode,initial=len(group),survive=sum(not v for v in bad.values()),
                                  minimum="",solutions="",example=""))
    return dict(losses=out,small=examples,reading_e=failure)

def extend(seq,keys,kept,pool,idx):
    rows=[];repeat=[];summary=[]
    tasks={}
    for sc in seq:
        for u in NEW:
            tasks[sc,u]=[w for w in select(idx,sc,set(ALPH+u)) if u in w]
    for rev in (0,1):
        ix=Index(w[::-1]if rev else w for w in pool)
        # Memoise the answer, never the large set of all possible values.
        cache={}
        def lookup(pairs):
            clean=tuple(sorted(set(pairs),key=lambda v:(-max(len(v[0]),len(v[-1])),-sum(map(len,v)),v)))
            if clean in cache:return cache[clean]
            domain=ix.intersect(clean)
            q=sorted(domain)
            a=dict(n=len(q),empty=int(""in domain),nonempty=len(domain-{""}),first=next((s for s in q if s),""),
                   longest=max(map(len,q),default=0),short=visible(q)if len(q)<=25 else "")
            cache[clean]=a
            return a
        for sc,ids in kept.items():
            for n in ids:
                r,t,z=keys[n]
                if r!=rev:continue
                for u in NEW:
                    items=tasks[sc,u]
                    pairs=tuple(terms(w,t,u)for w in items)
                    query=lookup(pairs)
                    if query["n"]:
                        assert all(query["first"].join(tpl)in ix.pool for tpl in pairs)
                    row=dict(scope=sc,id=n,reverse=rev,unit=u,conditions=len(items),**query)
                    rows.append(row)
                    if u in "ER":
                        x=t["e"]*(2 if u=="E"else 3)
                        miss=[w for w,p in zip(items,pairs)if x.join(p)not in ix.pool]
                        repeat.append(dict(scope=sc,id=n,unit=u,conditions=len(items),literal=x,
                             misses=len(miss),failed=" ".join(miss)))
        del ix
    for sc in seq:
        for u in NEW:
            cases=[r for r in rows if r["scope"]==sc and r["unit"]==u]
            assert len(cases)==len(kept[sc])
            literal=[r for r in repeat if r["unit"]==u and r["scope"]==sc and not r["misses"]]
            summary.append(dict(scope=sc,unit=u,conditions=len(tasks[sc,u]),total=len(cases),
                           possible=sum(bool(r["n"])for r in cases),empty_allowed=sum(r["empty"] for r in cases),
                           nonempty_possible=sum(bool(r["nonempty"])for r in cases),joint_count=sum(r["n"] for r in cases),
                           strict_count=sum(r["nonempty"]for r in cases),literal=len(literal) if u in "ER"else"",
                           literal_nonempty=sum(bool(r["literal"])for r in literal)if u in "ER"else""))
    return dict(extensions=rows,repeats=repeat,by_unit=summary)

def run(tmp,out,root=HOME/"resultats",shared=None):
    old=read_pool(shared or prepare(tmp,root),root)
    enlarged=old|block(books(),IDS)
    idx=all_b()
    outputs=defaultdict(list);full=[]
    for name,pool in (("old",old),("new",enlarged)):
        sc,keys,kept,record=cases(root,pool,name,idx)
        full.append((sc,keys,kept))
        outputs["keys"]+=record
        print("verified",name,{k:len(v)for k,v in kept.items()},flush=True)
        for function in (consequence(sc,keys,kept,record),changes(sc,keys,kept,pool,idx),extend(sc,keys,kept,pool,idx)):
            for label,rows in function.items():
                outputs[label].extend(dict(inventory=name,**r)for r in rows)
    equal=full[0]==full[1]
    for name,rows in outputs.items():
        rows.sort(key=lambda r:tuple(r.values()))
    folder(out)
    for k,v in outputs.items():save(out/(k+".csv"),v)
    dump(out/"agreement.json",dict(same_sets_and_predictions=equal,alphabet=ALPH))
    return outputs
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
