"""External genre stress test of the frozen calibration. Text is not redistributed."""
from __future__ import annotations
import argparse,itertools,tempfile,re,html,json,random
from pathlib import Path
from collections import Counter
from corpus import EXTERNAL,dump,digest,write_csv
from clear import normaliser,LETTRES
from key_controls import setup,LANGS,evaluation,compact,build
from hidden import (geometry,token_stream,as_lines,extract,keygen,encrypt,oracle,sha,ref_index,
                    find_ref,intersection,subset,sizes,SCRIPTS)
from search import lm_build,reference_spacing,SETTINGS
from transfer import call

MEDIEVAL={"latin":{"name":"coquina-a.html","url":"https://corpus.atliteg.org/testi/liber-de-coquina-a/93",
 "sha256":"03ee06d988fc73f37ce93183ef128d8786f6f5506e5c4e7ea255ec18e9df3e5e",
 "source":"Francesca Cupelloni, AtLiTeG, Liber de coquina (A), 10.35948/ATLITEG/Corpus/111",
 "license":"https://creativecommons.org/licenses/by-nc-nd/4.0/"},
 "italien":{"name":"pg33954.txt","url":"https://www.gutenberg.org/cache/epub/33954/pg33954.txt",
 "sha256":"124f23ba81ef44756d21dc4e86d1579d4d5a0e8da6304b1d4345fe8ee2146848",
 "source":"Il libro della cucina del sec. XIV, ed. Francesco Zambrini, Project Gutenberg 33954"}}


def data(folder,lang):
    v=MEDIEVAL[lang]
    raw=(Path(folder)/v["name"]).read_bytes()
    if digest(raw)!=v["sha256"]:
        raise ValueError("Recipe source changed")
    return raw.decode("utf-8-sig").splitlines()


def recipes(folder):
    t=data(folder,"latin")[266]
    assert "Cum</span> de coquina" in t and 'class="ricetta"' in t
    # Use paragraph contents only. Retain text inside the lexicon links, omit page numbers.
    t=re.sub(r'<span class="pagina"[^>]*>.*?</span>'," ",t)
    paras=re.findall(r'<p>(.*?)</p>',t)
    if len(paras)!=171:
        raise ValueError("Expected text paragraphs")
    latin=[html.unescape(re.sub(r"<[^>]+>","",q)) for q in paras]
    lines=data(folder,"italien")
    if lines[1162]!="=Dei Cauli.=" or "sirà agresto." not in lines[2782]:
        raise ValueError("Italian witness markers")
    body="\n".join(lines[1162:2783])
    pieces=re.split(r"\n\s*\n",body)
    italian=[re.sub(r"\[\d+\]","",p) for p in pieces if p.strip() and p.strip()[0] not in "=_"]
    return {lang:[tuple(w for w in map(normaliser,t.split()) if w) for t in texts if t.strip()]
            for lang,texts in zip(LANGS,(latin,italian))}


def flatten(doc):
    return [w for part in doc for w in part]


def sample(ref,old,docs):
    labels=[k for d in ref.values() for k in d]
    bodies=["".join(ws) for d in ref.values() for ws in d.values()]
    chunks=ref_index(bodies)
    seen={k+f"-{j}":"".join(q) for k,p in old.items() for j,q in enumerate(p)}
    passages={}
    audit={}
    for lang in LANGS:
        words=flatten(docs[lang])
        length=sum(map(len,words))
        for index,pct in enumerate((5,55),1):
            offset=length*pct//100
            key=f"recipe-{lang}-{index}"
            fit,a=extract(words,offset,8000)
            test,b=extract(words,offset+10000,3000)
            for part,ws in [("fit",fit),("test",test)]:
                s="".join(ws)
                hit=find_ref(chunks,bodies,s)
                if hit:
                    raise ValueError(f"Overlap {key} {labels[hit[0]]}")
                for previous,x in seen.items():
                    if intersection(x,s):
                        raise ValueError(f"Common 80-string {previous} in {key}")
                seen[key+"-"+part]=s
            passages[key]=(fit,test)
            audit[key]=dict(total=length,words=len(words),paragraphs=len(docs[lang]),source=MEDIEVAL[lang],
                          fit=a,test=b,common80=False,fit_hash=sha(fit),test_hash=sha(test))
    return passages,audit


