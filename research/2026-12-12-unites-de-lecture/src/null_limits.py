"""Conditional minimum obstructions and sensitivity to an added spelling."""
from __future__ import annotations
from collections import Counter,defaultdict
from itertools import chain
from pathlib import Path
import argparse
from study import HOME,save,dump,folder,load_rows,fingerprint
from panel7 import key,info,ALPH,read_pool
from remainders import visible,select
from twelve import ALPHA,CASES
from strong import all_b
from siena import books,block,IDS
from inventories import prepare
from proofs import shortest,bits,smallest_clauses
from oval_rule import terms,Index
from corpus import printable

EIGHT=ALPH+"E"

def decode(s,alph):
    return dict(zip(alph,[v.replace("-","")for v in s.split(".")],strict=True))

def mapping(root,src,sc,alpha):
    path="44-douze/tables.csv" if alpha==ALPHA else "43-residus/keys.csv"
    field="table"if alpha==ALPHA else "example"
    out=[]
    for r in load_rows(root/path):
        if r["inventory"]!=src or r["scope"]!=sc:continue
        t=decode(r[field],alpha)if alpha==ALPHA else key(r[field])
        out.append((int(r["reverse"]),t))
    return out

def eight(root,src,idx,pool):
    out=defaultdict(list)
    valid={(r["scope"],int(r["reverse"]),int(r["id"])):r for r in load_rows(root/"43-residus/extensions.csv")
         if r["inventory"]==src and r["unit"]=="E"}
    for rev in (0,1):
        ix=Index(w[::-1]if rev else w for w in pool)
        cache={}
        for sc in CASES:
            ws=[w for w in select(idx,sc,set(EIGHT)) if "E"in w]
            keys=[r for r in load_rows(root/"43-residus/keys.csv")
                   if r["inventory"]==src and r["scope"]==sc and int(r["reverse"])==rev]
            for r in keys:
                t=key(r["example"])
                h=tuple(sorted({terms(w,t,"E")for w in ws},key=lambda x:(-sum(map(len,x)),x)))
                if h not in cache:cache[h]=tuple(sorted(ix.intersect(h)))
                values=cache[h]
                reg=valid[sc,rev,int(r["id"])]
                assert len(values)==int(reg["n"])
                if len(values)<=25:assert visible(values)==reg["short"]
                out[sc].extend((rev,t|{"E":v})for v in values)
        del ix
    return out

def strength(root):
    ix=defaultdict(list)
    for r in load_rows(root/"31-reperes/positions.csv"):
        c=int(r["CD"]==r["eva"]);f=int(r["FG"]==r["eva"])
        surrounded=bool(int(r["left_inside"])and int(r["right_inside"]))
        ix[r["units"]].append((c+f,int(surrounded),int(r["block"])>=3,r))
    flags={}
    for w,t in ix.items():
        flags[w]=dict(old=any(c for c,s,b,r in t),both=any(c==2 for c,s,b,r in t),
           strong=any(c and s and b for c,s,b,r in t),inside=any(s and b for c,s,b,r in t),
           chosen=max(t,key=lambda z:(z[0]>0,z[1],z[0],z[2]))[3])
    return flags

def lower_bound(ws,alpha):
    # No spelling can be shorter than the number of nonempty signs that occur.
    digits={u:1<<j for j,u in enumerate(alpha)}
    aligns=[sum(digits[z]for z in set(w))for w in ws]
    tests=smallest_clauses(aligns)
    best=len(max(ws,key=len))+1;ways=[];counts=Counter()
    for m in range(1,1<<len(alpha)):
        if not all(m&b for b in tests):continue
        u="".join(alpha[j]for j in bits(m))
        t={z:int(z in u)for z in alpha}
        cnt=Counter(sum(t[z]for z in w)for w in ws)
        hi=max(cnt)
        assert 0 not in cnt
        counts[hi]+=1
        if hi<best:best=hi;ways=[]
        if hi==best:ways.append((u,dict(cnt)))
    return dict(allowed=sum(counts.values()),minimum=best,maximum=max(counts),
            histogram=dict(counts),witnesses=ways)

def conflicts(rows,base,target,idx,hints,tag):
    names=sorted(set(target)-set(base))
    def classify(v):
        q=shortest(v)
        return [tuple(names[i]for i in bits(j)) for j in q]
    masks=[sum(1<<j for j,w in enumerate(names)if w in lost)for id_,lost in rows]
    n=masks.count(0)
    answers=[];records=[];elimination=[]
    if not n:
        answers=classify(masks)
        assert answers
        def rank(t):
            return (sum(not hints[w]["both"]for w in t),sum(not hints[w]["strong"]for w in t),
                    sum(not hints[w]["old"]for w in t),sum(not hints[w]["inside"]for w in t),
                    -sum(len(idx[w])for w in t),t)
        for i,ws in enumerate(sorted(answers,key=rank)):
            records.append(dict(**tag,example=i+1,extra=len(ws),units=" ".join(ws),
                    eva=" ".join(printable(w,"ZL")for w in ws),
                    both=sum(hints[w]["both"]for w in ws),strong=sum(hints[w]["strong"]for w in ws)))
            if i:continue
            remain=rows
            for w in ws:
                before=len(remain)
                remain=[a for a in remain if w not in a[1]]
                vals={ix:lost[w] for ix,lost in rows if set(ws)&set(lost)=={w}}
                assert vals
                sel=hints[w]["chosen"]
                elimination.append(dict(**tag,units=w,eva=sel["eva"],locus=sel["locus"],slot=sel["slot"],
                   cd=sel["CD"],fg=sel["FG"],interior=hints[w]["inside"],before=before,after=len(remain),
                   only_drop=len(vals),first_id=min(vals),failed=vals[min(vals)],count=len(idx[w])))
            assert not remain
    return dict(**tag,required=len(base),available=len(names),start=len(rows),satisfy=n,
            min_added=len(answers[0])if answers else "",cores=len(answers),
            example=records[0]["units"]if records else ""),records,elimination

