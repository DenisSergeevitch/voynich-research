"""Build independent left and right masked views of optional qo/4o. No silent jumps."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from corpus import EXTERNAL, Line, load_corpus, digest, dump, printable
from evaluate import require_disjoint


def marks(tr):
    return ("4","9") if tr=="GC" else ("q","y")


@dataclass(frozen=True,slots=True)
class Left:
    group: str
    hand: str
    section: str
    role: str
    last: bool
    base: str
    end: str


@dataclass(frozen=True,slots=True)
class Event:
    loc: str
    index: int
    sheet: str
    folio: str
    page: str
    kind: str
    previous: str
    x: Left
    q: int
    following: str | None
    previous_loc: str

    def key(self):
        return (self.loc, self.index)

    def compare(self, y):
        return (self.x.base,self.x.group,self.x.hand,self.x.section,self.x.last,self.x.end==y)

    def stratum(self,y):
        x=self.x
        return (x.base,x.group,x.hand,x.section,x.end==y)


def follows(b,a):
    if a is None or a.page!=b.page:
        return False
    u,v=(t.loc.rsplit(".",1)[-1] for t in (a,b))
    return u.isdecimal() and v.isdecimal() and int(u)+1==int(v)


def extract(lines,tr):
    marker,_=marks(tr)
    records=[]
    total=Counter()
    prev=None
    for l in lines:
        for i,w in enumerate(l.words):
            if not w or not w.startswith(("o",marker+"o")):
                continue
            total["carriers"]+=1
            if i and l.words[i-1]:
                previous,previous_loc=l.words[i-1],l.loc
                kind="drawing" if i in l.breaks else "direct"
            elif not i and follows(l,prev) and prev.words[-1]:
                previous,previous_loc=prev.words[-1],prev.loc
                kind="turn" if l.role=="L" else "paragraph"
            else:
                total["unpaired_"+("inside" if i else "start")]+=1
                continue
            flag=int(w.startswith(marker))
            base=w[flag:]
            x=Left(l.group,l.hand,l.section,l.role,i==len(l.words)-1,base,previous[-1])
            following=l.words[i+1] if l.pair(i) else None
            e=Event(l.loc,i,l.sheet,l.folio,l.page,kind,previous,x,flag,following,previous_loc)
            records.append(e)
            total[kind]+=1
            if kind=="direct" and following:
                total["triplets"]+=1
        prev=l
    if len(set(e.key() for e in records))!=len(records):
        raise ValueError("Duplicate event")
    if total["carriers"]!=len(records)+sum(v for k,v in total.items() if k.startswith("unpaired_")):
        raise ValueError("Lost event")
    return records,dict(total)


def take(es,kind="direct",triples=False):
    return [e for e in es if e.kind==kind and (not triples or e.following is not None)]


def align(a,b,tr1,tr2):
    # Cross transcription check. Slot two after the first group is unambiguous in the
    # *tokenization*, but inconsistent word spacing can shift it relative to the page.
    x1={r.loc:r for r in take(a) if r.index==1}
    x2={r.loc:r for r in take(b) if r.index==1}
    z=sorted(x1.keys() & x2.keys())
    m1,m2=marks(tr1),marks(tr2)
    pairs=[(x1[k],x2[k]) for k in z]
    return dict(first=len(x1),second=len(x2),shared=len(z),
          agree_q=sum(r.q==s.q for r,s in pairs),
          agree_prev_y=sum((r.x.end==m1[1])==(s.x.end==m2[1]) for r,s in pairs),
          table_q={f"{r}{s}":sum((a.q,b.q)==(r,s) for a,b in pairs) for r in (0,1) for s in (0,1)},
          table_y={f"{r}{s}":sum((a.x.end==m1[1],b.x.end==m2[1])==(r,s) for a,b in pairs)
                   for r in (0,1) for s in (0,1)})


def prepare(folder):
    corpora,reserve,_,_=load_corpus(folder)
    data={}
    counts={}
    for tr in ("ZL","IT","GC"):
        xs=corpora[tr]
        fit=[l for l in xs if l.sheet not in reserve]
        test=[l for l in xs if l.sheet in reserve]
        require_disjoint(fit,test)
        (a,c),(b,d)=extract(fit,tr),extract(test,tr)
        data[tr]=(a,b)
        counts[tr]=dict(fit=c,test=d)
    return data,counts


def inventory(folder,out):
    if out.exists():
        raise FileExistsError("Fresh output required")
    data,counts=prepare(folder)
    agreed={k:align(data["ZL"][0],data[k][0],"ZL",k) for k in ("IT","GC")}
    dump(out/"counts.json",counts)
    dump(out/"train-alignment.json",agreed)
    return counts,agreed


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    counts,agreed=inventory(args.external,args.out)
    print(counts,agreed)
