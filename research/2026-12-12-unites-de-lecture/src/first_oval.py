"""Cross-check o/a at group onset, treating the two words in f106r.45 separately."""
from __future__ import annotations
import argparse
from pathlib import Path
from collections import Counter,defaultdict
from itertools import product
import numpy as np
from study import HOME,EXTERNAL,load_rows,read,save,dump,folder,digest
from contours import get,other_rows,CATEGORIES,HUMAN,read_scan,signal,summary,rect,scores,observe,SHIFTS,LEVELS
from ink import family,band
from pages_b import all_notes
from image_sources import native
from witnesses import parse,trace

PAIRS={"f106r.45.w2","f106r.45.w3","f103v.23.w9","f103v.23.w10","f79v.27.w3","f104v.39.w3",
       "f112r.27.w3","f114r.17.w7"}
LOCATIONS={"f106r.45","f103v.23","f79v.27","f104v.39"}

def scan_first(img,box,level):
    # No transcription or stroke label is an input. Centre estimate is 21 px
    # from the registered edge. A tall stem and the tail of a descender are
    # ineligible. All choices are returned for discrepancy review.
    x,y,b,k=box
    sub=img[y:k,x:b];h,w=sub.shape
    black,white=np.percentile(sub,[3,80]);threshold=white-(white-black)*level/100
    if white-black<27:return [],"contrast"
    row,_,_=band(sub,threshold,0,min(74,w),.64,13)
    n,lab,stats,mid=family(sub,threshold)
    choices=[]
    for i,(left,top,m,r,pix)in enumerate(stats[1:],1):
        left,top,m,r,pix=map(int,(left,top,m,r,pix))
        a=left+(m-1)/2;c=top+(r-1)/2
        if not(9<=m<=46 and 9<=r<=35 and pix>=42):continue
        if a>46 or abs(c-row)>23:continue
        penalty=abs(a-21)+.83*abs(c-row)+.41*abs(r-20)+.16*abs(m-26)
        choices.append((round(penalty,5),x+left,y+top,x+left+m,y+top+r))
    return sorted(choices),""if choices else "no_component"

def datasets(root):
    _,images,cards,_=get()
    lookup={tr:{l.loc:l for l in other_rows(tr,EXTERNAL,("P0",*CATEGORIES))[0]}for tr in ("ZL","GC")}
    viewed={r["id"]for fn in ("scores","omitted")for r in load_rows(root/("67-contours/"+fn+".csv"))}
    registry=load_rows(root/"31-reperes/positions.csv")
    items=[];left=set(PAIRS)
    def add(uid,line,word,ref,box,source,scope,reason,head):
        items.append(dict(id=uid,index=1,page=line.page,sheet=line.sheet,hand=line.hand,group=line.group,
                 section=line.section,word=word,category=word[:1],set=scope,source_box=source,
                 note=reason,gc=ref,gc_initial=ref[:1],suffix=word[1:],context=head,
                 left=box[0],top=box[1],right=box[2],bottom=box[3]))
    for r in registry:
        idx=r["locus"]+".w"+r["slot"];ref=r["GC"];loc=r["locus"];lab=r["units"]
        l=lookup["ZL"][loc]
        if idx in PAIRS:
            scope="probe";left.discard(idx);reason="named"
        elif len(lab)<2 or lab[0]not in "ao":continue
        elif loc in LOCATIONS:scope="omitted";reason="named_line"
        elif cards.get(idx,{}).get("trust","")in HUMAN:scope="omitted";reason="human"
        elif idx in viewed:scope="omitted";reason="prior"
        elif not ref or ref.startswith("?"):scope="omitted";reason="missing_GC"
        elif lookup["GC"][loc].breaks!=l.breaks:scope="omitted";reason="break"
        elif ref[0]in "ao"and lab[0]!=ref[0]:scope="conflict";reason="different_GC"
        elif ref[0]=="A":scope="capital";reason="capital_A"
        elif ref[0]!=lab[0]:scope="omitted";reason="other_GC"
        else:scope="control";reason="same"
        add(idx,l,r["eva"],ref,rect(r),"31",scope,reason,lab[1:2])
    for idx in sorted(left):
        loc=idx.rsplit(".w",1)[0]
        c=cards[idx]
        # Use the map only where the stricter corpus has no jointly readable
        # word. The 'category' records the source, not known truth.
        z=c["eva"]
        add(idx,lookup["ZL"][loc],z,"",tuple(c["ink"]),"58","probe","documentary",z[1])
    assert PAIRS=={r["id"]for r in items if r["set"]=="probe"}
    return sorted(items,key=lambda r:r["id"])

def vectors(items):
    notes=all_notes()
    visible=[];miss=[];coords=[]
    for r in items:
        if r["set"]=="omitted":continue
        img=read_scan(native(notes[r["page"]]))
        box=tuple(r[x]for x in ("left","top","right","bottom"))
        for lev in LEVELS:
            choices,why=scan_first(img,box,lev)
            sample=dict(r,level=lev,source="raw")
            if not choices:
                miss.append(dict(**sample,reason=why));continue
            penalty,x,y,b,k=choices[0]
            z=dict(**sample,penalty=penalty,options=len(choices),x0=x,y0=y,x1=b,y1=k)
            coords.append(z)
            for dx,dy in (SHIFTS if lev==49 and r["set"]in ("probe","conflict")else [(0,0)]):
                f=signal(img,(x,y,b,k),box,lev,dx,dy)
                if f is None:raise ValueError(r["id"])
                visible.append((dict(z,dx=dx,dy=dy),f))
    return visible,miss,coords

