"""Build a stress test from a complete, pinned Latin Library archive.

Keep source texts, streams and intermediate spelling tables outside the repository.
CLTK latin library 76229acaf0, public domain mark. The 34 previous files
are skipped entirely instead of adding back their first 400 words.
"""
from __future__ import annotations
import argparse,zipfile,re
from collections import Counter,defaultdict
from pathlib import Path
from functools import lru_cache
from study import HOME,EXTRA,EXTERNAL,load_rows,read,save,dump,digest,fingerprint,folder
from panel7 import read_pool
from siena import books,block,IDS
from inventories import export,prepare,series
from inputs import verify_bytes
from grid import normaliser
from certificate import readings,SIX,evaluate
from nine import prove

@lru_cache(maxsize=125000)
def normal(v):return normaliser(v)

def split(raw):
    a=[v for v in map(normal,raw.split())if v]
    b=[v for v in map(normal,re.findall(r"[^\W\d_]+",raw))if v]
    if "".join(a)!="".join(b):
        # Both original conventions may have distinct ligature or combining
        # character handling. Stop instead of silently dropping an entry.
        raise ValueError("Stream mismatch")
    return a,b

def corpus():
    src=read(HOME/"LATIN.json")["files"]["latin-library.zip"]
    raw=EXTRA/"latin-library.zip"
    verify_bytes(raw.read_bytes(),src)
    roots=read(HOME/"SOURCES.json")["external"]
    old={k["url"].split("/master/")[1]:(EXTERNAL/m)for m,k in roots.items()
         if "cltk/lat_text_latin_library"in k["url"]}
    assert len(old)==34
    with zipfile.ZipFile(raw)as z:
        paths={name.split("/",1)[1]:name for name in z.namelist()if name.endswith(".txt")}
        assert len(paths)==2141
        for f,path in sorted(paths.items()):
            payload=z.read(path)
            omit=f in old
            if omit:assert old.pop(f).read_bytes()==payload
            yield f,payload,omit
        assert not old

def streams(tmp,old,root):
    base={r["sha256"]for r in load_rows(root/"65-suite-continue/references.csv")}
    seen={};reg=[];entries=[];std=set();extended=set();focus=[]
    path=tmp/"books.txt";bounds=tmp/"limits.txt"
    with path.open("x",encoding="ascii")as f,bounds.open("x",encoding="ascii")as g:
        for name,payload,skip in corpus():
            h=digest(payload)
            raw=payload.decode("utf-8-sig")
            a,b=split(raw)
            s="".join(a);tag=digest(s.encode("ascii"))
            prior=seen.get(tag,"")
            note="previous"if skip else "no_letters"if not s else "included"
            entries.append(dict(file=name,sha256=h,nbytes=len(payload),status=note,letters=len(s),standard=len(a),
                    split=len(b),same_as=prior,earlier_stream=int(tag in base),normalized=tag))
            seen.setdefault(tag,name)
            if skip or not s:continue
            y=sorted(set(b)|set(a))
            for z in y:
                if z.startswith(("ferare","serare","ferrare","serrare","rre")):
                    focus.append(dict(entry=z,document=name,standard=a.count(z),split=b.count(z),in_earlier=int(z in old)))
            std.update(a);extended.update(b)
            idx=len(reg)
            print(idx,s,file=f)
            print(" ".join(str(len(w))for w in a),file=g)
            print(" ".join(str(len(w))for w in b),file=g)
            reg.append(dict(id=idx,section="Latin_Library",reference=name,language="mixed",
                            n=len(s),standard=len(a),split=len(b),sha256=tag))
    add=std|extended
    stat=dict(archive=len(entries),skipped=sum(r["status"]=="previous"for r in entries),
         empty=sum(r["status"]=="no_letters"for r in entries),files=len(reg),
         duplicates=len(reg)-len({r["sha256"]for r in reg}),
         letters=sum(r["n"]for r in reg),standard=sum(r["standard"]for r in reg),split=sum(r["split"]for r in reg),
         unique_standard=len(std),unique_split=len(extended),unique=len(add),additional=len(add-old),
         prior=len(old),expanded=len(add|old),dictionary=fingerprint(sorted(add|old)))
    assert "ferare"in add and "ferare"not in old
    return reg,entries,stat,focus,add

def check(lex,src):
    sols=[];tally=[]
    for rev in (0,1):
        v={s[::-1]for s in lex}if rev else lex
        candidates=sorted(readings(v))
        assert len(set(candidates))==len(candidates)
        accepted=0
        for key in candidates:
            preds,missing=evaluate(key,rev,SIX,lex)
            assert missing<={SIX[0]}
            if not missing:
                accepted+=1
                sols.append(dict(inventory=src,reverse=rev,values=".".join(key),outputs=" ".join(preds.values())))
        tally.append(dict(inventory=src,scope="six",reverse=rev,precursors=len(candidates),n=accepted))
    for r in prove(lex):
        tally.append(dict(inventory=src,scope="nine",reverse=r["reverse"],precursors="",n=r["n"]))
        if r["n"]:sols.append(dict(inventory=src,reverse=r["reverse"],values=r["first"],outputs="see nine.py"))
    print(tally,flush=True)
    return tally,sols

def run(tmp,out,root=HOME/"resultats",shared=None):
    path=shared or prepare(tmp,root)
    old=read_pool(path,root)|block(books(),IDS)
    assert len(old)==890348
    reg,entries,stat,focus,add=streams(tmp,old,root)
    print(stat,flush=True)
    export(tmp/"plus.txt",old|{"ferare"},series(root)[0])
    export(tmp/"expanded.txt",old|add,series(root)[0])
    calls=[];hits=[]
    for name,vocab in (("plus",old|{"ferare"}),("expanded",old|add)):
        x,y=check(vocab,name);calls+=x;hits+=y
    out=folder(out)
    for name,rows in (("references",reg),("entries",entries),("examples",focus),
                      ("counts",calls),("solutions",hits)):
        save(out/(name+".csv"),rows,columns=list(rows[0])if rows else ["inventory","reverse","values","outputs"])
    dump(out/"summary.json",stat)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
