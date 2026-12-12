"""Exhaustive exact 4-axis tests in finite inventories of normalized forms."""
from __future__ import annotations
import argparse,zipfile
from collections import Counter,defaultdict
from itertools import chain,combinations,product
from pathlib import Path
from study import HOME,EXTERNAL,dump,save,load_rows,folder,fingerprint,digest
from material import out_of_domain,blocks
from clear import books,normaliser,TECH,LETTRES
from corpus import printable
from holdout import VPL
from recipes import recipes,flatten

LABELS=tuple(q+"o"+h+v+d+"y"for h,q,v,d in product("kt",("","q"),"eE",("","d")))
SIGNS="qokteEdy"
assert set(SIGNS)==set("".join(LABELS))

def sources(root):
    paths=[]
    panel=books(EXTERNAL)
    panel.update({k+":medieval":flatten(v) for k,v in recipes(EXTERNAL).items()})
    for k,v in sorted(panel.items()):
        cal=k not in TECH and not k.endswith(":medieval")
        paths.append(("original",k,k.split(":")[0],cal,v))
    for edition,(_,payload) in VPL.items():
        with zipfile.ZipFile(EXTERNAL/(edition+"_vpl.zip")) as z:
            data=z.read(edition+"_vpl.txt")
        if digest(data)!=payload:raise ValueError(edition)
        docs=defaultdict(list)
        for row in data.decode("utf-8-sig").splitlines():
            code,cv,text=row.split(" ",2)
            docs[code].extend(w for w in map(normaliser,text.split())if w)
        for k,v in docs.items():paths.append((edition,k,"latin"if edition=="latVUC"else"italien",False,v))
    for k,v in sorted(out_of_domain().items()):
        paths.append(("extra",k,"latin" if k=="abelard" else "italien",False,v))
    expected=load_rows(root/"07-equations/sources.csv")
    if len(paths)!=192:raise ValueError("Wrong corpus")
    check=[]
    inventory=defaultdict(Counter)
    for (src,k,lang,cal,v),r in zip(paths,expected,strict=True):
        h=digest("".join(v).encode())
        if (src,k,h)!=(r["source"],r["name"],r["normalized_sha256"]):raise ValueError(k)
        check.append(dict(**r,language=lang,words=len(v),vocabulary=len(set(v)),calibration=int(cal),
                          with_boundaries=fingerprint(v)))
        inventory["full-"+lang].update(v)
        if cal:inventory["47-"+lang].update(v)
    assert sum(int(r["calibration"])for r in check)==47
    inventory["full-union"]=inventory["full-latin"]+inventory["full-italien"]
    return check,dict(inventory)

def positions():
    it={l.loc:l for l in chain(*blocks("IT"))}
    readings=[]
    alpha=set(SIGNS)
    for part,rows in zip(("fit","test"),blocks("ZL"),strict=True):
        for l in rows:
            r=it.get(l.loc)
            if l.group!="B" or not r or len(r.words)!=len(l.words)or l.breaks!=r.breaks:continue
            for j,(x,y)in enumerate(zip(l.words,r.words,strict=True),1):
                if not x or x!=y or set(x)-alpha:continue
                readings.append(dict(locus=l.loc,slot=j,page=l.page,sheet=l.sheet,hand=l.hand,
                      section=l.section,part=part,units=x,eva=printable(x,"ZL"),grid=int(x in LABELS)))
    extended=[];detail=[]
    groups=defaultdict(list)
    for r in readings:groups[r["units"]].append(r)
    for w,rs in sorted(groups.items()):
        m=dict(units=w,eva=printable(w,"ZL"),grid=int(w in LABELS))
        for part in ["fit","test"]:
            sel=[r for r in rs if r["part"]==part]
            m[part]=len(sel)
            m[part+"_sheets"]=len({r["sheet"]for r in sel})
        m["extra"]=int(len(w)>=2 and w not in LABELS and min(m["fit"],m["test"])>=5
                        and min(m["fit_sheets"],m["test_sheets"])>=3)
        if m["extra"]:extended.append(w)
        detail.append(m)
    summary=[]
    for kind in ("sheet","hand","section","part","page","all"):
        for x in sorted({r[kind] if kind!="all" else "*"for r in readings}):
            counts=Counter(r["units"]for r in readings if kind=="all" or r[kind]==x)
            summary.append(dict(unit=kind,value=x,present=sum(counts[w]>0 for w in LABELS),
                       n=sum(counts[w]for w in LABELS),**{printable(w,"ZL"):counts[w]for w in LABELS}))
    assert all(n in groups for n in LABELS) and len(extended)>0
    return readings,detail,summary,extended

def corners(q,b,d,y):
    return b+y,q+b+y,b+d+y,q+b+d+y