def assess(src,pool,idx,hints,alpha,sc,choices):
    fields=defaultdict(list)
    base=select(idx,sc,set(alpha))
    all_words=select(idx,"any1"if sc=="any2"else "multi1",set(alpha))
    head=dict(inventory=src,alphabet=alpha,scope=sc)
    rows=[];outputs=defaultdict(list)
    used=set()
    for i,(rev,t)in enumerate(choices,1):
        encoded=visible(t.values())
        assert (rev,encoded)not in used
        used.add((rev,encoded))
        assigned={w:info(w,t,rev)for w in all_words}
        assert all(assigned[w]in pool for w in base)
        cnt=Counter()
        for w in base:
            cnt[assigned[w]]+=len(idx[w])
            outputs[w].append(assigned[w])
        lost={w:v for w,v in assigned.items()if v not in pool}
        val=set(lost.values())
        rows.append((i,lost))
        fields["diagnoses"].append(dict(**head,id=i,reverse=rev,table=encoded,
             letters="".join(sorted(set("".join(t.values())))),nulls="".join(u for u,v in t.items()if not v),
             distinct=len(cnt),n=sum(cnt.values()),modal=cnt.most_common(1)[0][0],peak=max(cnt.values()),
             hit_five=int("iiiii"in cnt),hit_four=int("iiii"in cnt),additional=len(lost),
             missing_positions=sum(len(idx[w])for w in lost),additional_words=len(val-{""}),empty=sum(not s for s in lost.values()),
             needs=" ".join(sorted(val)),bad=" ".join(lost),digest=fingerprint(assigned)))
    assert len(rows)
    groups=defaultdict(list)
    for w,v in outputs.items():groups[tuple(v)].append(w)
    for g in groups.values():
        if len(g)>1:fields["collisions"].append(dict(**head,members=len(g),mass=sum(len(idx[w])for w in g),
                   forms=" ".join(g),eva=" ".join(printable(w,"ZL")for w in g)))
    for u in alpha:
        values=Counter(info(u,t,rev)for rev,t in choices)
        fields["assignments"].extend(dict(**head,unit=u,reading=v,occurrences=n)for v,n in sorted(values.items()))
    for mode in ("all","old","both","strong","inside","repeated"):
        target=base+[w for w in all_words if w not in base and
           (mode=="all"or (len(idx[w])>=2 if mode=="repeated"else hints[w][mode]))]
        row,ans,example=conflicts(rows,base,target,idx,hints,head|dict(quality=mode))
        fields["cores"].extend(ans);fields["examples"].extend(example)
        fields["targets"].append(row)
    candidates=fields["diagnoses"]
    possible=[r for r in candidates if not r["empty"]]
    def fewest(key,rows=candidates):
        return min((r[key]for r in rows),default="")
    changed={w for w in base if "e"in w and w.replace("e","")in base}
    eq=[w for w in changed if outputs[w]==outputs[w.replace("e","")]]
    fields["summary"].append(dict(**head,types=len(base),positions=sum(len(idx[w])for w in base),
          all_types=len(all_words),all_positions=sum(len(idx[w])for w in all_words),keys=len(choices),
          max_distinct=max(r["distinct"]for r in candidates),least_peak=fewest("peak"),
          classes=len(groups),forced_pairs=sum(len(g)*(len(g)-1)//2 for g in groups.values()),
          e_pairs=len(eq),e_positions=sum(len(idx[w])for w in eq),
          e_single=sum(len(idx[w])for w in base if "e"in w),
          least_types=fewest("additional"),least_positions=fewest("missing_positions"),
          no_empty=len(possible),least_words=fewest("additional_words",possible),
          least_words_types=fewest("additional",possible),
          plus_six=sum(not r["empty"] and set(r["needs"].split())<={"iiiiii"}for r in candidates)))
    print(fields["summary"][0],flush=True)
    return fields

def run(tmp,out,root=HOME/"resultats",shared=None):
    old=read_pool(shared or prepare(tmp,root),root)
    larger=old|block(books(),IDS)
    idx=all_b();hints=strength(root)
    data=defaultdict(list);agreement={};bounds={}
    for alpha in (ALPH,EIGHT,ALPHA):
        for sc in ("sheet","multi2","multi1","any1"):
            names=select(idx,sc,set(alpha))
            bounds[alpha+"_"+sc]=lower_bound(names,alpha)
    cubes={}
    choices={}
    for src,pool in (("old",old),("new",larger)):
        cubes[src]=sorted(x for x in pool if x*3 in pool)
        assert all(("i"*n in pool)==(n<=5)for n in range(1,11))
        extended=eight(root,src,idx,pool)
        for alpha in (ALPH,EIGHT,ALPHA):
            for sc in CASES:
                tables=extended[sc]if alpha==EIGHT else mapping(root,src,sc,alpha)
                if src=="old":choices[alpha,sc]=tables
                else:
                    agreement[alpha+"_"+sc]=choices[alpha,sc]==tables
                    assert agreement[alpha+"_"+sc]
                rows=assess(src,pool,idx,hints,alpha,sc,tables)
                for k,v in rows.items():data[k].extend(v)
    folder(out)
    for k,v in data.items():save(out/(k+".csv"),v)
    dump(out/"bounds.json",dict(cubes=cubes,same_choices=agreement,bounds=bounds))
    return data["summary"]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--lexicon",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,shared=a.lexicon)
