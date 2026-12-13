"""Revisit exactly the old masked passages with the new upper bound on types."""
from collections import Counter
from pathlib import Path
from statistics import median
import argparse
from study import HOME,save,load_rows,folder,dump,fingerprint,read
from word_scale import layout,text_data

def run(dest,root=HOME/"resultats"):
    mask,sheets,_=layout(root)
    base=root/"55-echelle"
    assert fingerprint(mask)==read(base/"mask.json")["positions_sha256"]
    maximum=read(root/"86-plafond/result.json")["maximum"]
    old=[r for r in load_rows(base/"passages.csv") if r["mode"]=="mask"]
    prior=iter(old)
    rows=[]
    for book,name,lang,raw,split in text_data(root):
        for label,words in (("standard",raw),("split",split)):
            width=len(sheets)
            for start in range(0,len(words)-width+1,width):
                x=[words[start+i] for i in mask]
                q=next(prior)
                assert (book,name,lang,label,start,len(x),fingerprint(x))==(
                     q["source"],q["name"],q["lang"],q["convention"],int(q["offset"]),int(q["n"]),q["sha256"])
                freq=Counter(x)
                assert len(freq)==int(q["unique"])
                covered=sum(n for w,n in freq.most_common(maximum))
                assert covered>=int(q["covered"])
                rows.append(dict(source=book,name=name,lang=lang,convention=label,offset=start,
                       n=len(x),unique=len(freq),maximum=maximum,covered=covered,omitted=len(x)-covered,
                       fraction=covered/len(x),sha256=q["sha256"]))
    assert next(prior,None) is None and len(rows)==len(old)
    report=[]
    for code in ("latin","italien","ALIM","all"):
        for label in ("standard","split"):
            group=[r for r in rows if r["convention"]==label and code in ("all",r["lang"],r["source"])]
            if not group: continue
            v=dict(choice=code,convention=label,blocks=len(group),
                   documents=len({(r["source"],r["name"]) for r in group}),cap=maximum)
            for field in ("unique","covered","omitted","fraction"):
                x=[r[field] for r in group]
                v.update({field+"_"+name:fn(x)for name,fn in (("min",min),("median",median),("max",max))})
            for key,field,fn in (("smallest","unique",min),("best","fraction",max)):
                r=fn(group,key=lambda r:r[field])
                v[key]=r["source"]+" "+r["name"]+" "+str(r["offset"])
            report.append(v)
    out=folder(dest)
    save(out/"passages.csv",rows)
    save(out/"summary.csv",report)
    dump(out/"result.json",dict(comparison=report[-2:],same_mask=fingerprint(mask),
         blocks=len(rows),maximum=maximum,best=max(r["covered"] for r in rows),
         n=len(mask),minimum=min(r["unique"] for r in rows)))
    print(report[-2:],flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
