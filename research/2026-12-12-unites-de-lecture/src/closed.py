"""Confront fully determined letters of two further rows with each entire reference."""
from __future__ import annotations
from collections import Counter,defaultdict,deque
from itertools import chain
from pathlib import Path
import argparse
from study import HOME,load_rows,read,dump,save,folder,fingerprint
from two_lines import separate,emit,places,parse,trace,blocks,library,bounds
from line_match import patterns
from print_audit import Raw

def references():
    out={};record={}
    for n in ("ZL","IT","ZL-char","IT-char"):
        d=[l for l in chain(*blocks(n)) if l.loc in ("f75r.39","f75r.46")]
        assert len(d)==2 and not any(l.breaks for l in d)
        assert d[0].loc=="f75r.39" and d[1].loc=="f75r.46"
        out[n]=[l.words for l in d];record[n]={l.loc:l.words for l in d}
    for n,base in (("CD","ZL-char"),("FG","IT-char")):
        data=parse(n)
        hist=trace(n,data)[0]
        assert data["f75r.39"].words==out[base][0]
        record[n]={l:dict(edition=data[l].raw,words=data[l].words,archive=hist.get(l))
                      for l in ("f75r.39","f75r.46")}
    probes={}
    for kind,suffix in (("unit",""),("char","-char")):
        u,v=(out[n+suffix] for n in ("ZL","IT"))
        assert u[1][:6]==v[1][:6]
        probes[kind]={"39-ZL-4":"".join(u[0][:4]),"39-IT-4":"".join(v[0][:4]),
                      "39-ZL-6":"".join(u[0]),"39-IT-6":"".join(v[0]),
                      "46-both-6":"".join(u[1][:6])}
    return probes,record

def run(dest,root=HOME/"resultats"):
    previous=root/"17-deux-lignes"
    data=load_rows(previous/"third.csv")
    group=read(previous/"register.json")["groups"]
    lib=library()
    pats=patterns(root/"01-releves")
    probes,reg=references()
    refs=[row[2] for row in lib]
    cache={}
    def locations(needle):
        if needle not in cache:
            cache[needle]=[(i,j) for i,s in enumerate(refs) for j in places(s,needle)]
        return cache[needle]
    scores=[];counts=defaultdict(list);hits=[]
    ids=set()
    for row in data:
        k=dict(s.split("=") for s in row["full"].split(","))
        idx=int(row["book"]);rev=int(row["reverse"])
        s=refs[idx];case=row["case"];mode=case.split("-")[1]
        ids.add((case,row["full"]))
        spans=[]
        for pref,w in zip(("ref","right","l"),(pats[case].line,"".join(group[mode][3:]),
                                                          "".join(group[mode][:3])),strict=True):
            a,b=int(row[pref+"_start"]),int(row[pref+"_end"])
            assert emit(w,k)==(s[a:b][::-1] if rev else s[a:b])
            assert all(separate((a,b),t) for t in spans)
            spans.append((a,b))
        for kind,w in probes[mode].items():
            if set(w)-k.keys():
                assert kind in ("39-ZL-6","39-IT-6") and set(w)-k.keys()=={"t"}
                continue
            pred=emit(w,k)
            if not pred:raise ValueError("No text to compare")
            code=fingerprint([case,row["full"]])
            direct=pred[::-1] if rev else pred
            m=dict(id=row["id"],case=case,key_sha256=code,probe=kind,reverse=rev,letters=len(pred),
                   prediction_sha256=fingerprint(pred),same=0,adjacent=0,overlap=0,elsewhere=0)
            for other,x in locations(direct):
                y=x+len(direct)
                if other==idx and any(not separate((x,y),r) for r in spans):
                    m["overlap"]+=1
                    continue
                m["same" if other==idx else "elsewhere"]+=1
                if other==idx and (y==spans[0][0] if rev else x==spans[0][1]):
                    m["adjacent"]+=1
                hits.append(dict(key_sha256=code,probe=kind,book=other,start=x,stop=y))
            counts[kind].append(m)
            scores.append(m)
    assert len(ids)==len(data)
    totals=[]
    for kind,rows in sorted(counts.items()):
        totals.append(dict(probe=kind,trials=len(rows),unique=len({x["prediction_sha256"] for x in rows}),
            min_length=min(x["letters"]for x in rows),max_length=max(x["letters"]for x in rows),
            **{v:sum(bool(x[v]) for x in rows) for v in ("same","adjacent","overlap","elsewhere")}))
    raw_cache={}
    for idx in {int(row["book"]) for row in data}:
        raw_cache[idx]=Raw(lib[idx][1],refs[idx])
    inventory=[]
    for r in data:
        t=raw_cache[int(r["book"])]
        d=dict(id=r["id"],case=r["case"],key_sha256=fingerprint([r["case"],r["full"]]))
        for part in ("ref","right","l"):
            q=t.trace(int(r[part+"_start"]),int(r[part+"_end"]))
            d.update({part+"_"+n:x for n,x in zip(("first","last","digits","start","end"),q,strict=True)})
        inventory.append(d)
    out=folder(dest)
    dump(out/"readings.json",dict(texts=reg,probes=probes))
    save(out/"traces.csv",inventory)
    save(out/"tests.csv",scores)
    save(out/"matches.csv",hits,["key_sha256","probe","book","start","stop"])
    save(out/"summary.csv",totals)
    return totals

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out))
