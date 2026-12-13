"""Where the sample outputs actually occur, distinguishing entries from prose."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import argparse,re
from study import HOME,EXTRA,load_rows,read,save,dump,digest,folder
from grid import normaliser
from lexicons import each_original
from sequences import ud_sentences
from siena import books
from joint import parse

def run(out,root=HOME/"resultats"):
    folder1=root/"63-deux-pages"
    base=load_rows(folder1/"keys.csv")
    old,new=([r for r in base if r["inventory"]==src]for src in ("old","new"))
    assert all(({j:v for j,v in a.items()if j!="inventory"}==
                {j:v for j,v in b.items()if j!="inventory"})for a,b in zip(old,new,strict=True))
    pairs=load_rows(root/"59-suites/occasions.csv")
    samples={tuple(r["phrase"].split())for r in pairs if r["id"]=="3"and r["primary"]=="1"}
    free=load_rows(root/"62-sans-ancre/keys.csv")
    unanchored=next(r for r in free if r["page"]=="f108r"and r["inventory"]=="old")
    words=set((unanchored["output"]+" "+unanchored["full"]).split())
    candidates=load_rows(root/"61-conflits/dropping.csv")
    words.update(w for r in candidates for w in (r["output"]+" "+r["attested"]).split())
    words.update({"saluiti","saluii","saluti","saliua","saldiua","dia","diario","diaria","daliua","adiua","alda"})
    groups=load_rows(folder1/"summary.csv")
    profile=load_rows(folder1/"predictions.csv")
    locs=load_rows(root/"60-regions/positions.csv")
    docs=read(folder1/"sets.json")
    extra=[r for r in locs if r["page"]in ("f106r","f108r")and
           (r["locus"],r["slot"]) not in {(s["locus"],s["slot"])for s in load_rows(
               root/"61-conflits/positions.csv")}]
    assert len(extra)==22 and len({r["units"]for r in extra}-docs["two_pages"].keys())==9
    regressions=[];best=[];ids=set();differences=[]
    for inv in ("old","new"):
        for term in sorted(set(docs["full_pages"])-docs["two_pages"].keys()):
            batch=[r for r in profile if r["inventory"]==inv and r["units"]==term]
            assert len(batch)==len(old)
            bad=Counter(a["output"]for a in batch if a["known"]=="0")
            regressions.append(dict(inventory=inv,units=term,tables=len(old),missed=bad.total(),
                         different=len(bad),outputs=" ".join(sorted(bad))))
            if term=="keodky":words.update(bad)
        for m in ("0","1","2"):
            for restriction in ("all","nonroman"):
                for scope in docs:
                    rows=[r for r in groups if r["inventory"]==inv and r["scope"]==scope and r["model"]==m
                         and (restriction=="all"or (set(old[int(r["id"])-1]["letters"])-set("iuxlcdm")))]
                    n=min(int(r["lost"])for r in rows)
                    t=[r for r in rows if int(r["lost"])==n]
                    max_dist=max(int(r["distinct"])for r in t)
                    z=next(r for r in t if int(r["distinct"])==max_dist)
                    if len(t)<10:ids.update(r["id"]for r in t)
                    best.append(dict(inventory=inv,model=m,subset=restriction,scope=scope,
                                 candidates=len(rows),size=z["types"],positions=z["n"],least_loss=n,
                                 tied=len(t),different_at_best=max_dist,example=z["id"]))
    words.update(r["output"]for r in profile if r["id"]in ids and r["inventory"]=="old"and int(r["full_pages"]))
    words.update(w for p in samples for w in p)
    words.discard("")
    refs=[];phrases=[];total=Counter()
    def inventory(label,name,language,tokens):
        counts=Counter();first={}
        for j,w in enumerate(tokens):
            if w in words:
                counts[w]+=1;first.setdefault(w,j)
                if j+1<len(tokens)and (w,tokens[j+1])in samples:
                    phrases.append(dict(layer=label,document=name,language=language,start=j,
                       pair=" ".join(tokens[j:j+2]),left=" ".join(tokens[max(0,j-2):j]),
                       right=" ".join(tokens[j+2:j+4])))
        for w in sorted(counts):
            total[w,label]+=counts[w]
            refs.append(dict(word=w,layer=label,document=name,language=language,n=counts[w],first=first[w]))
    for r,raw,a,b in each_original(root):
        for x,ls in (("original",a),("split",b)):inventory(x,r["index"],r["language"],ls)
    for code,book in books().items():
        for ix,a,b in book["records"]:
            for layer,z in (("ALIM",a),("ALIM_split",b)):inventory(layer,f"{code}#{ix}","latin",z)
    morph=[]
    for name,meta in sorted(read(HOME/"EXTENSION.json")["files"].items()):
        raw=(EXTRA/name).read_bytes();assert digest(raw)==meta["sha256"]
        if name.endswith(".conllu"):
            lang="latin"if "Latin"in meta["repo"]else "italien"
            for no,sent in enumerate(ud_sentences(name),1):inventory("UD",f"{name}#{no}",lang,sent)
            continue
        for j,s in enumerate(raw.decode("utf-8-sig").splitlines(),1):
            if not s or s.startswith("#"):continue
            lemma,form,features=s.split("\t")
            for kind,v in (("lemma",lemma),("paradigm",form)):
                if any(c.isspace()for c in v):continue
                w=normaliser(v)
                if w in words:
                    total[w,kind]+=1
                    morph.append(dict(word=w,layer=kind,file=name,line=j,lemma=lemma,form=form,features=features))
    counts=[dict(word=w,**{k:total[w,k]for k in ("original","split","UD","ALIM","ALIM_split","lemma","paradigm")})
            for w in sorted(words)]
    for r in counts:
        if r["word"]in (unanchored["output"]+" "+unanchored["full"]).split():
            print(r,flush=True)
    out=folder(out)
    for key,vals in (("forms",counts),("texts",refs),("morphology",morph),("pairs",phrases),
                  ("other_positions",extra),("missed",regressions),("optima",best)):
        save(out/(key+".csv"),vals)
    dump(out/"samples.json",dict(pairs=sorted(samples),words=sorted(words),keys=sorted(ids,key=int)))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
