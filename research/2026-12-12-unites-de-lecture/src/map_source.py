"""Time-specific CC BY 4.0 subset of Ryan Allen's Voynich glyph map.

The ongoing project's archive is mutable. Keep only the necessary derived
fields and contours of hand-traced words; omit notes, volunteer identifiers
and all unverified pixel masks. Never extract or execute archive members.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
import argparse,csv,gzip,io,json,zipfile
import numpy as np
from study import HOME,EXTRA,read,dump,digest,folder
from image_sources import INDEX,INDEX_SHA

URL="https://ryanallen.com/voynich/glyph-map/glyph-map.zip"
ARCHIVE_SHA="d0b9bf0b7b12f2a62848a83b0c0127555a6d0f0e4b20728249f2d51c1908b02e"
REF=HOME/"references"/"allen-2026-11-22"
LABELS=("owner-traced","owner-answered","auto-placed","auto-checked","auto")
HUMAN=LABELS[:2]
ADDED=("f49v","f58v","f100r")
COORDS=("x0","y0","x1","y1")
def rect(t,prefix=""):
    if not t[prefix+"x0"]:return None
    return [int(t[prefix+v]) for v in COORDS]

def grouped(z,name):
    return list(csv.DictReader(io.StringIO(z.read("glyph-map/"+name+".tsv").decode("utf8")),delimiter="\t"))

def page_check(rows):
    assert digest(INDEX.read_bytes())==INDEX_SHA
    ix={r["url"]:r for r in read(INDEX)if r.get("url")}
    assert len(rows)==204
    urls={}
    for t in rows:
        data=ix[t["iiif_image"]]
        assert int(t["width"])==data["width"] and int(t["height"])==data["height"]
        assert t["sha256"]==data["sha256"]
        urls[t["image"]]=dict(sha256=t["sha256"],url=t["iiif_image"],width=data["width"],height=data["height"])
    assert len(urls)==len(rows)
    return urls

def contour_check(z,by_page,words,letters,images):
    """Verify the pixel tables for all entries labelled as human interventions."""
    result={}
    for page in sorted(by_page):
        wanted=by_page[page]
        with np.load(io.BytesIO(z.read("glyph-map/masks/"+page+".npz")),allow_pickle=False)as data:
            ids=list(map(str,data["words"]))
            assert len(ids)==len(set(ids)) and set(wanted)<=set(ids)
            keys={ids.index(v) for v in wanted}
            ids_array=data["word"]
            chosen=np.zeros(len(ids),bool);chosen[list(keys)]=True
            assert ids_array.min()>=0 and ids_array.max()<len(ids)
            use=chosen[ids_array]
            wi=ids_array[use];l=data["letter"][use]
            x=data["x"][use];y=data["y"][use]
            img=data["image"][use];local=list(map(str,data["images"]))
            for target in sorted(keys):
                tag=ids[target];row=words[tag];px=wi==target
                assert len({local[k]for k in np.unique(img[px])}|{row["image"]})==1
                assert int((px&(l<0)).sum())==int(row["stray_pixels"])
                assert int((px&(l>=0)).sum())==int(row["ink_pixels"])
                src=images[row["image"]]
                assert np.all((x[px]>=0)&(x[px]<src["width"])&(y[px]>=0)&(y[px]<src["height"]))
                points=[]
                for i,r in enumerate(letters[tag]):
                    sel=px&(l==i)
                    a=x[sel];b=y[sel]
                    assert len(a)==int(r["pixels"]) and len(a)>0
                    assert rect(r)==[int(a.min()),int(b.min()),int(a.max())+1,int(b.max())+1]
                    assert abs(a.mean()-float(r["cx"]))<.051 and abs(b.mean()-float(r["cy"]))<.051
                    if row["trust"]=="owner-traced":
                        # Pixel positions only; no copy of the scans or handwriting colours.
                        points.append(sorted(map(int,(a+b.astype(np.int64)*src["width"]).tolist())))
                px&=l>=0
                assert rect(row,"ink_")==[int(x[px].min()),int(y[px].min()),int(x[px].max())+1,int(y[px].max())+1]
                if points:result[tag]=points
    return result

def from_zip(path):
    if digest(path.read_bytes())!=ARCHIVE_SHA:
        raise ValueError("Archive changed. Use the bundled derived tables, not a later release.")
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        meta={t.filename.split("/")[-1]:digest(z.read(t)) for t in z.infolist() if not t.filename.endswith(".npz")}
        original=grouped(z,"words");trust=grouped(z,"trust")
        images=page_check(grouped(z,"pages"));rows=grouped(z,"letters")
        assert len(original)==29236 and len(rows)==153617
        words={t["word_id"]:t for t in original}
        assert len(words)==len(original)
        per=Counter(t["trust"] for t in original)
        glyphs=Counter(t["trust"] for t in rows)
        assert tuple(t["trust"]for t in trust)==LABELS
        assert per=={r["trust"]:int(r["words"])for r in trust}
        assert glyphs=={r["trust"]:int(r["letters"])for r in trust}
        letters=defaultdict(list)
        for g in rows:letters[g["word_id"]].append(g)
        assert letters.keys()==words.keys()
        by_page=defaultdict(list)
        brief={}
        for tag,r in sorted(words.items()):
            assert tag==r["locus"]+".w"+r["word"] and r["locus"].startswith(r["page"]+".")
            assert r["image"]in images
            units=r["reading"].split();a=letters[tag]
            assert len(a)==int(r["letters"])and [q["eva"]for q in a]==units
            assert sum(int(q["pixels"])for q in a)==int(r["ink_pixels"])
            assert all(int(q["letter"])==i and q["trust"]==r["trust"] and q["image"]==r["image"] for i,q in enumerate(a,1))
            assert all("+"not in x for x in units)
            m=dict(eva="".join(units),trust=r["trust"],image=r["image"],ink=rect(r,"ink_"),held=int(r["held_out"]=="yes"))
            if r["trust"]in HUMAN:
                by_page[r["page"]].append(tag)
                m.update(box=rect(r,"box_"),glyphs=[[q["eva"],int(q["pixels"]),*rect(q)] for q in a])
                if r["trust"]=="owner-traced":
                    m["action"]={"web":"volunteer_approved","new":"new_word","traced":"traced_or_fixed"}[r["note"].split()[0]]
                else:m["action"]="answered"
            brief[tag]=m
        pts=contour_check(z,by_page,words,letters,images)
        assert len(pts)==333
        facts=dict(version="2026-11-22",sha256=ARCHIVE_SHA,url=URL,fields=meta,
             word_entries=len(original),letter_entries=len(rows),trust_words=per,trust_letters=glyphs,
             images=len(images),pages=len({r["page"] for r in original}),manual_pages=len(by_page),
             manual_images=len({r["image"]for r in original if r["trust"]in HUMAN}),
             manual_letters=sum(glyphs[t]for t in HUMAN),manual_words=sum(per[t]for t in HUMAN),
             traced_pixels=sum(sum(len(u)for u in v)for v in pts.values()))
    return facts,images,brief,pts

def serialize(data):
    return json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")

def freeze(path,dest):
    a,im,b,p=from_zip(path)
    folder(dest)
    meta={}
    for name,items in (("register",[im,b]),("traced",p)):
        raw=serialize(items)
        filename=name+".json.gz"
        with (dest/filename).open("xb")as f:
            with gzip.GzipFile(fileobj=f,filename="",mode="wb",mtime=0)as g:g.write(raw)
        meta[name]=dict(file=filename,sha256_raw=digest(raw))
    dump(dest/"receipt.json",dict(source=a,derived=meta,added_images={k:im[k]for k in ADDED}))
    print(a,flush=True)

def get(ref=REF,points=False):
    data=read(ref/"receipt.json")
    assert data["source"]["sha256"]==ARCHIVE_SHA
    def load(k):
        rec=data["derived"][k]
        raw=gzip.decompress((ref/rec["file"]).read_bytes())
        assert digest(raw)==rec["sha256_raw"]
        return json.loads(raw)
    im,entries=load("register")
    assert len(im)==204 and len(entries)==29236
    for k in ADDED:
        q=im[k]
        assert digest((EXTRA/(q["url"].split("/")[-5]+".jpg")).read_bytes())==q["sha256"]
    return data,im,entries,load("traced") if points else None

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zip",type=Path,default=EXTRA/"allen-glyph-map.zip")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    freeze(a.zip,a.out)
