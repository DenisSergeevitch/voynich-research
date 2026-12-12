"""Apply the single frozen procedure only where the hidden controls allow it."""
from __future__ import annotations
from pathlib import Path
import argparse,tempfile
from study import HOME,EXTERNAL,read,dump,save,folder,compile_cpp,load_rows
from decision import FIXED,admit,decisions
from controls import samples,vocabularies
from material import blocks,group,summary,rows,STRATA,LANGS
from solver import Language,application

def transfer(tmp,out,material,validation,decision_path):
    refs,vocab,cases=samples("final",material)
    gates=decisions(validation,cases,tmp/"gate_check")
    for f in (tmp/"gate_check").iterdir():
        if f.read_bytes()!=(decision_path/f.name).read_bytes():raise ValueError("gate disagreement")
    out=folder(out)
    runs=folder(out/"runs")
    exe=compile_cpp("mixed",tmp)
    registry={(x["source"],x["stratum"],x["part"]):x for x in load_rows(material/"population.csv")}
    res=[];history={};excluded=[]
    qfields=("C","G","U","frequency_kl","n","missing","windows","unknown_windows","empty_lines")
    for lg in LANGS:
        lang=Language(tmp,lg,refs[lg],vocab[lg])
        for tr in ("ZL","IT"):
            a,b=blocks(tr)
            for tag,(_,_,size) in STRATA.items():
                gt=gates[lg+"-"+size]
                if not gt["chain"]:
                    excluded.append(dict(lang=lg,source=tr,stratum=tag,size=size,reason="closed"))
                    continue
                u,v,spare=group(a,b,tag)
                fit,test=summary(u),summary(v)
                for part,info in (("fit",fit),("test",test)):
                    record=registry[tr,tag,part]
                    if any(str(val)!=record[k] for k,val in info.items()):raise ValueError("population changed")
                f,t=rows(u),rows(v)
                key=lg,fit["data_hash"],test["data_hash"]
                name=tr+"-"+lg+"-"+tag
                if key in history:
                    excluded.append(dict(lang=lg,source=tr,stratum=tag,size=size,reason="identical "+history[key]))
                    continue
                history[key]=name
                r=application(exe,lang,f,t,FIXED)
                q=r["quality"]
                status=admit(r,fit["signs"],t)
                line=dict(id=name,lang=lg,source=tr,stratum=tag,size=size,fit=fit["signs"],
                      test=test["signs"],sheets_test=test["sheets"],role_eligible=gt["role"],
                      words_eligible=gt["words"],**{k:q[k] for k in qfields},**status,
                      all_varying=r["stability"]["positions_vary"])
                dump(runs/(name+".json"),dict(fit=fit,test=test,summary=line,result=r))
                res.append(line)
                print(name,*(round(q[k],3) for k in qfields[:4]),status["failed"],flush=True)
    save(out/"scores.csv",res)
    save(out/"excluded.csv",excluded)
    dump(out/"account.json",dict(n=len(res),closed=sum(x["reason"]=="closed" for x in excluded),
         redundant=sum(x["reason"]!="closed" for x in excluded),admitted=[x["id"] for x in res if x["admitted"]]))
    return res

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--root",type=Path,default=HOME/"resultats")
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="ms408-transfer-") as tmp:
        transfer(Path(tmp),a.out,a.root/"02-materiel",a.root/"04-validation",a.root/"05-decision")
