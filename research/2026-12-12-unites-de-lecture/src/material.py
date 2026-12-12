"""Book selection, source disjointness and fixed physical splits."""
from __future__ import annotations
import argparse,re,html,sys
from itertools import chain
from collections import Counter
from pathlib import Path
from study import PRIOR,HOME,EXTERNAL,read,dump,save,folder,extra,digest,fingerprint
from corpus import read_ivt,printable
from hidden import streams,extract,ref_index,find_ref,intersection,sizes,head
from boundary import clean
from clear import normaliser

LENGTH={"short":3600,"long":8000}
TARGET=3000
DIST={"short":5200,"long":9600}
START={0:(8000,38000),1:(72000,132000),2:(184000,213000),3:(2000,17000),4:(36000,50000)}
NAMES={"latin":("celsus","abelard"),"italien":("artusi","boccaccio")}
LANGS=tuple(NAMES)
STRATA={"A":("A",None,"short"),"A1":("A","1","short"),"B":("B",None,"long"),
        "B2":("B","2","long"),"B3":("B","3","long")}

def out_of_domain():
    doc=extra("historia.html")
    para=[html.unescape(x.strip()) for x in re.findall(r"<p>(.*?)</p>",doc,re.I|re.S)
          if "<table" not in x.lower() and not x.strip().isupper()]
    assert len(para)==73 and para[0].startswith("Sepe humanos") and para[-1].endswith("Vale.")
    latin=" ".join(para)
    data=extra("pg47565.txt","utf-8-sig").splitlines()
    assert data[106].startswith("«Ruppemi") and "FINE DEL SECONDO VOLUME" in data[9725]
    italian=" ".join(t for t in data[106:9725] if not t.strip().isupper()
              and not t.strip().startswith("[Nota: Lez.") and not t.strip().isdigit())
    return {author:[w for w in map(normaliser,text.split()) if w]
            for author,text in (("abelard",latin),("boccaccio",italian))}

def technical(tech):
    return {"celsus":tech["latin:celsus"],"artusi":tech["italien:59047"],**out_of_domain()}

def seen(tech):
    existing={}
    for n,cases in [(17,read(PRIOR/"17-passages/passages.json")["cases"]),
                    (33,read(PRIOR/"33-role-q/passages.json"))]:
        for k,v in cases.items():
            author="celsus" if "latin" in k else "artusi"
            for side in ("fit","test"):
                p=v[side]
                w,_=extract(tech[author],p["start"],p["chars"])
                # Phase 17 and 33 use the same JSON serialization.
                assert fingerprint(w)==v[side+"_hash"]
                existing[str(n)+"-"+k+"-"+side]="".join(w)
    return existing

def material():
    refs,old=streams(EXTERNAL)
    tech=technical(old)
    previous=seen(tech)
    return refs,tech,previous

