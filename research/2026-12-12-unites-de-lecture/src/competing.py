"""Transfer the frozen seven-sign candidates. Do not add new entries or values."""
from __future__ import annotations
import argparse,itertools,subprocess
from collections import Counter,defaultdict
from pathlib import Path
from study import HOME,save,read,load_rows,folder,dump,compile_cpp
from deletions import PANEL,NEW
from material import blocks
from panel7 import ALPH,info,key,read_pool
from inventories import prepare
from corpus import printable
from grid import render
from oval_rule import Index,terms
from sequences import sources

def positions(root):
    index=defaultdict(list)
    out=[]
    evidence={(r["locus"],int(r["slot"])):r for r in load_rows(root/"31-reperes/positions.csv")}
    it={l.loc:l for l in itertools.chain(*blocks("IT"))}
    for part,lines in zip(("fit","test"),blocks("ZL"),strict=True):
        for l in lines:
            s=it.get(l.loc)
            if not (l.group in ("A","B")and s and s.breaks==l.breaks and len(l.words)==len(s.words)):continue
            for j,(w,v)in enumerate(zip(l.words,s.words,strict=True),1):
                if not w or w!=v:continue
                if l.group=="B":assert evidence.pop((l.loc,j))["units"]==w
                if not set(w)<=set(ALPH+NEW):continue
                p=dict(group=l.group,part=part,sheet=l.sheet,hand=l.hand,section=l.section,
                       page=l.page,locus=l.loc,slot=j,units=w,eva=printable(w,"ZL"),
                       before=int(l.pair(j-2)),after=int(l.pair(j-1)),panel=int(w in PANEL))
                index[l.group,w].append(p)
                if set(w)<=set(ALPH):out.append(p)
    assert not evidence
    return index,out

def windows(pos):
    ref={(p["locus"],p["slot"]):p for p in pos if p["panel"]}
    out=[]
    for (loc,j),r in ref.items():
        pattern=[r["units"]]
        for n in range(2,6):
            q=ref.get((loc,j+n-1))
            if not q or not q["before"]:break
            assert ref[loc,j+n-2]["after"]
            pattern.append(q["units"])
            out.append(dict(group=r["group"],part=r["part"],locus=loc,slot=j,hand=r["hand"],sheet=r["sheet"],
                            size=n,units=".".join(pattern)))
    return out

def candidates(root,raw,pool):
    rows=load_rows(raw)
    assert len(rows)==21 and {int(r["empty_bits"])for r in rows}=={68}
    cases=[]
    for r in rows:
        rev=int(r["reverse"]);t=key(r["values"])
        assert [u for u in t if not t[u]]==["k","y"]
        words={info(w,t,rev)for w in PANEL}
        assert words<=pool
        if len(words)==24:cases.append(("two",rev,r["values"]))
    assert len(cases)==3
    for r in load_rows(root/"32-sept/identities.csv"):
        if r["threshold"]=="10"and r["family"]in ("one_null","frequent"):
            cases.append((r["family"],int(r["reverse"]),r["example"]))
    assert len(cases)==11
    results=[]
    for i,(family,rev,x)in enumerate(sorted(cases),1):
        t=key(x)
        row=dict(id=i,family=family,example=x,reverse=rev,title=info("qokCedy",t,rev))
        results.append(row)
    return results

def extension(pool,idx,cases):
    out=[]
    for rev in (0,1):
        ix=Index(word[::-1]if rev else word for word in pool)
        for c in cases:
            if c["family"]!="two" or c["reverse"]!=rev:continue
            t=key(c["example"])
            for u in NEW:
                for b in (10,5):
                    forms=sorted((w for (g,w),v in idx.items() if g=="B"and len(v)>=b and
                                  set(w)-set(ALPH)=={u} and len(w)>1),
                                 key=lambda w:(-len(idx["B",w]),w))
                    query={w:terms(w,t,u)for w in forms}
                    d=ix.intersect(sorted(query.values(),key=lambda v:-max(len(v[0]),len(v[-1]))))
                    remain=None;breaks=None
                    for w,h in query.items():
                        if remain is None:
                            remain=ix.pool.copy()if h==("","")else ix.domain(h)
                        else:remain={v for v in remain if v.join(h)in ix.pool}
                        if not remain:
                            breaks=w
                            break
                    assert d==remain
                    out.append(dict(id=c["id"],unit=u,minimum=b,forms=len(forms),
                        occurrences=sum(len(idx["B",w])for w in forms),nonempty=len(d-{""}),
                        null=int(""in d),first_break=breaks,tests=" ".join(forms),
                        candidates=" ".join(sorted(d-{""})) if len(d)<100 else ""))
        del ix
    return out

