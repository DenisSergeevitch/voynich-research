"""Independent parsers and counter for the primary page comparison. Fixed k=50."""
from __future__ import annotations
import argparse,csv,re,tempfile,subprocess,operator,json
from itertools import groupby,chain,pairwise
from collections import Counter,defaultdict
from pathlib import Path
from corpus import IVT,EXTERNAL,FNS,read_pin,write_csv,dump
from constraints import build
from clear import books,LETTRES
from recipes import recipes,flatten

COMPOUND={"ch":"C","sh":"S","ckh":"K","cth":"T","cph":"P","cfh":"F",
          "ii":"I","iii":"J","ee":"E","eee":"R"}


def unitize(w):
    result=[]
    while w:
        n=next((k for k in (3,2) if len(w)>=k and w[:k] in COMPOUND),1)
        result.append(COMPOUND.get(w[:n],w[:n]))
        w=w[n:]
    return result


def alternatives(text):
    if "[" in text:
        left,other=text.split("[",1)
        choices,right=other.split("]",1)
        for token in choices.split(":"):
            yield from alternatives(left+token+right)
    elif "," in text:
        for bridge in ["","."]:
            yield from alternatives(text.replace(",",bridge,1))
    else:
        yield text


def page_data(page,tr):
    numbered={}
    for raw in read_pin(IVT/FNS[tr]).decode("latin1").splitlines():
        if not raw.startswith("<"+page+"."):
            continue
        where,contents=raw.split(">",1)
        assert where.endswith("P0")
        pos=int(where.split(".")[1].split(",")[0])
        parts=re.sub(r"<[^>]+>","",contents.strip())
        numbered[pos]=list(alternatives(parts))
    assert sorted(numbered)==list(range(1,len(numbered)+1))
    return numbered


def count_line(text,switched,types):
    previous=None
    table="0"
    pairs=0
    length=0
    for w in text.split("."):
        if not w.isalpha():
            raw=re.sub(r"@\d+;","??"[0],w)
            length+=len(raw)+raw.count("?")
            previous=None
            table="?" if switched else "0"
        else:
            for t in unitize(w):
                length+=1
                current=table+t
                if (previous,current) in types:
                    pairs+=1
                previous=current
            table="1" if switched and w[-1]=="y" else "0"
    return pairs,length


def recheck(row,table):
    types={tuple(p.split(".")) for p in row["types"].split()}
    assert len(types)==50
    it=page_data(row["unit"],"IT")
    zl=page_data(row["unit"],"ZL")
    assert it.keys()==zl.keys()
    count=width=0
    for i in sorted(it):
        counts=[count_line(s,row["state"]=="1",types) for s in it[i]+zl[i]]
        low=min(p for p,w in counts)
        high=max(w for p,w in counts)
        count+=low
        width+=high
        table.append(dict(unit=row["unit"],line=i,state=int(row["state"]),
                variants=len(counts),minimum=low,maximum_width=high))
    if width!=int(row["length"]) or count!=int(row["count"]):
        raise ValueError("Failed line verification "+str((row["unit"],width,count)))
    return width


def run(folder,base,out):
    if out.exists():
        raise FileExistsError("Fresh folder only")
    with (base/"bounds.csv").open() as f:
        comparisons=[q for q in csv.DictReader(f) if
        (q["faces"],q["mode"],q["m"],q["k"],q["chars"])==("1","either","2","50","0")]
    if len(comparisons)!=36:
        raise ValueError("Wrong dimensions")
    table=[]
    widths=sorted(set(recheck(r,table) for r in comparisons))
    panel=books(folder)
    for k,v in recipes(folder).items():
        panel[k+":medieval"]=flatten(v)
    out.mkdir(parents=True)
    write_csv(out/"lines.csv",table)
    result=[]
    with tempfile.TemporaryDirectory() as tmp:
        exe=build(tmp,"recount")
        for j,(name,ws) in enumerate(sorted(panel.items()),1):
            text="".join(ws)
            data=LETTRES+"\n"+text+"\n"+" ".join(str(w) for w in widths)+"\n"
            raw=subprocess.check_output([str(exe)],input=data,text=True)
            if len(raw.splitlines())!=len(widths):
                raise ValueError("Missing width")
            for record in raw.splitlines():
                n,score,i=map(int,record.split())
                v=Counter(pairwise(text[i:i+n]))
                if score!=sum(t for _,t in v.most_common(50)):
                    raise ValueError("Bad reference offset")
                result.append(dict(book=name,letters=n,maximum=score,offset=i))
            if j%12==0:
                print("source count",j,flush=True)
    write_csv(out/"witnesses.csv",result)
    final=[]
    for r in comparisons:
        n=int(r["length"])
        best=max(v["maximum"] for v in result if v["letters"]==n)
        need=max(0,(int(r["count"])-best+1)//2)
        assert best==int(r["peak"]) and need==int(r["min_errors"])
        final.append(dict(page=r["unit"],lines=int(r["lines"]),state=int(r["state"]),width=n,
                guaranteed=int(r["count"]),max_reference=best,exceptions=need))
    write_csv(out/"confirmed.csv",final)
    for state in (0,1):
        v=[r for r in final if r["state"]==state]
        print(state,len(v),sum(t["exceptions"]>0 for t in v),sum(t["exceptions"] for t in v))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--external",type=Path,default=EXTERNAL)
    ap.add_argument("--base",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    run(args.external,args.base,args.out)
