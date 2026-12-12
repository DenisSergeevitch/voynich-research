"""Independent enumeration by pairs of reversed stems. Allow word and sign collisions."""
from __future__ import annotations
import argparse,csv,zipfile
from collections import defaultdict,Counter
from itertools import product,permutations,chain
from pathlib import Path
from study import HOME,EXTERNAL,digest,read,dump,folder,save,load_rows,fingerprint
from grid import SIGNS,LABELS,sources,render,printable,normaliser,VPL,books,flatten,recipes,out_of_domain

def blocks_in(dictionary):
    rows=defaultdict(set)
    for present in sorted(dictionary):
        for i in range(1,len(present)):
            q=present[:i]
            bare=present[i:]
            if bare not in dictionary:continue
            for a in range(1,len(bare)+1):
                y=bare[a:]
                for j in range(a):
                    s=bare[:j]
                    if s+y in dictionary and q+s+y in dictionary:
                        rows[q,bare[j:a],y].add(s)
    return rows

def cuts(a,b,hit):
    # A and B are O+K and O+T. Include all possible splits of the common O.
    for j in range(min(len(a),len(b))+1):
        if a[:j]!=b[:j]:break
        if hit and (not j or not a[j:] or not b[j:]):continue
        yield a[:j],a[j:],b[j:]

def prepare(blocks):
    # Index by suffix then stems, a different join order from grid.pairs.
    suffixes=defaultdict(set)
    for w in sorted(blocks):
        for j in range(len(w)+1):
            suffixes[w[j:]].add(w[:j])
    return suffixes

def active(rows):
    for (q,d,y),s in sorted(rows.items()):
        # Two active binary axes require at least three distinct combined strings.
        if len(s)<3:continue
        stems=defaultdict(list)
        for e,x in sorted(prepare(s).items()):
            for h,t in permutations(sorted(x),2):stems[h,t].append(e)
        for (a,b),ends in sorted(stems.items()):
            if len(ends)<2:continue
            for u,v in permutations(ends,2):
                for o,h,t in cuts(a,b,False):
                    yield dict(q=q,d=d,y=y,o=o,k=h,t=t,e=u,E=v)

def collapsed(rows):
    # Every symbol emits a non-empty string. At least one choice is neutralized.
    for (q,d,y),s in sorted(rows.items()):
        if not y:continue
        sides=defaultdict(list)
        for u,t in sorted(prepare(s).items()):
            if not u:continue
            valid=sorted(a for a in t if len(a)>=2)
            for a in valid:
                sides[a].append(u)
                for b in valid:
                    for o,k,w in cuts(a,b,True):
                        yield dict(q=q,d=d,y=y,o=o,k=k,t=w,e=u,E=u)
        for a,ends in sorted(sides.items()):
            for u,v in permutations(ends,2):
                for o,k,w in cuts(a,a,True):
                    yield dict(q=q,d=d,y=y,o=o,k=k,t=w,e=u,E=v)

def interior_cases(old,capacity,rev,extra,header):
    dictionary={x[::-1]for x in capacity} if rev else set(capacity)
    groups=blocks_in(dictionary)
    summaries=[];detail=[];acc=defaultdict(Counter)
    signatures=set();bycount=Counter()
    for k in chain(active(groups),collapsed(groups)):
        axis=("both" if k["k"]==k["t"] and k["e"]==k["E"] else
                "same_bar" if k["k"]==k["t"] else "same_loop" if k["e"]==k["E"] else "four")
        issued=[render(w,k) for w in LABELS]
        if not all(x in dictionary for x in issued):raise ArithmeticError("Not in source")
        size=len(set(issued))
        silent="".join(c for c in SIGNS if not k[c])
        if axis!="four":assert not silent
        if size==16:
            sig=fingerprint(k)
            if sig in signatures:raise ValueError("Duplicate")
            signatures.add(sig)
        forecast=[render(w,k)for w in extra]
        freq=sum(w in dictionary for w in forecast)
        many=len(set([*issued,*forecast]))
        for kind in (["any-active"] if axis=="four"else [])+(["original"] if size==16 else [])+(
                     [axis] if not silent else []):
            m=acc[kind];m["keys"]+=1
            m["literal"]+=int(k["e"]*2==k["E"])
            m["max_hits"]=max(m["max_hits"],freq)
            m["with_y"]+=int(bool(k["y"]))
            m["with_no_empty"]+=int(not silent)
            if freq!=len(extra):continue
            m["matched"]+=1
            m["max_unique"]=max(m["max_unique"],many)
            m["all_distinct"]+=int(many==16+len(extra))
            m["with_y_match"]+=int(bool(k["y"]))
            m["no_empty_match"]+=int(not silent)
            m["literal_match"]+=int(k["e"]*2==k["E"])
            if k["y"]:m["max_with_y"]=max(m["max_with_y"],many)
            bycount[kind,silent,many]+=1
        if freq==len(extra) and not silent:
            detail.append(dict(**header,axis=axis,key=fingerprint(k),**k,unique_grid=size,unique_all=many))
    if signatures!=old:
        raise ArithmeticError(("Signatures of 16 distinct forms",len(signatures-old),len(old-signatures)))
    for kind in ["original","any-active","four","same_bar","same_loop","both"]:
        m=acc[kind]
        summaries.append(dict(**header,criterion=kind,**{t:m[t]for t in
          ("keys","with_y","with_no_empty","literal","max_hits","matched","with_y_match","no_empty_match",
           "literal_match","all_distinct","max_unique","max_with_y")}))
    return summaries,[dict(**header,criterion=k,silent=q,unique=n,keys=m)
                 for (k,q,n),m in sorted(bycount.items())],detail

def run(out,root=HOME/"resultats"):
    source=root/"19-seize-formes"
    extra=read(source/"probe.json")["additional"]
    given=defaultdict(set)
    with (source/"keys.csv").open() as h:
        for row in csv.DictReader(h):
            given[row["collection"],row["direction"]].add(row["identity"])
    _,inventory=sources(root)
    summary=[];buckets=[];survivors=[]
    for name,words in sorted(inventory.items()):
        for rev in (False,True):
            direction="reverse" if rev else "direct"
            a,b,c=interior_cases(given[name,direction],words,rev,extra,dict(collection=name,direction=direction))
            print(name,direction,[r["keys"]for r in a],[r["matched"]for r in a],flush=True)
            summary+=a;buckets+=b;survivors+=c
    out=folder(out)
    save(out/"summary.csv",summary)
    save(out/"omissions.csv",buckets)
    save(out/"unabridged.csv",survivors,["collection","direction","axis","key",*SIGNS,"unique_grid","unique_all"])
    dump(out/"agreement.json",dict(identity=True,keys=sum(len(v) for v in given.values())))
    return summary

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