def classify(rows,needed,example,known,idx,pool):
    list_by_type=[];rates=[];out={}
    t=key(example["example"]);rev=example["reverse"];d=example["id"]
    for g,w in sorted(idx):
        if not set(w)<=set(t):continue
        v=idx[g,w]
        p=info(w,t,rev);out[w]=p
        flags={lang+"_"+method:known[p,method][lang]for method in ("original","split","UD","UniMorph")
                                      for lang in ("latin","italien")}
        assert (p in pool)==bool(sum(flags.values()))
        list_by_type.append(dict(id=d,group=g,units=w,eva=printable(w,"ZL"),prediction=p,n=len(v),
                    panel=int(w in PANEL),met=int(p in pool),first=v[0]["locus"],slot=v[0]["slot"],**flags))
    for g in ("A","B"):
        original=[r for r in rows if r["group"]==g]
        for subset in ("all","fit","test")+tuple(sorted(set(r["hand"]for r in original))):
            items=[r for r in original if subset in ("all",r["hand"],r["part"])]
            for label in ("panel","fit13","extra5","extra_low","multi_out","multi_unseen_B","single"):
                if label=="panel":sub=[r for r in items if r["panel"]]
                elif label=="fit13":sub=[r for r in items if r["units"]in needed]
                elif label=="single":sub=[r for r in items if len(r["units"])==1]
                else:
                    sub=[r for r in items if not r["panel"]and len(r["units"])>1]
                    if label=="extra5":sub=[r for r in sub if len(idx[g,r["units"]])>=5]
                    if label=="extra_low":sub=[r for r in sub if len(idx[g,r["units"]])<5]
                    if label=="multi_unseen_B":sub=[r for r in sub if ("B",r["units"])not in idx]
                if not sub:continue
                a=Counter(r["units"]for r in sub)
                bad=[w for w in a if out[w]not in pool]
                first=min(bad,key=lambda u:(-a[u],u))if bad else ""
                rates.append(dict(id=d,group=g,subset=subset,definition=label,types=len(a),n=sum(a.values()),
                         distinct=len({out[w]for w in a}),failed=len(bad),lost=sum(a[w]for w in bad),
                         missing_forms=len(set(out[w]for w in bad)),worst=first,loss=a[first],value=out.get(first,"")))
    return list_by_type,rates

def analyse(root,out,raw,pool):
    index,pos=positions(root)
    pairs=windows(pos)
    cases=candidates(root,raw,pool)
    actual=set(w for (g,w),v in index.items()if g=="B"and len(w)>1 and len(v)>=13 and set(w)<=set(ALPH))
    assert len(actual)==18
    focus=[c for c in cases if c["family"]!="one_null"]
    query=set(("i","ii","iii","iiii","iiiii","iiiiii"))
    bycase={}
    for c in cases:
        t=key(c["example"]);rev=c["reverse"]
        query.update(info(w,t,rev)for g,w in index if set(w)<=set(t))
        for s in {r["units"] for r in pairs}:
            z=tuple(info(w,t,rev)for w in s.split("."))
            for alt in (0,1):
                bycase[c["id"],s,alt]=z[::-1]if alt else z
    hist,places,src,lex=sources(root,set(bycase.values()),query-{""})
    results=[];pred=[];matches=[];lookup=[];evidence=[]
    for c in cases:
        d=c["id"]
        terms,rates=classify(pos,actual,c,lex,index,pool)
        results.extend(rates);pred.extend(terms)
        for s in sorted({v["units"]for v in pairs}):
            for alt in (0,1):
                z=bycase[d,s,alt]
                o=dict(id=d,units=s,size=len(z),reverse_groups=alt,words=" ".join(z))
                for source in hist:
                    loc,i=places[source].get(z,("",""))
                    o.update({source+"_n":hist[source][z],source+"_source":loc,source+"_token":i})
                lookup.append(o)
        for g in ("A","B"):
            for part in ("all","fit","test"):
                for n in range(2,6):
                    seq=[r["units"]for r in pairs if r["group"]==g and r["size"]==n and part in ("all",r["part"])]
                    if not seq:continue
                    for alt in (0,1):
                        z=[bycase[d,s,alt]for s in seq]
                        found={a for a in z if any(v[a]for v in hist.values())}
                        r=dict(id=d,group=g,part=part,size=n,reverse_groups=alt,
                          main=int(alt==c["reverse"]),positions=len(z),patterns=len(set(seq)),
                          outputs=len(set(z)),hits=sum(a in found for a in z),unique_hits=len(found))
                        for method,h in hist.items():
                            r[method+"_hits"]=sum(h[a]>0 for a in z)
                            r[method+"_unique"]=sum(h[a]>0 for a in set(z))
                        matches.append(r)
    for w in sorted(query-{""}):
        z=dict(word=w,found=int(w in pool))
        for name in ("original","split","UD","UniMorph"):
            samples=[r for r in src if r["word"]==w and r["method"]==name]
            z[name+"_latin"]=lex[w,name]["latin"]
            z[name+"_italien"]=lex[w,name]["italien"]
            if name!="UniMorph":z[name+"_streams"]=len(samples)
        evidence.append(z)
    extra=extension(pool,index,focus)
    output=folder(out)
    dump(output/"cases.json",cases)
    for name,rows in (("register",pos),("predictions",pred),("transfer",results),("extension",extra),
        ("windows",pairs),("contexts",lookup),("phrases",matches),("occurrences",src),
        ("forms",evidence)):
        save(output/(name+".csv"),rows)
    print(f"{len(cases)} cases, {len(query)} outputs, {len(pos)} positions, {len(pairs)} windows",flush=True)
    return cases

def run(tmp,out,root=HOME/"resultats",shared=None):
    f=shared or prepare(tmp,root)
    exe=compile_cpp("verification7",tmp)
    (tmp/"empty.txt").touch(exist_ok=False)
    subprocess.run([exe,f,"0",str(128+68),tmp/"empty.txt",tmp/"summary.csv",tmp/"rows.csv"],check=True)
    return analyse(root,out,tmp/"rows.csv",read_pool(f,root))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
