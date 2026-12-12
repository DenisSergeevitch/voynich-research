"""Reconstruct one damaged or contested unit. Choices never enter the predictor."""
from __future__ import annotations
import argparse,itertools,json,math,re
from collections import Counter,defaultdict
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from corpus import (EXTERNAL,ROOT,IVT,FNS,PAGE,LINE,META,HAND,Line,digest,dump,read_pin,
                    load_corpus,read_ivt,alphabet,split_fields,to_units,printable,write_csv)
from qdata import extract,take
from qleft import qpred,qscore,qi,exact
from evaluate import seal_objects

EXTRA=("P1","Pb","Pc","Pr","Pt","Cc")
BLANK=re.compile(r"([a-z]*)(\?|\[[a-z?]+:[a-z?]+\])([a-z]*)")
ALPH=tuple(sorted(alphabet("ZL")))
INDEX={k:i for i,k in enumerate(ALPH)}
MIN_SCORE=.85


def other_rows(tr,folder,kind):
    src=(Path(folder) if tr=="GC" else IVT)/FNS[tr]
    labels={}
    meta={}
    seen=set()
    lines=[]
    for no,row in enumerate(read_pin(src).decode("latin1").splitlines(),1):
        if (p:=PAGE.match(row)):
            meta=dict(META.findall(p[2]))
            continue
        m=LINE.match(row)
        if not m:
            continue
        page,pos,relation,cat,body=m.groups()
        if (h:=HAND.search(body)):
            meta["H"]=h[1]
        if cat not in kind or meta.get("L") not in ("A","B") or meta.get("H") not in tuple("12345"):
            continue
        words,breaks=split_fields(body,tr)
        loc=page+"."+pos
        opener=page not in seen
        role="P" if "<%>" in body else "L"
        line=Line(loc,meta["Q"]+meta["B"],page,meta["L"],meta["H"],meta["I"],role,opener,words,breaks)
        if loc in labels:
            raise ValueError("Duplicate locus")
        lines.append(line)
        labels[loc]=(cat,no,body)
        seen.add(page)
    return lines,labels


def transfer(folder,out):
    report={}
    for tr in ("ZL","IT","GC"):
        p0,_=read_ivt(tr,folder)
        learn=take(extract(p0,tr)[0])
        extra,labels=other_rows(tr,folder,EXTRA)
        events=take(extract(extra,tr)[0])
        forecasts=[]
        test=[]
        for sheet in sorted({v.sheet for v in events}):
            fit=[e for e in learn if e.sheet!=sheet]
            target=[e for e in events if e.sheet==sheet]
            forecasts+=qpred(fit,target)
            test+=target
        write_csv(out/(tr+"-forecast.csv"),forecasts)
        scored=qscore(forecasts,test,tr)
        for r in scored:
            r["layout"]=labels[r["locus"]][0]
        write_csv(out/(tr+"-score.csv"),scored)
        result={}
        for k in (*EXTRA,"linear","all"):
            group=[r for r in scored if k=="all" or r["layout"]==k or (k=="linear" and r["layout"]!="Cc")]
            result[k]=dict(n=len(group),sheets=sorted(set(r["sheet"] for r in group)),
                faces=sorted(set(r["page"] for r in group)),score=qi(group),matched=exact(group))
            if k in ("Cc","linear","all"):
                a=result[k]["score"]
                print(tr,k,len(group),len(result[k]["sheets"]),a.get("hits_gain"),a.get("bits_gain"))
        report[tr]=result
    dump(out/"layouts.json",report)


def raw_slots(body):
    s=HAND.sub("",re.sub(r"<![^>]*>","",body)).strip().removeprefix("<%>").removesuffix("<$>")
    s=re.sub(r"\[[^\]]*[,\.][^\]]*\]|\{[^}]*[,.][^}]*\}","#",s)
    return re.split(r"\.|<->|<~>",s)


def damaged(folder):
    # Read ZL only. The alternative text is kept apart from the query and inspected only later.
    ls,labels=other_rows("ZL",folder,("P0",*EXTRA))
    for l in ls:
        kind,no,body=labels[l.loc]
        slots=raw_slots(body)
        if len(slots)!=len(l.words):
            raise ValueError("Ambiguous local tokenization "+l.loc)
        for j,w in enumerate(slots):
            m=BLANK.fullmatch(w)
            if m and (m[1] or m[3]):
                assert l.words[j] is None
                yield l,j,kind,no,m[1],m[3],m[2]


@dataclass(frozen=True,slots=True)
class Query:
    group: str
    hand: str
    section: str
    role: str
    where: str
    prev: str
    left: str
    right: str

    def category(self):
        if not self.left:
            return "line" if self.where=="first" else "initial"
        return "inside" if self.right else "final"


def make(l,j,prefix,suffix):
    where="first" if j==0 else "last" if j==len(l.words)-1 else "middle"
    prev=l.words[j-1][-1] if j and j not in l.breaks and l.words[j-1] else "?"
    return Query(l.group,l.hand,l.section,l.role,where,prev,prefix,suffix)


def features(q):
    a,b,c,d,g=q.left,q.right,q.category(),q.where,q.group
    n=min(len(a)+1+len(b),8)
    loc=(min(len(a),4),min(len(b),4))
    return (
       ("all",),("c",c),("g",c,g),("place",c,g,q.hand,q.section,d,q.role),
       ("n",c,g,n),("loc",g,loc),
       ("l",c,a[-1:]),("r",c,b[:1]),("lr",a[-1:],b[:1]),("gc",c,g,a[-1:],b[:1]),
       ("w2",a[-2:],b[:2]),("w3",a[-3:],b[:3]),("gap",a,b),
       ("prior",g,c,q.prev),("prior2",g,c,q.prev,b[:1]))


