"""Exhaustive local line constraints against a fixed finite library."""
from __future__ import annotations
from collections import Counter,defaultdict
from dataclasses import dataclass,asdict
from pathlib import Path
import argparse,itertools,subprocess,tempfile
from study import HOME,EXTERNAL,PRIOR,folder,dump,save,read,compile_cpp,digest,load_rows
from corpus import read_ivt,to_units
from clear import books,LETTRES
from recipes import recipes,flatten
from holdout import edition,VPL
from material import out_of_domain

@dataclass(frozen=True)
class Pattern:
    name:str
    x:str
    y:str
    w:str
    prefix:str
    suffix:str
    @property
    def core(self):
        return self.x+self.w+self.y*2+self.x
    @property
    def line(self):
        return self.prefix+self.core+self.suffix
    def definition(self):
        return " ".join(x or "-" for x in vars(self).values())

def patterns(landmarks=HOME/"resultats/01-releves"):
    z=read(landmarks/"landmarks.json")
    loc=("f25r.5","f75r.38")
    def take(tr):
        ls=read_ivt(tr,EXTERNAL)[0]
        r={x.loc:tuple(x.words) for x in ls if x.loc in loc}
        assert len(r)==len([x for x in ls if x.loc in loc])==2
        return tuple(r[k] for k in loc)
    comp=take("ZL")
    chars=take("ZL-char")
    gc=take("GC")
    assert comp==take("IT") and chars==take("IT-char")
    cd=tuple(tuple(z[v]["CD"]["eva"]) for v in loc)
    assert tuple(tuple(z[v]["FG"]["eva"]) for v in loc)==chars
    assert cd[0]==chars[0] and cd[1][1:]==chars[1][1:] and cd[1][0]=="qoteedy"
    items=[]
    for id,a,b in (("unit",*comp),("char",*chars),("gc",*gc)):
        assert a[2]==a[5] and a[3]==a[4] and len(a)==7
        assert b[0]==b[4] and b[2]==b[3] and len(b)==6
        items.append(Pattern("25-"+id,a[2],a[3],"","".join(a[:2]),a[-1]))
        if id=="gc":
            assert b[1]!=b[0]
            items.append(Pattern("75-gc",b[0],b[2],b[1],"",b[-1]))
        else:
            assert b[0]==b[1]
            for label,first in [("common",b[0]),("cd",to_units(cd[1][0],"ZL" if id=="unit" else "ZL-char"))]:
                items.append(Pattern(f"75-{id}-{label}",b[1],b[2],"",first,b[-1]))
    return {r.name:r for r in items}

def library():
    known=load_rows(PRIOR/"31-bibliotheque/sources.csv")
    refs=books(EXTERNAL)
    refs.update({k+":medieval":flatten(v) for k,v in recipes(EXTERNAL).items()})
    old=[("original",name,"".join(words)) for name,words in sorted(refs.items())]
    for code in VPL:
        old.extend((code,name,t) for name,t,*_ in edition(EXTERNAL,code))
    assert len(old)==len(known)==190
    for (source,name,text),r in zip(old,known,strict=True):
        if (source,name,len(text),digest(text.encode()))!=(r["source"],r["book"],int(r["n"]),r["normalized_sha256"]):
            raise ValueError((source,name,"unexpected edition"))
    return old+[("extra",name,"".join(ws)) for name,ws in sorted(out_of_domain().items())]

def sources(lib):
    return [dict(index=i,source=s,name=t,n=len(text),normalized_sha256=digest(text.encode()))
            for i,(s,t,text) in enumerate(lib)]

def compute(exe,pats,strings,details=False):
    header=[str(len(pats))]+[p.definition() for p in pats.values()]
    data="\n".join(header+strings)+"\n"
    cmd=[str(exe)]+(["whole" if details=="whole" else "detail"] if details else [])
    records=subprocess.check_output(cmd,text=True,input=data).splitlines()
    backwards={}
    allowed=set(LETTRES)
    for row in records:
        kind,b,r,name,lev,z,c,p,x,y,w,a,end,key=row.split()
        i,d,level,m,count,at,lx,ly,lw,start,stop=map(int,(b,r,lev,z,c,p,x,y,w,a,end))
        assert 0<=m<=3 and count>0 and 0<=i<len(strings)
        t=strings[i]
        if d:
            if i not in backwards:backwards[i]=t[::-1]
            t=backwards[i]
        length=len(t)
        assert 0<=start<=at-lx-lw and at+2*ly+lx<=stop<=length
        X=t[at-lx-lw:at-lw];Y=t[at:at+ly]
        assert t[at+ly:at+2*ly]==Y and t[at+2*ly:at+2*ly+lx]==X
        if level:
            values=dict(pair.split("=") for pair in key.rstrip(",").split(","))
            pat=pats[name]
            convert=lambda s:"".join(values[k] for k in s)
            assert convert(pat.core if level==1 else pat.line)==t[start:stop]
            assert convert(pat.x)==X and convert(pat.y)==Y and len(convert(pat.w))==lw
            assert sum(not v for v in values.values())==m and max(map(len,values.values()))<=3
            assert set(values)==set(pat.core if level==1 else pat.line)
        yield dict(kind=kind,book=i,reverse=d,case=name,level=level,min_empty=m,count=count,
                   yy_offset=at,x=lx,y=ly,w=lw,first=start,stop=stop,
                   book_start=length-stop if d else start,book_stop=length-start if d else stop,
                   key=key.rstrip(","),distinct=int(X!=Y))

def summary(pats,records):
    sums=Counter()
    for r in records:sums[r["case"],r["level"],r["min_empty"],r["reverse"]]+=r["count"]
    rows=[]
    for case in pats:
        for z in range(4):
            counts={(level,d):sum(sums[case,level,m,d] for m in range(z+1)) for level in range(3) for d in (0,1)}
            raw,core,whole=[sum(counts[k,d] for d in (0,1)) for k in range(3)]
            assert 0<=whole<=core<=raw
            rows.append(dict(case=case,empty_cap=z,groups=raw,core=core,full=whole,
                      direct=counts[2,0],inverse=counts[2,1]))
    return rows

def run(tmp,out,landmarks=HOME/"resultats/01-releves"):
    pats=patterns(landmarks)
    src=library()
    index=sources(src)
    assert len(index)==192 and all(not set(t)-set(LETTRES) for _,_,t in src)
    print(len(src),"streams",sum(len(t) for _,_,t in src),"letters",flush=True)
    exe=compile_cpp("equations",tmp)
    r=list(compute(exe,pats,[t for _,_,t in src]))
    assert all(v["kind"]=="S" for v in r)
    out=folder(out)
    dump(out/"patterns.json",{k:{**asdict(v),"core":v.core,"line":v.line} for k,v in pats.items()})
    save(out/"sources.csv",index)
    save(out/"first.csv",r)
    rows=summary(pats,r)
    save(out/"summary.csv",rows)
    print(*(v for v in rows if v["empty_cap"]==3),sep="\n")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix="ms408-equations-") as td:
        run(Path(td),a.out)
