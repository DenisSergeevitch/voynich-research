"""Transfer every exact solution of f75r.38 to two non-touching snippets at f75r.13."""
from __future__ import annotations
from itertools import chain,product
from collections import Counter,defaultdict
from pathlib import Path
import argparse,re
from study import HOME,EXTERNAL,EXTRA,read,save,dump,load_rows,folder,fingerprint
from material import blocks
from corpus import FNS,IVT,read_pin
from witnesses import parse,trace
from line_match import patterns,library
from print_audit import Raw,complete,core_choices
from placement import import_code,place
from image_sources import inputs

def snippets():
    lines=("f75r.13","f75r.38")
    notes=inputs()
    boxes,reg=place("f75r",notes["f75r"],import_code())
    record={"source":notes["f75r"],"calibration":reg}
    for loc in lines:
        raw={}
        for code,f in FNS.items():
            text=read_pin((EXTERNAL if code=="GC" else IVT)/f).decode("latin1")
            x=[(n,r) for n,r in enumerate(text.split("\n"),1)if r.startswith("<"+loc+",")]
            assert len(x)==1
            raw[code]=x[0]
        old={}
        for code in ("CD","FG"):
            data=parse(code);locs=trace(code,data)[0]
            d=data[loc]
            old[code]=dict(edition=d.raw,archive=locs[loc],eva=d.words)
        record[loc]=dict(raw=raw,historical=old,positions={str(j):r for (m,j),r in boxes.items()if m==loc})
    def line(n):
        return next(l for l in chain(*blocks(n)) if l.loc==lines[0])
    z,i,e,f,g=map(line,("ZL","IT","ZL-char","IT-char","GC"))
    assert z.breaks==i.breaks==(3,) and z.words==i.words and e.words==f.words
    assert len(g.words)==len(z.words)==8
    assert e.words==tuple(record[lines[0]]["historical"]["CD"]["eva"])
    assert e.words==tuple(record[lines[0]]["historical"]["FG"]["eva"])
    groups={"unit":z.words,"char":e.words,"gc":g.words}
    sides={k:("".join(v[:3]),"".join(v[3:]))for k,v in groups.items()}
    record["groups"]=groups
    return sides,record

def emit(word,key):
    return "".join(key[c] for c in word)

def anchors(s,key):
    p=0
    while p<len(s) and s[p] in key:p+=1
    q=len(s)
    while q>p and s[q-1] in key:q-=1
    return emit(s[:p],key),s[p:q],emit(s[q:],key)

def places(text,needle):
    if not needle:raise ValueError("Empty anchor")
    i=text.find(needle)
    while i>=0:
        yield i
        i=text.find(needle,i+1)

def fits(text,start,mid,suffix,key):
    # Enumerate mappings for still-uncovered symbols only. Never change a known value.
    def seek(i,at,slack):
        if i==len(mid):
            if text.startswith(suffix,at):yield at+len(suffix),dict(v)
            return
        c=mid[i]
        if c in v:
            if text.startswith(v[c],at):yield from seek(i+1,at+len(v[c]),slack)
            return
        for n in range(int(not slack),min(3,len(text)-at-len(suffix))+1):
            v[c]=text[at:at+n]
            yield from seek(i+1,at+n,slack-int(not n))
        v.pop(c,None)
    v=key.copy()
    slack=3-sum(not s for s in v.values())
    if slack>=0:yield from seek(0,start,slack)

def separate(u,v):
    return u[1]<=v[0] or v[1]<=u[0]

def left_fits(text,s,key,blocked):
    # Find the fully determined suffix, then work toward the start.
    before,mid,tail=anchors(s,key)
    assert tail and not before
    for i in places(text,tail):
        b=i+len(tail)
        if not all(separate((i,b),v) for v in blocked):continue
        rev={k:v[::-1] for k,v in key.items()}
        for length,v in fits(text[max(i-len(mid)*3,0):i][::-1],0,mid[::-1],"",rev):
            a=i-length
            if all(separate((a,b),t) for t in blocked):
                tr={k:x[::-1] for k,x in v.items()}
                assert emit(s,tr)==text[a:b]
                yield a,b,tr

def bounds(a,b,n,rev):
    return (n-b,n-a) if rev else (a,b)

def hcase(r):
    return dict(yy_offset=int(r["yy"]),**{k:int(r[k]) for k in ("x","y","w")})

def map_str(k):
    return ",".join(c+"="+v for c,v in sorted(k.items()))