def shift(lines):
    text="".join("".join(row) for row in lines)
    p=list(itertools.accumulate(sizes(lines)))
    end=[0]+[k+3 for k in p[:-1]]+[p[-1]]
    return [(text[a:b],) for a,b in itertools.pairwise(end)]


def concentration(cipher,mode):
    seq=token_stream(cipher,mode)
    x=Counter(c for s in seq for c in s)
    y=Counter(it for s in seq for it in itertools.pairwise(s))
    return dict(n=x.total(),glyph=x.most_common(1)[0][1]/x.total(),pairs=y.total(),
                pair=y.most_common(1)[0][1]/y.total(),
                top20=sum(v for k,v in y.most_common(20))/y.total())


def prepare(passages,corpora,res):
    count=0
    for lang,index,tr in itertools.product(LANGS,(1,2),SCRIPTS):
        seed=1213000+count
        count+=1
        label=f"recipe-{lang}-{index}"
        fit,_=subset(corpora[tr],res,"B")
        for j,kind in enumerate(("one","two","alt")):
            base=[as_lines(q,sizes(fit),random.Random(seed*100+60+i)) for i,q in enumerate(passages[label])]
            for shifted in (False,True):
                rng=random.Random(seed*100+j)
                tables=keygen(lang,"B",tr,rng)
                corpus=[shift(q) for q in base] if shifted else base
                versions=[]
                for rows in corpus:
                    cipher,plain=encrypt(rows,tables,"B",kind,rng)
                    if oracle(cipher,tables,kind)!=plain:
                        raise ValueError("Failed recovery with true key")
                    versions.append(cipher)
                desc=dict(name=label,seed=seed,key_sha256=sha(tables if kind!="one" else tables[:1]),
                    fit=geometry(versions[0]),test=geometry(versions[1]),
                    concentration={m:concentration(versions[1],m) for m in ("one","two")})
                name=f"{label}-{tr}-{kind}"+("-offset" if shifted else "")
                yield dict(id=name,lang=lang,source=lang,group="B",script=tr,kind=kind,
                       inputs=desc,shifted=shifted),versions,base[1],corpus[1]


def run(folder,base,out):
    if out.exists():
        raise FileExistsError("Fresh output required")
    ref,old,corpora,res=setup(folder)
    passages,audit=sample(ref,old,recipes(folder))
    expects=json.loads((base/"snapshot.json").read_text())
    out.mkdir(parents=True)
    dump(out/"passages.json",audit)
    tests=list(prepare(passages,corpora,res))
    summary=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"key_search")
        for lang in LANGS:
            model=Path(tmp)/lang
            lp,h=lm_build(ref[lang],model)
            if h!=expects["models"][lang]:
                raise ValueError("LM changed")
            spacer=reference_spacing(ref[lang])
            for info,versions,truth,shaped in tests:
                if info["lang"]!=lang:
                    continue
                result=evaluation(exe,model,lp,spacer,versions,shaped,SETTINGS)
                if info["shifted"]:
                    # Letter scores valid after shifting, discard the artificial word scores.
                    for v in result.values():
                        v["accuracy"]={k:u for k,u in v["accuracy"].items() if k in
                                    ("accuracy","correct","letters","all_characters","full_lines_letters","lines")}
                entry=dict(**info,result=result)
                entry["decision"]=call(entry)
                dump(out/"key_records"/(entry["id"]+".json"),entry)
                row=dict(**compact(entry),shifted=int(info["shifted"]),decision=entry["decision"])
                summary.append(row)
                m=info["kind"]
                if m!="alt":
                    print(info["id"],entry["decision"],*(round(row[m+"_"+k],4)
                          for k in ("bits","gain","letters")),flush=True)
    write_csv(out/"verdicts.csv",summary)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(a.external,a.base,a.out)
