"""Out-of-inventory tests on four public ALIM TEI editions. No text export."""
from __future__ import annotations
import argparse, re, subprocess, xml.etree.ElementTree as et
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
from study import HOME,EXTRA,dump,save,load_rows,folder,read,fingerprint,digest,compile_cpp
from line_match import patterns,compute,library,summary
from material import ref_index,find_ref,intersection
from grid import normaliser,LETTRES
from inventories import large,prepare
from certificate import readings,evaluate,SIX,PANEL,minimality
from lacuna import probes
from panel7 import read_pool,key,info,TEST,ALPH
from corpus import printable

MAIN=(213,427,553)
IDS=MAIN+(192,)
def normalise(line):
    a=[u for u in map(normaliser,line.split())if u]
    b=[u for u in map(normaliser,re.findall(r"[^\W\d_]+",line))if u]
    if "".join(a)!="".join(b):raise ArithmeticError("Non-preserved letter stream")
    return a,b

def segments(code):
    name=f"alim-{code}.xml"
    item=read(HOME/"ALIM.json")["files"][name]
    b=(EXTRA/name).read_bytes()
    if digest(b)!=item["sha256"]:raise ValueError(name)
    root=et.fromstring(b)
    assert root.tag=="{http://www.tei-c.org/ns/1.0}TEI"
    body=root.find(".//{*}body")
    fields=[q for q in body.iter() if q.tag.split("}")[-1]in ("p","l")]
    assert len(fields)==item["segments"]
    indices=set()
    for j,q in enumerate(fields):
        text="".join(q.itertext()).strip()
        if code==213:
            if j==0 or 10<=j<=62 or text.isupper():continue
            text=re.sub(r"\[[^]]*\]"," ",text)
        elif code==427:
            if j==0:text=text.removeprefix("LIBER I. INCIPIT PROLOGUS. ")
            if j==15:text=text.removeprefix("INCLPIT LIBER DE SECRETIS MULIERUM. ")
            if text.startswith("CAP."):
                text=re.sub(r"^CAP\.\s*[0-9]+\s*\.?\s*","",text)
                indices.add(j)
                if j in (28,33,55,63,97,121):
                    assert text.startswith("De ")
                    text=text.partition(".")[2]
        if code==553:
            if q.tag.endswith("}p"):
                lines=[s.strip()for s in text.splitlines()if s.strip()]
                assert len(lines)==12
            else:lines=[text]
        else:lines=[text]
        for h,line in enumerate(lines):
            if code==553:
                s=re.sub(r"^(?:[IVX]+\.\s*)?\[[^]]+\]\s*(?:-\s*)?","",line)
                if s!=line:indices.add(j)
                line=s.replace("[","").replace("]","")
            a,b=normalise(line)
            if a:yield str(j)+("."+str(h)if len(lines)>1 else ""),a,b
    if code==427:assert len(indices)==46
    if code==553:assert len(indices)==34

def books():
    items={}
    for code in IDS:
        raw=list(segments(code))
        letters="".join("".join(a)for j,a,b in raw)
        assert set(letters)<=set(LETTRES)
        items[code]=dict(records=raw,letters=letters,
             words=[v for j,a,b in raw for v in a],split=[v for j,a,b in raw for v in b])
    return items

def overlap(sets):
    texts=[s for _,_,s in library()]
    idx=ref_index(texts)
    seen=[];rows=[]
    for code,d in sets.items():
        word=d["letters"]
        match=find_ref(idx,texts,word)
        pair=[i for i in seen if intersection(sets[i]["letters"],word)]
        seen.append(code)
        rows.append(dict(code=code,retained=len(d["records"]),n=len(word),tokens=len(d["words"]),
               split=len(d["split"]),forms=len(set(d["words"])),split_forms=len(set(d["split"])),
               unique=len(set(d["words"]+d["split"])),letters_sha256=digest(word.encode()),
               source_positions=fingerprint(d["records"]),first_80_in_192=match or "",
               common_80_with=" ".join(map(str,pair))))
    return rows

def block(sets,ids):
    return {s for i in ids for method in ("words","split")for s in sets[i][method]}

def additions(pool,extra,root,label):
    enlarged=pool|extra
    positive=minimality(enlarged,root/"32-sept/obstructions.csv",expanded=True)
    base={ (int(r["reverse"]),*r["values"].split(".")[:-1])for r in load_rows(root/"32-sept/five.csv")}
    counts=[];new=[];matched=[]
    for rev in (0,1):
        lex={s[::-1]for s in enlarged}if rev else enlarged
        old=0;total=0;complete=0
        for vals in sorted(readings(lex)):
            total+=1
            pred,bad=evaluate(vals,rev,SIX,enlarged)
            assert bad<={SIX[0]}
            old+=int((rev,*vals)in base)
            complete+=int(not bad)
            if (rev,*vals)not in base or not bad:
                q,miss=evaluate(vals,rev,PANEL,enlarged)
                item=dict(level=label,reverse=rev,values=".".join(vals),miss=len(miss),
                    not_in_old=" ".join(w for w in SIX if pred[w]not in pool),six=int(not bad),
                    words=" ".join(pred[g]for g in SIX),failed=" ".join(sorted(miss)))
                new.append(item)
                if not bad:matched.append(item)
        assert old==sum(way==rev for way,*_ in base)
        counts.append(dict(level=label,reverse=rev,types=len(enlarged),added=len(enlarged)-len(pool),
               sha256=fingerprint(sorted(enlarged)),five=total,new_five=total-old,six=complete,**positive))
    return counts,new,matched