def families(words):
    """All solutions of [Q] B [D] Y. The longest form fixes Q and the slice D."""
    bins=defaultdict(set)
    for w in sorted(words):
        n=len(w)
        for m in range(1,n):
            if w[m:] not in words:continue
            q=w[:m]
            for j in range(m,n):
                for l in range(j+1,n+1):
                    y=w[l:]
                    if w[:j]+y not in words or w[m:j]+y not in words:continue
                    if w[:j]+y==w[m:]:continue
                    bins[q,w[j:l],y].add(w[m:j])
    return bins

def pairs(bases):
    # All factorizations into two (ordered) stems and two (ordered) tails.
    tails=defaultdict(list)
    for b in sorted(bases):
        for i in range(len(b)+1):tails[b[:i]].append(b[i:])
    index=defaultdict(list)
    for stem,values in sorted(tails.items()):
        for p in combinations(sorted(values),2):index[p].append(stem)
    for (u,v),rows in sorted(index.items()):
        for h,k in combinations(rows,2):
            if len({h+u,h+v,k+u,k+v})!=4:continue
            yield h,k,u,v

def render(s,table):
    return "".join(table[c] for c in s)

def common_prefix(a,b):
    n=0
    while n<min(len(a),len(b)) and a[n]==b[n]:n+=1
    return n

def grids(bins):
    """Enumerate ordered keys, keeping distinct decompositions of O."""
    for (q,d,y),blocks in sorted(bins.items()):
        if len(blocks)<4:continue
        for h,k,u,v in pairs(blocks):
            predicted={w for s,t in product((h,k),(u,v))for w in corners(q,s+t,d,y)}
            if len(predicted)!=16:continue
            for a,b in ((h,k),(k,h)):
                for e,f in ((u,v),(v,u)):
                    for m in range(common_prefix(a,b)+1):
                        yield dict(q=q,o=a[:m],k=a[m:],t=b[m:],e=e,E=f,d=d,y=y)

def screen(name,capacity,rev,extra):
    words={w[::-1]for w in capacity} if rev else set(capacity)
    bins=families(words)
    header=dict(collection=name,direction="reverse" if rev else "direct")
    ranked=sorted(bins.items(),key=lambda r:(-len(r[1]),r[0]))
    survivors=[];known=set();families_=set()
    many=[];signatures=set()
    for (q,d,y),bases in ranked:
        if len(bases)<4:break
        many.append(dict(**header,pre=q,addition=d,last=y,base_count=len(bases),
                        bases="|".join(sorted(bases))))
    def original(w):return w[::-1] if rev else w
    for key in grids(bins):
        m=tuple(key[z]for z in SIGNS)
        assert m not in signatures
        signatures.add(m)
        decoded=tuple(render(w,key)for w in LABELS)
        assert len(set(decoded))==16 and all(w in words for w in decoded)
        known.add(decoded)
        families_.add(tuple(sorted(decoded)))
        next_=tuple(render(w,key) for w in extra)
        candidates=decoded+next_
        hits=sum(w in words for w in next_)
        ok=int(hits==len(extra) and len(set(candidates))==len(candidates))
        stats=dict(**header,identity=fingerprint(key),**key,repeat=int(key["e"]*2==key["E"]),
              max_width=max(map(len,m)),silent=m.count(""),support=min(capacity[original(w)] for w in decoded),
              recognized=hits,probe_count=len(extra),size=len(set(candidates)),all_match=ok)
        survivors.append(stats)
    report=dict(**header,words=sum(capacity.values()),distinct=len(words),min_word=min(map(len,words)),
          max_word=max(map(len,words)),blocks=sum(map(len,bins.values())),families=len(bins),
          max_bases=len(ranked[0][1])if ranked else 0,at_least_four=len(many),keys=len(survivors),
          assignments=len(known),sets=len(families_),literal_ee=sum(t["repeat"]for t in survivors),
          best=max((x["recognized"]for x in survivors),default=None),n_probes=len(extra),
          survives=sum(x["all_match"] for x in survivors))
    return report,many,survivors

def run(out,root=HOME/"resultats"):
    readings,detail,distribution,extra=positions()
    ref,inventories=sources(root)
    summary=[];many=[];survivors=[]
    for name,capacity in sorted(inventories.items()):
        for rev in (False,True):
            info,top,cases=screen(name,capacity,rev,extra)
            summary.append(info);many.extend(top);survivors.extend(cases)
            print(info,flush=True)
    out=folder(out)
    save(out/"sources.csv",ref)
    save(out/"positions.csv",readings)
    save(out/"counts.csv",detail)
    save(out/"distribution.csv",distribution)
    save(out/"summary.csv",summary)
    save(out/"contexts.csv",many,"collection direction pre addition last base_count bases".split())
    save(out/"keys.csv",survivors,["collection","direction","identity",*SIGNS,
        "repeat","max_width","silent","support","recognized","probe_count","size","all_match"])
    dump(out/"probe.json",dict(labels=LABELS,additional=extra))
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
