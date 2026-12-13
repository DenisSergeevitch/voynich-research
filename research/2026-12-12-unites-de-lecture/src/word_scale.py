"""A distributional yardstick for the 26-unit result, without topic or language inference."""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
from pathlib import Path
from statistics import median
from itertools import chain
from study import HOME,save,load_rows,folder,dump,fingerprint
from twentysix import partition,all_b
from lexicons import each_original
from siena import books
from contexts import consensus
from corpus import printable

def layout(root):
    idx=all_b()
    words,_,_=partition(idx,"sheet")
    data={r["locus"]:k for k,part in enumerate(consensus("B")) for r in
          (dict(locus=l.loc)for l in part)}
    # Preserve physical order as encountered in ZL, not train/test order.
    from material import blocks
    from corpus import read_ivt
    from study import EXTERNAL
    order={l.loc:i for i,l in enumerate(read_ivt("ZL",EXTERNAL)[0])}
    seen=set(words)
    rows=sorted(chain(*idx.values()),key=lambda r:(order[r["locus"]],r["slot"]))
    mask=[i for i,r in enumerate(rows)if r["units"]in seen]
    assert len(rows)==10732 and len(mask)==8790 and len(seen)==826
    assert {r["locus"]for r in rows}<=set(data)
    return mask,[r["sheet"]for r in rows],[r["eva"]for r in rows]

def measure(x):
    counts=Counter(x)
    top=counts.most_common(49)
    return dict(n=len(x),unique=len(counts),peak=top[0][1],top=top[0][0],covered=sum(n for w,n in top),
          omitted=len(x)-sum(n for w,n in top),fraction=sum(n for w,n in top)/len(x),
          sha256=fingerprint(x))

def capture(words,mask,sheets):
    used={}
    for s,w in zip(sheets,words,strict=True):used.setdefault(w,set()).add(s)
    kept=[w for w in words if len(used[w])>=2]
    return {"mask":measure([words[i]for i in mask]),"recurring":measure(kept)if kept else None}

def text_data(root):
    for meta,_,raw,split in each_original(root):
        yield meta["source"],meta["name"],meta["language"],raw,split
    for num,d in books().items():yield "ALIM",str(num),"latin",d["words"],d["split"]

def run(dest,root=HOME/"resultats"):
    mask,sheets,source=layout(root)
    products=[];report=[];texts=0
    for book,name,lang,raw,split in text_data(root):
        texts+=1
        for label,words in (("standard",raw),("split",split)):
            for rule,width in (("contiguous",len(mask)),("template",len(sheets))):
                for start in range(0,len(words)-width+1,width):
                    chunk=words[start:start+width]
                    phases={"contiguous":measure(chunk)} if rule=="contiguous"else capture(chunk,mask,sheets)
                    for mode,nums in phases.items():
                        if nums:
                            products.append(dict(source=book,name=name,lang=lang,convention=label,mode=mode,
                                  offset=start,source_words=len(words),**nums))
    for code in ("latin","italien","all","ALIM"):
        for label in ("standard","split"):
            for mode in ("contiguous","mask","recurring"):
                subset=[r for r in products if r["convention"]==label and r["mode"]==mode and
                    (code=="all"or r["lang"]==code or code==r["source"])]
                if not subset:continue
                v=dict(choice=code,convention=label,mode=mode,blocks=len(subset),
                       documents=len({(r["source"],r["name"])for r in subset}))
                for f in ("n","unique","peak","covered","omitted","fraction"):
                    arr=[r[f]for r in subset]
                    v.update({f+"_"+name:fn(arr)for name,fn in (("min",min),("median",median),("max",max))})
                for col,fn in (("unique",min),("peak",max),("fraction",max)):
                    r=fn(subset,key=lambda r:r[col])
                    v[col+"_where"]=r["source"]+" "+r["name"]+" "+str(r["offset"])
                report.append(v)
    subject=capture(source,mask,sheets)
    assert texts==196 and subject["recurring"]["n"]>=len(mask)
    assert subject["mask"]["unique"]==826
    maximum=max(int(r["maximum"])for r in load_rows(root/"54-plafond/summary.csv")if r["scope"]=="sheet")
    assert maximum==49
    out=folder(dest)
    save(out/"passages.csv",products)
    save(out/"summary.csv",report)
    dump(out/"mask.json",dict(manuscript=subject,positions_sha256=fingerprint(mask),sheets_sha256=fingerprint(sheets),
           texts=texts,maximum=maximum,length=len(mask),base=len(source)))
    for r in report:
        if r["mode"]=="mask"and r["convention"]=="split":print(r,flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
