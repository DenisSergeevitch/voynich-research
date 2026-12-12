"""Whole-tag equality forces equal normalized blocks independently of the key."""
from __future__ import annotations
from collections import Counter,defaultdict
import argparse,json,statistics
from pathlib import Path
import numpy as np
from corpus import EXTERNAL,load_corpus,digest,dump,write_csv,read_pin,ROOT,printable,Line,to_units
from boundary import clean
from qdata import marks
from clear import books,TECH
from simulate import sim_data,generator_module

PERIODS=range(4,11)
METHODS=("plain","state")


def tagged(l,tr,mode):
    sw=marks(tr)[1]
    return [(int(mode=="state" and i>0 and l.words[i-1].endswith(sw)),t)
            for i,w in enumerate(l.words) for t in w]


def text_squares(s,periods=PERIODS):
    """Return separate starts and periods, sorted by starts then ends."""
    n=len(s)
    # A square is a run of m consecutive agreements between x[0:-m] and x[m:].
    v=np.frombuffer(s.encode("ascii"),dtype=np.uint8)
    stops=[]
    for k in periods:
        if n<2*k:
            continue
        b=(v[:-k]==v[k:])
        where=np.flatnonzero(b[:n-2*k+1])
        for z in range(1,k):
            where=where[b[where+z]]
        stops.extend((int(i),k) for i in where)
    return sorted(stops)


def likelihood_pairs(v):
    return [(i,m) for m in range(1,17) for i in range(len(v)-2*m+1)
                  if v[i:i+m]==v[i+m:i+2*m]]


def max_inside(occ,n,width):
    """All peaks happen when the window's right edge reaches an occurrence end."""
    if n<width:
        return None
    if not occ:
        return 0,0
    # An occurrence [i,i+2m) is included for starts max(0,i+2m-width) ... min(i,n-width).
    sweep=Counter()
    for i,m in occ:
        a=max(0,i+2*m-width)
        b=min(i,n-width)
        if a<=b:
            sweep[a]+=1
            sweep[b+1]-=1
    count=pos=best=0
    for k,d in sorted(sweep.items()):
        count+=d
        if count>best:
            best,pos=count,k
    return best,pos


def count_lines(lines,tr,mode,details=False):
    freq=Counter()
    slots=defaultdict(int)
    records=[]
    intervals=[]
    letters=0
    for l in lines:
        v=tagged(l,tr,mode)
        t="".join(a for _,a in v)
        letters+=len(t)
        for p in range(1,17):
            slots[p]+=max(0,len(v)-2*p+1)
        pairs=likelihood_pairs(v)
        z=[(i,p) for i,p in pairs if p in PERIODS]
        for i,p in pairs:
            freq[p]+=1
        if z:
            intervals.append((l.loc,len(v),len(z)))
        if details:
            for i,p in z:
                records.append(dict(locus=l.loc,page=l.page,sheet=l.sheet,group=l.group,role=l.role,
                        hand=l.hand,section=l.section,position=i+1,period=p,line_length=len(t),
                        unit_string=t[i:i+p],
                        rendered=printable(t[i:i+p],tr),
                        state="".join(str(m) for m,x in v[i:i+p]),
                        line=".".join(printable(w,tr) for w in l.words)))
    result=dict(letters=letters,n_lines=len(lines),with_square=len(intervals),
         counts={str(t):freq[t] for t in range(1,17)},opportunities=slots,
         count=sum(freq[t] for t in PERIODS),possible=sum(slots[t] for t in PERIODS),
         short=sum(freq[t] for t in range(1,4)),long=sum(freq[t] for t in range(11,17)))
    return result,records,intervals


def panel(folder,widths):
    matches={}
    for name,words in sorted(books(folder).items()):
        s="".join(words)
        occ=text_squares(s)
        peaks={str(width):max_inside(occ,len(s),width) for width in sorted(widths)}
        matches[name]=dict(chars=len(s),squares=len(occ),hash=digest(s.encode()),maxima=peaks)
    return matches


def best(matches):
    out={}
    for k in list(matches.values())[0]["maxima"]:
        data=sorted(((v["maxima"][k][0],book,v["maxima"][k][1]) for book,v in matches.items()
                     if v["maxima"][k] is not None),reverse=True)
        d={lg:max(s for s,b,i in data if b.startswith(lg)) for lg in ("latin","italien")}
        out[int(k)]=dict(width=int(k),maximum=data[0][0],source=data[0][1],offset=data[0][2],
                   median=statistics.median(s for s,b,i in data),sources=len(data),by_language=d,
                   technical={b:s for s,b,i in data if b in TECH})
    return out


def simulations(lines,reserve):
    fit=[l for l in lines if l.sheet not in reserve]
    test=[l for l in lines if l.sheet in reserve]
    gen=generator_module()
    reports=[]
    for seed in range(1212700,1212720):
        a,b,_=sim_data(fit,test,seed,gen)
        for g in "AB":
            subset=[l for l in a+b if l.group==g and clean(l)]
            for mode in METHODS:
                r=count_lines(subset,"ZL",mode)[0]
                reports.append(dict(seed=seed,group=g,mode=mode,**r))
    raw=read_pin(ROOT/"voynich_phase6/data/timm_generated_text.txt").decode()
    text=[s.split() for s in raw.splitlines() if s.strip() and not s.startswith("#")]
    xs=[Line(str(i),"T","T","T","?","?","L",False,tuple(to_units(w,"ZL") for w in ws))
           for i,ws in enumerate(text)]
    return dict(runs=reports,timm={mode:count_lines([l for l in xs if clean(l)],"ZL",mode)[0] for mode in METHODS})


def run(folder,out):
    if out.exists():
        raise FileExistsError("Fresh folder only")
    out.mkdir(parents=True)
    corpora,res,_,_=load_corpus(folder)
    widths=set()
    data,intervals={},{}
    scores=[]
    for tr in ("ZL","ZL-char","IT","IT-char","GC"):
        for g in ("A","B"):
            for part in ("all","test"):
                subset=[l for l in corpora[tr] if l.group==g and clean(l) and
                        (part=="all" or l.sheet in res)]
                for mode in METHODS:
                    name="_".join((tr,g,part,mode))
                    final,rows,events=count_lines(subset,tr,mode,True)
                    data[name]=final
                    intervals[name]=events
                    widths.add(final["letters"])
                    widths.update(w for _,w,_ in events)
                    if part=="all":
                        scores.extend([dict(transcription=tr,mode=mode,test=int(r["sheet"] in res),**r)
                                      for r in rows])
                    if tr=="ZL":
                        print(name,final["letters"],final["count"],flush=True)
    matches=panel(folder,widths)
    bests=best(matches)
    dump(out/"sources.json",matches)
    dump(out/"reference-peaks.json",bests)
    write_csv(out/"positions.csv",scores)
    for name,d in data.items():
        top=bests[d["letters"]]
        d["peak"]=top["maximum"]
        d["reference"]=top["source"]
        d["excess"]=d["count"]-d["peak"]
        d["single_line_excess"]=[dict(locus=l,n=w,value=h,threshold=bests[w]["maximum"])
               for l,w,h in intervals[name] if h>bests[w]["maximum"]]
    dump(out/"summary.json",data)
    for k,v in data.items():
        if k.startswith("ZL"):
            print(k,v["count"],v["peak"],v["reference"],len(v["single_line_excess"]),flush=True)
    dump(out/"simulations.json",simulations(corpora["ZL"],res))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    run(a.external,a.out)
