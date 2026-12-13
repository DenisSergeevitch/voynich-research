"""Read source tokens behind all triplets and test their external flanks."""
from __future__ import annotations
import argparse,re,zipfile
from itertools import chain
from pathlib import Path
from collections import Counter,defaultdict
from study import HOME,EXTERNAL,read,save,load_rows,dump,folder,digest
from word_support import predictions
from joint import merge,parse
from panel7 import ALPH
from material import blocks
from library_expansion import corpus,normal
from lexicons import raw_originals,files
from grid import VPL
from without_y import contains
from corpus import printable

def originals(root,requests):
    target={r["reference"]for r in requests if r["section"]=="added"}
    for name,b,skip in corpus():
        if not skip and name in target:
            yield "added",name,name,list(enumerate(b.decode("utf-8-sig").splitlines(),1))
    refs={r["reference"]for r in requests if r["section"]=="library"}
    old={(r["source"],r["name"]):r["index"]for r in load_rows(root/"19-seize-formes/sources.csv")if r["index"]in refs}
    for k,raw in raw_originals():
        if k not in old:continue
        label=old[k]
        if k[0]=="ita1885":
            with zipfile.ZipFile(EXTERNAL/"ita1885_vpl.zip")as f:payload=f.read("ita1885_vpl.txt")
            assert digest(payload)==VPL["ita1885"][1]
            vals=[(i,r.split(" ",2)[2])for i,r in enumerate(payload.decode("utf-8-sig").splitlines(),1)
                  if r.startswith(k[1]+" ")]
            assert raw=="\n".join(v for j,v in vals)
            yield "library",label,"ita1885_vpl.txt",vals
        else:
            assert k[0]=="original"and k[1].startswith("italien:")
            path=files(EXTERNAL).get(k[1],EXTERNAL/"pg59047.txt")
            fname=str(path.relative_to(EXTERNAL if path.is_relative_to(EXTERNAL)else HOME.parents[1]))
            original=path.read_text(encoding="utf-8",errors="ignore")
            raw=raw.replace("\r\n","\n")
            i=original.index(raw)
            yield "library",label,fname,list(enumerate(raw.splitlines(),original.count("\n",0,i)+1))

def evidence(root,requests):
    qs=defaultdict(dict)
    for j,q in enumerate(requests,1):
        qs[q["section"],q["reference"],q["mode"]][int(q["offset"])]=(j,q)
    detail=[]
    for section,ref,name,lines in originals(root,requests):
        for mode in ("standard","split"):
            needs=qs.pop((section,ref,mode),{})
            if not needs:continue
            loc=[];rexp=re.compile(r"\S+"if mode=="standard"else r"[^\W\d_]+")
            stop=max(needs)+4
            for lineno,line in lines:
                for m in rexp.finditer(line):
                    word=normal(m[0])
                    if word:loc.append((word,lineno,m.start(),m.end(),m[0],line))
                if len(loc)>=stop:break
            for j,(n,q)in needs.items():
                seq=loc[j:j+3]
                assert [r[0]for r in seq]==q["phrase"].split()
                assert (loc[j-1][0]if j else "")==q["previous"]
                assert (loc[j+3][0]if j+3<len(loc)else "")==q["following"]
                a,b,c=seq
                parts=[v[-2]for v in seq]
                raw=a[-1][a[2]:c[3]]if a[1]==c[1]else " | ".join(parts)
                if len(raw)>64:raw=" | ".join(parts)
                # Retain only the three matched tokens and their source coordinates.
                detail.append(dict(id=n,**q,file=name,first=a[1],last=c[1],column=a[2]+1,original=raw))
    assert not qs and len(requests)==len(detail)
    return sorted(detail,key=lambda v:v["id"])

def pattern(word,row):
    # Unknown units are allowed independent arbitrary substrings. Thus a
    # failed test cannot be rescued by choosing missing values retrospectively.
    m=int(row["model"]);rev=int(row["reverse"])
    table=parse(row["values"])if m>=0 else dict(zip(ALPH,row["values"].split("."),strict=True))
    w=merge(word,m)
    mask="".join(table.get(c,"*")for c in w)
    return mask[::-1]if rev else mask

def side(line,slot,target,table):
    if not 0<=slot<len(line.words)or line.words[slot]is None:return "","","unavailable"
    v=line.words[slot]
    pro=pattern(v,table)
    if not target:return v,pro,"boundary"
    ok=contains(target,tuple(pro.split("*")))
    return v,pro,("possible"if "*"in pro else"exact")if ok else"excluded"

def check(root,rows,detail):
    labels=load_rows(root/"77-deux-faces/tables.csv")
    refs=defaultdict(list)
    for q in detail:refs[q["phrase"]].append(q)
    lines={k:{l.loc:l for l in chain(*blocks(k))}for k in ("ZL","IT")}
    outcomes=[];tests=[];stats=Counter();by=defaultdict(set)
    for n,r in enumerate(rows,1):
        j=int(r["slot"])-1
        t=labels[int(r["table"])-1];rev=int(t["reverse"]);order=int(r["order"])
        assert all(t[k]==r[k]for k in ("panel","values","reverse"))
        assert r["size"]=="3" and r["primary"]==str(int(order==rev))
        for label,book in lines.items():
            line=book[r["locus"]]
            assert ".".join(line.words[j:j+3])==r["units"]
            assert " ".join([pattern(u,t)for u in line.words[j:j+3]][::-1 if order else 1])==r["phrase"]
            for q in refs[r["phrase"]]:
                before,after=q["previous"],q["following"]
                if order:before,after=after,before
                def test(i,z):
                    if not line.pair(i if i<j else i-1):return "","","unavailable"
                    return side(line,i,z,t)
                left,a,b=test(j-1,before);right,c,d=test(j+3,after)
                data=dict(match=n,source=q["id"],witness=label,table=r["table"],locus=r["locus"],
                   slot=r["slot"],primary=r["primary"],phrase=r["phrase"],before=before,left=left,left_pattern=a,
                   left_status=b,after=after,right=right,right_pattern=c,right_status=d)
                stats[r["locus"],r["slot"],r["primary"],label,b,d]+=1
                by[r["phrase"],label].add((b,d))
                if label=="ZL"and q["mode"]=="standard"and r["group"]=="B":
                    assert b==d=="excluded"
                tests.append(data)
            outcomes.append(dict(id=n,witness=label,locus=line.loc,slot=r["slot"],table=r["table"],
                model=t["model"],reverse=rev,order=order,units=r["units"],phrase=r["phrase"],
                primary=r["primary"],sheet_lost=t["sheet_lost"],all_lost=t["all_lost"],full_pages_lost=t["full_pages_lost"]))
    sums=[dict(locus=k,slot=j,primary=p,witness=x,left=a,right=b,n=ct)
          for (k,j,p,x,a,b),ct in sorted(stats.items())]
    return outcomes,tests,sums

def run(out,root=HOME/"resultats"):
    req=load_rows(root/"83-passages/originals.csv")
    rows=load_rows(root/"83-passages/long.csv")
    sources=evidence(root,req)
    cases,tests,summary=check(root,rows,sources)
    positions=[r for r in load_rows(root/"31-reperes/positions.csv")
         if (r["locus"]in ("f106r.2","f84v.22")and int(r["slot"])>=5)or r["units"]=="CokCedy"]
    out=folder(out)
    for title,items in (("locations",sources),("tables",cases),("tests",tests),("summary",summary),("positions",positions)):
        save(out/(title+".csv"),items)
    print(len(rows),len(sources),len(tests),len(summary),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);run(p.parse_args().out)