def prove(cases,lib,pats,segments,raw):
    # Use the same orientation for both pieces. Gaps may be arbitrarily long.
    seen={};values=[];reused=[];third=[];external=[]
    texts=[[s for _,_,s in lib],[s[::-1] for _,_,s in lib]]
    def locations(rev,head):
        if (rev,head) not in seen:
            seen[rev,head]=[(i,a) for i,s in enumerate(texts[rev])for a in places(s,head)]
        return seen[rev,head]
    for row_id,r in enumerate(cases):
        name=r["case"]
        if not name.startswith("75-"):continue
        pat=pats[name];left,right=segments[name.split("-")[1]]
        idx=int(r["book"]);rev=int(r["reverse"]);s=texts[rev][idx]
        allkeys=list(complete(pat,s,hcase(r)))
        assert len(allkeys)==int(r["keys"])
        for rank,(a,b,key,nul,extra) in enumerate(allkeys):
            ref=f"{row_id+1}-{rank+1}"
            loc=bounds(a,b,len(s),rev)
            head,mid,tail=anchors(right,key)
            assert head and len(head)>=7  # the predicted suffix may legitimately be empty
            proof=dict(id=ref,case=name,book=idx,reverse=rev,first=loc[0],stop=loc[1],
                key=map_str(key),removed=nul,extra=extra,head=head,tail=tail,unknown=mid)
            one=set();different=set();right_ok=set();right_both=set();out=set();next_ok=set()
            for other,t in locations(rev,head):
                same=other==idx
                target=texts[rev][other]
                end=t+len(head)
                if same:
                    one.add(t)
                    if not separate((t,end),(a,b)):continue
                    different.add(t)
                for u,k in fits(target,end,mid,tail,key):
                    assert emit(right,k)==target[t:u] and emit(pat.line,k)==s[a:b]
                    if same and not separate((t,u),(a,b)):continue
                    x,y=bounds(t,u,len(target),rev)
                    detail=dict(id=ref,case=name,book=idx,reverse=rev,ref_start=loc[0],ref_end=loc[1],
                                other=other,right_start=x,right_end=y,key=map_str(k))
                    if not same:
                        out.add((other,t,u))
                        external.append(detail)
                        continue
                    startline,endline,digits,*_=raw[idx].trace(x,y)
                    n_orig=raw[idx].trace(*loc)[2]
                    right_ok.add((t,u))
                    if not digits and not n_orig:right_both.add((t,u))
                    reused.append(dict(**detail,right_line=startline,last_line=endline,
                                right_skipped_digits=digits,first_skipped_digits=n_orig))
                    for m,n,full in left_fits(s,left,k,[(a,b),(t,u)]):
                        start,endpos=bounds(m,n,len(s),rev)
                        next_ok.add((t,u,m,n))
                        assert emit(pat.line,full)==s[a:b] and emit(right,full)==s[t:u]
                        third.append(dict(**detail,l_start=start,l_end=endpos,full=map_str(full),
                                   left_skipped_digits=raw[idx].trace(start,endpos)[2]))
            proof.update(head_any=len(one),head_overlapping=len(one)-len(different),
              head_disjoint=len(different),disjoint_right=len(right_ok),both_no_digits=len(right_both),
              other_right=len(out),three_parts=len(next_ok))
            values.append(proof)
    return values,reused,external,third

def run(out,root=HOME/"resultats"):
    pats=patterns(root/"01-releves")
    lib=library()
    apart,register=snippets()
    raw={}
    cases=load_rows(root/"08-imprimes/full.csv")
    for idx in sorted(set(int(r["book"])for r in cases if r["case"].startswith("75-"))):
        raw[idx]=Raw(lib[idx][1],lib[idx][2])
    values,reused,external,third=prove(cases,lib,pats,apart,raw)
    counts=[]
    for name in pats:
        if not name.startswith("75-"):continue
        sel=[r for r in values if r["case"]==name]
        fields=("head_any","head_overlapping","head_disjoint","disjoint_right",
                "both_no_digits","other_right","three_parts")
        counts.append(dict(case=name,anchors=sum(r["case"]==name for r in cases),trials=len(sel),
          distinct_keys=len({r["key"] for r in sel}),predictions=len({r["head"]for r in sel}),
          **{k:sum(r[k]>0 for r in sel) for k in fields}))
    assert sum(r["trials"] for r in counts)==sum(int(r["keys"]) for r in cases if r["case"].startswith("75-"))
    out=folder(out)
    dump(out/"register.json",register)
    save(out/"summary.csv",counts)
    save(out/"solutions.csv",values)
    basic="id case book reverse ref_start ref_end other right_start right_end key".split()
    save(out/"right.csv",reused,basic+"right_line last_line right_skipped_digits first_skipped_digits".split())
    save(out/"other.csv",external,basic)
    save(out/"third.csv",third,basic+"l_start l_end full left_skipped_digits".split())
    core_choices.cache_clear()
    return counts

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    print(run(p.parse_args().out))
