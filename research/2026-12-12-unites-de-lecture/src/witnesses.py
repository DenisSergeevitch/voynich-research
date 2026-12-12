"""Compare historical graphic witnesses without selecting a slot by its contents."""
from __future__ import annotations
import argparse,re
from collections import Counter,defaultdict
from dataclasses import dataclass
from study import PRIOR,EXTERNAL,read,dump,save,folder,load_rows,extra
from corpus import PAGE,LINE,HAND,printable
from uncertain import other_rows,EXTRA

# Direct table 1 of R. Zandbergen, transcr.html, transcribed in the direction toward EVA.
CD=dict(zip("4O892ERSZPBFVQWXYAC",
            "q o d y s l r ch sh t p k f cth cph ckh cfh a e".split(),strict=True))
CD.update(dict(zip("IGH1TU0DNM3JKL567nv",
                   "i il iil iiil ir iir iiir n in iin iiin m im iim iiim g j x v".split(),strict=True)))
FG=dict(zip("4O8G2ERTSHPDFACILNMK67YV",
            "q o d y s l r ch sh t p k f a e i n in iin m g j x v".split(),strict=True))
FG.update(HZ="cth",DZ="ckh",FZ="cfh",PZ="cph")
MAP={"CD":CD,"FG":FG}

def glyphs(raw,name):
    table=MAP[name]
    out=[]
    i=0
    while i<len(raw):
        x=raw[i:i+2] if raw[i:i+2] in table else raw[i]
        if x not in table:
            return None
        out.append(table[x])
        i+=len(x)
    return "".join(out) or None

@dataclass(frozen=True)
class Old:
    loc:str
    cat:str
    num:int
    raw:str
    slots:tuple
    words:tuple
    breaks:tuple
    text:str

def parse(name):
    out={}
    for no,raw in enumerate(extra(name+"2a-n.txt","latin1").splitlines(),1):
        if (p:=PAGE.match(raw)):
            page=p[1]
        if not (m:=LINE.match(raw)):
            continue
        label,pos,rel,cat,body=m.groups()
        if page!=label:raise ValueError("Page ambiguity")
        loc=page+"."+pos
        if loc in out: raise ValueError("duplicate "+loc)
        body=HAND.sub("",re.sub(r"<![^>]*>","",body)).strip().removeprefix("<%>").removesuffix("<$>")
        split=re.split(r"(<->|<~>|\.)",body)
        slots=tuple(split[::2])
        breaks=tuple(i for i,v in enumerate(split[1::2],1) if v!=".")
        out[loc]=Old(loc,cat,no,raw,slots,tuple(glyphs(w,name) for w in slots),breaks,".".join(slots))
    return out

def raw_index(name):
    index=defaultdict(list)
    src="FSG.txt" if name=="FG" else "voynich_orig.txt"
    page=None
    # Use physical line numbers. A form feed is not a new source line.
    for no,raw in enumerate(extra(src,"latin1").split("\n"),1):
        raw=raw.rstrip("\r")
        if name=="FG":
            if (m:=re.match(r"^#\s*folio\s+([0-9]+[rv][0-9]*)\s*$",raw,re.I)):
                page="f"+m[1]
            elif re.match(r"^#\s*(folio|page)",raw,re.I):
                page=None
            if not raw or raw.startswith("#") or not page: continue
            # Never pick between alternative readings in parentheses.
            text=raw.rstrip("-=").replace(",",".").replace("0","?")
            index[(page,text)].append((no,page,raw))
        else:
            if not (m:=re.fullmatch(r"(\d{3})\d\d[A-Z]\s+(\S+)",raw)): continue
            page=m[1]
            text=m[2].rstrip("-#").replace("/",".").replace("*","?")
            index[("",text)].append((no,page,raw))
    return index

