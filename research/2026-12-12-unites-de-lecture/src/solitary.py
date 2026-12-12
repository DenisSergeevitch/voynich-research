"""Document the 23 stand-alone y readings, including doubtful cuts and comparison editions."""
from __future__ import annotations
from pathlib import Path
import argparse,hashlib
from itertools import chain
from study import HOME,EXTERNAL,EXTRA,read,save,dump,digest,folder,load_rows
from image_sources import INDEX,REF,BOX,inputs
from placement import import_code,place
from grid import positions,blocks
from corpus import printable
from witnesses import parse,trace
BLOBS={
  "f26r": "952be7bedeab8c49d90a75e2e44b9ea68c355dd4",
  "f33r": "d32f6baaae93995642846c317e521e35c3936b71",
  "f39r": "ebe420c64004a431e8108de83692a8ef7be89342",
  "f50r": "5a3d4f9444403c1d7ff0e919c3a6716613d89f52",
  "f55r": "9dff401cc27724cdfca1677401f8e54f2bf847bb",
  "f104r": "ede376e52d814c9c1b76f55f2f6ec8f25400065c",
  "f95v2": "e748bfa3a9661399293b8a944f0357cd2aa82eed"
}

def bundle():
    ix={p["label"]:p for p in read(INDEX) if p.get("url")}
    notes={};files={}
    for pg,sha in BLOBS.items():
        v=ix[pg[1:] if pg!="f95v2" else "95v (part)"]
        scan=v["url"].split("/")[-5]+".jpg"
        loc=pg+".json"
        ref=pg+".ref.jpg"
        data=(EXTRA/loc).read_bytes().rstrip(b"\n")
        assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==sha
        notes[pg]=dict(scan=scan,layout=loc,reference=ref,native_url=v["url"],new=True,pilot=False,
                       native_sha256=v["sha256"],height=v["height"],width=v["width"])
        files[scan]=dict(sha256=v["sha256"],url=v["url"])
        files[ref]=dict(sha256=digest((EXTRA/ref).read_bytes()),url=REF+pg+".jpg")
        files[loc]=dict(sha256=digest(data),url=BOX+pg+".js",blob=sha,ignore_final_lf=True)
        assert digest((EXTRA/scan).read_bytes())==v["sha256"]
    a=ix["95v"];name=a["url"].split("/")[-5]+".jpg"
    assert digest((EXTRA/name).read_bytes())==a["sha256"]
    files[name]=dict(sha256=a["sha256"],url=a["url"])
    return dict(notes=notes,files=files,wrong_fold=name)

def combined():
    extra=bundle()
    if extra!=read(HOME/"SOLITARY.json"):raise ValueError("Changed source evidence")
    return inputs()|read(HOME/"REPLICATION.json")["notes"]|extra["notes"]

def run(dir_,root=HOME/"resultats"):
    notes=combined();reg=import_code()
    failed=False
    try:reg.recaler(EXTRA/notes["f95v2"]["reference"],EXTRA/bundle()["wrong_fold"])
    except AssertionError:failed=True
    if not failed:raise ValueError("Check registration of foldout")
    group=[r for r in load_rows(root/"19-seize-formes/positions.csv") if r["units"]=="y"]
    lines={n:{l.loc:l for l in chain(*blocks(n))}for n in ("ZL","IT","GC")}
    aux={n:parse(n) for n in ("CD","FG")}
    old={n:trace(n,v)[0]for n,v in aux.items()}
    pages=sorted(set(r["page"]for r in group))
    assert len(group)==23
    qa={};entries=[];sources={}
    for pg in pages:
        locations,qa[pg]=place(pg,notes[pg],reg)
        for v in group:
            if v["page"]!=pg:continue
            loc=v["locus"];j=int(v["slot"])
            u=lines["IT"][loc];z=lines["ZL"][loc]
            assert z.words[j-1]==u.words[j-1]=="y"
            label=loc+"#"+str(j)
            row=dict(**v,position="initial" if j==1 else "final" if j==len(u.words) else "inside",
                     left_gap=int(j-1 in u.breaks),right_gap=int(j in u.breaks))
            r=locations.get((loc,j))
            if r:assert r["word"]=="y"
            row.update(box_id="" if not r else r["number"],block="" if not r else r["block"])
            for k,t in zip(("x0","y0","x1","y1"),r["box"]if r else [""]*4,strict=True):row[k]=t
            sources[label]=dict(scan=notes[pg]["native_url"],readings={})
            for n in ("ZL","IT","GC","CD","FG"):
                w=lines[n].get(loc) if n in lines else aux[n].get(loc)
                words=w.words if w else []
                same=bool(w and len(words)==len(u.words))
                row[n]=(printable(words[j-1],n) if same else "")
                if n=="GC":row[n+"_y"]=int(row[n]=="9")
                elif n in aux:row[n+"_y"]=int(row[n]=="y")
                row[n+"_length"]=len(words)
                sources[label]["readings"][n]=dict(words=[printable(t,n)or"?" for t in words],
                     breaks=w.breaks if w else [],archive=old[n].get(loc) if n in old else None)
            entries.append(row)
    for item in entries:assert item["x0"]!="" and item["block"]>=3
    out=folder(dir_)
    save(out/"positions.csv",entries)
    dump(out/"references.json",sources)
    dump(out/"calibration.json",dict(reference_failure=failed,pages=qa))
    return entries

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-manifest",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.write_manifest:dump(HOME/"SOLITARY.json",bundle())
    if a.out:print(len(run(a.out)))
