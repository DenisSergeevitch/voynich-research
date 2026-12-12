"""Sensitivity of top-pair inequalities and an exact, separate equality test on intact lines."""
from pathlib import Path
import argparse,bisect,csv,json,re,subprocess,tempfile,zipfile
from collections import Counter,defaultdict
from itertools import product,pairwise
from corpus import HOME,EXTERNAL,dump,digest,read_ivt,write_csv,printable
from clear import books,LETTRES,normaliser
from recipes import recipes,flatten
from constraints import build,template
from boundary import clean
from squares import tagged

VPL={
 "latVUC":("e9414a60cc1787669c5a299482da4917905546951d4cdce55b0553222e67285b",
           "41de172765e2209386d273d352695df54dc2ac85a8ce522fd807f52f6e3fc398"),
 "ita1885":("5cecd38ac89342b46dc5ba43e166959f393a3f450329531b1ace9632f083156c",
            "a5b7237987519ef0bf6828b595dcd0f1cf81e0a5cd748809ec2abe9cba7437de")}
RES=HOME/"resultats"

def edition(folder,code):
    f=folder/(code+"_vpl.zip")
    with zipfile.ZipFile(f) as z:
        entry=z.getinfo(code+"_vpl.txt")
        if entry.file_size>7000000:
            raise ValueError("Large VPL")
        data=z.read(entry)
    if digest(data)!=VPL[code][1]:
        raise ValueError("VPL member has changed")
    bybook=defaultdict(list)
    for row in data.decode("utf-8-sig").splitlines():
        book,cv,raw=row.split(" ",2)
        if not re.fullmatch("[A-Z0-9]{3}",book) or not re.fullmatch(r"[0-9]+:[0-9]+",cv):
            raise ValueError("VPL format")
        # Keep bracketed letters as part of the edition. No headers or verse numbers.
        text=normaliser(raw)
        if text:
            bybook[book].append((cv,text))
    for book,items in bybook.items():
        where=[]
        spans=[]
        size=0
        for cv,text in items:
            where.append(size)
            spans.append(cv)
            size+=len(text)
        yield book,"".join(s for cv,s in items),where,spans,len(items)

def table(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))

def common_lines(folder,faces):
    lines={tr:{l.loc:l for l in read_ivt(tr,folder)[0] if l.page in faces and clean(l)}
           for tr in ("ZL","IT","ZL-char","IT-char")}
    agree=defaultdict(list)
    for loc,l in lines["ZL"].items():
        if not all(loc in group for group in lines.values()):
            continue
        if any(lines[tr][loc].words!=lines[ref][loc].words
               for tr,ref in (("ZL","IT"),("ZL-char","IT-char"))):
            continue
        agree[l.page].append(l)
    rows=[]
    seq={}
    for face in faces:
        valid=agree[face]
        if not valid:
            raise ValueError("No intact common line on "+face)
        chosen=min(valid,key=lambda l:(-sum(map(len,l.words)),int(l.loc.split(".")[1])))
        for tr,state,reverse in product(("ZL","ZL-char"),(0,1),(0,1)):
            l=lines[tr][chosen.loc]
            v=tagged(l,tr,"state" if state else "plain")
            t=template(v[::-1] if reverse else v)
            index=len(rows)
            seq[index]=t
            rows.append(dict(id=index,page=face,locus=chosen.loc,choices=len(valid),
                             text=".".join(printable(w,tr) for w in l.words),script=tr,
                             state=state,reverse=reverse,width=len(t),equalities=len(t)-len(set(t)),
                             signature=" ".join(map(str,t))))
    return rows,seq

def run_one(exe,text,seq,thresholds):
    data=[LETTRES,text]
    data+=["E "+str(i)+" "+" ".join(map(str,v)) for i,v in seq.items()]
    data+=[f"W {w} {a} {b}" for w,(a,b) in thresholds.items()]
    raw=subprocess.check_output([str(exe)],text=True,input="\n".join(data)+"\n")
    equalities={}
    windows={}
    for line in raw.splitlines():
        code,*values=line.split()
        if code=="W":
            width,k,total,ex,high,at=map(int,values)
            if total!=len(text)-width+1 or not 0<=at<total:
                raise ValueError("Range mismatch")
            exact=sum(m for _,m in Counter(pairwise(text[at:at+width])).most_common(k))
            if exact!=high:
                raise ValueError("Recount error")
            windows[width,k]=(total,ex,high,at)
        elif code=="E":
            index,n,hits,at=map(int,values)
            v=seq[index]
            if n!=max(0,len(text)-len(v)+1):
                raise ValueError("Failed enumeration")
            if hits:
                clear=text[at:at+len(v)]
                d=dict(zip(v,clear))
                assert "".join(d[x] for x in v)==clear
            equalities[index]=(n,hits,at)
        else:
            raise ValueError("Format")
    if len(equalities)!=len(seq) or len(windows)!=2*sum(w<=len(text) for w in thresholds):
        raise ValueError("Missing result")
    return equalities,windows

