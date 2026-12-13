"""Compare the three Lp entries with corpus locations and previous blinded visual votes."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import argparse,json
from labels import HERE,ROOT,save,dump,parse,FAM
from successor import tokens,raw_data,STYLES,VIEWS

DIR=HERE.parents[1]
SRC=DIR/"2026-11-18-formes-souterraines"
FLOWER=DIR/"2026-11-18-fleurs/corolles"
STEMS=("otaim","dam","alam","otaimdam")
ALL=("ytoail","keeredal","keerodal",*STEMS)
LINKS=(("otaim","dam"),("dam","alam"),("otaimdam","alam"),("otaim","dam","alam"))
ORIG={"f2r.14","f41v.1","f65r.1"}
PIN="""fe73347491ebf521cee8abbb2ab71670c28918606bf480854e280fd76cec17b6
4261743166bde7a39a0603fa7b7f7efff9913fcc21b9d1e101aaa4556b66d9fc
69e0ec83678945b6c203f7056702fb7e4c3915f476e42f60508dbca69f5da75a
a0ade8d44fb2c6abc7cab8787de2d77ad28729c9ddc7933dd5a26db957142b08
411cbbfb0d3a8ad12a084adb9acfa103374466262b3169cd0aaa56ae509caa8c
05235efbf09ebe13d585290068504aeb21f73ca3bb45a3274d68b57620fdedde
a34f1a87b9f634c744df83f223eb23a1e9fd94501967ec310f091e1d7e7274d8
bacc2421bddf52577103cb4c51c11d45a41addcd294fddff9f525d92372718c5""".split()
PATHS=[SRC/(k+"-"+q+".json") for k in ("cle","lecteur-I","lecteur-II") for q in("apprentissage","reserve")]+[FLOWER/q for q in ("A.json","BC.json")]
def read_votes():
    data=[]
    for f,h in zip(PATHS,PIN,strict=True):
        b=f.read_bytes();assert sha256(b).hexdigest()==h
        data.append(json.loads(b))
    roots={};flowers={}
    for i in (0,1):
        x=data[i];a=data[i+2];b=data[i+4];assert set(x)==set(a)==set(b)
        for key,pos in x.items():
            roots[pos["face"]]=a[key]["vote"]+b[key]["vote"]
        for pg,v in data[i+6].items():
            flowers[pg]="".join({"oui":"O","non":"N","incertain":"?"}[w]for w in v)
    assert len(roots)==85 and len(flowers)==45 and set(flowers)<=set(roots)
    return dict(root=roots,flower=flowers)

def record(src,style):
    rows,_=raw_data()
    reports={}
    for loc,x in rows[src].items():
        words,gap=tokens(x["raw"],style)
        for i,w in enumerate(words):
            if not w:continue
            seen=[]
            if w in ALL:seen.append((w,w))
            for width in (2,3):
                piece=tuple(words[i:i+width])
                if len(piece)!=width or any(i<a<i+width for a in gap):continue
                if piece in LINKS:seen.append((" ".join(piece)," ".join(piece)))
                if width==3 and all(t.endswith("m") for t in piece):seen.append(("m m m"," ".join(piece)))
            for word,expr in seen:
                reports.setdefault((loc,x["kind"],word),[]).append((i+1,expr,i+len(expr.split())==len(words)))
    return reports
def both(style):
    files,pages=raw_data();one=record("ZL",style);two=record("IT",style)
    for loc,k,label in sorted(set(one)|set(two)):
        p=loc.split(".")[0];info=pages[p];key=(loc,k,label)
        a=one.get(key,[]);b=two.get(key,[])
        yield dict(style=style,locus=loc,page=p,kind=k,sheet=info["Q"]+info["B"],section=info["I"],
           hand=info.get("H","?"),candidate=label,original=int(loc in ORIG),same_line=int(bool(a and b)),
           common_phrase=int(any(u[1]==v[1]for u in a for v in b)),same_rank=int(bool(set(x[:2]for x in a)&set(x[:2]for x in b))),
           zl=len(a),it=len(b),zl_at=" ".join(str(x[0])for x in a),it_at=" ".join(str(x[0])for x in b),
           zl_end=sum(x[2]for x in a),it_end=sum(x[2]for x in b),ZL=files["ZL"].get(loc,{}).get("raw",""),
           IT=files["IT"].get(loc,{}).get("raw",""))
def observations(raw,votes):
    info=raw_data()[1]
    summary=[];detail=[]
    for scope,evidence in votes.items():
        for p,v in sorted(evidence.items()):
            r=info[p]
            assert r["I"]=="H"and r["H"]=="1"and r["L"]=="A"
            found={word:" ".join(a["locus"] for a in raw if a["page"]==p and a["kind"]=="P0"and a["candidate"]==word and a["same_line"] and a["style"]=="strict")for word in STEMS}
            detail.append(dict(feature=scope,page=p,sheet=r["Q"]+r["B"],votes=v,**found))
        for style in STYLES:
            for mode,field in (("both","same_line"),("ZL","zl"),("IT","it")):
                for word in STEMS:
                    aa={r["page"] for r in raw if r["style"]==style and r["kind"]=="P0"and r[field]and r["candidate"]==word}
                    usable=lambda x:{p for p,v in evidence.items()if v==x+x}
                    yes=usable("O");no=usable("N");pick=yes&aa;bad=no&aa
                    pos={info[p]["Q"]+info[p]["B"] for p in pick}
                    flag=len(pos)>=3 and len(pick)>len(bad)and 2*len(pick)>=len(yes)
                    summary.append(dict(feature=scope,style=style,mode=mode,word=word,yes=len(yes),no=len(no),
                       excluded=len(evidence)-len(yes)-len(no),tp=len(pick),fp=len(bad),sheets=len(pos),passed=flag,
                       hits=" ".join(sorted(pick)),miss=" ".join(sorted(bad)),uncertain=" ".join(sorted((aa&set(evidence))-yes-no))))
    return summary,detail
def run(out):
    test,_=raw_data()
    lp=sorted({k for d in test.values()for k,r in d.items()if r["kind"]=="Lp"})
    assert set(lp)==ORIG
    labels={k:{src:rows.get(k)for src,rows in test.items()}for k in lp}
    raw=[r for style in STYLES for r in both(style)]
    votes=read_votes()
    summary,detail=observations(raw,votes)
    stats=[]
    for style in STYLES:
        for mode,field in (("both","same_line"),("ZL","zl"),("IT","it")):
            for word in ALL+tuple(map(" ".join,LINKS))+("m m m",):
                a=[r for r in raw if r["style"]==style and r[field]and r["candidate"]==word and not r["original"]]
                prose=[r for r in a if r["kind"]=="P0"]
                tagged=[r for r in a if r["kind"]in FAM]
                stats.append(dict(style=style,mode=mode,word=word,loci=len(a),pages=len({r["page"]for r in a}),
                  paragraphs=len(prose),herbal=sum(r["section"]=="H"for r in prose),labels=len(tagged),
                  exact_locus=sum(r["common_phrase"]for r in a),at_labels=" ".join(r["locus"]for r in tagged),
                  at=" ".join(r["locus"]for r in a)))
    out.mkdir(parents=True)
    dump(out/"labels.json",labels)
    for key,ls in (("occurrences",raw),("inventory",stats),("pages",detail),("features",summary)):save(out/(key+".csv"),ls)
    for a in stats:
        if a["style"]=="separate" and a["mode"]=="both":print(a["word"],a["loci"],a["pages"],a["herbal"],a["at"][:134])
    print([v for v in summary if v["mode"]=="both"and v["style"]=="strict"])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
