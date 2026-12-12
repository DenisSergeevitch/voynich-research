"""Localise repetitions and potential counterexamples using a pinned Yale inventory."""
from __future__ import annotations
from pathlib import Path
from itertools import chain
import hashlib,argparse
from study import HOME,EXTRA,read,dump,digest,folder,save
from image_sources import INDEX,INDEX_SHA,BOX,REF
from placement import place,import_code
from strong import all_b
from material import blocks
from witnesses import parse,trace
from exhibits import notes
from corpus import printable

PAGES="f106v f33v f34r f40r f43r f48r f48v f50v f78v f81r f81v f85r1 f86v3 f86v6 f94v f95r1 f95v1".split()
SPECIAL={"f85r1":1006228,"f86v6":1006229,"f86v3":1006230,"f94v":1006241,"f95r1":1006241,"f95v1":1006243}
FOCUS=["qokCedy","qokCey","qokeol","okCey","ykedy","okCedy","kCedy"]
def inventory():
    assert digest(INDEX.read_bytes())==INDEX_SHA
    src=read(INDEX)
    entries={};files={}
    for p in PAGES:
        number=SPECIAL.get(p)
        tag=next(r for r in src if (r["url"].split("/")[-5]==str(number)if number else r["label"]==p[1:]))
        scan=tag["url"].split("/")[-5]+".jpg"
        ref=p+".ref.jpg";name=p+".json"
        b=(EXTRA/name).read_bytes().rstrip(b"\n")
        blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        assert digest((EXTRA/scan).read_bytes())==tag["sha256"]
        if p!="f95v1":files[scan]=dict(url=tag["url"],sha256=tag["sha256"])
        else:assert scan==read(HOME/"SOLITARY.json")["wrong_fold"]
        files[ref]=dict(url=REF+p+".jpg",sha256=digest((EXTRA/ref).read_bytes()))
        files[name]=dict(url=BOX+p+".js",sha256=digest(b),blob=blob,ignore_final_lf=True)
        entries[p]=dict(scan=scan,reference=ref,layout=name,new=True,pilot=False,native_url=tag["url"],
                  height=tag["height"],width=tag["width"],native_sha256=tag["sha256"])
    assert len(files)==49
    return dict(notes=entries,files=files)
def images():
    inv=inventory()
    assert inv==read(HOME/"FREQUENT.json")
    now=notes()
    assert not set(now)&set(inv["notes"])
    return now|inv["notes"]

def run(out,root=HOME/"resultats"):
    inventory_b=all_b()
    selected=[r for w in FOCUS for r in inventory_b[w]]
    idx=images()
    comp={k:{l.loc:l for l in chain(*blocks(k))}for k in ("ZL","IT","GC")}
    other={n:parse(n)for n in ("CD","FG")}
    traced={n:trace(n,v)[0]for n,v in other.items()}
    ref={};rows=[];checks={};reg=import_code()
    for pg in sorted({r["page"]for r in selected}):
        mapping,stats=place(pg,idx[pg],reg);checks[pg]=stats
        for u in selected:
            if u["page"]!=pg:continue
            m=u["locus"];j=int(u["slot"])
            el=comp["ZL"][m];assert printable(el.words[j-1],"ZL")==u["eva"]
            refs={};coord=mapping.get((m,j))
            row={**u,"id":"","block":"","x0":"","y0":"","x1":"","y1":""}
            if coord and coord["word"]==u["eva"]:
                row.update(id=coord["number"],block=coord["block"],
                           **dict(zip(("x0","y0","x1","y1"),coord["box"])))
            for key,dd in (comp|other).items():
                raw=dd.get(m)
                ws=[printable(w,key)or"?"for w in raw.words]if raw else []
                refs[key]=dict(groups=ws,breaks=raw.breaks if raw else [],
                        archive=traced[key].get(m) if key in traced else None)
                if raw and key in other:refs[key]["edition"]=raw.raw
                row[key]=ws[j-1]if len(ws)==len(el.words)else ""
            ref[m]=dict(scan=idx[pg]["native_url"],readings=refs,registered={
             str(s):x for (w,s),x in mapping.items()if w==m})
            rows.append(row)
    out=folder(out)
    dump(out/"lines.json",ref);dump(out/"register.json",checks)
    save(out/"positions.csv",rows)
    print(len(rows),"cases",len(checks),"faces",sum(r["id"]!=""for r in rows),"registered")
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-manifest",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.write_manifest:dump(HOME/"FREQUENT.json",inventory())
    if a.out:run(a.out)
