"""Concentration constraints for deterministic decoding independent of the search engine."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
import re,itertools,json,argparse,subprocess,tempfile
from constraints import build,template
from corpus import EXTERNAL,dump,load_corpus,write_csv,printable
from clear import books,LETTRES
from boundary import clean
from squares import tagged,METHODS

KS={1:tuple(range(1,23)),2:(1,5,10,20,50,100),3:(1,5,10,20,50,100)}
TABLE=str.maketrans(LETTRES,"abcdefghijklmnopqrstuv")
FOCUS={"f25r.5":["f25r.5"],"f75r.38":["f75r.38"],"f75r.36-39":[f"f75r.{i}" for i in range(36,40)]}


def grams(seq,m):
    return (tuple(seq[i:i+m]) for i in range(len(seq)-m+1))


def top(lines):
    out={}
    for m,ks in KS.items():
        counts=Counter(a for row in lines for a in grams(row,m))
        ranked=counts.most_common()
        for k in ks:
            out[(m,k)]=dict(total=sum(n for _,n in ranked[:k]),available=counts.total(),types=len(counts),
                heaviest=".".join(str(t)+u for t,u in ranked[0][0]),leading=ranked[0][1])
    return out


def longest(lines,g,reserve):
    runs=[]
    prev=None
    for l in lines:
        m=re.fullmatch(r"f\w+\.(\d+)",l.loc)
        if not (m and clean(l) and l.group==g and l.sheet in reserve):
            prev=None
            continue
        if prev!=(l.page,int(m[1])):
            runs.append([])
        prev=l.page,int(m[1])+1
        runs[-1].append(l)
    return max(runs,key=lambda ls:sum(len(w) for l in ls for w in l.words))


def readings(corpora,res):
    groups={}
    for tr in ("ZL","ZL-char","IT","IT-char"):
        for g in "AB":
            if tr.startswith("ZL"):
                groups[tr,g+"-test"]=[l for l in corpora[tr] if l.group==g and clean(l) and l.sheet in res]
            groups[tr,g+"-run"]=longest(corpora[tr],g,res)
    for tr in ("ZL","ZL-char","GC"):
        for k,ids in FOCUS.items():
            ls=[l for l in corpora[tr] if l.loc in ids and clean(l)]
            if [l.loc for l in ls]==ids:
                groups[tr,k]=ls
    records=[]
    pat={}
    lines={}
    search=[]
    for (tr,k),ls in groups.items():
        for mode in METHODS:
            seq=[tagged(l,tr,mode) for l in ls]
            info=dict(tr=tr,selection=k,mode=mode,n=sum(map(len,seq)),lines=len(ls),
                      first=ls[0].loc,last=ls[-1].loc)
            lines[f"{tr}-{k}"]=[l.loc for l in ls]
            for (m,t),v in top(seq).items():
                records.append(dict(**info,m=m,k=t,**v))
            if k in FOCUS:
                for inv in (False,True):
                    raw=sum(seq,[])
                    ids=template(raw[::-1] if inv else raw)
                    key=pat.setdefault(ids,len(pat))
                    search.append(dict(**info,reverse=int(inv),id=key))
    return records,{n:v for v,n in pat.items()},search,lines


def process(exe,raw,widths,patterns):
    text=raw.translate(TABLE)+"\n"
    for w in sorted(widths):
        for m,ks in KS.items():
            text+=f"M {w} {m} "+" ".join(map(str,ks))+"\n"
    for k,seq in patterns.items():
        text+=f"D {k} "+" ".join(map(str,seq))+"\n"
    answers=subprocess.check_output([str(exe)],input=text,text=True).splitlines()
    peaks={}
    best={}
    for line in answers:
        op,*v=line.split()
        if op=="M":
            w,m,k,n,i=map(int,v)
            peaks[w,m,k]=(n,i)
        elif op=="D":
            k,w,loss,i,hits=map(int,v)
            if w!=len(patterns[k]):
                raise ValueError("Bad length")
            best[k]=(loss,i,hits)
        else:
            raise ValueError("Unknown result")
    return peaks,best


def modal_reading(seq,s):
    index=defaultdict(Counter)
    for t,b in zip(seq,s):
        index[t][b]+=1
    loss=sum(h.total()-h.most_common(1)[0][1] for h in index.values())
    return loss


def run(folder,out):
    if out.exists():
        raise FileExistsError("Fresh directory only")
    out.mkdir(parents=True)
    corpora,res,*_=load_corpus(folder)
    records,patterns,search,lines=readings(corpora,res)
    widths={v["n"] for v in records}
    dump(out/"lines.json",lines)
    dump(out/"templates.json",patterns)
    print("window widths",len(widths),"keys",len(patterns),flush=True)
    peaks=defaultdict(list)
    fits=defaultdict(list)
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"concentration")
        for book,ws in sorted(books(folder).items()):
            raw="".join(ws)
            p,b=process(exe,raw,widths,patterns)
            for (w,m,k),(n,i) in p.items():
                peaks[w,m,k].append(dict(book=book,length=w,m=m,k=k,peak=n,offset=i))
            for k,(loss,i,hits) in b.items():
                if modal_reading(patterns[k],raw[i:i+len(patterns[k])])!=loss:
                    raise ValueError("Failed to confirm best letter map")
                fits[k].append(dict(book=book,id=k,loss=loss,offset=i,hits=hits))
    write_csv(out/"peaks.csv",itertools.chain.from_iterable(peaks.values()))
    write_csv(out/"errors.csv",itertools.chain.from_iterable(fits.values()))
    for v in records:
        options=peaks[v["n"],v["m"],v["k"]]
        best=max(options,key=lambda r:r["peak"])
        deficit=v["total"]-best["peak"]
        v.update(sources=len(options),peak=best["peak"],book=best["book"],offset=best["offset"],
            deficit=deficit,min_errors=max(0,(deficit+v["m"]-1)//v["m"]),
            latin=max(i["peak"] for i in options if i["book"].startswith("latin")),
            italien=max(i["peak"] for i in options if i["book"].startswith("italien")))
    write_csv(out/"concentration.csv",records)
    for v in search:
        options=fits[v["id"]]
        winner=min(options,key=lambda r:r["loss"])
        v.update(loss=winner["loss"],book=winner["book"],offset=winner["offset"],
          locations=sum(t["hits"] for t in options if t["loss"]==winner["loss"]),
          latin=min(i["loss"] for i in options if i["book"].startswith("latin")),
          italien=min(i["loss"] for i in options if i["book"].startswith("italien")))
    write_csv(out/"distance.csv",search)
    maxima={}
    for key,group in itertools.groupby(records,key=lambda r:(r["tr"],r["selection"],r["mode"])):
        v=list(group)
        top=max(v,key=lambda r:r["min_errors"])
        maxima["-".join(key)]=dict(peak=top,by_order={i:max(r["min_errors"] for r in v if r["m"]==i)
                                              for i in KS})
        if key[0]=="ZL":
            print(*key,top["n"],top["m"],top["k"],top["min_errors"],flush=True)
    dump(out/"summary.json",maxima)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    run(a.external,a.out)
