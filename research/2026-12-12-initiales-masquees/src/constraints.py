"""Equality of variable length expansions and of single letter assignments."""
from __future__ import annotations
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import os
import subprocess
import tempfile
from corpus import (EXTERNAL,ROOT,IVT,FNS,TRS,LINE,load_corpus,read_pin,digest,dump,write_csv,
                    printable,Line,to_units)
from clear import books
from qdata import marks
from squares import METHODS
from boundary import clean
from simulate import sim_data,generator_module

SHAPES=("XYYX","XXYYX","XYYXX")
TARGETS={"f25r.5":(2,6),"f75r.38":(1,5)}
CAP=64


def build(tmp,name="fixed_patterns"):
    exe=Path(tmp)/name
    subprocess.run([os.environ.get("CXX","c++"),"-O3","-std=c++17","-fno-fast-math",
                    "-Wall","-Wextra",str(Path(__file__).with_name(name+".cpp")),"-o",str(exe)],check=True)
    return exe


def template(v):
    codes={}
    return tuple(codes.setdefault(x,len(codes)) for x in v)


def groups(l,tr,mode,strip=False):
    q,sw=marks(tr)
    return [(int(mode=="state" and j>0 and l.words[j-1].endswith(sw)),
            w[1:] if strip and w.startswith(q+"o") else w) for j,w in enumerate(l.words)]


def evaluate(lines,tr,mode):
    cnt=Counter(lines=len(lines),words=sum(len(l.words) for l in lines))
    cases=[]
    for row in lines:
        pairs=groups(row,tr,mode)
        for shape in SHAPES:
            for i in range(len(pairs)-len(shape)+1):
                cnt["opportunities_"+shape]+=1
                v=pairs[i:i+len(shape)]
                x,y=v[0],v[shape.index("Y")]
                if all(v[j]==(x if z=="X" else y) for j,z in enumerate(shape)):
                    same=x[1]==y[1]
                    cnt[shape]+=1
                    cnt[shape+"_same_written"]+=int(same)
                    cases.append(dict(tr=tr,mode=mode,locus=row.loc,sheet=row.sheet,group=row.group,
                         start=i+1,shape=shape,same_written=int(same),same_tag=int(x==y),
                         text=".".join(printable(w,tr) for s,w in v),states="".join(str(s) for s,w in v)))
    for shape in SHAPES:
        cnt[shape+"_different_written"]=cnt[shape]-cnt[shape+"_same_written"]
    return dict(cnt),cases


def patterns(corpora):
    obj={}
    mapping=[]
    for tr,mode,target,strip,core,inv in product(TRS,METHODS,TARGETS,(False,True),(False,True),(False,True)):
        l=next(l for l in corpora[tr] if l.loc==target)
        assert clean(l)
        p=groups(l,tr,mode,strip)
        if core:
            a,b=TARGETS[target]
            p=p[a:b]
        v=[(s,t) for s,w in p for t in w]
        k=template(v[::-1] if inv else v)
        mapping.append(dict(pattern=obj.setdefault(k,len(obj)),tr=tr,mode=mode,locus=target,
                 stripped=int(strip),core=int(core),reverse=int(inv),length=len(v),
                 constraints=len(k)-len(set(k)),text=".".join(printable(w,tr) for s,w in p),
                 states="".join(str(s) for s,w in p)))
    return {i:k for k,i in obj.items()},mapping


def search(exe,words,patterns,cap=CAP):
    data=" ".join(words)+"\n"+"".join(f"{i} "+" ".join(map(str,v))+"\n" for i,v in patterns.items())
    rows=subprocess.check_output([str(exe),str(cap)],input=data,text=True).splitlines()
    motifs,results=[],{}
    for row in rows:
        flag,*values=row.split()
        if flag=="M":
            i,x,y,same,bound,n,offset=map(int,values)
            motifs.append(dict(shape=SHAPES[i],x=x,y=y,equal=same,all_boundaries=bound,n=n,offset=offset))
        elif flag=="P":
            i,tests,n,maxprefix,offset=map(int,values)
            if tests!=len(patterns[i])-len(set(patterns[i])):
                raise AssertionError("Counter error")
            results[i]=dict(n=n,matched=maxprefix,offset=offset)
        else:
            raise ValueError("Unexpected output")
    if set(results)!=set(patterns):
        raise ValueError("Missing output")
    return motifs,results


