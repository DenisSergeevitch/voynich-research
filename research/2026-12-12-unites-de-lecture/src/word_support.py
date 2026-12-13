"""Trace the restored readings to raw strings and stress-test the source count."""
from __future__ import annotations
from pathlib import Path
from collections import Counter,defaultdict
import argparse,re
from study import HOME,load_rows,read,save,folder,dump,fingerprint
from library_expansion import corpus,normal
from panel7 import ALPH,info
from joint import merge,parse
from more_letters import sets
FOCUS=set("ferare serare ferrare serrare rre xixii xixiii sintis iatis suius iiiiii iiiii iiiiiii xxxiii".
          split())
CHECK=("six","nine","frequent","two_pages","full_pages","sheet","all")
def predictions(r,terms):
    m=int(r["model"])
    t=parse(r["values"])if m>=0 else dict(zip(ALPH,r["values"].split("."),strict=True))
    return {w:info(merge(w,m),t,int(r["reverse"]))for w in terms}

def indexed(root):
    panels=read(root/"77-deux-faces/panels.json")
    rows=load_rows(root/"77-deux-faces/tables.csv")
    for n,r in enumerate(rows,1):
        if r["inventory"]=="expanded":yield n,r
def provenance(focus):
    docs=Counter();hits=Counter();first={};detail=[];totals=Counter()
    for filename,blob,skip in corpus():
        if skip:continue
        found={}
        for j,line in enumerate(blob.decode("utf-8-sig").splitlines(),1):
            for mode,tokens in (("standard",line.split()),("split",re.findall(r"[^\W\d_]+",line))):
                for k,token in enumerate(tokens,1):
                    word=normal(token)
                    if not word:continue
                    totals[mode]+=1
                    if mode=="standard"or word in focus:
                        hits[mode,word]+=1
                        if (mode,word)not in found:
                            docs[mode,word]+=1
                            found[mode,word]=(j,k,token)
                            if word in focus:
                                first.setdefault((mode,word),dict(doc=filename,line=j,token=token))
        for (mode,w),(j,k,s)in sorted(found.items()):
            if w in FOCUS:
                detail.append(dict(word=w,mode=mode,doc=filename,line=j,raw_token=k,original=s))
    return docs,hits,first,detail,totals

def run(tmp,out,root=HOME/"resultats",source=None):
    pools=sets(source,root)
    base=pools["plus"]-{"ferare"}
    full=pools["expanded"]
    panels=read(root/"77-deux-faces/panels.json")
    terms=sorted(panels["all"])
    assert all(set(panels[k])<=set(terms)for k in CHECK)
    focus=set(FOCUS)
    for n,r in indexed(root):
        y=predictions(r,terms)
        for v in CHECK:
            if r[v+"_miss"]=="0":
                focus.update(k for w,k in y.items()if w in panels[v]and k not in base)
        if r["known"]=="1":focus.add(r["keodky"])
    docs,hits,first,detail,counts=provenance(focus)
    meta=read(root/"74-bibliotheque/summary.json")
    assert all(meta[k]==counts[k]for k in ("standard","split"))
    support={w:f for (mode,w),f in docs.items()if mode=="standard"}
    assert len(support)==meta["unique_standard"]
    filters={"prior":base,"two_files":base|{w for w,k in support.items()if k>=2},
            "standard":base|set(support),"expanded":full}
    assert filters["two_files"]<=filters["standard"]<=full
    stats={k:dict(entries=len(v),additional=len(v-base),sha=fingerprint(sorted(v)))for k,v in filters.items()}
    print([(k,r["entries"])for k,r in stats.items()],flush=True)
    origins=[]
    for w in sorted(focus):
        rr=dict(word=w,prior=int(w in base),expanded=int(w in full))
        for mode in ("standard","split"):
            f=first.get((mode,w),{})
            rr.update({mode+"_files":docs[mode,w],mode+"_count":hits[mode,w],mode+"_first":f.get("doc",""),
              mode+"_line":f.get("line",""),mode+"_token":f.get("token","")})
        assert w in base or (w in full)==bool(docs["standard",w]or docs["split",w])
        origins.append(rr)
    assignments=[];totals=Counter();max_div=Counter();seen=set()
    for n,r in indexed(root):
        label=r["panel"]
        y=predictions(r,terms)
        text=dict(id=n,panel=label,values=r["values"],reverse=r["reverse"],old=r["prior"])
        for v in CHECK:
            valid={y[w]for w in panels[v]}
            extra=valid-base
            assert (valid<=full)==(r[v+"_miss"]=="0")
            assert len(valid)==int(r[v+"_distinct"])
            if not valid<=full:continue
            assert extra<=focus
            text[v]=" ".join(sorted(extra))
            for criterion,vocab in filters.items():
                if not valid<=vocab:continue
                for tag in (label,"previous"if r["prior"]=="1"else ""):
                    if not tag:continue
                    key=(tag,criterion,v);totals[key]+=1
                    max_div[key]=max(max_div[key],len(valid))
        for v in CHECK:text.setdefault(v,"-")
        assignments.append({k:text[k]for k in ["id","panel","values","reverse","old",*CHECK]})
    sums=[]
    for lab in ("six","nine","joint0","joint1","joint2","previous"):
        for criterion in filters:
            for v in CHECK:
                k=(lab,criterion,v)
                # A table that already fails its input panel cannot newly pass
                # on a smaller dictionary. Counts below also require the input.
                starter=lab if lab in ("six","nine")else "two_pages"
                if not set(panels[starter])<=set(panels[v]):continue
                sums.append(dict(panel=lab,lexicon=criterion,scope=v,solutions=totals[k],
                              distinct_max=max_div[k]if totals[k]else ""))
    out=folder(out)
    save(out/"counts.csv",sums)
    save(out/"lineage.csv",assignments)
    save(out/"words.csv",origins)
    save(out/"samples.csv",detail)
    dump(out/"sensitivity.json",stats)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,source=a.source)
