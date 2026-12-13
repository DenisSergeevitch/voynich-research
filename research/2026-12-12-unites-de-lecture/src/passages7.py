"""Check every adjacent group of two to five tokens for each fixed weighted key."""
from __future__ import annotations
from collections import defaultdict,Counter
from pathlib import Path
from itertools import chain
import argparse
from study import HOME,load_rows,read,save,folder,dump,fingerprint
from competing import positions,windows
from sequences import sources
from siena import books,IDS
from budgets import data,info,key
from corpus import printable

def runs(root):
    _,items=positions(root)
    # Do not silently turn two surviving tokens separated by a disagreement
    # or a line break into a pair. The original integer positions are preserved.
    valid=[dict(p,panel=1)for p in items if len(p["units"])>1]
    loc={(r["locus"],r["slot"]):r for r in valid}
    assert len(loc)==len(valid)
    raw=windows(valid)
    groups=data()
    tiers={k:j for j,ii in enumerate((0,1,2))for k,a in groups.items()if a[ii]and not any(a[:ii])}
    for r in raw:
        a=r["units"].split(".")
        assert r["size"]==len(a)
        for i,w in enumerate(a):assert loc[r["locus"],r["slot"]+i]["units"]==w
        r["minimum"]=("frequent","sheet","all","new_A")[max(tiers.get(w,3)for w in a)]
    return valid,raw

def reads(root):
    items=load_rows(root/"57-frequences/tables.csv")
    old,new=({(int(r["reverse"]),r["values"],r["scope"],r["lost"],r["different"])
             for r in items if r["inventory"]==src} for src in ("old","new"))
    assert old==new
    return sorted(set((s,v)for s,v,*_ in old))

def alim(tokens,terms):
    counts=Counter()
    locations={}
    seen=Counter()
    for name,entry in books().items():
        for row,_,words in entry["records"]:
            seen.update(w for w in words if w in terms)
            for k in range(2,6):
                for i in range(len(words)-k+1):
                    a=tuple(words[i:i+k])
                    if a in tokens:
                        counts[a]+=1
                        locations.setdefault(a,(str(name)+"#"+str(row),i))
    return counts,locations,seen

def analysis(root):
    keys=reads(root)
    rows,snips=runs(root)
    words=sorted(set(r["units"]for r in rows))
    forms=sorted(set(r["units"]for r in snips))
    targets={};terms=set();stat=[];candidates=[];texts=set()
    for j,(rev,k)in enumerate(keys,1):
        t=key(k)
        pred={w:info(w,t,rev)for w in words}
        terms.update(pred.values())
        words_in="".join(sorted(set("".join(t.values()))))
        candidates.append(dict(id=j,reverse=rev,values=k,letters=words_in,
              roman=int(set(words_in)<=set("iuxlcdm")),output=info("qokCedy",t,rev)))
        for s in forms:
            p=tuple(pred[w]for w in s.split("."))
            for order in (0,1):
                z=p[::-1] if order else p
                targets[j,s,order]=z
                texts.add(z)
    catalogs,places,_,sources_by_type=sources(root,texts,terms)
    counts,locations,alim_terms=alim(texts,terms)
    catalogs["ALIM"]=counts;places["ALIM"]=locations
    layers=tuple(catalogs)
    freq=Counter((p["group"],p["units"]) for p in rows)
    bkeys={p["units"] for p in rows if p["group"]=="B"}
    provenance=[]
    for j,(rev,k)in enumerate(keys,1):
        t=key(k)
        for w in words:
            p=info(w,t,rev)
            a={label+"_"+lang:sources_by_type[p,label][lang]for label in ("original","split","UD","UniMorph")
               for lang in ("latin","italien")}
            provenance.append(dict(id=j,units=w,eva=printable(w,"ZL"),word=p,B=freq["B",w],A=freq["A",w],
                                   alim=alim_terms[p],**a))
    met={};hits=[]
    for (j,pattern,order),phrase in targets.items():
        met[j,pattern,order]={v:catalogs[v].get(phrase,0)for v in layers}
        if any(met[j,pattern,order].values()):
            r=dict(id=j,units=pattern,n=len(phrase),reverse_words=order,primary=int(order==keys[j-1][0]),
                   phrase=" ".join(phrase))
            for v in layers:
                r[v]=met[j,pattern,order][v]
                r[v+"_source"],r[v+"_offset"]=places[v].get(phrase,("",""))
            hits.append(r)
    # This is a transfer count, not a new hold-out. Both group orders are reported.
    events=[]
    for j,(rev,k)in enumerate(keys,1):
        for group in ("B","A"):
            for order in (0,1):
                for n in range(2,6):
                    active=[p for p in snips if p["group"]==group and p["size"]==n]
                    for e in active:
                        h=met[j,e["units"],order]
                        if any(h.values()):
                            events.append(dict(id=j,reverse_words=order,primary=int(order==rev),**e,
                                               phrase=" ".join(targets[j,e["units"],order]),**h))
                    def sub(use,label):
                        if not use:return
                        q=[met[j,x["units"],order]for x in use]
                        stat.append(dict(id=j,group=group,reverse_words=order,primary=int(order==rev),n=n,scope=label,
                                positions=len(use),forms=len({p["units"]for p in use}),
                                output=len({targets[j,p["units"],order]for p in use}),
                                found=sum(any(s.values())for s in q),
                                **{v:sum(s[v]>0 for s in q)for v in layers}))
                    sub(active,"all")
                    if group=="A":sub([r for r in active if set(r["units"].split("."))-bkeys],"unseen_B")
                    else:
                        sub([r for r in active if r["minimum"]=="frequent"],"frequent")
                        sub([r for r in active if r["minimum"]in ("frequent","sheet")],"sheet")
                        sub([r for r in active if r["minimum"]!="frequent"],"outside")
    meta=dict(spellings=len(terms),unique_phrases=len(texts),forms=len(forms),keys=len(keys),
        matched_predictions=len(hits),matched_window_keys=len(events),spans=len(snips),register_sha256=fingerprint(rows),
        layers=list(layers),primary_max_length=max((r["size"]for r in events if r["primary"]),default=0))
    return meta,candidates,stat,hits,events,snips,provenance

def run(out,root=HOME/"resultats"):
    meta,candidates,stat,hits,events,snips,provenance=analysis(root)
    out=folder(out)
    dump(out/"meta.json",meta)
    for name,values in (("tables",candidates),("counts",stat),("windows",snips),("sources",provenance)):
        save(out/(name+".csv"),values)
    for name,values in (("matches",hits),("occasions",events)):
        save(out/(name+".csv"),values,columns=list(values[0])if values else ["id","units","phrase"])
    print(meta,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    run(p.parse_args().out)