def trace(name,old):
    index=raw_index(name)
    candidates={}
    support=defaultdict(Counter)
    for loc,l in old.items():
        face=loc.split(".")[0]
        rows=index.get((face if name=="FG" else "",l.text),[])
        if len(rows)==1:
            candidates[loc]=rows[0]
            support[face][rows[0][1]]+=1
    pages={}
    for face,counts in support.items():
        top=counts.most_common()
        if name=="FG" or (top[0][1]>=2 and (len(top)==1 or top[0][1]>top[1][1])):
            pages[face]=top[0][0]
    ok={loc:row for loc,row in candidates.items() if pages.get(loc.split(".")[0])==row[1]}
    return ok,dict(lines=len(old),unique=len(candidates),verified=len(ok),pages=len(pages),
                   source_pages=pages,page_counts=support)

def locate(l,j,w,cat="P0"):
    """Do not use either disputed value or its prefix/suffix to break a tie."""
    if w is None:return "absent",None
    if cat!=w.cat:return "layout",None
    candidates=[]
    for i in range(len(w.words)):
        if (j==0)!=(i==0) or (j+1==len(l.words))!=(i+1==len(w.words)): continue
        left=(j>0 and j not in l.breaks and i not in w.breaks and bool(l.words[j-1]) and
              printable(l.words[j-1],"ZL")==w.words[i-1])
        right=(j+1<len(l.words) and j+1 not in l.breaks and i+1 not in w.breaks and bool(l.words[j+1]) and
              printable(l.words[j+1],"ZL")==w.words[i+1])
        if left or right:
            candidates.append((i,int(left),int(right)))
    if len(candidates)!=1:return ("multiple" if candidates else "no_anchor"),None
    i,a,b=candidates[0]
    return ("aligned" if w.words[i] else "unreadable"),(i,a,b)

def evaluate(l,j,cat,old,proof):
    u=old.get(l.loc)
    state,found=locate(l,j,u,cat)
    rec=proof.get(l.loc)
    row=dict(state=state,source_line=u.num if u else "",slot="",raw="",eva="",left="",right="",rank=0,
             trace=int(bool(rec)),early_line=rec[0] if rec else "")
    if found:
        i,a,b=found
        row.update(slot=i+1,raw=u.slots[i],eva=u.words[i] or "",left=a,right=b,
                   rank=int(i==j and len(l.words)==len(u.words)))
    return row

def prefix(key,row):
    return {key+"_"+k:v for k,v in row.items()}

def control(z,it,old,proof):
    out={}
    byloc=[]
    for l in z.values():
        if not (r:=it.get(l.loc)) or len(l.words)!=len(r.words):continue
        c=Counter()
        for j,a in enumerate(l.words):
            if not a or a!=r.words[j]:continue
            c["n"]+=1
            h=evaluate(l,j,"P0",old,proof)
            c[h["state"]]+=1
            if h["state"]=="aligned":
                for s,t in (("all",True),("rank",h["rank"]),("trace",h["trace"]),
                            ("both",h["rank"] and h["trace"]),("two_neighbors",h["left"] and h["right"])):
                    if t:
                        c[s+"_n"]+=1
                        c[s+"_hits"]+=int(h["eva"]==printable(a,"ZL"))
        if c:
            byloc.append((l.loc,c))
    total=sum((v for _,v in byloc),Counter())
    return dict(total),byloc

def chosen(w,key,trace=False,rank=False):
    if key=="joint":
        x=chosen(w,"CD",trace,rank)
        return x if x and chosen(w,"FG",trace,rank)==x else ""
    return w[key+"_eva"] if (not trace or w[key+"_trace"]) and (not rank or w[key+"_rank"]) else ""

def counts(rows):
    report={}
    for name in ("CD","FG","joint"):
        for method,trace,rank in (("primary",False,False),("early",True,False),
                                  ("strict",False,True),("strict_early",True,True)):
            for label,fn in (("all",lambda w:True),("high",lambda w:w["propose"]=="1"),
                             ("blank",lambda w:w["blank"]=="1"),("choice",lambda w:w["blank"]=="0")):
                places=[w for w in rows if fn(w)]
                selected=[(r,chosen(r,name,trace,rank)) for r in places]
                ok=[(r,x) for r,x in selected if x]
                sites=[(r,x) for r,x in ok if r["IT_status"]=="aligned"]
                first=[(r,x) for r,x in ok if r["blank"]=="0" and r["choice_read"]]
                report[name+"_"+method+"_"+label]=dict(n=len(places),aligned=len(ok),
                   model=sum(w["rendered"]==x for w,x in ok),it_n=len(sites),
                   it=sum(w["IT_word"]==x for w,x in sites),model_on_it=sum(w["rendered"]==x for w,x in sites),
                   first_n=len(first),first=sum(w["choice_read"]==x for w,x in first),
                   model_on_first=sum(w["rendered"]==x for w,x in first))
    return report

