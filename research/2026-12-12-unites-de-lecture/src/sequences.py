"""Check the four residual maps against all eligible forms and consecutive windows."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import chain,combinations
import argparse,csv,re
from pathlib import Path
from study import HOME,read,digest,fingerprint,save,dump,folder,load_rows,EXTERNAL,EXTRA
from material import blocks
from grid import LABELS,SIGNS,render,normaliser
from lexicons import each_original,morphology
from corpus import printable
from panel import files,targets

def queries(root):
    q=read(root/"22-flexions/queries.json")
    scope=q["grid"]+q["extra"]+q["further"]
    observations=load_rows(root/"19-seize-formes/counts.csv")
    leaves={r["units"]:r for r in observations}
    choice=[w for w,r in leaves.items()if w not in scope and min(int(r["fit"]),int(r["test"]))>0 and
            int(r["fit"])+int(r["test"])>=5]
    assert len(scope)==34 and len(choice)==11
    return scope,choice,leaves

def labels(root):
    with (root/"19-seize-formes/keys.csv").open()as fh:
        a=[r for r in csv.DictReader(fh)if r["collection"]=="full-union"and r["all_match"]=="1"]
    b=[r for r in load_rows(root/"22-flexions/survivors.csv")if r["level"]=="large" and
         r["language"]=="union"and r["hits"]==r["probes"]]
    assert (len(a),len(b))==(9,4)
    return [(r["identity"],0,r,True)for r in a]+[(r["key"],int(r["reverse"]),r,False)for r in b]

def windows(root,scope):
    by={l.loc:l for l in chain(*blocks("ZL"))}
    positions={(r["locus"],int(r["slot"])):r for r in load_rows(root/"19-seize-formes/positions.csv")
                   if r["units"] in scope}
    rows=[]
    for (loc,j),r in positions.items():
        for k in range(2,6):
            if not by[loc].pair(j+k-3) or (loc,j+k-1) not in positions:break
            body=tuple(positions[loc,j+h]["units"]for h in range(k))
            assert all(by[loc].pair(j+h-1)for h in range(k-1))
            rows.append(dict(locus=loc,slot=j,n=k,sheet=r["sheet"],part=r["part"],pattern=".".join(body)))
    return rows

def output(group,key,reverse):
    s=render(group,key)
    return s[::-1]if reverse else s

def predict(pattern,key,reverse,mode):
    t=tuple(output(g,key,reverse)for g in pattern.split("."))
    return t[::-1]if reverse and mode=="line" else t

def ud_sentences(name):
    sent=[]
    for line in (EXTRA/name).read_text().splitlines()+[""]:
        if line.startswith("#"):continue
        if not line:
            if sent:yield sent
            sent=[]
            continue
        f=line.split("\t")
        if f[0].isdigit()and not re.search(r"\s",f[1]) and (word:=normaliser(f[1])):sent.append(word)

def order(tokens,first,counts,intervals,label):
    for i,x in enumerate(tokens):
        if x not in first:continue
        for k in first[x]:
            t=tuple(tokens[i:i+k])
            if t in counts:
                counts[t]+=1
                intervals.setdefault(t,(label,i))

def sources(root,patterns,target):
    first=defaultdict(set)
    for t in patterns:first[t[0]].add(len(t))
    catalogs={};locs={};indices=[];known=defaultdict(Counter)
    for layer in ("original","split","UD"):
        catalogs[layer]=dict.fromkeys(patterns,0);locs[layer]={}
    for r,raw,a,b in each_original(root):
        name=r["index"];lg=r["language"]
        for method,rows in zip(("original","split"),(a,b),strict=True):
            order(rows,first,catalogs[method],locs[method],name)
            ct=Counter(w for w in rows if w in target)
            for w,f in sorted(ct.items()):
                known[w,method][lg]+=f
                indices.append(dict(method=method,source=name,language=lg,word=w,n=f,
                      token=rows.index(w),title=r["source"]+"/"+r["name"]))
    for name,meta in sorted(read(HOME/"EXTENSION.json")["files"].items()):
        if not name.endswith(".conllu"):continue
        lg="latin"if "Latin"in meta["repo"]else "italien"
        ct=Counter()
        for j,t in enumerate(ud_sentences(name)):
            order(t,first,catalogs["UD"],locs["UD"],name+"#"+str(j))
            ct.update(v for v in t if v in target)
        for w,f in sorted(ct.items()):
            known[w,"UD"][lg]+=f
            indices.append(dict(method="UD",source=name,language=lg,word=w,n=f,token="",title=meta["repo"]))
    _,m=morphology()
    for lg in ("latin","italien"):
        for w in sorted(target&m["UniMorph",lg]):known[w,"UniMorph"][lg]=1
    return catalogs,locs,indices,known

def printed():
    records=[]
    needles={"latin:cato_cato.agri":{"xluiiii"},"latin:pliny1":{"xliiii","luiiii","xluiiii"},
           "latin:pliny2":{"liiii"},"latin:varro.rr1":{"aliaa"}}
    for name,k in needles.items():
        f=files(EXTERNAL)[name];ref=targets()[name]
        s=f.read_text(encoding="utf8",errors="ignore")
        for j,line in enumerate(s.split("\n"),1):
            for raw in line.split():
                form=normaliser(raw)
                if form in k:
                    records.append(dict(title=name,url=ref["url"],sha256=ref["sha256"],line=j,
                             raw=raw,normalized=form))
    return records

def run(dest,root=HOME/"resultats"):
    scope,choice,leaves=queries(root)
    cases=labels(root)
    snippets=windows(root,scope)
    windows_by_key={}
    words=set()
    for sig,d,tab,old in cases:
        words.update(output(w,tab,d) for w in (scope[:25]if old else leaves))
        if old:continue
        for mode in (("line","word") if d else ("line",)):
            for x in snippets:
                pattern=x["pattern"]
                windows_by_key[sig,mode,pattern]=predict(pattern,tab,d,mode)
    needed=set(windows_by_key.values())
    hist,indices,locations,lex=sources(root,needed,words)
    print("lexical forms",len(words),"strings",len(needed),flush=True)
    report=[];terms=[];agreements=[];fails=defaultdict(set)
    stream_count=Counter(r["word"] for r in locations if r["method"]=="original")
    for sig,d,k,old in cases:
        h=dict(set="original25"if old else"large34",key=sig,reverse=d)
        verdict={};keys={}
        for w in (scope[:25]if old else leaves):
            word=output(w,k,d);keys[w]=word
            extra={lg+"_"+method:lex[word,method][lg]for lg in ("latin","italien")
                   for method in ("original","split","UD","UniMorph")}
            original=sum(lex[word,"original"].values())
            match=bool(original if old else sum(extra.values()))
            terms.append(dict(**h,units=w,eva=printable(w,"ZL"),frequency=int(leaves[w]["fit"])+int(leaves[w]["test"]),
                      supplied=int(w in scope[:25 if old else 34]),extra=int(w in choice),out=word,included=int(match),
                      original=original,streams=stream_count[word],**extra))
            verdict[w]=match
        for typ,seq in ([("initial16",scope[:16]),("first25",scope[:25])] if old else [
              ("first34",scope),("extra11",choice),("remainder",[w for w in leaves if w not in scope]),
              ("all",list(leaves))]):
            counts=[sum(lex[keys[w],"original"].values())for w in seq]
            freq={w:int(leaves[w]["fit"])+int(leaves[w]["test"])for w in seq}
            success=sum(verdict[w]for w in seq)
            report.append(dict(**h,scope=typ,n=len(seq),match=success,unique=len({keys[w] for w in seq}),
                       positions=sum(freq.values()),covered=sum(freq[w]for w in seq if verdict[w]),
                       original_min=min(counts),two_occurrences=sum(c>=2 for c in counts),
                       two_streams=sum(stream_count[keys[w]]>=2 for w in seq),
                       original_latin=sum(bool(lex[keys[w],"original"]["latin"])for w in seq),
                       original_italian=sum(bool(lex[keys[w],"original"]["italien"])for w in seq)))
            if typ in ("first34","initial16","first25"):assert success==len(seq)
        if old:continue
        for w in leaves:
            if not verdict[w]:fails[w].add(sig)
        for mode in (("line","word") if d else ("line",)):
            for n in range(2,6):
                for part in ("fit","test","all"):
                    items=[x for x in snippets if x["n"]==n and (part=="all"or x["part"]==part)]
                    phrases=[windows_by_key[sig,mode,x["pattern"]]for x in items]
                    count=dict(**h,order=mode,part=part,n=n,positions=len(items),
                        inputs=len(set(x["pattern"]for x in items)),strings=len(set(phrases)))
                    for layer in hist:
                        count[layer+"_hits"]=sum(hist[layer][s]>0 for s in phrases)
                        count[layer+"_unique"]=sum(hist[layer][s]>0 for s in set(phrases))
                    count["any_hits"]=sum(any(hist[layer][s] for layer in hist)for s in phrases)
                    count["any_unique"]=sum(any(hist[layer][s] for layer in hist)for s in set(phrases))
                    agreements.append(count)
    examples=[]
    for (sig,mode,p),s in sorted(windows_by_key.items()):
        z=dict(key=sig,order=mode,pattern=p,n=len(s),prediction_sha256=fingerprint(s))
        for layer in hist:
            j,i=indices[layer].get(s,("",""))
            z.update({layer+"_n":hist[layer][s],layer+"_source":j,layer+"_at":i})
        examples.append(z)
    trials=[]
    for label,obs in [("eleven",choice),("remaining",[w for w in leaves if w not in scope])]:
        minima=[]
        for n in range(1,5):
            minima=[" ".join(q) for q in combinations(obs,n) if len(set().union(*(fails[w]for w in q)))==4]
            if minima:break
        trials.append(dict(name=label,min_sets=minima,single=[w for w in obs if len(fails[w])==4]))
    out=folder(dest)
    dump(out/"counts.json",dict(sets=trials,extension=choice,old=scope))
    save(out/"summary.csv",report)
    save(out/"words.csv",terms)
    save(out/"sources.csv",locations)
    save(out/"raw.csv",printed())
    save(out/"windows.csv",snippets)
    save(out/"contexts.csv",examples)
    save(out/"sequence_summary.csv",agreements)
    return trials
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out))
