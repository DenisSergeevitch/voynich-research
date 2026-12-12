"""Revisit exact matches with an independent length-vector search and source mapping."""
from __future__ import annotations
from functools import lru_cache
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import argparse,bisect,re,tempfile
from study import HOME,EXTERNAL,read,load_rows,save,dump,folder,compile_cpp
from line_match import library,patterns,compute
from panel import files
from clear import normaliser

@lru_cache(None)
def core_choices(pat):
    ci=sorted(set(pat.core))
    width=lambda s:sum(v[c] for c in s)
    z=defaultdict(list)
    for numbers in product(range(4),repeat=len(ci)):
        if numbers.count(0)>3:continue
        v=dict(zip(ci,numbers))
        z[width(pat.x),width(pat.y),width(pat.w)].append(v)
    return z

def complete(pat,text,h):
    at=h["yy_offset"]
    x,y,w=(h[k] for k in ("x","y","w"))
    pos=at-x-w
    end=at+2*y+x
    free=sorted(set(pat.line)-set(pat.core))
    for base in core_choices(pat)[x,y,w]:
        zeros=list(base.values()).count(0)
        for nums in product(range(4),repeat=len(free)):
            if nums.count(0)+zeros>3:continue
            sizes={**base,**dict(zip(free,nums))}
            a=pos-sum(sizes[c] for c in pat.prefix)
            b=end+sum(sizes[c] for c in pat.suffix)
            if a<0 or b>len(text):continue
            key={};i=a
            for s in pat.line:
                u=text[i:i+sizes[s]]
                if key.setdefault(s,u)!=u:break
                i+=sizes[s]
            else:
                assert i==b
                silent=sum(not sizes[c] for c in pat.line)
                extra=sum(max(0,sizes[c]-1) for c in pat.line)
                yield a,b,key,silent,extra

class Raw:
    def __init__(self,book,t):
        p=files(EXTERNAL)[book]
        self.raw=p.read_text(encoding="utf8",errors="ignore")
        starts=[m.start() for m in re.finditer(r"\S+",self.raw) if normaliser(m.group())]
        begin=starts[400]
        self.letters=[]
        for i in range(begin,len(self.raw)):
            self.letters.extend([i]*len(normaliser(self.raw[i])))
        self.nl=[m.start() for m in re.finditer(r"\n",self.raw)]
        assert len(self.letters)==len(t) and normaliser(self.raw[begin:])==t
    def trace(self,a,b):
        u=self.letters[a];v=self.letters[b-1]
        s=self.raw[u:v+1]
        return (bisect.bisect_left(self.nl,u)+1,bisect.bisect_left(self.nl,v)+1,
                sum(c.isdecimal() for c in s),u,v+1)

def run(tmp,destination,root=HOME/"resultats"):
    pats=patterns(root/"01-releves")
    lib=library()
    exe=compile_cpp("equations",tmp)
    data=list(compute(exe,pats,[t for _,_,t in lib],"whole"))
    checked=load_rows(root/"07-equations/first.csv")
    assert [{k:str(v) for k,v in r.items()} for r in data if r["kind"]=="S"]==checked
    entries=[r for r in data if r["kind"]=="E"]
    ck=lambda r:tuple(r[k] for k in ("book","reverse","case","min_empty"))
    assert Counter(ck(r) for r in entries)==Counter({ck(r):r["count"] for r in data if r["kind"]=="S" and r["level"]==2})
    grids=[]
    raw={}
    for h in entries:
        idx=h["book"];source,name,t=lib[idx]
        pat=pats[h["case"]]
        rev=h["reverse"]
        track=not pat.name.endswith("gc")
        if track and idx not in raw:raw[idx]=Raw(name,t)
        xs=[];keys=set();bounds=set();covered=set()
        for start,stop,k,z,e in complete(pat,t[::-1] if rev else t,h):
            a,b=(len(t)-stop,len(t)-start) if rev else (start,stop)
            assert "".join(k[c] for c in pat.line)==(t[a:b][::-1] if rev else t[a:b])
            keys.add(tuple(sorted(k.items())))
            bounds.add((a,b))
            if track:covered.add(raw[idx].trace(a,b))
            xs.append((sum(v=="" for v in k.values()),z,e))
        assert len(keys)==len(xs)>0 and min(u[0] for u in xs)==h["min_empty"]
        n=len(pat.line)
        grids.append(dict(case=pat.name,book=idx,source=source,title=name,reverse=rev,yy=h["yy_offset"],
              x=h["x"],y=h["y"],w=h["w"],length=n,distinct=h["distinct"],keys=len(keys),intervals=len(bounds),
              core_start=h["yy_offset"]-h["w"]-h["x"],min_null=h["min_empty"],
              min_removed=min(z for m,z,e in xs),max_removed=max(z for m,z,e in xs),
              local20=int(any(100*z<=20*n for m,z,e in xs)),
              local20_22=int(any(100*z<=20*n and 100*e<=22*n for m,z,e in xs)),
              raw_first=min((v[0] for v in covered),default=""),raw_last=max((v[1] for v in covered),default=""),
              min_digits=min((v[2] for v in covered),default=""),max_digits=max((v[2] for v in covered),default=""),
              at_raw=min((v[3] for v in covered),default=""),end_raw=max((v[4] for v in covered),default=""),
              first_key=h["key"]))
    output=[]
    for name,p in pats.items():
        w=[x for x in grids if x["case"]==name]
        output.append(dict(case=name,n=len(w),keys=sum(x["keys"] for x in w),length=len(p.line),
            min_removed=min((x["min_removed"] for x in w),default=""),
            max_removed=max((x["max_removed"] for x in w),default=""),
            same=sum(not x["distinct"] for x in w),local20=sum(x["local20"] for x in w),
            local20_22=sum(x["local20_22"] for x in w),
            no_digits="" if name.endswith("gc") else sum(x["min_digits"]==0 for x in w),
            min_digits=min((x["min_digits"] for x in w),default="")))
    out=folder(destination)
    save(out/"full.csv",grids);save(out/"summary.csv",output)
    print(len(grids),"anchors checked",flush=True)
    core_choices.cache_clear()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="ms408-raw-") as tmp:
        run(Path(tmp),args.out)