def run(dest):
    out=folder(dest)
    old={k:parse(k) for k in MAP}
    links={};quality={};controls={};audit=[]
    for k in MAP:
        links[k],quality[k]=trace(k,old[k])
    dump(out/"tables.json",MAP)
    dump(out/"provenance.json",quality)
    zl,refs=other_rows("ZL",EXTERNAL,("P0",*EXTRA))
    z={l.loc:l for l in zl}
    it={l.loc:l for l in other_rows("IT",EXTERNAL,("P0",))[0]}
    for k in MAP:
        controls[k],items=control({a:l for a,l in z.items() if refs[a][0]=="P0"},it,old[k],links[k])
        audit.extend(dict(source=k,locus=a,**v) for a,v in items)
    cols=sorted(set().union(*(r.keys() for r in audit))-{"source","locus"})
    save(out/"calibration.csv",audit,["source","locus",*cols])
    dump(out/"calibration.json",controls)
    print("Controls",controls)
    rows=[]
    for r in load_rows(PRIOR/"29-comparaison/comparison.csv"):
        l=z[r["locus"]]
        j=int(r["slot"])-1
        assert l.words[j] is None
        row={k:r[k] for k in ("locus","slot","sheet","layout","group","hand","section","ZL_word",
            "blank","choice","rendered","model_score","propose","IT_word")}
        row["IT_status"]=r["status"]
        row["choice_read"]=r["prefix"]+r["choice"]+r["suffix"] if r["choice"] and "?" not in r["choice"] else ""
        for k in MAP:
            row.update(prefix(k,evaluate(l,j,r["layout"],old[k],links[k])))
        rows.append(row)
    assert len(rows)==527
    save(out/"readings.csv",rows)
    answer=counts(rows)
    dump(out/"scores.json",answer)
    print("Joint",answer["joint_primary_all"],answer["joint_early_all"])
    reg=read(PRIOR/"30-images/registre.json")["items"]
    selected=[dict(id=e.get("code","plate"),locus=e["locus"],slot=e["ZL_slot"]) for e in reg]
    selected.extend(dict(id="pair-"+r["id"],locus=r["locus"],slot=int(r["slot"]))
                    for r in load_rows(PRIOR/"11-contradictions/ZL+IT-test.csv"))
    bank={}
    for e in selected:
        loc=e["locus"]; j=e["slot"]-1
        l=z[loc]
        e["ZL"]=printable(l.words[j],"ZL") or next((r["ZL_word"] for r in rows
                                   if r["locus"]==loc and int(r["slot"])==j+1),"")
        entry=bank.setdefault(loc,dict(ZL=refs[loc][2]))
        for k in MAP:
            h=evaluate(l,j,refs[loc][0],old[k],links[k])
            e.update(prefix(k,h))
            if loc in old[k]:
                w=old[k][loc]
                entry[k]=dict(raw=w.raw,line=w.num,eva=w.words,breaks=w.breaks,early=links[k].get(loc))
    save(out/"landmarks.csv",selected)
    dump(out/"landmarks.json",bank)
    dump(out/"selection.json",dict(codes=16,regions=19,contradictory_instances=14,
          alignment_states={k:Counter(w[k+"_state"] for w in rows) for k in MAP},
          matched_both=sum(bool(r["FG_eva"] and r["CD_eva"]) for r in rows),
          disagree=sum(bool(r["FG_eva"] and r["CD_eva"] and r["FG_eva"]!=r["CD_eva"]) for r in rows)))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True)
    run(p.parse_args().out)
