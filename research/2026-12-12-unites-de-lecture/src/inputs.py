"""Audit source versions. Network is off unless --download is explicitly passed."""
from __future__ import annotations
from collections import Counter
import argparse,hashlib,subprocess
from pathlib import Path
from urllib.parse import urlsplit
from study import HOME,REPO,OLD,EXTERNAL,EXTRA,BASE,DATA,read,dump,digest
from placement import CALIBRATION,EXPECTED
from image_sources import INDEX,INDEX_SHA
import sources as old
SETS=("IMAGES","REPLICATION","SOLITARY","EXTENSION","WITNESS","FREQUENT","PAGES_B","ALIM","BARS")
HOSTS={"raw.githubusercontent.com","www.voynichese.com","collections.library.yale.edu",
       "www.voynich.nu","www.thelatinlibrary.com","www.gutenberg.org","alim-admin.unisi.it",
       "codeload.github.com"}|old.HOSTS

def manifest():
    previous=read(OLD/"SOURCES.json")
    if previous!=dict(base=old.BASE,repo=old.archive(),external=old.inputs()):
        raise ValueError("Prior source registry has changed")
    inside=previous["repo"].copy()
    inside[str(CALIBRATION.relative_to(REPO))]=EXPECTED
    inside[str(INDEX.relative_to(REPO))]=INDEX_SHA
    inside[str((OLD/"SOURCES.json").relative_to(REPO))]="10d49d2bfca84e259d4ad5bca233b5270f6f5d6eeeaa2136977e4677afca0957"
    docs={k:dict(url=u,sha256=h)for k,(u,h)in DATA.items()}
    for name in SETS:
        x=read(HOME/(name+".json"))["files"]
        if set(x)&set(docs):raise ValueError("Repeated path")
        docs.update(x)
    added=read(HOME/"references/allen-2026-11-22/receipt.json")["added_images"]
    for item in added.values():
        name=item["url"].split("/")[-5]+".jpg"
        assert name not in docs
        docs[name]={k:item[k]for k in ("url","sha256")}
    assert len(docs)==287
    docs.update(read(HOME/"LATIN.json")["files"])
    assert len(docs)==288
    return dict(base=BASE,repo=inside,external=previous["external"],additional=docs)

def verify_bytes(b,v):
    if v.get("ignore_final_lf"):b=b.rstrip(b"\n")
    if "blob"in v:
        blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        if blob!=v["blob"]:raise ValueError("unexpected Git blob")
    if "text_fingerprint"in v:
        import zipfile,io
        from study import fingerprint
        with zipfile.ZipFile(io.BytesIO(b))as z:
            if z.comment.decode("ascii")!=v["commit"]or sum(r.file_size for r in z.infolist())>110000000:
                raise ValueError("Unexpected Latin Library metadata")
            rows=sorted([k.split("/",1)[1],digest(z.read(k))]for k in z.namelist()if k.endswith(".txt"))
        if len(rows)!=v["members"]or fingerprint(rows)!=v["text_fingerprint"]:raise ValueError("Latin Library texts changed")
        return "identical"if digest(b)==v["sha256"]else "texts_only"
    status=old.check(b,v)
    return status

def check_item(root,name,v,download=False):
    path=(root/name).resolve()
    if path==root or not path.is_relative_to(root) or ".."in Path(name).parts:
        raise ValueError("Not a local relative source")
    if not path.exists()and download:
        if path==REPO or REPO in path.parents:raise ValueError("Inputs must stay outside the repository")
        source=urlsplit(v["url"])
        if source.scheme!="https"or source.netloc not in HOSTS:raise ValueError("Unlisted source")
        data=subprocess.check_output(["curl","--proto","=https","--proto-redir","=https",
           "--location","--fail","--silent","--show-error","--max-time","120","--retry","1",
           "--max-filesize","50000000",v["url"]])
        if v.get("recode"):data=data.decode("latin-1").encode("utf8")
        verify_bytes(data,v)
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open("xb") as f:f.write(data)
    return verify_bytes(path.read_bytes(),v)

def audit(download=False,create=False):
    if not __debug__:raise SystemExit("Do not disable assertions")
    inventory=manifest()
    if not create and read(HOME/"SOURCES.json")!=inventory:raise ValueError("Registry mismatch")
    for p,h in inventory["repo"].items():
        if digest((REPO/p).read_bytes())!=h:raise ValueError("Unexpected file: "+p)
    issues=[];count=Counter()
    for label,root in (("external",EXTERNAL),("additional",EXTRA)):
        for filename,r in sorted(inventory[label].items()):
            try:
                check=check_item(root,filename,r,download)
                count[check]+=1
                if check!="identical":print(filename,check,flush=True)
            except Exception as ex:issues.append((filename,str(ex)))
    if issues:raise RuntimeError(issues)
    if create:dump(HOME/"SOURCES.json",inventory)
    n=dict(repository=len(inventory["repo"]),prior=len(inventory["external"]),
        additional=len(inventory["additional"]),status=dict(count))
    print("Verified sources",n,flush=True)
    return n

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--download",action="store_true",help="Retrieve missing public files only, outside the repository")
    p.add_argument("--write-manifest",action="store_true")
    a=p.parse_args()
    audit(a.download,a.write_manifest)
