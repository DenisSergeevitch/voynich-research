"""Separate lexical sources and two boundary conventions, preserving their letter stream."""
from __future__ import annotations
from pathlib import Path
import re,html,unicodedata,zipfile,hashlib,xml.etree.ElementTree as et
from collections import Counter,defaultdict
from study import HOME,EXTERNAL,EXTRA,read,extra,save,digest,folder,load_rows,fingerprint
from grid import LABELS,SIGNS,render,VPL,normaliser
from recipes import data
from clear import pin,read_para
from panel import files

def raw_originals():
    for name,p in files(EXTERNAL).items():
        raw=p.read_text(encoding="utf8",errors="ignore")
        m=0
        for v in re.finditer(r"\S+",raw):
            if normaliser(v.group()):
                m+=1
                if m==401:break
        yield ("original",name),raw[v.start():]
    body=et.fromstring(pin(EXTERNAL/"celsus.xml")).find(".//{*}body")
    yield ("original","latin:celsus")," ".join(read_para(p)for p in body.findall(".//{*}p"))
    art=pin(EXTERNAL/"pg59047.txt").decode("utf8")
    yield ("original","italien:59047"),re.split(r"^\*\*\* (?:START|END).*?\*\*\*\s*$",art,flags=re.M)[1]
    t=data(EXTERNAL,"latin")[266]
    t=re.sub(r'<span class="pagina"[^>]*>.*?</span>'," ",t)
    yield ("original","latin:medieval")," ".join(html.unescape(re.sub(r"<[^>]+>","",q))
                                               for q in re.findall(r'<p>(.*?)</p>',t))
    s=data(EXTERNAL,"italien")
    pieces=re.split(r"\n\s*\n","\n".join(s[1162:2783]))
    yield ("original","italien:medieval")," ".join(re.sub(r"\[\d+\]","",p)for p in pieces
                                                    if p.strip() and p.strip()[0]not in "=_")
    for edition,(_,payload) in VPL.items():
        with zipfile.ZipFile(EXTERNAL/(edition+"_vpl.zip"))as f:
            b=f.read(edition+"_vpl.txt")
        if digest(b)!=payload:raise ValueError(edition)
        by=defaultdict(list)
        for line in b.decode("utf-8-sig").splitlines():
            book,verse,text=line.split(" ",2)
            by[book].append(text)
        for book,t in by.items():yield (edition,book),"\n".join(t)
    t=extra("historia.html")
    out=[html.unescape(q.strip()) for q in re.findall(r"<p>(.*?)</p>",t,re.I|re.S)
          if "<table" not in q.lower() and not q.strip().isupper()]
    yield ("extra","abelard")," ".join(out)
    s=extra("pg47565.txt","utf-8-sig").splitlines()
    yield ("extra","boccaccio")," ".join(t for t in s[106:9725] if not t.strip().isupper()
          and not t.strip().startswith("[Nota: Lez.") and not t.strip().isdigit())

def each_original(root):
    links={(r["source"],r["name"]):r for r in load_rows(root/"19-seize-formes/sources.csv")}
    assert len(links)==192
    for k,raw in raw_originals():
        r=links.pop(k)
        original=[s for s in map(normaliser,raw.split())if s]
        if fingerprint(original)!=r["with_boundaries"]:raise ValueError(k)
        words=[s for s in map(normaliser,re.findall(r"[^\W\d_]+",raw)) if s]
        if digest("".join(words).encode())!=r["normalized_sha256"]:raise ValueError((k,"new letters"))
        yield r,raw,original,words
    assert not links

def morphology():
    records=[]
    result=defaultdict(set)
    for filename,r in sorted(read(HOME/"EXTENSION.json")["files"].items()):
        raw=(EXTRA/filename).read_bytes()
        if digest(raw)!=r["sha256"] or hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!=r["blob"]:
            raise ValueError(filename)
        lang="latin" if "Latin" in r["repo"] or filename=="ext-lat" else "italien"
        method="UD" if filename.endswith(".conllu") else "UniMorph"
        vocab=set();lemma=set();stat=Counter()
        for line in raw.decode("utf-8-sig").splitlines():
            if not line or line.startswith("#"):continue
            fields=line.split("\t")
            if method=="UD":
                if not fields[0].isdigit():continue
                assert len(fields)==10
            else:
                assert len(fields)==3
                if not re.search(r"\s",fields[0]) and (name:=normaliser(fields[0])):lemma.add(name)
            stat["entries"]+=1
            form=fields[1]
            if re.search(r"\s",form):
                stat["multiple"]+=1
                continue
            if v:=normaliser(form):vocab.add(v)
            else:stat["empty"]+=1
        total=vocab|lemma
        records.append(dict(file=filename,language=lang,method=method,entries=stat["entries"],
                      multi=stat["multiple"],empty=stat["empty"],distinct_forms=len(vocab),
                      lemmas=len(lemma),distinct_all=len(total),sha256=fingerprint(sorted(total))))
        result[method,lang].update(total)
    return records,dict(result)

def vocabulary(root):
    counts=[];base=defaultdict(set)
    for r,raw,words,finer in each_original(root):
        lang=r["language"]
        base["original",lang].update(words)
        base["split",lang].update(finer)
        counts.append(dict(index=r["index"],name=r["name"],language=lang,n0=len(words),
           n1=len(finer),v0=len(set(words)),v1=len(set(finer)),
           separated=fingerprint(finer),shared_letters=r["normalized_sha256"]))
    register,extra=morphology()
    base.update(extra)
    for k in ["original","split","UD","UniMorph"]:
        base[k,"union"]=base[k,"latin"]|base[k,"italien"]
    assert len(base["original","union"])==211831
    return base,counts,register
