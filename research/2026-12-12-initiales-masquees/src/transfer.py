"""Apply locked acceptance gates and withhold manuscript analysis when uncalibrated."""
from __future__ import annotations
import argparse,csv,itertools,json,tempfile
from pathlib import Path
from constraints import build
from corpus import ROOT,HOME,EXTERNAL,dump,write_csv,to_units,printable
from key_controls import LANGS,METHODS,setup,evaluation,compact
from search import SETTINGS,lm_build
from hidden import TRAIN,TEST,SCRIPTS,geometry,subset,head,negative,sha
from simulate import sim_data,generator_module
from boundary import clean

SEEDS=(1212981,1212982)


def copies(corpora,res):
    lines=corpora["ZL"]
    for seed in SEEDS:
        a,b,_=sim_data([l for l in lines if l.sheet not in res],[l for l in lines if l.sheet in res],
                         seed,generator_module())
        for g,tr in itertools.product("AB",SCRIPTS):
            def recode(rows,n):
                return head([tuple(to_units(printable(w,"ZL"),tr) for w in l.words)
                           for l in rows if clean(l) and l.group==g],n)
            versions=recode(a,TRAIN[g]),recode(b,TEST)
            info=dict(seed=seed,fit=geometry(versions[0]),test=geometry(versions[1]))
            yield g,tr,seed,info,versions


def call(row):
    def viable(k):
        s=row["result"][k]
        return (s["score"]["bits"]<=3.5 and s["order_gain"]>=4.
                and s["missing_letters"]/s["letters"]<=.01)
    delta=row["result"]["one"]["score"]["bits"]-row["result"]["two"]["score"]["bits"]
    if delta<=.25 and viable("one"):
        return "one"
    if delta>=.60 and viable("two"):
        return "two"
    return "abstain"


def gate(rows,m):
    correct=[v for v in rows if v["source"]==v["lang"] and v["kind"]==m]
    decoys=[r for r in rows if r not in correct]
    if len(correct)!=2 or len(decoys)!=11:
        raise ValueError(f"Need 2 positives and 11 other controls, got {len(correct)} and {len(decoys)}")
    hits=sum(call(v)==m for v in correct)
    false=[v["id"] for v in decoys if call(v)==m]
    summary=[v["result"][m]["accuracy"] for v in correct]
    acc=min(v["accuracy"] for v in summary)
    f1=min(v["f1"] for v in summary)
    word=min(v["word_accuracy"] for v in summary)
    letters=acc>=.95 and hits==2 and not false
    reading=letters and f1>=.90 and word>=.80
    return dict(letters=letters,spacing=reading,correct=hits,false_ids=false,
                min_letters=acc,min_f1=f1,min_words=word,controls=[v["id"] for v in correct],
                impostors=len(decoys))


def coverage(lines,fit,test):
    valid={id(l):l for l in lines if clean(l)}
    return dict(fit=geometry(fit),test=geometry(test),used_fit=len(fit),used_test=len(test),
             short_fit=sum(x<5 for x in map(lambda r:sum(map(len,r)),fit)),
             short_test=sum(x<5 for x in map(lambda r:sum(map(len,r)),test)),
             not_clean=len(lines)-len(valid),clean_unused=len(valid)-len(fit)-len(test))


def list_rows(path):
    return [json.loads(p.read_text()) for p in sorted((path/"key_records").glob("*.json"))]


