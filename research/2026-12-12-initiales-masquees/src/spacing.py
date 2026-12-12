"""Diagnostic agreement with graphic word divisions, never a historical correction."""
from __future__ import annotations
import argparse,json,re,statistics
from pathlib import Path
from collections import Counter
from corpus import EXTERNAL,IVT,FNS,LINE,HAND,alphabet,read_pin,load_corpus,split_fields,write_csv,dump
from boundary import Guided,Unspaced,cutpoints,split_at,clean
from spacecal import calls,pack,MODS,score_models,aggregate,measure
from evaluate import require_disjoint,seal_objects
from simulate import sim_data,generator_module


def exclude(lines):
    count=Counter()
    for l in lines:
        if l.breaks:
            count["drawing"]+=1
        elif not all(l.words):
            count["uncertain"]+=1
        elif sum(map(len,l.words))<2:
            count["too_short"]+=1
        else:
            count["retained"]+=1
    return dict(count,total=len(lines))


def refit(fit,tr):
    guide=Guided([l.words for l in fit],alphabet(tr))
    blind=Unspaced(["".join(l.words) for l in fit],alphabet(tr))
    return guide,blind


def measure_spacing(train,test,tr,out=None):
    fit=[l for l in train if clean(l)]
    keep=[l for l in test if clean(l)]
    require_disjoint(fit,keep)
    guide,blind=refit(fit,tr)
    samples={l.loc:"".join(l.words) for l in keep}
    forecasts={key:calls(guide,blind,s) for key,s in samples.items()}
    if out is not None:
        out.mkdir()
        dump(out/"proposals.json",{k:pack(v) for k,v in forecasts.items()})
    gold={l.loc:l.words for l in keep}
    summary=dict(fit=exclude(train),test=exclude(test),
        performance=score_models(gold,forecasts,guide.mode),
        hash=seal_objects([(k,pack(v)) for k,v in forecasts.items()]))
    for role in ("P","L"):
        subset={l.loc:l.words for l in keep if l.role==role}
        summary[role]=score_models(subset,{k:forecasts[k] for k in subset},guide.mode)
    if out is not None:
        dump(out/"accuracy.json",summary)
        rows=[]
        for l in keep:
            stream=samples[l.loc]
            rec=dict(locus=l.loc,sheet=l.sheet,group=l.group,hand=l.hand,section=l.section,role=l.role,
                     reference=".".join(l.words))
            for mod,p in forecasts[l.loc].items():
                rec[mod]=".".join(split_at(stream,p.cuts))
                rec[mod+"_first_score"]=p.first_p
            rows.append(rec)
        write_csv(out/"predictions.csv",rows)
    return summary,(guide,blind),gold,forecasts


def shared(v1,v2):
    _,_,g1,f1=v1
    _,_,g2,f2=v2
    common=sorted(set(g1)&set(g2))
    same=[k for k in common if "".join(g1[k])=="".join(g2[k])]
    out=Counter()
    rows=[]
    for loc in same:
        text="".join(g1[loc])
        p1,p2=set(cutpoints(g1[loc])),set(cutpoints(g2[loc]))
        out["same_boundaries"]+=int(p1==p2)
        for i in range(1,len(text)):
            is1,is2=int(i in p1),int(i in p2)
            out[f"{is1}{is2}"]+=1
            line=dict(locus=loc,position=i,text=text,ZL=is1,IT=is2)
            for tr,d in (("ZL",f1),("IT",f2)):
                for m in MODS:
                    x=int(i in d[loc][m].cuts)
                    out[f"{tr}_{m}_{is1}{is2}_called"]+=x
                    line[tr+"_"+m]=x
            if is1!=is2:
                rows.append(line)
    stats={}
    for tr,d in (("ZL",f1),("IT",f2)):
        for ref,g in (("ZL",g1),("IT",g2)):
            stats[tr+"_against_"+ref]={m:measure({k:g[k] for k in same},{k:d[k][m] for k in same}) for m in MODS}
    return (dict(both_eligible=len(common),common_stream=len(same),outcomes=out,
              cross=stats,disagreement=len(rows)),rows)


