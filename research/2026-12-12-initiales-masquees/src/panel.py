"""Restore exactly the 47 texts in the project's repertoire table. No changes to prior areas."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import time
import re
from urllib.parse import urlparse
import sys
from corpus import ROOT,HOME,EXTERNAL,digest

G=HOME.parent/"2026-12-08-message-ou-generateur"
R=HOME.parent/"2026-12-16-repertoire"
CHECKS={
    R/"RESULTATS.json":"3ec4a6a9628883bf99c5c4496edb8fc7bd9f20217e35756629f4e3b55b3df76b",
    G/"commun.py":"cd2a54b11aaaf1cedf9af28fe5f3355ea44d9f6b024cb6d9a6453a54fb7fe562",
    G/"SOURCES_LATIN.json":"9e88575f7fcd212e9d8120bcb7dc1e0cbac897a39f24dae1e7784954c7044b32",
    G/"SOURCES_ITALIEN.json":"3dfe6a1d87aa7118eeae02afeb2147ac26c8b8ba6d2306dda0b692038a844e9e",
}
DANTE="aafa15bbc0644dac7680ce3d0e4494b99775fbc83394cb7ad88145a0f8d6b31e"


def verify():
    for file,h in CHECKS.items():
        if digest(file.read_bytes())!=h:
            raise ValueError("Modified prior record "+str(file))


def targets():
    verify()
    panel=json.loads((R/"RESULTATS.json").read_text())["panel"]
    table={}
    for lg in ("latin","italien"):
        index=json.loads((G/("SOURCES_"+lg.upper()+".json")).read_text())
        for row in index:
            src=row["source"]
            name=row["local"]
            key=lg+":"+name[:-4]
            if key not in panel:
                continue
            table[key]=dict(name=name,url=src.split(" ")[0],recode="latin-1" in src,
                            sha256=row.get("sha256") or row["sha256_local"])
    data=json.loads((ROOT/"voynich_phase2/SOURCES_AND_LIMITS.json").read_text())["sources"]
    d=next(v for v in data if v.get("file")=="data/dante.txt")
    if d["sha256"]!=DANTE:
        raise ValueError("Dante reference changed")
    table["italien:dante"]=dict(name="dante.txt",url=d["url"],recode=False,sha256=DANTE)
    if set(table)!=set(panel) or len(table)!=47:
        raise ValueError("Wrong set of books")
    for k,v in table.items():
        u=urlparse(v["url"])
        if u.scheme!="https" or u.netloc!="raw.githubusercontent.com" or not re.fullmatch(
                "[A-Za-z0-9._-]+[.]txt",v["name"]):
            raise ValueError(k)
    return table


def get(root,key,v,fetch=False):
    dest=Path(root)/"panel"/key.split(":")[0]/v["name"]
    if not dest.exists() and fetch:
        data=subprocess.check_output(["curl","--fail","--location","--silent","--show-error",
               "--proto","=https","--max-time","55","--retry","1",v["url"]])
        if v["recode"]:
            data=data.decode("latin1").encode("utf8")
        if digest(data)!=v["sha256"]:
            raise ValueError("Remote digest mismatch "+key+" "+digest(data))
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open("xb") as f:
            f.write(data)
    if digest(dest.read_bytes())!=v["sha256"]:
        raise ValueError("Local digest mismatch "+key)
    return dest


def files(root):
    return {key:get(root,key,v) for key,v in targets().items()}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--download",action="store_true",help="Fetch missing pinned public texts only")
    ap.add_argument("--sample",action="store_true",help="Check the first target only")
    a=ap.parse_args()
    warnings=[]
    for i,(k,v) in enumerate(targets().items(),1):
        try:
            result=get(a.external,k,v,a.download)
        except (OSError,subprocess.CalledProcessError,ValueError) as exc:
            print(k,str(exc),flush=True)
            warnings.append(k)
        else:
            print(i,k,v["sha256"][:10],flush=True)
        if a.sample:
            break
    if warnings:
        raise SystemExit("Could not restore "+str(warnings))