def do_controls(folder,base,out):
    if out.exists():
        raise FileExistsError("New directory only")
    ref,_,corpora,res=setup(folder)
    out.mkdir(parents=True)
    examples=list(copies(corpora,res))
    snap=json.loads((base/"snapshot.json").read_text())
    assert snap["mode"]=="final"
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"key_search")
        for lang in LANGS:
            model=Path(tmp)/lang
            lp,h=lm_build(ref[lang],model)
            if h!=snap["models"][lang]:
                raise ValueError("LM mismatch")
            for g,tr,seed,info,versions in examples:
                result=evaluation(exe,model,lp,None,versions,None,SETTINGS)
                item=dict(id=f"copy-{seed}-{g}-{tr}-{lang}",source="copy",lang=lang,group=g,script=tr,
                          kind="copy",inputs=info,result=result)
                dump(out/"key_records"/(item["id"]+".json"),item)
    rows=list_rows(base)+list_rows(out)
    if len(rows)!=104 or len({r["id"] for r in rows})!=104:
        raise ValueError("Expected 104 trials")
    gates={}
    for lang,g,tr in itertools.product(LANGS,"AB",SCRIPTS):
        key=f"{lang}-{g}-{tr}"
        sel=[v for v in rows if (v["lang"],v["group"],v["script"])==(lang,g,tr)]
        gates[key]={m:gate(sel,m) for m in METHODS}
        for m,check in gates[key].items():
            print(key,m,check["letters"],check["spacing"],check["correct"],len(check["false_ids"]),
                *(round(check[k],4) for k in ("min_letters","min_f1","min_words")),flush=True)
    dump(out/"gates.json",gates)
    write_csv(out/"verdicts.csv",[dict(**compact(r),decision=call(r)) for r in rows])


def manuscript(folder,base,gates_path,out):
    if out.exists():
        raise FileExistsError("New directory only")
    gate_data=json.loads((gates_path/"gates.json").read_text())
    rows=list_rows(base)+list_rows(gates_path)
    ref,_,corpora,res=setup(folder)
    snap=json.loads((base/"snapshot.json").read_text())
    out.mkdir(parents=True)
    summary=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"key_search")
        for lang in LANGS:
            model=Path(tmp)/lang
            lp,h=lm_build(ref[lang],model)
            if h!=snap["models"][lang]:
                raise ValueError("LM mismatch")
            for g,tr in itertools.product("AB",SCRIPTS):
                key=f"{lang}-{g}-{tr}"
                sel=[v for v in rows if (v["lang"],v["group"],v["script"])==(lang,g,tr)]
                if gate_data[key]!={m:gate(sel,m) for m in METHODS}:
                    raise ValueError("Unverified acceptance")
                use=[m for m in METHODS if gate_data[key][m]["letters"]]
                if not use:
                    print("Withheld",key)
                    continue
                raw,test=subset(corpora[tr],res,g)
                fit=head(raw,TRAIN[g])
                info=coverage([l for l in corpora[tr] if l.group==g],fit,test)
                labels=[l for l in corpora[tr] if clean(l) and l.group==g]
                info["fit_loci"]=[l.loc for l in labels if l.sheet not in res][:len(fit)]
                info["test_loci"]=[l.loc for l in labels if l.sheet in res]
                if ({l.sheet for l in labels if l.loc in info["fit_loci"]} &
                    {l.sheet for l in labels if l.loc in info["test_loci"]}):
                    raise ValueError("Sheet overlap")
                result=evaluation(exe,model,lp,None,(fit,test),None,SETTINGS)
                for m,v in result.items():
                    best=v["optimization"][v["winner"]]["key"]
                    v["distinct_assignments"]=len(set(best.values()))
                    v["total_ids"]=len(best)
                    v["agreed_trigger_pairs"]=sum(b==best.get("1"+a[1:]) for a,b in best.items() if a.startswith("0"))
                item=dict(id=key,source="MS",lang=lang,group=g,script=tr,kind="unknown",inputs=info,
                             result=result,eligible=use)
                decision=call(item)
                item["decision"]=decision if decision in use else "abstain"
                dump(out/"key_records"/(key+".json"),item)
                summary.append(dict(**compact(item),eligible="+".join(use),decision=item["decision"]))
                print(key,use,*(round(summary[-1][k],4) for k in ("one_bits","two_bits","one_gain","two_gain")),
                    item["decision"],flush=True)
    if summary:
        write_csv(out/"verdicts.csv",summary)
    dump(out/"coverage.json",dict(permitted=[r["id"] for r in summary],withheld=[k for k in gate_data
                    if not any(v["letters"] for v in gate_data[k].values())]))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--base",type=Path,required=True)
    ap.add_argument("--gates",type=Path)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    if a.gates is None:
        do_controls(a.external,a.base,a.out)
    else:
        manuscript(a.external,a.base,a.gates,a.out)