def comma_lines(test,other,models):
    scope={l.loc for l in test}
    it={l.loc:l for l in other if clean(l)}
    raw=read_pin(IVT/FNS["ZL"]).decode("latin1")
    rows=[]
    for row in raw.splitlines():
        m=LINE.match(row)
        if not m or m[4]!="P0":
            continue
        loc=m[1]+"."+m[2]
        if loc not in scope or loc not in it:
            continue
        cleaned=HAND.sub("", re.sub(r"<![^>]*>", "", m[5])).strip().removeprefix("<%>").removesuffix("<$>")
        if "," not in cleaned or not re.fullmatch("[a-z]+(?:[.,][a-z]+)*",cleaned):
            continue
        text=cleaned.replace(",","").replace(".","")
        if text!="".join(it[loc].words):
            continue
        predictors={tr:calls(*model,text) for tr,model in models.items()}
        i=0
        for c in cleaned:
            if c.isalpha():
                i+=1
            if c!=",":
                continue
            info=dict(locus=loc,position=i,ZL=cleaned,IT=".".join(it[loc].words),
                      IT_stop=int(i in cutpoints(it[loc].words)))
            for tr,pred in predictors.items():
                for mod,proposal in pred.items():
                    info[tr+"_"+mod]=int(i in proposal.cuts)
            rows.append(info)
    def stats(key):
        return dict(stops=sum(r[key] for r in rows),match=sum(r[key]==r["IT_stop"] for r in rows),
              match_if_stop=sum(r[key] and r["IT_stop"] for r in rows),
              match_if_join=sum(not r[key] and not r["IT_stop"] for r in rows))
    return dict(positions=len(rows),lines=len(set(r["locus"] for r in rows)),
                IT_stop=sum(r["IT_stop"] for r in rows),
                models={k+"_"+m:stats(k+"_"+m) for k in models for m in MODS}),rows


def run(folder,out):
    corpora,reserve,_,_=load_corpus(folder)
    models={}
    whole={}
    tests={}
    for tr,name in (("ZL-char","ZL"),("IT-char","IT"),("GC","GC")):
        train=[l for l in corpora[tr] if l.sheet not in reserve]
        test=[l for l in corpora[tr] if l.sheet in reserve]
        whole[name]=measure_spacing(train,test,tr,out/name)
        tests[name]=test
        models[name]=whole[name][1]
        s=whole[name][0]
        print(tr,s["test"],[(m,round(a.get("f1",0.),3),a["first"],a.get("whole"))
                  for m,a in s["performance"].items()])
    allsame,rows=shared(whole["ZL"],whole["IT"])
    dump(out/"overlap.json",allsame)
    if rows:
        write_csv(out/"disagreement.csv",rows)
    commas,rows=comma_lines(tests["ZL"],tests["IT"],{k:models[k] for k in ("ZL","IT")})
    dump(out/"uncertain.json",commas)
    if rows:
        write_csv(out/"uncertain.csv",rows)
    print("shared",allsame["common_stream"],"different intervals",allsame["disagreement"])
    print("uncertain",commas["positions"],commas["IT_stop"])


def baseline(folder,out):
    from dataclasses import replace
    from corpus import printable
    corpora,reserve,_,_=load_corpus(folder)
    fit=[l for l in corpora["ZL"] if l.sheet not in reserve]
    test=[l for l in corpora["ZL"] if l.sheet in reserve]
    gen=generator_module()
    def simple(lines):
        return [replace(l,words=tuple(printable(w,"ZL") if w else None for w in l.words)) for l in lines]
    records=[]
    for seed in range(1239100,1239110):
        a,b,_=sim_data(fit,test,seed,gen)
        result=measure_spacing(simple(a),simple(b),"ZL-char")[0]
        records.append(dict(seed=seed,**result))
        print(seed,flush=True)
    dump(out/"replicates.json",records)
    summ={}
    for k in MODS:
        vals=[r["performance"][k] for r in records]
        summ[k]=aggregate(vals)
        for key in ("f1","first","whole"):
            v=[m[key] for m in vals]
            summ[k][key+"_spread"]=[min(v),statistics.median(v),max(v)]
    dump(out/"summary.json",summ)
    print([(k,summ[k]["f1_spread"],summ[k]["first_spread"]) for k in MODS])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--simulate",action="store_true")
    a=ap.parse_args()
    if a.out.exists():
        raise FileExistsError("Select a fresh run directory")
    a.out.mkdir(parents=True)
    (baseline if a.simulate else run)(a.external,a.out)
