"""Blind controls for four rival readings of group-initial qo. No fitting on answers."""
from pathlib import Path
from itertools import product
from collections import Counter,defaultdict
import argparse,json,random,tempfile
from corpus import EXTERNAL,HOME,digest,dump,write_csv,read_ivt
from hidden import (extract,intersection,ref_index,find_ref,as_lines,subset,sizes,head,
                    TRAIN,TEST,sha,geometry)
from key_controls import setup,build,LANGS
from clear import LETTRES
from search import lm_build,readout,recover,apply,logscore,SETTINGS
from simulate import sim_data,generator_module

PRIORITY=("N","D","L","S")
TYPES=(*PRIORITY,"alt","mix")
RES=HOME/"resultats"
CODES="abcdefghijklmnp rstuvwxyzABCDEFTK".replace(" ","").replace("q","")
if len(set(CODES))!=len(CODES) or any(x in CODES for x in "oq"):
    raise ValueError("Reserved symbols")

def passage_plan(ref,known,folder):
    from clear import tech
    from recipes import recipes,sample
    old,_=sample(ref,known,recipes(folder))
    text=tech(folder)
    existing={k+str(i):"".join(words) for d in [known,old] for k,paired in d.items()
              for i,words in enumerate(paired)}
    body=["".join(ws) for doc in ref.values() for ws in doc.values()]
    chunks=ref_index(body)
    cases={}
    for lang in LANGS:
        words=next(v for k,v in text.items() if k.startswith(lang+":"))
        for i,start in enumerate([440000,465000,490000,515000]):
            label=lang+"-"+"AB"[i//2]+str(i%2+1)
            g="AB"[i//2]
            fit,f=extract(words,start,TRAIN[g])
            test,t=extract(words,start+11000,TEST)
            for j,part in enumerate([fit,test]):
                s="".join(part)
                if find_ref(chunks,body,s):
                    raise ValueError("Reference overlap "+label)
                for k,prev in existing.items():
                    if intersection(s,prev):
                        raise ValueError("Overlap "+label+" with "+k)
                existing[label+str(j)]=s
            cases[label]=(dict(fit=f,test=t,source=lang,group=g,overlap80=False,
                               fit_hash=sha(fit),test_hash=sha(test)),fit,test)
    return cases

def table(o,lang,g,rng):
    symbols=CODES[:(27 if g=="A" else 29)]
    basic=LETTRES.replace(o,"")
    common=("ei uatsrnmocdlp" if lang=="latin" else "eaoitl nrcusdm").replace(" ","").replace(o,"")
    values=list(basic)+rng.sample(common,len(symbols)-len(basic))
    rng.shuffle(values)
    return {"o":o,**dict(zip(symbols,values))}

def inverted(tab):
    v=defaultdict(list)
    for k,x in tab.items():
        v[x].append(k)
    return v

def tokenize(word,hyp):
    if not word.startswith("qo") or hyp=="L":
        return word
    if hyp=="N":
        return word[1:]
    if hyp=="D":
        return "~"+word[2:]
    if hyp=="S":
        return "".join(chr(0xe000+ord(x)) for x in word[1:])
    raise ValueError(hyp)

def rendered(lines,hyp):
    return [tuple(tokenize(w,hyp) for w in line) for line in lines]

def family(lang,g,i,seed):
    rng=random.Random(seed)
    bigram=(("qu","in") if lang=="latin" else ("te","la"))[i]
    if bigram=="in":
        # Require a vowel in the second position for the Latin alternative too.
        bigram="ti"
    other=rng.choice(("eiua" if lang=="latin" else "eaio").replace(bigram[1],""))
    ref=table(bigram[1],lang,g,rng)
    alt=table(other,lang,g,rng)
    return bigram,other,ref,alt

def encode(lines,kind,key,g,rng):
    bigram,other,ref,alt=key
    r,a=inverted(ref),inverted(alt)
    cipher=[]
    gold=[]
    for words in lines:
        source="".join(words)
        if kind=="mix":
            temp=list(source)
            rng.shuffle(temp)
            source="".join(temp)
        pos=0
        row=[]
        original=[]
        while pos<len(source):
            cap=rng.randint(3,7)
            marker=source.startswith(bigram,pos) if kind=="L" else (
               source[pos]==(bigram[1] if kind in ("N","mix") else other) and rng.random()<
               (.27 if g=="A" else .52))
            advance=(2 if kind=="L" else 1) if marker else 0
            stop=min(pos+cap,len(source))
            for j in range(pos+max(advance,1),stop):
                if (kind=="L" and source.startswith(bigram,j)) or (
                   kind!="L" and source[j] in (other,bigram[1]) and rng.random()<.83):
                    stop=j
                    break
            rv=a if (marker and kind=="S") or (not marker and kind=="alt" and len(row)%2==1) else r
            clear=source[pos:stop]
            token=("qo" if marker else "")+"".join(rng.choice(rv[c]) for c in clear[advance:])
            if marker and kind=="L":
                assert clear[:2]==bigram
            if marker and kind in ("D","S","alt"):
                assert clear[:1]==other
            if marker and kind in ("N","mix"):
                assert clear[:1]==bigram[1]
            if not marker:
                assert not token.startswith("qo")
            row.append(token)
            original.append(clear)
            pos=stop
        if "".join(original)!=source:
            raise ValueError("Source shape mismatch")
        cipher.append(tuple(row))
        gold.append(tuple(original))
    if kind in PRIORITY:
        oracle=dict(ref)
        if kind=="L":
            oracle["q"]=bigram[0]
        if kind=="D":
            oracle["~"]=other
        if kind=="S":
            oracle.update({chr(0xe000+ord(k)):v for k,v in alt.items()})
        check=[[ "".join(oracle[x] for x in token) for token in line] for line in rendered(cipher,kind)]
        if [tuple(line) for line in check]!=gold:
            raise ValueError("Incorrect key construction")
    return cipher,gold

def instances(passages,corpora,res):
    for j,(name,(meta,fit,test)) in enumerate(passages.items()):
        lang=meta["source"]
        g=meta["group"]
        rows,_=subset(corpora["ZL"],res,g)
        seed=1215000+j
        layout=[as_lines(ws,sizes(rows),random.Random(seed*100+90+i)) for i,ws in enumerate([fit,test])]
        for idx,kind in enumerate(TYPES):
            key=family(lang,g,j%2,seed*100+idx)
            rng=random.Random(seed*100+30+idx)
            tr,_=encode(layout[0],kind,key,g,rng)
            te,truth=encode(layout[1],kind,key,g,rng)
            yield dict(id=name+"-"+kind,lang=lang,group=g,kind=kind,seed=seed,
                       key_hash=sha(key),fit=geometry(tr),test=geometry(te)),tr,te,truth
    raw=corpora["ZL"]
    for seed in (1215088,1215089):
        tr,te,_=sim_data([l for l in raw if l.sheet not in res],[l for l in raw if l.sheet in res],
                         seed,generator_module())
        for g in "AB":
            a,b=subset(tr+te,res,g)
            a=head(a,TRAIN[g])
            b=head(b,TEST)
            for lang in LANGS:
                yield dict(id=f"{lang}-{g}-{seed}-copy",lang=lang,group=g,kind="copy",
                           seed=seed,key_hash=None,fit=geometry(a),test=geometry(b)),a,b,None

def stats(lines):
    words=[w for row in lines for w in row]
    return dict(groups=len(words),qo=sum(w.startswith("qo") for w in words),
                o=sum(w.startswith("o") for w in words),other_q=sum(w.count("q")-int(w.startswith("qo"))
                for w in words),carrier_lines=sum(any(w.startswith("qo") for w in l) for l in lines))

def adjudicate(metrics,n):
    viable=[]
    for h in PRIORITY:
        s=metrics[h]
        if (s["score"]["bits"]<=3.5 and s["order_gain"]>=4 and s["missing_letters"]/s["letters"]<=.01
            and s["carrier_cost"] is not None):
            viable.append(h)
    if n<20 or not viable:
        return "abstain",viable,"insufficient" if n<20 else "scores"
    low=min(metrics[k]["carrier_cost"] for k in viable)
    close=[h for h in viable if metrics[h]["carrier_cost"]<=low+.015]
    if len({metrics[k]["clear_sha256"] for k in close})!=1:
        return "abstain",viable,"different readings"
    return close[0],viable,"single" if len(close)==1 else "identical"

def assess(exe,model,lp,train,test):
    metrics={}
    outputs={}
    for hyp in PRIORITY:
        fit,held=rendered(train,hyp),rendered(test,hyp)
        key,raw=recover(exe,model,lp,fit,"one",SETTINGS)
        result=readout(held,"one",key,lp,None)
        decoded=apply(held,"one",key)
        marked=[s for line,s in zip(test,decoded) if any(w.startswith("qo") for w in line)]
        focus=logscore(marked,lp)["bits"] if any(len(s)>=5 for s in marked) else None
        outputs[hyp]=[tuple("".join(key.get("0"+u,"?") for u in w) for w in row) for row in held]
        assert ["".join(row) for row in outputs[hyp]]==decoded
        metrics[hyp]=dict(**result,key_search=raw,carrier_cost=focus)
    a,b=stats(train),stats(test)
    decision,eligible,reason=adjudicate(metrics,b["qo"])
    return dict(groups_fit=a,groups_test=b,metrics=metrics,decision=decision,eligible=eligible,reason=reason),outputs

def score(test,truth,guessed):
    n=Counter(total=0,hits=0,carriers=0,carrier_hits=0,carrier_groups=0,carrier_exact=0,
              carrier_length_errors=0,perfect_lines=0)
    for line,gold,pred in zip(test,truth,guessed,strict=True):
        n["perfect_lines"]+=int("".join(gold)=="".join(pred))
        for raw,x,y in zip(line,gold,pred,strict=True):
            n["total"]+=len(x)
            h=sum(a==b for a,b in zip(x,y)) if len(x)==len(y) else 0
            n["hits"]+=h
            if raw.startswith("qo"):
                n["carriers"]+=len(x)
                n["carrier_hits"]+=h
                n["carrier_groups"]+=1
                n["carrier_exact"]+=int(x==y)
                n["carrier_length_errors"]+=int(len(x)!=len(y))
    return dict(**n,accuracy=n["hits"]/n["total"],carrier_accuracy=n["carrier_hits"]/max(1,n["carriers"]))

def row(record):
    result={k:record[k] for k in ("id","lang","group","kind","decision","reason")}
    result.update(carriers=record["groups_test"]["qo"],viable=" ".join(record["eligible"]))
    for m in PRIORITY:
        v=record["metrics"][m]
        result.update({m+"_C":v["score"]["bits"],m+"_G":v["order_gain"],m+"_focus":v["carrier_cost"]})
    for k in ["true","called"]:
        v=record.get(k,{})
        result.update({k+"_"+name:v.get(name,"") for name in ("accuracy","carrier_accuracy","carrier_exact")})
    return result

def check(rows):
    report={}
    for lang,g in product(LANGS,"AB"):
        part=[v for v in rows if (v["lang"],v["group"])==(lang,g)]
        good=[v for v in part if v["kind"] in PRIORITY]
        bad=[v for v in part if v["kind"] not in PRIORITY]
        if len(good)!=8 or len(bad)!=6:
            raise ValueError("Invalid control count")
        ok=sum(v["kind"]==v["decision"] and v["called"]["accuracy"]>=.95 and
               v["called"]["carrier_accuracy"]>=.95 for v in good)
        false=[v["id"] for v in bad if v["decision"]!="abstain"]
        report[lang+"-"+g]=dict(allowed=ok==8 and not false,
              right_family=sum(v["kind"]==v["decision"] for v in good),all_requirements=ok,
              false=false,misses=[v["id"] for v in good if v["kind"]!=v["decision"]])
    return report

def run(folder,out,baseline,gate=None):
    if out.exists():
        raise FileExistsError(out)
    ref,known,corpora,res=setup(folder)
    expected=json.loads((baseline/"snapshot.json").read_text())
    out.mkdir(parents=True)
    table=[]
    if gate is None:
        samples=passage_plan(ref,known,folder)
        dump(out/"passages.json",{k:v[0] for k,v in samples.items()})
        trials=list(instances(samples,corpora,res))
    else:
        controls=[json.loads(p.read_text()) for p in sorted((gate/"runs").glob("*.json"))]
        frozen=json.loads((gate/"gates.json").read_text())
        if check(controls)!=frozen:
            raise ValueError("Control data changed")
        trials=[]
        for lang,g in product(LANGS,"AB"):
            if frozen[lang+"-"+g]["allowed"]:
                tr,te=subset(corpora["ZL"],res,g)
                tr=head(tr,TRAIN[g])
                trials.append((dict(id=lang+"-"+g,lang=lang,group=g,kind="MS",fit=geometry(tr),
                                     test=geometry(te)),tr,te,None))
        if not trials:
            raise ValueError("No transfer allowed")
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"key_search")
        for lang in LANGS:
            model=Path(tmp)/lang
            lp,h=lm_build(ref[lang],model)
            if h!=expected["models"][lang]:
                raise ValueError("Frozen reference changed")
            for info,x,y,truth in trials:
                if info["lang"]!=lang:
                    continue
                result,outputs=assess(exe,model,lp,x,y)
                v=dict(**info,**result)
                if info["kind"] in PRIORITY:
                    v["true"]=score(y,truth,outputs[info["kind"]])
                    if v["decision"] in PRIORITY:
                        v["called"]=score(y,truth,outputs[v["decision"]])
                dump(out/"runs"/(v["id"]+".json"),v)
                table.append(v)
                print(v["id"],v["decision"],v["reason"],v["groups_test"]["qo"],flush=True)
    write_csv(out/"verdicts.csv",[row(r) for r in table])
    if gate is None:
        # Always compute gates in stable ID order, including failures.
        gates=check(sorted(table,key=lambda v:v["id"]))
        dump(out/"gates.json",gates)
        print(gates)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--base",type=Path,default=RES/"19-cles")
    p.add_argument("--gate",type=Path)
    a=p.parse_args()
    run(a.external,a.out,a.base,a.gate)
