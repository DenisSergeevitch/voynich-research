"""Audit the locked decoder against formulaic, legible texts unseen in solver calibration."""
from pathlib import Path
import argparse,itertools,random,zipfile,json,tempfile
from collections import Counter
from holdout import edition,RES,EXTERNAL,VPL,LETTRES,normaliser,digest,build,write_csv,dump
from key_controls import setup,evaluation,LANGS
from hidden import (as_lines,encrypt,keygen,oracle,extract,intersection,ref_index,find_ref,
                    subset,sizes,SCRIPTS,sha,geometry)
from search import lm_build,reference_spacing,logscore,shuffled,SETTINGS
from transfer import call

def stimuli(folder,ref):
    index={}
    for lang,code in zip(LANGS,VPL):
        books={b:(s,dict(zip(cv,locs))) for b,s,locs,cv,_ in edition(folder,code)}
        with zipfile.ZipFile(folder/(code+"_vpl.zip")) as z:
            txt=z.read(code+"_vpl.txt").decode("utf-8-sig").splitlines()
        for book,a,b in ([("DAN",0,"3:51"),("PSA",70000,"135:1")] if lang=="latin" else
                       [("EZR",10000,"2:1"),("PSA",70000,"136:1")])+[("GEN",6000,34000),("EXO",6000,34000)]:
            text,starts=books[book]
            words=[w for row in txt if row.startswith(book+" ") for w in
                     map(normaliser,row.split(" ",2)[2].split()) if w]
            if "".join(words)!=text:
                raise ValueError("Edition normalization mismatch")
            fit,f=extract(words,a,8000)
            test,t=extract(words,starts[b] if isinstance(b,str) else b,3000)
            if min(t["end"],f["end"])>max(t["start"],f["start"]):
                raise ValueError("Overlapping fit/test")
            label=lang+"-"+book
            index[label]=(dict(lang=lang,source=code,book=book,fit=f,test=t,requested=b,
                               fit_sha256=sha(fit),test_sha256=sha(test),overlap=[]),fit,test)
    strings={f"{label}-{j}":"".join(q) for label,(_,a,b) in index.items() for j,q in enumerate((a,b))}
    docs=["".join(ws) for v in ref.values() for ws in v.values()]
    chunks=ref_index(docs)
    for ident,s in strings.items():
        key=ident.rsplit("-",1)[0]
        if find_ref(chunks,docs,s):
            index[key][0]["overlap"].append([ident,"reference"])
        for tag,y in strings.items():
            if tag!=ident and intersection(s,y):
                index[key][0]["overlap"].append([ident,tag])
    return index

def check_plain(lines,lp):
    true=["".join(row) for row in lines]
    d=logscore(true,lp)
    shuffled_costs=[logscore(shuffled(true,16470+j),lp)["bits"] for j in range(5)]
    gain=sum(shuffled_costs)/5-d["bits"]
    counts=Counter(x for row in true for x in itertools.pairwise(row))
    top=sum(t for k,t in counts.most_common(50))/counts.total()
    return dict(oracle_bits=d["bits"],oracle_gain=gain,oracle_pass=int(d["bits"]<=3.5 and gain>=4),
                pairs50_fraction=top)

def run(folder,out,baseline):
    if out.exists():
        raise FileExistsError(out)
    ref,_,corpora,res=setup(folder)
    passages=stimuli(folder,ref)
    snap=json.loads((baseline/"snapshot.json").read_text())
    out.mkdir(parents=True)
    dump(out/"passages.json",{k:meta for k,(meta,_,_) in passages.items()})
    summary=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"key_search")
        seed=1214200
        for lang in LANGS:
            model=Path(tmp)/lang
            lp,h=lm_build(ref[lang],model)
            if snap["models"][lang]!=h:
                raise ValueError("Reference model changed")
            spacer=reference_spacing(ref[lang])
            for name,(meta,fit,test) in passages.items():
                if meta["lang"]!=lang:
                    continue
                for tr in SCRIPTS:
                    base,_=subset(corpora[tr],res,"B")
                    plain=[as_lines(ws,sizes(base),random.Random(seed*100+60+i))
                           for i,ws in enumerate([fit,test])]
                    oracle_check=check_plain(plain[1],lp)
                    for j,kind in enumerate(("one","two","alt")):
                        rng=random.Random(seed*100+j)
                        tables=keygen(lang,"B",tr,rng)
                        cipher=[]
                        for lines in plain:
                            version,truth=encrypt(lines,tables,"B",kind,rng)
                            if oracle(version,tables,kind)!=truth:
                                raise ValueError("Incorrect oracle")
                            cipher.append(version)
                        scores=evaluation(exe,model,lp,spacer,cipher,plain[1],SETTINGS)
                        id=name+"-"+tr+"-"+kind
                        record=dict(id=id,group="B",lang=lang,script=tr,kind=kind,seed=seed,
                             key_sha256=sha(tables[:1] if kind=="one" else tables),
                             fit=geometry(cipher[0]),test=geometry(cipher[1]),result=scores,**oracle_check)
                        choice=call(record)
                        record["decision"]=choice
                        dump(out/"key_records"/(id+".json"),record)
                        actual=scores.get(kind,{})
                        a=actual.get("accuracy",{})
                        target="abstain" if kind=="alt" else kind
                        summary.append(dict(id=id,source=meta["source"],book=meta["book"],
                            group="formula" if meta["book"] not in ("GEN","EXO") else "comparison",
                            conflict=int(bool(meta["overlap"])),lang=lang,script=tr,kind=kind,
                            decision=choice,expected=target,pass_decision=int(choice==target),
                            letters=a.get("letters",""),correct=a.get("correct",""),accuracy=a.get("accuracy",""),
                            exact_words=a.get("word_accuracy",""),cost=actual.get("score",{}).get("bits",""),
                            gain=actual.get("order_gain",""),missing=actual.get("missing_letters",""),
                            **oracle_check))
                    seed+=1
                    print(name,tr,flush=True)
    if seed!=1214216:
        raise ValueError("Missing cases")
    write_csv(out/"verdicts.csv",summary)
    print(Counter((q["conflict"],q["group"],q["kind"],q["decision"]) for q in summary))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--base",type=Path,default=RES/"19-cles")
    a=p.parse_args()
    run(a.external,a.out,a.base)
