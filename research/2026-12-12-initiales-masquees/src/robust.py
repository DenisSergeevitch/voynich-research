"""Lower bounds valid for every specified line-wise combination of IT and ZL readings."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import product,groupby
from pathlib import Path
import argparse,json,re,tempfile
from corpus import EXTERNAL,ROOT,FNS,IVT,LINE,PAGE,META,HAND,read_pin,digest,dump,write_csv,to_units
from constraints import build
from limits import KS,books,process,grams
from recipes import recipes,flatten

OPTIONS=re.compile(r'\[([^\[\]]+)\]|,')
SUBJECTS=("ZL","IT","either")
BOOKS=("ZL","IT","GC")
SCANS=("106r","107r")
TOPS={1:tuple(range(1,23)),2:(1,5,10,20,50,100),3:(1,5,10,20,50,100)}
assert KS==TOPS


def inspect_sources(folder):
    pages={}
    locs=defaultdict(dict)
    for tr in BOOKS:
        raw=read_pin((folder if tr=="GC" else IVT)/FNS[tr]).decode("latin1")
        for i,row in enumerate(raw.splitlines(),1):
            page=PAGE.match(row)
            if page:
                detail=dict(META.findall(page[2]))
                continue
            m=LINE.match(row)
            if not m or not re.fullmatch(r"f1(?:0[3-8]|1[1-6])[rv]",m[1]):
                continue
            face,pos,kind,v=m[1],m[2],m[4],m[5]
            if tr=="GC":
                if face in ("f106r","f107r") and pos in ("3","6","28","29","30"):
                    locs[face+"."+pos][tr]=dict(line=i,text=row)
                continue
            if face not in pages:
                pages[face]={}
            meta=pages[face].setdefault(tr,dict(sheet=detail.get("Q","")+detail.get("B",""),
                    hand=detail.get("H"),kind=Counter(),switched=False,lines={}))
            meta["kind"][kind]+=1
            if HAND.search(v):
                meta["switched"]=True
            if kind=="P0":
                if int(pos) in meta["lines"]:
                    raise ValueError("Duplicate line")
                meta["lines"][int(pos)]=v
            if face in ("f106r","f107r") and pos in ("3","6","28","29","30"):
                locs[face+"."+pos][tr]=dict(line=i,text=row)
    scans=[v for v in json.loads((ROOT/"voynich_resources/yale/image_index.json").read_text())
                  if v["label"] in SCANS]
    if len(scans)!=2:
        raise ValueError("Missing scan")
    for v in scans:
        photo=folder/(v["url"].split("/iiif/2/")[1].split("/")[0]+".jpg")
        if digest(photo.read_bytes())!=v["sha256"]:
            raise ValueError("Wrong photo")
    return pages,dict(scans=scans,locs=dict(locs))


def catalogue(pages):
    info={}
    keep=[]
    for face,p in pages.items():
        issues=[]
        ids=set().union(*(v["lines"].keys() for v in p.values()))
        for tr in ("ZL","IT"):
            if tr not in p:
                issues.append("absent "+tr)
                continue
            w=p[tr]
            if set(w["kind"])!={"P0"}:
                issues.append("non P0 "+tr)
            if w["switched"] or w["hand"]!="3":
                issues.append("hand "+tr)
            if set(w["lines"])!=set(range(1,max(ids,default=0)+1)):
                issues.append(f"{tr} missing {sorted(set(range(1,max(ids,default=0)+1))-set(w['lines']))}")
        if len({v["sheet"] for v in p.values()})>1:
            issues.append("sheet mismatch")
        fields={tr:{k:v for k,v in d.items() if k!="lines"} for tr,d in p.items()}
        info[face]=dict(issues=issues,labels=fields,positions=len(ids))
        if not issues:
            keep.append(face)
    return info,keep


def variants(s):
    s=re.sub(r"<![^>]*>|<%>|<\$>|<@H=.>","",s).strip()
    cuts=[]
    pieces=[]
    pos=0
    for m in OPTIONS.finditer(s):
        pieces.append(s[pos:m.start()])
        cuts.append(m[1].split(":") if m[1] else ("","."))
        pos=m.end()
    pieces.append(s[pos:])
    for each in product(*cuts):
        row="".join(p+t for p,t in zip(pieces,each))+pieces[-1]
        ws=row.split(".")
        if any(not w or not re.fullmatch(r"(?:[a-z{}?']|@\d+;)+",w) for w in ws):
            raise ValueError("Unsupported field "+s)
        yield tuple(ws)


def ambiguity(lines,chars,switched):
    """Return a list of counts per version and an upper length, with holes as barriers."""
    sizes=[]
    all_counts={m:[] for m in KS}
    for words in lines:
        seq=[]
        n=0
        last=0
        for w in words:
            token=to_units(w,"ZL-char" if chars else "ZL")
            if token is None:
                n+=len(re.sub(r"@\d+;|\?","xx",w))
                seq.append(None)
                last=None if switched else 0
                continue
            n+=len(token)
            if last is not None:
                seq.extend(f"{last}{u}" for u in token)
            else:
                seq.append(None)
            last=int(switched and token.endswith("y"))
        sizes.append(n)
        for m in KS:
            all_counts[m].append(Counter(z for z in grams(seq,m) if None not in z))
    return max(sizes),all_counts


def bound(rows,order,ks):
    guaranteed=Counter()
    it=Counter()
    for versions,base in rows:
        common=versions[0].copy()
        for v in versions[1:]:
            common&=v
        guaranteed.update(common)
        it.update(base)
    universe=set(guaranteed)|set(it)
    ordered=sorted(universe,key=lambda t:(-guaranteed[t],-it[t],t))
    if any(len(q)!=order for q in ordered):
        raise ValueError("Wrong order")
    result=[]
    for k in ks:
        chosen=set(ordered[:k])
        n=sum(min(sum(c for q,c in v.items() if q in chosen) for v in versions)
              for versions,_ in rows)
        result.append((k,n,ordered[:k]))
    return result


def all_options(page):
    v=[]
    for pos,s in page["IT"]["lines"].items():
        zl=list(variants(page["ZL"]["lines"][pos]))
        it=list(variants(s))
        if len(it)!=1:
            raise ValueError("Unexpected IT alternative")
        v.append((zl,it))
    return v


def records(info,options):
    units={k:[k] for k in options}
    for face in options:
        other=face[:-1]+"v"
        if face.endswith("r") and other in options:
            units[face[:-1]]=[face,other]
    output=[]
    # At most a few variants per line. Cache only per setting, without mixing the choices.
    for simple,state in product((False,True),repeat=2):
        data={}
        for face,v in options.items():
            page=[]
            for zl,it in v:
                width,z=ambiguity(zl,simple,state)
                other,t=ambiguity(it,simple,state)
                page.append((width,z,other,t))
            data[face]=page
        for label,names in units.items():
            rows=[r for face in names for r in data[face]]
            for mode in SUBJECTS:
                n=sum(width if mode=="ZL" else other if mode=="IT" else max(width,other)
                      for width,z,other,t in rows)
                for m in KS:
                    choices=[(z[m] if mode=="ZL" else t[m] if mode=="IT" else z[m]+t[m],t[m][0])
                            for width,z,other,t in rows]
                    for k,num,glyphs in bound(choices,m,KS[m]):
                        output.append(dict(unit=label,sheet=info[names[0]]["labels"]["IT"]["sheet"],
                              faces=len(names),lines=len(rows),mode=mode,length=n,chars=int(simple),
                              state=int(state),m=m,k=k,count=num,
                              types=" ".join(".".join(a) for a in glyphs)))
    return output


def compare(folder,widths,out):
    sources=books(folder)
    for lang,doc in recipes(folder).items():
        sources[lang+":medieval"]=flatten(doc)
    maxima=defaultdict(list)
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"concentration")
        for i,(book,ws) in enumerate(sorted(sources.items()),1):
            text="".join(ws)
            p,_=process(exe,text,widths,{})
            for k,(n,offset) in p.items():
                maxima[k].append((n,book,offset))
            if i%10==0:
                print("reference",i,flush=True)
    table=[]
    peaks={}
    for (w,m,k),values in sorted(maxima.items()):
        if len(values)!=51:
            raise ValueError("Incomplete panel")
        n,b,i=max(values)
        normal=max(z for z,r,_ in values if not r.endswith(":medieval"))
        med=max(z for z,r,_ in values if r.endswith(":medieval"))
        assert n==max(normal,med)
        record=dict(peak=n,original=normal,medieval=med,book=b,offset=i,
          latin=max(z for z,r,_ in values if r.startswith("latin:")),
          italien=max(z for z,r,_ in values if r.startswith("italien:")),
          coquina=next(z for z,r,_ in values if r=="latin:medieval"),
          cucina=next(z for z,r,_ in values if r=="italien:medieval"))
        table.append(dict(length=w,m=m,k=k,**record))
        peaks[w,m,k]=record
    write_csv(out/"peaks.csv",table)
    return peaks


def run(folder,out,previous):
    if out.exists():
        raise FileExistsError("New directory only")
    out.mkdir(parents=True)
    p,samples=inspect_sources(folder)
    info,keep=catalogue(p)
    options={face:all_options(p[face]) for face in keep}
    for face,v in options.items():
        info[face]["ZL_versions"]=sum(len(zl) for zl,it in v)
        info[face]["IT_is_ZL_variant"]=sum(it[0] in zl for zl,it in v)
    dump(out/"pages.json",info)
    dump(out/"scans.json",samples)
    items=records(info,options)
    widths={v["length"] for v in items}
    import csv
    with (previous/"concentration.csv").open() as f:
        old=list(csv.DictReader(f))
    widths.update(int(v["n"]) for v in old)
    print("widths",len(widths),"faces",len(keep),"records",len(items),flush=True)
    peaks=compare(folder,widths,out)
    for v in old:
        r=peaks[int(v["n"]),int(v["m"]),int(v["k"])]
        if r["original"]!=int(v["peak"]):
            raise ValueError("Original context mismatch")
    for v in items:
        m=v["m"]
        r=peaks[v["length"],m,v["k"]]
        v.update(**r,deficit=v["count"]-r["peak"],
            min_errors=max(0,(v["count"]-r["peak"]+m-1)//m))
    write_csv(out/"bounds.csv",items)
    best=[]
    for key,g in groupby(items,key=lambda v:(v["chars"],v["state"],v["unit"],v["mode"])):
        rows=list(g)
        selected=max(rows,key=lambda r:r["min_errors"]).copy()
        selected.update({"min_m"+str(i):max(r["min_errors"] for r in rows if r["m"]==i) for i in KS})
        selected.pop("types")
        best.append(selected)
    write_csv(out/"maxima.csv",best)
    for simple,state in product((0,1),repeat=2):
        v=[r for r in best if r["chars"]==simple and r["state"]==state and r["mode"]=="either" and r["faces"]==1]
        print(simple,state,len(v),sum(r["min_errors"]>0 for r in v),
              [(r["unit"],r["min_errors"]) for r in v if r["sheet"]=="T5"])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--previous",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    run(a.external,a.out,a.previous)