class Model:
    def __init__(self,lines):
        self.sheets={l.sheet for l in lines}
        self.freq={}
        self.per=defaultdict(dict)
        self.prior=np.ones(len(ALPH))/len(ALPH)
        for l in lines:
            for j,w in enumerate(l.words):
                if not w:
                    continue
                for i,v in enumerate(w):
                    target=INDEX[v]
                    q=make(l,j,w[:i],w[i+1:])
                    for key in features(q):
                        for d in (self.freq,self.per[l.sheet]):
                            if key not in d:
                                d[key]=np.zeros(len(ALPH),dtype=np.int32)
                            d[key][target]+=1
        self.cache={}

    def counts(self,key,held):
        if key not in self.freq:
            return None
        a=self.freq[key]
        if held and held in self.per and key in self.per[held]:
            available=a-self.per[held][key]
            return available if available.any() else None
        return a

    def forecast(self,q,held=None):
        tag=(q,held)
        if tag in self.cache:
            return self.cache[tag]
        ks=features(q)
        def update(i,p,m):
            row=self.counts(ks[i],held)
            return p if row is None else (row+m*p)/(row.sum()+m)
        p=self.prior
        for i,m in enumerate((2,8,18,35)):
            p=update(i,p,m)
        pos=.2*p+.35*update(4,p,40)+.45*update(5,p,24)
        near=.5*update(6,pos,14)+.5*update(7,pos,14)
        v=update(8,near,10)
        v=update(9,v,22)
        v=update(10,v,8)
        v=update(11,v,6)
        base=update(12,v,6)
        context=base
        if q.category()=="initial" and q.prev!="?":
            r=update(13,pos,45)
            s=update(14,base,40)
            adjusted=base*np.power((r+.001)/(pos+.001),.42)
            context=.35*s+.65*adjusted/adjusted.sum()
        result=(pos,base,context)
        self.cache[tag]=result
        return result


def proposal(l,j,q,kind,model,held,source_line=None):
    probs=model.forecast(q,held)
    row=dict(locus=l.loc,slot=j+1,layout=kind,source_line=source_line,sheet=l.sheet,
      group=q.group,hand=q.hand,section=q.section,role=q.role,where=q.where,prev=q.prev,
      prefix=printable(q.left,"ZL"),suffix=printable(q.right,"ZL"),category=q.category(),
      before_o=int(not q.left and q.right.startswith("o")))
    for k,p in zip(("position","interior","model"),probs):
        i=int(np.argmax(p))
        row[k]=printable(ALPH[i],"ZL")
        row[k+"_score"]=float(p[i])
        if abs(float(p.sum())-1)>1e-9:
            raise ValueError("Not normalized")
    row["propose"]=int(row["model_score"]>=MIN_SCORE)
    row["rendered"]=row["prefix"]+row["model"]+row["suffix"]
    return row


def check_stats(rows,truth="actual"):
    info={}
    for k in ("position","interior","model"):
        z=[r for r in rows if r[k+"_score"]>=MIN_SCORE]
        correct=sum(r[k]==r[truth] for r in z)
        info[k]=dict(n=len(rows),hits=sum(r[k]==r[truth] for r in rows),answered=len(z),
            answered_hits=correct,precision=correct/len(z) if z else None,
            coverage=len(z)/len(rows) if rows else None,reliable=len(z)>=30 and correct>=.95*len(z))
    return info


def summarize(rows):
    return {k:check_stats([r for r in rows if k=="all" or r["category"]==k or k=="before_o" and r["before_o"]])
          for k in ("all","line","initial","inside","final","before_o")}


def artificial(folder,out):
    c,res,*_=load_corpus(folder)
    model=Model([l for l in c["ZL"] if l.sheet not in res])
    summary={}
    for task in ("one_per_group","all_starts"):
        rows=[]
        for l in c["ZL"]:
            if l.sheet not in res:
                continue
            if l.sheet in model.sheets:
                raise ValueError("Sheet overlap")
            for j,w in enumerate(l.words):
                if not w or len(w)<2:
                    continue
                i=0 if task=="all_starts" else int(digest(f"{l.loc}|{j+1}".encode()),16)%len(w)
                q=make(l,j,w[:i],w[i+1:])
                rows.append(dict(**proposal(l,j,q,"P0",model,None),index=i+1,actual=printable(w[i],"ZL")))
        summary[task]=summarize(rows)
        write_csv(out/(task+".csv"),rows)
        print(task,summary[task]["all"]["model"])
    dump(out/"calibration.json",summary)


def predict(folder,out):
    lines,_=read_ivt("ZL",folder)
    model=Model(lines)
    forecasts=[]
    for l,j,kind,no,before,after,_ in damaged(folder):
        q=make(l,j,to_units(before,"ZL") if before else "",to_units(after,"ZL") if after else "")
        forecasts.append(proposal(l,j,q,kind,model,l.sheet,no))
    write_csv(out/"proposals.csv",forecasts)
    dump(out/"commitment.json",dict(sha256=seal_objects(forecasts),count=len(forecasts),cutoff=MIN_SCORE,
                                   by_category=Counter(r["category"] for r in forecasts)))
    print("uncertain slots",len(forecasts),sum(r["propose"] for r in forecasts))


def run(folder,out):
    if out.exists():
        raise FileExistsError("Fresh output only")
    out.mkdir(parents=True)
    artificial(folder,out)
    predict(folder,out)
    transfer(folder,out)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    run(a.external,a.out)