def evaluate(items,rows):
    allref={r["id"]:r for r in items if r["set"]=="control"}
    sub=defaultdict(Counter)
    for r in allref.values():sub[r["suffix"]][r["category"]]+=1
    shared={s for s,c in sub.items()if min(c['a'],c['o'])>0}
    strict={s for s,c in sub.items()if min(c['a'],c['o'])>=5}
    groups={"all":lambda r:True,"before_k":lambda r:r["context"]=="k",
            "both":lambda r:r["suffix"]in shared,"five":lambda r:r["suffix"]in strict}
    groups.update({"hand_"+q:(lambda r,q=q:r["hand"]==q)for q in sorted({r["hand"]for r in allref.values()})})
    by=defaultdict(list)
    for r in rows:
        if r["set"]=="control":by[r["level"],r["scope"]].append(r)
    stats=[];gates=[]
    for (lev,rule),opts in sorted(by.items()):
        for name,f in groups.items():
            q=[r for r in opts if f(r)];u=Counter(r["category"]for r in allref.values()if f(r))
            recorded={}
            for measure in ("shape","baseline"):
                z=summary([(r[measure],r["category"])for r in q])
                a,o=u["a"],u["o"]
                v=dict(level=lev,scope=rule,selection=name,metric=measure,possible_a=a,possible_o=o,
                       unplaced=a+o-len(q),**z)
                v["a_all"]=v["correct_a"]/a if a else ""
                v["o_all"]=v["correct_o"]/o if o else ""
                stats.append(v);recorded[measure]=v
            if lev==49 and rule in ("sheet","hand")and name=="all":
                z=recorded["shape"];d=recorded["baseline"]
                gates.append(bool(z["AUC"]>=.8 and z["correct_a"]>=.7*z["a"]and z["correct_o"]>=.7*z["o"]
                                and z["balanced"]-d["balanced"]>=.05))
    assert len(gates)==2
    return stats,all(gates),sorted(shared),sorted(strict)

def token_model(items,scores):
    # Empirical initial frequencies, trained without the physical sheet.
    use={r["id"]:r for r in items if r["set"]=="control"}
    grouped=Counter((r["suffix"],r["category"])for r in use.values())
    local=Counter((r["sheet"],r["suffix"],r["category"])for r in use.values())
    rows=[]
    for r in scores:
        if r["scope"]!="sheet"or r["level"]!=49 or r["dx"]or r["dy"]:continue
        s=r["suffix"]
        a,o=(grouped[s,c]-local[r["sheet"],s,c]for c in "ao")
        opts=[u for u in use.values() if u["sheet"]!=r["sheet"]] if not (a+o)else []
        naive="a"if a>o else "o"if a+o else Counter(z["category"]for z in opts).most_common(1)[0][0]
        rows.append(dict(id=r["id"],set=r["set"],suffix=s,reference=r["category"],a=a,o=o,
                     text=naive,shape=r["prediction"],novel=int(a+o==0)))
    return rows

def probes(items,rows,gate):
    by=defaultdict(list)
    for r in rows:
        if r["scope"]in ("sheet","hand","sheet_word") and (r["scope"]=="sheet"or not(r["dx"]or r["dy"])):
            by[r["id"]].append(r)
    result=[]
    for r in items:
        if r["set"]not in ("probe","conflict","capital"):continue
        data=by[r["id"]]
        primary=[x for x in data if x["scope"]=="sheet"and x["level"]==49 and not x["dx"]and not x["dy"]]
        calls=Counter(x["prediction"]for x in data)
        steady="a"if calls["a"]==17 else "o"if calls["o"]==17 else ""
        result.append(dict(id=r["id"],set=r["set"],word=r["word"],gc=r["gc"],pred=primary[0]["prediction"]if primary else "",
            score=primary[0]["shape"]if primary else "",a=calls["a"],o=calls["o"],trials=len(data),
            stable=steady,eligible=steady if gate else ""))
    return result

def run(out,root=HOME/"resultats"):
    bank,_,_,_=observe(root)
    items=datasets(root)
    print(Counter(t["set"]for t in items),flush=True)
    sig,miss,coords=vectors(items)
    rows=scores(bank,sig)
    stats,gate,common,strict=evaluate(items,rows)
    checks=probes(items,rows,gate)
    text=token_model(items,rows)
    for r in stats:
        if r["level"]==49 and r["selection"]=="all"and r["scope"]=="sheet":print(r,flush=True)
    out=folder(out)
    for nm,data in (("register",items),("rectangles",coords),("misses",miss),
                ("metrics",stats),("checks",checks),("text",text),("scores",rows)):
        save(out/(nm+".csv"),data)
    dump(out/"gate.json",dict(eligible=gate,shared=common,at_least_five=strict))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