def plan():
    refs,tech,previous=material()
    books={k:"".join(v) for d in refs.values() for k,v in d.items()}
    # Index consecutive text within each book only, no cross-book substring.
    names=list(books)+list(previous)
    texts=list(books.values())+list(previous.values())
    recs={}
    accepted={}
    matches=[]
    for n in (80,60,40):
        idx=ref_index(texts,k=n//2)
        def check(label,row,x,include):
            m=find_ref(idx,texts,x,k=n//2)
            if m:matches.append(dict(width=n,id=label,part=row,hit=names[m[0]],
                                     at=m[1],offset=m[2]))
            for k,q in include.items():
                if intersection(x,q,n=n):
                    matches.append(dict(width=n,id=label,part=row,hit=k,at="",offset=""))
        if n==80:
            for i,starts in START.items():
                for lang in LANGS:
                    author=NAMES[lang][int(i>=3)]
                    words=tech[author]
                    for size,offset in zip(LENGTH,starts,strict=True):
                        tag=f"{lang}-{size}-{i}"
                        base=dict(id=tag,set="pilot" if i==0 else "final",index=i,lang=lang,size=size,author=author)
                        for shift in range(7):
                            try:
                                a,fit=extract(words,offset+1000*shift,LENGTH[size])
                                b,test=extract(words,offset+1000*shift+DIST[size],TARGET)
                            except ValueError:
                                break
                            v=len(matches)
                            check(tag+"-try"+str(shift),"fit","".join(a),accepted)
                            check(tag+"-try"+str(shift),"test","".join(b),{**accepted,tag+"-fit":"".join(a)})
                            if v==len(matches):
                                recs[tag]=dict(**base,accepted=True,shift=shift,fit=fit,test=test,
                                               fit_hash=fingerprint(a),test_hash=fingerprint(b))
                                accepted[tag+"-fit"]="".join(a)
                                accepted[tag+"-test"]="".join(b)
                                break
                        if tag not in recs:
                            recs[tag]=dict(**base,accepted=False)
        else:
            prior={}
            for name,x in accepted.items():
                tag,part=name.rsplit("-",1)
                check(tag,part,x,prior)
                prior[name]=x
        del idx
    return dict(cases=recs,overlaps=matches,old_passages=len(previous),
                sources={a:dict(words=len(ws),letters=sum(map(len,ws)),sha256=fingerprint(ws))
                for a,ws in tech.items()},
                training={k:dict(letters=len(x),sha256=digest(x.encode())) for k,x in books.items()})

def blocks(tr="ZL"):
    data,c=read_ivt(tr,EXTERNAL)
    plan=read(PRIOR/"01-inventaire/split.json")
    fit,test=set(plan["fit"]),set(plan["test"])
    assert not fit&test and (len(fit),len(test))==(26,22)
    for l in data:
        assert plan["folio_to_sheet"][l.folio]==l.sheet and l.sheet in fit|test
    return [l for l in data if l.sheet in fit],[l for l in data if l.sheet in test]

def group(a,b,tag):
    g,h,size=STRATA[tag]
    good=lambda l:l.group==g and (h is None or l.hand==h) and clean(l)
    u,v=([l for l in z if good(l)] for z in (a,b))
    count=0
    for i,l in enumerate(u):
        count+=sum(map(len,l.words))
        if count>=LENGTH[size]:break
    if count<LENGTH[size] or not v:raise ValueError(("size",tag,count))
    return u[:i+1],v,u[i+1:]

def rows(lines):
    return ["".join(l.words) for l in lines]

def summary(lines):
    z=rows(lines)
    return dict(lines=len(lines),signs=sum(map(len,z)),types=len(set("".join(z))),
               sheets=len({l.sheet for l in lines}),faces=len({l.page for l in lines}),
               loci_hash=fingerprint([l.loc for l in lines]),data_hash=fingerprint(z))

def population():
    totals=[];detail=[]
    for tr in ("ZL","IT"):
        a,b=blocks(tr)
        for tag,(g,h,size) in STRATA.items():
            parts=group(a,b,tag)
            for kind,ls in zip(("fit","test","spare_fit"),parts,strict=True):
                totals.append(dict(source=tr,stratum=tag,size=size,part=kind,**summary(ls)))
                for l in ls:
                    detail.append(dict(source=tr,stratum=tag,part=kind,sheet=l.sheet,locus=l.loc,
                        hand=l.hand,section=l.section,signs=sum(map(len,l.words)),groups=len(l.words)))
    return totals,detail

def passages(series,path=HOME/"resultats/02-materiel"):
    refs,orig=streams(EXTERNAL)
    records=read(Path(path)/"passages.json")["cases"]
    tech=technical(orig)
    dataset={}
    for name,s in sorted(records.items()):
        if s["set"]!=series or not s["accepted"]:continue
        pair=[]
        for k in ("fit","test"):
            meta=s[k]
            ws,info=extract(tech[s["author"]],meta["start"],meta["chars"])
            if meta!=info or fingerprint(ws)!=s[k+"_hash"]:
                raise ValueError("Changed passage "+name)
            pair.append(ws)
        dataset[name]=(s,*pair)
    return refs,dataset

def run(dest):
    out=folder(dest)
    totals,detail=population()
    save(out/"population.csv",totals)
    save(out/"loci.csv",detail)
    doc=plan()
    dump(out/"passages.json",doc)
    print("Reserved",sum(w["accepted"] for w in doc["cases"].values()),"of",len(doc["cases"]))
    print("Shifted or unavailable",[(k,v.get("shift"))for k,v in doc["cases"].items() if v.get("shift")!=0])
    print("Overlap log",Counter(p["width"] for p in doc["overlaps"]))
    print("Signed passages checked",doc["old_passages"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True)
    run(p.parse_args().out)
