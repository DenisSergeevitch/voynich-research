"""Reproducible pilot and validation with the same separation of inputs."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
import argparse,tempfile
from study import HOME,PRIOR,dump,save,folder,compile_cpp,digest,read
from controls import samples,POS,LANGS
from solver import Language,application,best,PILOT
from search import reference_spacing
from metrics import key_score,compact

def run_one(exe,lang,spacer,sample,st,opts):
    r=application(exe,lang,sample.fit,sample.test,st,opts)
    info=dict(sample=sample.header(),result=r)
    if sample.positive:
        info["accuracy"]=key_score(sample.test,best(r),sample.key,sample.gold,spacer)
    return info

def batch(tmp,destination,series,settings,options,manifest,jobs,cpp="mixed"):
    out=folder(destination)
    runs=folder(out/"runs")
    exe=compile_cpp(cpp,tmp)
    refs,vocab,cases=samples(series,manifest)
    print(len(cases),"cases",Counter(x.kind for x in cases),flush=True)
    dump(out/"inventory.json",dict(series=series,source_sha=digest((HOME/"src"/(cpp+".cpp")).read_bytes()),
         vocabulary=vocab,cases=[x.header() for x in cases]))
    results=[]
    for lg in LANGS:
        lang=Language(tmp,lg,refs[lg],vocab[lg])
        spacer=reference_spacing(refs[lg])
        selected=sorted((x for x in cases if x.lang==lg),key=lambda x:x.tag)
        def one(sample):
            return run_one(exe,lang,spacer,sample,settings,options)
        with ThreadPoolExecutor(max_workers=jobs) as q:
            for r in q.map(one,selected):
                x=compact(r)
                dump(runs/(x["id"]+".json"),r)
                results.append(x)
                print(x["id"],*(round(float(x[k]),4) for k in ("C","G","U","frequency_kl")),
                      x["zero_types"],x["long_types"],str(x["unit_accuracy"])[:7],flush=True)
        del lang,spacer
    save(out/"scores.csv",sorted(results,key=lambda x:x["id"]))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--manifest",type=Path,default=HOME/"resultats/02-materiel")
    p.add_argument("--jobs",type=int,default=2,choices=(1,2,3,4))
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="ms408-mixed-") as tmp:
        batch(Path(tmp),a.out,"pilot",PILOT,(),a.manifest,a.jobs)
if __name__=="__main__":
    cli()
