"""Read-only references for 21 sheets of image evidence. Native files remain untouched."""
from __future__ import annotations
from pathlib import Path
import argparse,hashlib
from study import REPO,HOME,EXTRA,EXTERNAL,PRIOR,digest,read,dump
INDEX=REPO/"voynich_resources/yale/image_index.json"
INDEX_SHA="3c59a5759c384faab8d5cd073a07b1c6f3278c6da8a1cc8ddbba109c60351e19"
PIN="66f8adaadc120f93e8a4c906685ba66a9d3ab847"
BOX="https://raw.githubusercontent.com/lrozanova/voynich-units/"+PIN+"/morphometry_voynichese/voynichese_boxes/"
REF="https://www.voynichese.com/2/data/folio/image/glance/color/large/"
ADD=("f24v","f46r","f77r","f40v","f49r","f77v")
BLOBS={
  "f1r": "03c1496e260c1bce920e8384eb6bbf003d5715f6",
  "f6r": "1327d7d68a9af146780d54ac1737399fecae7b5b",
  "f23r": "17686a37b815a40bd4d79b7273659739d2f099e2",
  "f23v": "f6c4165f893e4afaf776313cf5c90f9cadb54223",
  "f24v": "b8f9e926996710b0db362361cfb7c54edc553721",
  "f25r": "4931e093ec1522a1128ca08dbdca47609c7f1d38",
  "f40v": "908c2596caa0950f30dce95aa469f8e85e71fcf1",
  "f46r": "c81cf6da43be15c248a7412e694f456e2e94b754",
  "f49r": "4f370de9a91efe7dedee95ac64f6b4f41cc4b9b1",
  "f52r": "d982c2328dbcbd3a2af9b1e4f45b3b72327ac936",
  "f75r": "6c8cc4de6e153c777eaad947780f5de7ba662d87",
  "f76r": "4ccf5d4a86f52e35d7ce51d6ae3d96102334b7f0",
  "f77r": "f92645d5f0026f0c01f9aa2e25189c27a3bffa54",
  "f77v": "de658b8157e525820105b845bda4b34073cf71a3",
  "f82r": "478a7cf0eefd714a976f22a6850c0cb6bf455369",
  "f103r": "e27016a6298de2aa166098e0116487104f7c6281",
  "f105r": "de17886f2e62458a2689cbfa30c71b23116710cc",
  "f106r": "2b655a06d22773634df1ea42458c7757ff3b4fb3",
  "f107r": "bc219b419e5a86dca68cbbe29ad4cf02c7f34970",
  "f108r": "6f51d65c19af6c896159d79baab3870afe78e25c",
  "f116r": "decd28f0daf993e52ea8ebcfadcc98e1166f178d"
}
PILOT={"f1r","f75r","f108r"}

def record():
    prior=read(PRIOR/"30-images/registre.json")
    assert digest(INDEX.read_bytes())==prior["index_sha256"]==INDEX_SHA
    yale={"f"+s["label"]:s for s in read(INDEX) if "url" in s}
    files={"v101a.jpg":dict(url="https://www.voynich.nu/img/extra/v101a.jpg",
            sha256="381c3bab1162db757de8579dab668820c5a5eee5b8aa27b283ff011ee819d4f0")}
    assert set(BLOBS)==set(prior["scans"])|set(ADD)
    notes={}
    for pg,blob in BLOBS.items():
        name=pg+".json"
        # GitHub returns a string with no last newline. The local copy ends with LF.
        j=(EXTRA/name).read_bytes().rstrip(b"\n")
        if hashlib.sha1(b"blob "+str(len(j)).encode()+b"\0"+j).hexdigest()!=blob:
            raise ValueError("Layout file changed")
        ref=pg+".ref.jpg"
        native=yale[pg]
        idx=native["url"].split("/")[-5]
        file=idx+".jpg"
        if pg in ADD:
            files[file]=dict(url=native["url"],sha256=native["sha256"])
        path=(EXTRA if pg in ADD else EXTERNAL)/file
        assert digest(path.read_bytes())==native["sha256"]
        files[ref]=dict(url=REF+pg+".jpg",sha256=digest((EXTRA/ref).read_bytes()))
        files[name]=dict(url=BOX+pg+".js",sha256=digest(j),ignore_final_lf=True,blob=blob)
        notes[pg]=dict(scan=file,reference=ref,layout=name,native_url=native["url"],
          width=native["width"],height=native["height"],native_sha256=native["sha256"],
          new=pg in ADD,pilot=pg in PILOT)
    for k,v in files.items():
        b=(EXTRA/k).read_bytes()
        if v.get("ignore_final_lf"):b=b.rstrip(b"\n")
        assert digest(b)==v["sha256"]
    return dict(files=files,notes=notes)

def inputs():
    index=read(HOME/"IMAGES.json")
    if record()!=index:raise ValueError("Image evidence changed")
    return index["notes"]

def native(row):
    return (EXTRA if row["new"] else EXTERNAL)/row["scan"]
if __name__=="__main__":
    dump(HOME/"IMAGES.json",record())