def summarize(motifs):
    result={}
    for shape,closed,diff in product(SHAPES,(False,True),(False,True)):
        subset=[r for r in motifs if r["shape"]==shape and (not closed or r["all_boundaries"])
                     and (not diff or not r["equal"])]
        name=shape+("_word" if closed else "_any")+("_distinct" if diff else "_all")
        top=max(subset,key=lambda r:(min(r["x"],r["y"]),r["x"]+r["y"]),default=None)
        result[name]=dict(count=sum(r["n"] for r in subset),example=top,
                      min_width_max=max((min(r["x"],r["y"]) for r in subset),default=0),
                      minimum={a:sum(r["n"] for r in subset if min(r["x"],r["y"])>=a)
                              for a in (1,2,3,4,5,6,8,12,16,24,32,48,64)})
    return result


def check_examples(folder):
    index=json.loads((ROOT/"voynich_resources/yale/image_index.json").read_text())
    scans=[v for v in index if v["label"] in ("25r","75r")]
    assert len(scans)==2
    examples={}
    for v in scans:
        raw=Path(folder)/(v["url"].split("/iiif/2/")[1].split("/")[0]+".jpg")
        if digest(raw.read_bytes())!=v["sha256"]:
            raise ValueError("Photograph mismatch")
    for tr in ("ZL","IT","GC"):
        src=read_pin((Path(folder) if tr=="GC" else IVT)/FNS[tr]).decode("latin1")
        for i,line in enumerate(src.splitlines(),1):
            m=LINE.match(line)
            if m and m[1]+"."+m[2] in TARGETS:
                examples.setdefault(m[1]+"."+m[2],{})[tr]=dict(line=i,text=line)
    assert len(examples)==2 and all(len(row)==3 for row in examples.values())
    return dict(scans=scans,examples=examples)


def run(folder,out):
    if out.exists():
        raise FileExistsError("Fresh output directory only")
    out.mkdir(parents=True)
    corpora,reserve,_,_=load_corpus(folder)
    pat,mapping=patterns(corpora)
    dump(out/"examples.json",check_examples(folder))
    dump(out/"equivalence.json",pat)
    records=[]
    counts={}
    for tr,mode,g in product(TRS,METHODS,"AB"):
        stats,ev=evaluate([l for l in corpora[tr] if clean(l) and l.group==g],tr,mode)
        counts[f"{tr}_{mode}_{g}"]=stats
        records.extend(dict(test=int(v["sheet"] in reserve),**v) for v in ev)
    write_csv(out/"manuscript.csv",records)
    raw=read_pin(ROOT/"voynich_phase6/data/timm_generated_text.txt").decode()
    words=[s.split() for s in raw.splitlines() if s.strip() and not s.startswith("#")]
    xs=[Line(str(i),"T","T","T","?","?","L",False,tuple(to_units(w,"ZL") for w in ws))
           for i,ws in enumerate(words)]
    for mode in METHODS:
        counts["timm_"+mode]=evaluate([l for l in xs if clean(l)],"ZL",mode)[0]
    dump(out/"observed.json",counts)
    gen=generator_module()
    sim=[]
    fit=[l for l in corpora["ZL"] if l.sheet not in reserve]
    test=[l for l in corpora["ZL"] if l.sheet in reserve]
    for seed in range(1212700,1212720):
        a,b,_=sim_data(fit,test,seed,gen)
        for g,mode in product("AB",METHODS):
            stats,_=evaluate([l for l in a+b if l.group==g and clean(l)],"ZL",mode)
            sim.append(dict(seed=seed,group=g,mode=mode,**stats))
    dump(out/"simulated.json",sim)
    matches=[]
    motifs=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp)
        for book,words in sorted(books(folder).items()):
            clear="".join(words)
            rows,stats=search(exe,words,pat)
            for r in rows:
                i=r["offset"]
                v=clear[i:i+r["x"]*r["shape"].count("X")+2*r["y"]]
                motifs.append(dict(book=book,**r,example=v))
            for k,v in stats.items():
                matches.append(dict(book=book,id=k,**v))
    for v in mapping:
        subset=[r for r in matches if r["id"]==v["pattern"]]
        best=max(subset,key=lambda r:r["matched"])
        v.update(matches=sum(r["n"] for r in subset),matched=best["matched"],book=best["book"],
                 offset=best["offset"],books=sum(bool(r["n"]) for r in subset))
    write_csv(out/"letter-counts.csv",mapping)
    write_csv(out/"letter-sources.csv",matches)
    write_csv(out/"lengths.csv",motifs)
    report=summarize(motifs)
    dump(out/"motifs.json",report)
    print("single letter",len(pat),sum(r["n"] for r in matches))
    for k,v in report.items():
        print(k,v["count"],v["min_width_max"],v["example"])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    run(a.external,a.out)
