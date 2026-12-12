"""Normalized references for the two-state and no-space diagnostics."""
from __future__ import annotations
import json
import re
import sys
import string
from pathlib import Path
import xml.etree.ElementTree as et
from corpus import EXTERNAL,ROOT,digest
from panel import files,targets,verify,G

verify()
if digest((G/"modele_langue.py").read_bytes())!="a1cd134b84bb2b148e23e3dbed3e5f534799d0cf13be913ae1026823e0e306e7":
    raise ValueError("Language model builder changed")
sys.path.insert(0,str(G))
from commun import LETTRES,normaliser

FIXED={"celsus.xml":"a4a5194ba38a7efd5192d20f2a7b696f4fa64105010eb629aa7c35255a935145",
       "pg59047.txt":"4b49e6e754b3f7c90e394d00b421f60061bffb39b9c212d2f956efad70901e47"}
TECH=("latin:celsus","italien:59047")


def pin(path):
    data=Path(path).read_bytes()
    if digest(data)!=FIXED[Path(path).name]:
        raise ValueError("Technical witness changed")
    return data


def read_para(t):
    tag=t.tag.split("}")[-1]
    if tag in ("note","head","sic","del","figure"):
        return ""
    if tag=="foreign":
        return " "
    return (t.text or "")+"".join(read_para(s)+(s.tail or "") for s in t)


def tech(folder):
    body=et.fromstring(pin(Path(folder)/"celsus.xml")).find(".//{*}body")
    txt=" ".join(read_para(p) for p in body.findall(".//{*}p"))
    art=pin(Path(folder)/"pg59047.txt").decode("utf8")
    parts=re.split(r"^\*\*\* (?:START|END).*?\*\*\*\s*$",art,flags=re.M)
    if len(parts)!=3:
        raise ValueError("Gutenberg marker missing")
    return {k:[w for w in map(normaliser,doc.split()) if w] for k,doc in zip(TECH,(txt,parts[1]))}


def books(folder):
    """Keep the same word handling as the repetition panel, skipping the 400-word headers."""
    d={name:[w for w in map(normaliser,path.read_text(encoding="utf8",errors="ignore").split())
               if w][400:] for name,path in files(folder).items()}
    return {**d,**tech(folder)}


def windows(text,n=80):
    return (text[i:i+n] for i in range(max(0,len(text)-n+1)))


def check_overlap(refs,fit,heldout,n=80):
    if len(fit)<n or len(heldout)<n:
        raise ValueError("Not enough text")
    wanted=set(windows(fit,n)) | set(windows(heldout,n))
    return (sum(1 for doc in refs for x in windows(doc,n) if x in wanted),
            len(set(windows(fit,n)) & set(windows(heldout,n))))
