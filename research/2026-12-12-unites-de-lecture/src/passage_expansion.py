"""Adjoining output words of fixed tables. Preserve file, sentence and ALIM boundaries."""
from __future__ import annotations
import argparse
from pathlib import Path
from collections import Counter,defaultdict
from study import HOME,read,load_rows,folder,save,dump,digest
from more_letters import sets
from word_support import indexed,predictions
from blocks108 import references
from siena import books

def streams(root,source):
    # Raw words for the new sources were already normalized and fingerprinted
    # in stage 74. Reload only those streams and their two boundary tracks.
    expected=load_rows(root/"74-bibliotheque/references.csv")
    with (source/"books.txt").open()as f,(source/"limits.txt").open()as lengths:
        for r,line in zip(expected,f,strict=True):
            i,s=line.split()
            assert i==r["id"]and digest(s.encode())==r["sha256"]
            for label in ("standard","split"):
                sizes=[int(v)for v in next(lengths).split()]
                assert len(sizes)==int(r[label])and min(sizes)>0 and sum(sizes)==len(s)
                p=0;ws=[]
                for w in sizes:
                    ws.append(s[p:p+w]);p+=w
                yield "added",label,r["reference"],ws
        assert not lengths.read()
    for kind,name,lang,a,b in references(root):
        if kind=="ALIM":continue
        yield kind,"standard",name,a
        if kind!="UD":yield kind,"split",name,b
    for code,entry in books().items():
        for paragraph,a,b in entry["records"]:
            yield "ALIM","standard",str(code)+"#"+paragraph,a
            yield "ALIM","split",str(code)+"#"+paragraph,b

def enumerate_phrases(root,forms):
    terms=sorted({u for s in forms for u in s.split(".")})
    for n,r in indexed(root):
        vals=predictions(r,terms)
        for form in forms:
            x=tuple(vals[g]for g in form.split("."))
            for order in (0,1):
                yield n,r,form,order,x[::-1]if order else x

def scan(seq,first,candidates):
    # End indices are exclusive. Do not match past the current source unit.
    n=len(seq)
    for j,w in enumerate(seq):
        if w not in first:continue
        for size in first[w]:
            if j+size>n:continue
            z=tuple(seq[j:j+size])
            if z in candidates:yield j,z

def run(tmp,out,root=HOME/"resultats",source=None):
    full=sets(source,root)["expanded"]
    raw=load_rows(root/"59-suites/windows.csv")
    assert len(raw)==341
    forms=sorted({r["units"]for r in raw})
    positions=defaultdict(list)
    for s in raw:positions[s["units"]].append(s)
    candidates=set();first=defaultdict(set)
    k=0;m=0;v=0
    for n,r,form,order,phrase in enumerate_phrases(root,forms):
        k+=1
        if not all(phrase):continue
        v+=1
        if not all(w in full for w in phrase):continue
        m+=1
        candidates.add(phrase);first[phrase[0]].add(len(phrase))
    print("predicted",k,v,m,len(candidates),flush=True)
    # Every monitored token belongs to 'expanded', verified during the scan.
    f={w:sorted(s) for w,s in first.items()}
    hits=Counter();counts=Counter();words=Counter()
    locations=defaultdict(list);matched=set();all_long=[]
    for kind,layer,doc,seq in streams(root,source):
        counts[kind,layer]+=1
        words[kind,layer]+=len(seq)
        assert all(w in full for w in seq)
        for j,z in scan(seq,f,candidates):
            matched.add(z);hits[z,kind,layer]+=1
            row=dict(phrase=" ".join(z),size=len(z),section=kind,mode=layer,reference=doc,
                 offset=j,previous=seq[j-1]if j else "",following=seq[j+len(z)]if j+len(z)<len(seq)else "")
            if len(locations[z,kind,layer])<1:locations[z,kind,layer].append(row)
            if len(z)>=3:all_long.append(row)
    print("matched",len(matched),len(all_long),flush=True)
    assert counts["added","standard"]==counts["added","split"]==2107
    assert counts["library","standard"]==counts["library","split"]==192
    assert counts["UD","standard"]==5142
    stats=[dict(section=x,mode=y,streams=counts[x,y],words=words[x,y])for x,y in sorted(counts)]
    keys=defaultdict(set);summary=Counter();actual=Counter();long=[];grouped=defaultdict(Counter);examples=[]
    for n,r,form,order,phrase in enumerate_phrases(root,forms):
        primary=int(order==int(r["reverse"]))
        name=r["panel"]
        found=phrase in matched
        size=len(phrase)
        if found:
            got=dict(table=n,panel=name,values=r["values"],reverse=r["reverse"],order=order,primary=primary,
                   units=form,size=size,phrase=" ".join(phrase),
                   **{x+"_"+y:hits[phrase,x,y]for x,y in sorted(counts)})
            examples.append(got)
        for point in positions[form]:
            group=point["group"]
            spec=name,group,primary,size
            summary[spec]+=1
            if not found:continue
            keys[spec].add(n);actual[spec]+=1
            grouped[n,primary,group][size]+=1
            if size>=3:long.append(dict(**got,locus=point["locus"],slot=point["slot"],group=group))
    assert sum(summary.values())==len(raw)*2*len(list(indexed(root)))
    total=[dict(panel=a,group=b,primary=c,size=d,attempts=summary[a,b,c,d],
            hits=actual[a,b,c,d],tables=len(keys[a,b,c,d]))for a,b,c,d in sorted(summary)]
    observations=[dict(table=k,primary=j,group=g,**{"n"+str(i):v[i]for i in range(2,6)})
             for (k,j,g),v in sorted(grouped.items())]
    assert k==len(forms)*2*len(list(indexed(root)))
    summary_doc=dict(positions=len(raw),templates=len(forms),tables=len(list(indexed(root))),predictions=k,
          nonempty=v,admissible=m,distinct=len(candidates),hits=len(matched),long=len(all_long))
    out=folder(out)
    for title,arr in (("sources",stats),("keys",observations),("coverage",total),("matched",examples),
           ("first",[q[0]for _,q in sorted(locations.items())]),("long",long),("originals",all_long)):
        save(out/(title+".csv"),arr,columns=list(arr[0])if arr else ["phrase"])
    dump(out/"summary.json",summary_doc)
    print(summary_doc,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,source=a.source)