def original(ref):
    confirmed=table(ref/"25-verification/confirmed.csv")
    faces={v["page"]:int(v["width"]) for v in confirmed if v["state"]=="0"}
    assert len(faces)==18
    panel=defaultdict(dict)
    for r in table(ref/"25-verification/witnesses.csv"):
        panel[int(r["letters"])][r["book"]]=int(r["maximum"])
    loo=[]
    for pg,n in faces.items():
        values=panel[n]
        assert len(values)==51
        ordered=sorted(values.items(),key=lambda item:(-item[1],item[0]))
        best=ordered[0]
        nextbest=ordered[1]
        no_isidore=max(t for b,t in ordered if not b.startswith("latin:isidore_"))
        loo.append(dict(page=pg,width=n,book=best[0],maximum=best[1],
                    runner=nextbest[0],second=nextbest[1],unique=int(best[1]>nextbest[1]),
                    other44=no_isidore,family_gap=best[1]-no_isidore))
    bounds=[r for r in table(ref/"24-variantes/bounds.csv") if r["mode"]=="either"
            and r["faces"]=="1" and r["m"]=="2" and r["k"] in ("20","50")]
    if len(bounds)!=18*8:
        raise ValueError("Expected 144 records")
    p={(int(r["length"]),int(r["k"])):int(r["peak"]) for r in bounds}
    thresholds={w:(p[w,20],p[w,50]) for w in sorted(set(w for w,k in p))}
    return faces,loo,bounds,thresholds

def run(folder,out,ref):
    if out.exists():
        raise FileExistsError(out)
    faces,loo,bounds,thresholds=original(ref)
    chosen,seq=common_lines(folder,faces)
    old=books(folder)
    old.update({k+":medieval":flatten(v) for k,v in recipes(folder).items()})
    results=[]
    windows=[]
    sources=[]
    survivors=[]
    with tempfile.TemporaryDirectory() as work:
        exe=build(work,"holdout")
        def test(source,name,text,beg=None,cv=None,verses=None):
            eq,counts=run_one(exe,text,seq,thresholds if beg else {})
            sources.append(dict(source=source,book=name,n=len(text),verses=verses or "",
                          normalized_sha256=digest(text.encode())))
            def label(i):
                return cv[bisect.bisect_right(beg,i)-1] if beg else ""
            for i,(n,h,at) in eq.items():
                results.append((i,source,n,h))
                if h:
                    survivors.append(dict(id=i,source=source,book=name,hits=h,first=at,place=label(at)))
            for (w,k),(total,ex,high,at) in counts.items():
                windows.append(dict(source=source,book=name,width=w,k=k,starts=total,
                  original=thresholds[w][int(k==50)],exceeded=ex,peak=high,offset=at,
                  first=label(at),last=label(at+w-1)))
        for name,ws in sorted(old.items()):
            test("original",name,"".join(ws))
        for code in VPL:
            for name,text,beg,cv,n in edition(folder,code):
                test(code,name,text,beg,cv,n)
    full=[]
    for r in chosen:
        counts=Counter()
        for i,source,n,h in results:
            if i==r["id"]:
                counts[source+"_starts"]+=n
                counts[source+"_hits"]+=h
        n=sum(counts[s+"_starts"] for s in ("original",*VPL))
        h=sum(counts[s+"_hits"] for s in ("original",*VPL))
        full.append(dict(**r,**counts,opportunities=n,hits=h))
    bykey=defaultdict(list)
    for row in windows:
        bykey[row["source"],row["width"],row["k"]].append(row)
    added=[]
    for r in bounds:
        width,k=int(r["length"]),int(r["k"])
        stats={}
        for code in VPL:
            selected=bykey[code,width,k]
            v=max(selected,key=lambda x:x["peak"])
            stats.update({code+"_best":v["peak"],code+"_locus":v["book"]+" "+v["first"]+"–"+v["last"],
                          code+"_starts":sum(t["starts"] for t in selected),
                          code+"_exceed":sum(t["exceeded"] for t in selected)})
        peak=max(int(r["peak"]),*(stats[s+"_best"] for s in VPL))
        added.append(dict(page=r["unit"],width=width,k=k,chars=int(r["chars"]),state=int(r["state"]),
                 guaranteed=int(r["count"]),original=int(r["peak"]),prior_bound=int(r["min_errors"]),
                 **stats,new_peak=peak,new_bound=max(0,(int(r["count"])-peak+1)//2)))
    summary={}
    for chars,state,k in product([0,1],[0,1],[20,50]):
        rows=[r for r in added if (chars,state,k)==(r["chars"],r["state"],r["k"])]
        assert len(rows)==18
        summary[f"{chars}-{state}-{k}"]=dict(faces=18,
              old=sum(r["prior_bound"]>0 for r in rows),new=sum(r["new_bound"]>0 for r in rows),
              added_sources={src:dict(better=sum(r[src+"_best"]>r["original"] for r in rows),
                   max_rate=max(r[src+"_exceed"]/r[src+"_starts"] for r in rows)) for src in VPL},
              lower=sum(r["new_bound"] for r in rows))
    totals=dict(table=summary,shape_tests=len(full),hits=sum(r["hits"] for r in full),
        opportunities=sum(r["opportunities"] for r in full),sources={k:dict(
            books=sum(r["source"]==k for r in sources),letters=sum(r["n"] for r in sources if r["source"]==k))
            for k in ["original",*VPL]},
        isolated_winners=dict(Counter(r["book"] for r in loo if r["unique"])),survivors=survivors)
    out.mkdir(parents=True)
    for name,rows in [("book_maxima",loo),("selected",full),("sources",sources),
                         ("windows",windows),("comparison",added)]:
        write_csv(out/(name+".csv"),rows)
    dump(out/"summary.json",totals)
    print(totals["shape_tests"],totals["hits"],totals["opportunities"])
    print(totals["table"]["0-0-50"],totals["isolated_winners"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--base",type=Path,default=RES)
    a=p.parse_args()
    run(a.external,a.out,a.base)
