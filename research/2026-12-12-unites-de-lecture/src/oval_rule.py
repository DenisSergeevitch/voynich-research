"""A single local exception, followed by exact out-of-panel constraints."""
from __future__ import annotations
import argparse,subprocess,shutil
from pathlib import Path
from bisect import bisect_left
from collections import Counter,defaultdict
from itertools import chain,combinations
from study import HOME,compile_cpp,read,save,load_rows,folder,dump,fingerprint
from grid import SIGNS,render
from inventories import prepare,series
from proofs import bits,shortest
from sequences import windows,sources
from material import blocks
from corpus import printable

def special(w):
    return w.replace("eod","e@d").replace("Eod","E@d")

def terms(w,k,variable):
    return tuple(render(q,k)for q in w.split(variable))

def expands(t,v):
    return v.join(t)

class Index:
    def __init__(self,words):
        self.forward=sorted(words)
        self.backward=sorted(s[::-1]for s in self.forward)
        self.pool=set(self.forward)
    def domain(self,t):
        assert len(t)>1
        if t==("",""):return None
        p,z=t[0],t[-1]
        def span(arr,v):return bisect_left(arr,v),bisect_left(arr,v+"{")
        i,j=span(self.forward,p)
        l,r=span(self.backward,z[::-1])
        reverse=r-l<j-i
        if reverse:i,j=l,r
        known=sum(map(len,t))
        out=set()
        for h in range(i,j):
            s=self.backward[h][::-1] if reverse else self.forward[h]
            n=len(s)-known
            if n<0 or n%(len(t)-1):continue
            v=s[len(p):len(p)+n//(len(t)-1)]
            if v.join(t)==s:out.add(v)
        return out
    def intersect(self,templates):
        # A bare sign admits every one-word form but cannot be empty.
        bare=False;valid=None
        for t in templates:
            if t==("",""):bare=True;continue
            if valid is None:valid=self.domain(t)
            else:valid={u for u in valid if u.join(t)in self.pool}
            if not valid:return set()
        if valid is None:
            if not bare:raise ValueError("No condition")
            return self.pool.copy()
        return valid & self.pool if bare else valid
    def solve(self,query):
        keys=list(query)
        domains={w:self.domain(t)for w,t in query.items()}
        counts={w:(len(self.pool)if d is None else len(d))for w,d in domains.items()}
        at=sorted(keys,key=lambda w:counts[w])
        valid=self.intersect([query[w]for w in at])
        if valid:return counts,valid,[]
        # Check singleton and pair obstructions first. If necessary, at each
        # size enumerate subsets; all tried sets contain a nontrivial type.
        def compatible(group):
            cand=None;bare=False
            for w in sorted(group,key=lambda w:counts[w]):
                d=domains[w]
                if d is None:bare=True;continue
                if cand is None:cand=d
                else:cand=cand&d
                if not cand:return False
            return cand is None or (any(v in self.pool for v in cand)if bare else bool(cand))
        for n in range(1,len(at)+1):
            miss=[g for g in combinations(keys,n) if not compatible(g)]
            if miss:return counts,valid,miss
        raise ArithmeticError("Unsatisfied system without obstruction")

def alternatives(file,root,idx,way):
    panel,_,_=series(root)
    bad={w for w in panel if "@" in special(w)}
    assert len(bad)==5
    found=set();out=[]
    for r in load_rows(file):
        if int(r["reverse"])!=way:continue
        key=dict(zip(SIGNS,r["example"].split("."),strict=True))
        assert {w for w in panel if render(w,key)not in idx.pool}=={panel[j]for j in bits(int(r["failed"]))}
        assert not any(render(w,key)not in idx.pool for w in set(panel)-bad)
        # Start with the longest fixed prefix to keep the first lookup small.
        q={w:terms(special(w),key,"@")for w in sorted(bad,key=lambda w:(-len(w),w))}
        valid=idx.intersect(q.values())
        h=fingerprint(key)
        assert h not in found;found.add(h)
        for o in sorted(valid):
            table={**key,"@":o}
            assert all(render(special(w),table)in idx.pool for w in panel)
            out.append(dict(reverse=way,base=h,key=fingerprint([way,table]),**table,
                            different=int(key["k"]!=key["t"]and key["e"]!=key["E"]),
                            zero=int(o==""),roman=int(set("".join(table.values()))<=set("iuxlcdm"))))
    return found,out

def unrelated():
    it={l.loc:l for l in chain(*blocks("IT"))}
    pos=[];outside=[]
    for part,arr in zip(("fit","test"),blocks("ZL"),strict=True):
        for l in arr:
            v=it.get(l.loc)
            if not v or l.group!="B"or l.breaks!=v.breaks or len(l.words)!=len(v.words):continue
            for j,(a,b)in enumerate(zip(l.words,v.words,strict=True),1):
                if a and a==b and (novel:=set(a)-set(SIGNS)):
                    row=dict(locus=l.loc,slot=j,page=l.page,sheet=l.sheet,hand=l.hand,section=l.section,
                             part=part,units=a,eva=printable(a,"ZL"),novel="".join(sorted(novel)))
                    if len(novel)==1:pos.append(row)
                    else:outside.append(row)
    return pos,outside

def other_signs(pos):
    by=defaultdict(list);counts=defaultdict(dict)
    for r in pos:by[r["units"]].append(r)
    for w,rs in sorted(by.items()):
        if len(rs)>=5 and len({r["part"]for r in rs})==2:
            counts[rs[0]["novel"]][w]=(len(rs),len({r["sheet"]for r in rs}))
    return dict(counts)

def diagnose(index,table,rows):
    totals=[];records=[];conflicts=[];extensions={}
    for u,words in sorted(rows.items()):
        q={w:terms(special(w),table,u)for w in words}
        sizes,valid,fail=index.solve(q)
        rank=lambda a:(-min(words[w][0] for w in a),-min(words[w][1]for w in a),-sum(words[w][0]for w in a),a)
        order=sorted(fail,key=rank)
        head=dict(key=table["key"],different=table["different"],reverse=table["reverse"],added=u,eva=printable(u,"ZL"))
        totals.append(dict(**head,forms=len(words),positions=sum(n for n,s in words.values()),
                     values=len(valid),includes_zero=int(""in valid),min_size=len(order[0])if fail else 0,
                     min_count=len(order),first=" ".join(order[0])if fail else "",rejected=sum(s==0 for s in sizes.values())))
        for w,c in sizes.items():
            records.append(dict(**head,units=w,frequency=words[w][0],sheets=words[w][1],
                    domains=c,pieces="|".join(q[w]),zero=int("".join(q[w])in index.pool)))
        for i,o in enumerate(order,1):
            conflicts.append(dict(**head,rank=i,conflict=" ".join(o)))
        if valid:extensions[u]=sorted(valid)
    return totals,records,conflicts,extensions

def fixed(tab,w):
    s=render(special(w),tab)
    return s[::-1] if tab["reverse"] else s

def check_all(tables,root):
    eligible=load_rows(root/"19-seize-formes/counts.csv")
    panel,_,_=series(root)
    allw={r["units"]:r for r in eligible}
    snippets=windows(root,allw)
    before=set(panel)
    probes=set(allw)-before
    def paired(w):return min(int(allw[w]["fit"]),int(allw[w]["test"]))>0
    assert len(probes)==117 and sum(map(paired,probes))==25
    query={};complete=set();translations={}
    for tab in tables:
        name=tab["key"]
        terms={w:fixed(tab,w)for w in allw}
        translations[name]=terms
        for r in snippets:
            p=r["pattern"]
            seq=tuple(terms[w]for w in p.split("."))
            query[name,p]=seq[::-1] if tab["reverse"] else seq
        complete.update(terms.values())
    cat,locs,indices,news=sources(root,set(query.values()),complete)
    lookup=lambda s,layer:sum(news[s,layer].values())
    output=[];tall=[];matches=[];contexts=[]
    for tab in tables:
        header=dict(key=tab["key"],reverse=tab["reverse"],different=tab["different"],zero=tab["zero"])
        id=tab["key"];terms=translations[id]
        def count(w):return int(allw[w]["fit"])+int(allw[w]["test"])
        ok={};flows=Counter(r["word"] for r in indices if r["method"]=="original")
        for w,r in sorted(allw.items()):
            s=terms[w]
            evidence={lg+"_"+layer:news[s,layer][lg]for lg in ("latin","italien")
                    for layer in ("original","split","UD","UniMorph")}
            ok[w]=any(evidence.values())
            output.append(dict(**header,units=w,eva=r["eva"],n=count(w),panel=int(w in before),
                   both=int(paired(w)),exception=int("@"in special(w)),word=s,found=int(ok[w]),
                   original_streams=flows[s],**evidence))
        assert all(ok[w]for w in before)
        for label,words in (("45",before),("117",probes),("25",{w for w in probes if paired(w)}),
                         ("oval",{w for w in probes if "@"in special(w)})):
            tall.append(dict(**header,scope=label,n=len(words),match=sum(ok[w]for w in words),
                 distinct=len({terms[w] for w in words}),occurrences=sum(map(count,words)),
                 retained=sum(count(w)for w in words if ok[w]),
                 original=sum(lookup(terms[w],"original")>0 for w in words),
                 continuous=sum(any(lookup(terms[w],a)>0 for a in cat)for w in words),
                 latin=sum(any(news[terms[w],a]["latin"]for a in (*cat,"UniMorph"))for w in words),
                 italian=sum(any(news[terms[w],a]["italien"]for a in (*cat,"UniMorph"))for w in words)))
        for n in (2,3,4,5):
            for scope in ("45","with_other"):
                hits=[r for r in snippets if r["n"]==n and (scope=="45")==set(r["pattern"].split(".")).issubset(before)]
                seq=[query[id,r["pattern"]]for r in hits]
                matched=[s for s in seq if any(d[s]for d in cat.values())]
                matches.append(dict(**header,scope=scope,n=n,count=len(seq),types=len(set(seq)),hits=len(matched),
                        distinct_hits=len(set(matched)),original=sum(cat["original"][s]>0 for s in seq)))
                for r,s in zip(hits,seq,strict=True):
                    if s in matched:
                        ev=next(k for k in cat if cat[k][s])
                        src,start=locs[ev][s]
                        contexts.append(dict(**header,scope=scope,**r,outputs=" ".join(s),edition=ev,
                                             source=src,offset=start,frequency=cat[ev][s]))
    return output,tall,matches,contexts,indices,snippets

def analyse(tmp,out,root):
    assert (tmp/"two-raw.csv").read_bytes()==(root/"25-ecarts/profiles.csv").read_bytes()
    assert (tmp/"two-pass.csv").read_bytes()==(root/"25-ecarts/pass.csv").read_bytes()
    with open(tmp/"lexicon.txt")as f:
        for _ in range(48):next(f)
        pool=set(f.read().splitlines())
    assert fingerprint(sorted(pool))==load_rows(root/"22-flexions/inventory.csv")[-1]["sha256"]
    pos,outside=unrelated()
    rows=other_signs(pos)
    checks=[];tests=[];conflicts=[];alltabs=[];ext={};total=0
    for rev in (0,1):
        ix=Index((v[::-1]if rev else v)for v in pool)
        found,tabs=alternatives(tmp/"frags.csv",root,ix,rev)
        print("direction",rev,"on 40",len(found),"on 45",len(tabs),flush=True)
        alltabs.extend(tabs);total+=len(found)
        for t in tabs:
            a,b,c,d=diagnose(ix,t,rows)
            checks+=a;tests+=b;conflicts+=c
            ext[t["key"]]=d
            if set(d)==set(rows):raise RuntimeError("A full surviving extension requires a joint check")
        del ix
    assert total==28
    forms,report,matches,examples,refs,seq=check_all(alltabs,root)
    out=folder(out)
    shutil.copyfile(tmp/"frags.csv",out/"base.csv")
    save(out/"keys.csv",alltabs);save(out/"predictions.csv",forms)
    save(out/"summary.csv",report);save(out/"cooccurrences.csv",matches)
    if examples:save(out/"alignments.csv",examples)
    save(out/"references.csv",refs);save(out/"windows.csv",seq)
    save(out/"additional.csv",checks);save(out/"constraints.csv",tests)
    save(out/"conflicts.csv",conflicts)
    save(out/"locations.csv",[r for r in pos if r["novel"]in rows and r["units"]in rows[r["novel"]]])
    dump(out/"extend.json",ext)
    dump(out/"inventory.json",dict(groups=rows,candidates=len(pos),multiple_outside=len(outside)))
    return report

def run(tmp,out,root=HOME/"resultats",shared=None):
    if shared is None:
        path=prepare(tmp,root)
        mask=sum(1<<j for j,w in enumerate(series(root)[0])if "@" in special(w))
        exe=compile_cpp("near",tmp)
        subprocess.run([exe,path,tmp/"two-raw.csv",tmp/"two-pass.csv",str(mask),tmp/"frags.csv"],check=True)
    else:
        for orig,name in (("raw.csv","two-raw.csv"),("pass.csv","two-pass.csv"),("frags.csv","frags.csv"),("lexicon.txt","lexicon.txt")):
            shutil.copyfile(shared/orig,tmp/name)
    return analyse(tmp,out,root)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out)
