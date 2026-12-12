"""Critical apparatus at supporting and adverse readings for the fixed, non-empty test."""
from __future__ import annotations
from pathlib import Path
from itertools import chain
import argparse,hashlib
from study import HOME,EXTRA,EXTERNAL,digest,load_rows,save,read,folder,dump
from image_sources import REF,BOX,INDEX
from placement import place,import_code
from solitary import combined
from material import blocks
from witnesses import parse,trace
from corpus import printable
BLOBS={
  "f31r": "86714f32361992bca9810d53fa18e36362d9e3db",
  "f41v": "6a05f9afaa853720ceab455436f347ff305e2794",
  "f57r": "378eee35b3754726d8a3022bb1b5d314acd14c4b"
}
FOCUS={"qokeeody","qokeody"}

def inventory():
    docs=combined()
    ix={"f"+v["label"]:v for v in read(INDEX) if "url" in v}
    files={};notes={}
    for p,h in sorted(BLOBS.items()):
        data=(EXTRA/(p+".json")).read_bytes().rstrip(b"\n")
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==h
        tag=ix[p];scan=tag["url"].split("/")[-5]+".jpg";ref=p+".ref.jpg"
        assert digest((EXTRA/scan).read_bytes())==tag["sha256"]
        files[scan]=dict(sha256=tag["sha256"],url=tag["url"])
        files[ref]=dict(sha256=digest((EXTRA/ref).read_bytes()),url=REF+p+".jpg")
        files[p+".json"]=dict(sha256=digest(data),url=BOX+p+".js",ignore_final_lf=True,blob=h)
        notes[p]=dict(scan=scan,reference=ref,layout=p+".json",new=True,pilot=False,native_url=tag["url"],
                  height=tag["height"],width=tag["width"],native_sha256=tag["sha256"])
    assert not set(docs)&set(notes)
    return dict(notes=notes,files=files)

def notes():
    inv=inventory()
    if inv!=read(HOME/"WITNESS.json"):raise ValueError("Image mismatch")
    return combined()|inv["notes"]

def run(out,root=HOME/"resultats"):
    selected=[r for r in load_rows(root/"19-seize-formes/positions.csv")if r["eva"] in FOCUS]
    assert len(selected)==13
    idx=notes()
    comp={k:{l.loc:l for l in chain(*blocks(k))}for k in ("ZL","IT","GC")}
    other={n:parse(n)for n in ("CD","FG")}
    traced={n:trace(n,v)[0]for n,v in other.items()}
    ref={};rows=[];checks={}
    reg=import_code()
    for pg in sorted({r["page"]for r in selected}):
        mapping,stats=place(pg,idx[pg],reg);checks[pg]=stats
        for u in selected:
            if u["page"]!=pg:continue
            m=u["locus"];j=int(u["slot"])
            el=comp["ZL"][m]
            assert printable(el.words[j-1],"ZL")==u["eva"]
            refs={};coord=mapping.get((m,j))
            row={**u,"id":"","block":"","x0":"","y0":"","x1":"","y1":""}
            if coord:
                assert coord["word"]==u["eva"]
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
    print(len(rows),"cases",sum(r["id"]!=""for r in rows),"registered")
    return rows
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-manifest",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.write_manifest:dump(HOME/"WITNESS.json",inventory())
    if a.out:run(a.out)