def incidence(root,sets,pool):
    candidates=read(root/"36-concurrence/cases.json")
    values=load_rows(root/"36-concurrence/predictions.csv")
    transfer=[];forms=[];neighbours=[]
    record={c["id"]:c for c in candidates}
    for code,d in sets.items():
        whole=Counter(d["words"]);finer=Counter(d["split"])
        first1={};first2={};adj=Counter();initial={}
        for j,a,b in d["records"]:
            for word in a:first1.setdefault(word,j)
            for word in b:first2.setdefault(word,j)
            for n in range(2,6):
                for h in range(len(b)-n+1):
                    span=tuple(b[h:h+n])
                    adj[span]+=1;initial.setdefault(span,(j,h))
        for row in values:
            i=int(row["id"])
            if row["group"]!="B"or record[i]["family"]=="one_null":continue
            w=row["units"];p=row["prediction"]
            forms.append(dict(code=code,id=i,units=w,eva=row["eva"],prediction=p,n=int(row["n"]),
               panel=int(row["panel"]),old=int(p in pool),words=whole[p],split=finer[p],new=int(
               p not in pool and bool(whole[p]+finer[p])),first_whole=first1.get(p,""),first_split=first2.get(p,"")))
        for context in load_rows(root/"36-concurrence/contexts.csv"):
            i=int(context["id"])
            if record[i]["family"]=="one_null":continue
            p=tuple(context["words"].split())
            assert len(p)==int(context["size"])
            j,h=initial.get(p,("",""))
            neighbours.append(dict(code=code,id=i,units=context["units"],prediction=context["words"],
                main=int(int(context["reverse_groups"])==record[i]["reverse"]),
                n=len(p),hits=adj[p],segment=j,offset=h))
    for group,ids in [*((str(i),[i])for i in IDS),("three",MAIN),("four",IDS)]:
        v=block(sets,ids)
        for i,c in record.items():
            if c["family"]=="one_null":continue
            for part in ("panel","extra5","outside","single"):
                z=[r for r in values if r["group"]=="B"and int(r["id"])==i]
                def eligible(r):
                    if part=="panel":return r["units"]in PANEL
                    if part=="single":return len(r["units"])==1
                    return len(r["units"])>1 and r["units"]not in PANEL and (part!="extra5"or int(r["n"])>=5)
                use=[r for r in z if eligible(r)]
                new=[r for r in use if r["prediction"]in v and r["prediction"]not in pool]
                transfer.append(dict(source=group,id=i,scope=part,forms=len(use),
                    lexical=sum(r["prediction"]in v for r in use),old=sum(r["prediction"]in pool for r in use),
                    added=len(new),additional=" ".join(r["units"]for r in new),
                    distinct=len({r["prediction"] for r in use if r["prediction"] in v})))
    return forms,neighbours,transfer

def run(tmp,out,root=HOME/"resultats",shared=None):
    sets=books()
    material=overlap(sets)
    print("texts",[(x["code"],x["n"],x["unique"],x["first_80_in_192"])for x in material],flush=True)
    pool=large(root)if not shared else read_pool(shared,root)
    letters=[d["letters"]for d in sets.values()]
    exe=compile_cpp("equations",tmp)
    pats=patterns(root/"01-releves")
    found=list(compute(exe,pats,letters,details="whole"))
    reports=[]
    for order,code in enumerate(sets):
        reports.extend(dict(code=code,**r)for r in summary(pats,[q for q in found if q["book"]==order and q["kind"]=="S"]))
    forms,neighbours,transfer=incidence(root,sets,pool)
    print("line reports",Counter((r["level"],r["kind"])for r in found),flush=True)
    counts=[];keys=[];all_correct=[];extended=[];pairs=[]
    for label,ids in (("three",MAIN),("four",IDS)):
        extra=block(sets,ids)
        a,b,c=additions(pool,extra,root,label)
        print(label,a,flush=True)
        counts+=a;keys+=b;all_correct+=c
        c1,c2=probes(root,pool|extra)
        extended.extend(dict(source=label,**r) for r in c1)
        pairs.extend(dict(source=label,**r)for r in c2)
    data=folder(out)
    dump(data/"complete.json",all_correct)
    for name,rows in (("material",material),("forms",forms),("adjacent",neighbours),
                  ("transfer",transfer),("bounds",counts),("additional",keys),("local",extended),
                  ("pairs",pairs),("lines",reports),("witness",found)):
        if rows:save(data/(name+".csv"),rows)
    return counts,found

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
