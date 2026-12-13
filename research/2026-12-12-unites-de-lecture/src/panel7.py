"""Certificate for exact fixed nonempty readings in the seven-unit B panel."""
from __future__ import annotations
import argparse,shutil,subprocess
from itertools import chain
from pathlib import Path
from collections import Counter,defaultdict
from study import HOME,fingerprint,folder,dump,save,load_rows,compile_cpp
from grid import render
from inventories import prepare
from proofs import shortest,smallest_clauses,bits
from pages_b import SIX,NINE
from strong import all_b
from corpus import printable
from oval_rule import Index,terms

ALPH="qokCedy"
FIX="qokCedy"
CORNERS="qokCdy Cedy Cdy".split()
REST=("dy qokedy Cey qoky qokey Ceody Ceky okedy oky Cody Cy qokCey "
      "ykedy okCey okCedy kCedy okey kedy Ceo dCedy kCdy ody okeody qokCy").split()
TEST=CORNERS+REST
ALL=(1<<27)-1
CORE=ALL-7
INNER=sum(1<<i for i,w in enumerate(TEST)if "od"not in w and not w.startswith("y"))
EXTRA6="keody qokeody qo o y".split()

def key(s,letters=ALPH):
    z=s.split(".")
    assert len(z)==8 and all(v=="-"for v in z[len(letters):])
    return {u:v.replace("-","")for u,v in zip(letters,z)}

def code(ws):return sum(1<<TEST.index(w)for w in ws)
def words(m):return [TEST[j]for j in bits(m)]
def info(s,k,rev):return render(s,k)[::-1]if rev else render(s,k)

def read_pool(path,root):
    d=path.read_text().splitlines()
    assert int(d[47])==len(d[48:]) and len(d[48:])==len(set(d[48:]))
    assert fingerprint(d[48:])==load_rows(root/"22-flexions/inventory.csv")[-1]["sha256"]
    return set(d[48:])

def check_cuts(path,lex):
    # In this part only, qokCedy and three other corners are compulsory.
    result=Counter();sample={}
    for r in load_rows(path):
        rev=int(r["reverse"]);k=key(r["example"]);hits=int(r["hit"])
        assert all(k.values()) and all(info(w,k,rev)in lex for w in CORNERS+[FIX])
        assert hits==sum(1<<i for i,w in enumerate(REST+["y"]) if info(w,k,rev)in lex)
        mask=CORE&~(hits<<3)
        result[rev,mask]+=int(r["n"])
        sample[rev,mask]=r["example"]
    return result,sample

def cuts_1(masks):
    selected=set()
    for a in (ALL,INNER):
        q=shortest([t&a for t in masks])
        for m in q:
            for i in range(8):selected.add(m|i)
    return sorted(selected)

def cuts_2(masks):
    reduced=smallest_clauses(masks)
    return sorted({m for a in (ALL,INNER)for m in shortest([s&a for s in reduced])})

def check_extras(path,lex,hist,samples,nulls=False):
    rows=load_rows(path)
    for r in rows:
        rev=int(r["reverse"]);n=int(r["n"]);k=key(r["example"])
        m=int(r["mask"]);z=int(r["null"])
        assert n>0 and (nulls==(z>=0))
        assert [j for j,t in enumerate(ALPH)if not k[t]]==([z]if nulls else [])
        assert info(FIX,k,rev)in lex
        assert m==sum(1<<j for j,w in enumerate(TEST)if info(w,k,rev)not in lex)
        # The same key can appear in multiple independent checks. Keep only
        # one witness per fail vector; frequencies must not be added here.
        if not nulls:
            hist.add(m);samples[rev,m]=r["example"]
    return rows

def survey(masks,scope):
    good=smallest_clauses(m&scope for m in masks)
    return shortest(good)

def subset_summary(name,masks,first,second,shots,idx):
    # Success at a lower bound needs *both* a cover of known counterexamples
    # and an exhaustive verification of that particular candidate.
    result=[];cert=[]
    for domain,allowed in (("any",ALL),("internal",INNER)):
        for restrict in (False,True):
            a=[m for m in masks if not restrict or not m&7]
            least=survey(a,allowed)
            for rank,m in enumerate(least,1):
                if restrict:m|=7
                exists=m in first or m in second or restrict
                places=[FIX]+words(m)
                h=dict(step=name,domain=domain,require_corners=int(restrict),candidates=len(least),
                      rank=rank,tests=m,size=len(places),all_splits_checked=int(exists),
                      min_occurrences=min(len(idx[w])for w in places),positions=sum(len(idx[w])for w in places),
                      types=" ".join(places))
                result.append(h)
                if exists and not restrict:
                    for bit in bits(m):
                        possible=[(way,y,ex)for (way,y),ex in shots.items() if y&m==1<<bit]
                        assert possible
                        rev,miss,witness=min(possible,key=lambda t:(t[1].bit_count(),t))
                        cert.append(dict(step=name,domain=domain,tests=m,relax=TEST[bit],
                                         reverse=rev,example=witness,mask=miss))
    return result,cert

def inspect_opts(rev,ix,k,idx,base):
    rows=[]
    for u in "lEtS":
        for t in (25,18,10):
            groups=[w for w in sorted(idx)if len(idx[w])>=t and len(w)>1 and set(w)-set(k)=={u}]
            ts=[terms(w,k,u)for w in groups]
            vals=ix.intersect(ts)
            rows.append(dict(**base,reverse=rev,unit=u,threshold=t,groups=len(groups),positions=sum(len(idx[w])for w in groups),
                         nonempty=len(vals-{""}),null=int(""in vals),first=min(vals-{""},default=""),
                         candidates=" ".join(sorted(vals-{""}))if len(vals)<=40 else ""))
    return rows

def run_analysis(tmp,root,out,pool):
    idx=all_b()
    assert {w for w in idx if set(w)<=set(ALPH)and len(w)>1 and len(idx[w])>=10}==set(TEST+[FIX])
    assert {w for w in idx if set(w)<=set("qokedy") and len(idx[w])>=5}==set(EXTRA6)|{w for w in TEST if "C"not in w}
    total_count,samples=check_cuts(tmp/"scutsb.csv",pool)
    masks={m for _,m in total_count}
    step1=cuts_1(masks)
    first,cert1=subset_summary("fixed_corners",masks,[],[],samples,idx)
    larger=check_extras(tmp/"confirm.csv",pool,masks,samples)
    step2=cuts_2(masks)
    other=check_extras(tmp/"filter.csv",pool,masks,samples)
    final,cert2=subset_summary("any_with_anchor",masks,step1,step2,samples,idx)
    assert all(s in step1 or s in step2 for s in (code(SIX[1:]),code(NINE[1:])))
    assert all(all(y&s for y in masks)for s in (code(SIX[1:]),code(NINE[1:])))
    assert list(map(int,(tmp/"target.lst").read_text().splitlines()))==step1
    assert list(map(int,(tmp/"bound.lst").read_text().splitlines()))==step2
    for r in larger:
        assert int(r["mask"]).bit_count()<=3 or any(not int(r["mask"])&m for m in step1)
    for r in other:assert any(not int(r["mask"])&m for m in step2)
    zero=check_extras(tmp/"one-null.csv",pool,masks,samples,True)
    assert all(int(r["mask"]).bit_count()<=1 for r in zero)
    five=load_rows(tmp/"five.csv")
    relaxed=set()
    for r in five:
        k=key(r["values"]);rev=int(r["reverse"])
        m=code(w for w in TEST if info(w,k,rev)not in pool)
        assert all(k.values())and not m&code(SIX[1:])and int(r["anchor"])==int(info(FIX,k,rev)in pool)==0
        assert (rev,r["values"])not in relaxed
        relaxed.add((rev,r["values"]))
        masks.add(m)
    # Every failure vector used here is a real table, whether or not it
    # meets FIX. Thus this lower bound applies also to subsets omitting FIX.
    lower=survey(masks,ALL)
    assert lower[0].bit_count()>=6
    min_size=min(x["size"]for x in final if x["domain"]=="any"and x["all_splits_checked"])
    assert min_size==6
    # tabulate the 2 survivors, counts and output predictions by fixed mask.
    progress=[];ver=[];trials=[];joined=[];variants=[];trans=[]
    for rev in [0,1]:
        ix=Index((u[::-1]if rev else u)for u in pool)
        fixed=[(m,n)for (a,m),n in total_count.items()if a==rev]
        for floor in (18,16,15,14,13,12,11,10):
            for domain,test in (("all",ALL),("internal",INNER)):
                m=code(w for w in TEST if len(idx[w])>=floor)&test
                active=[FIX]+words(m)
                count=sum(n for y,n in fixed if not y&m)
                progress.append(dict(reverse=rev,threshold=floor,domain=domain,tests=m,
                         types=len(active),positions=sum(len(idx[w])for w in active),remaining=count,
                         low_sheets=min(len({z["sheet"]for z in idx[w]})for w in active)))
        selected=code(w for w in TEST if len(idx[w])>=18)
        for (z,m),n in total_count.items():
            if z!=rev or m&selected:continue
            assert n==1
            trials.append(("frequent",samples[rev,m],m))
        for r in zero:
            if int(r["reverse"])==rev and not int(r["mask"]):
                assert int(r["n"])==1
                trials.append(("one_null",r["example"],0))
        for r in load_rows(tmp/"six.csv"):
            if int(r["reverse"])!=rev:continue
            k=key(r["values"],"qokedy")
            assert all(k.values())and all(render(w,k)in ix.pool for w in TEST if "C"not in w)
            assert int(r["hit"])==sum(1<<j for j,w in enumerate(EXTRA6)if render(w,k)in ix.pool)
            wanted=[terms(w,k,"C")for w in TEST if "C"in w]
            valid=ix.intersect(wanted)
            joined.append(dict(reverse=rev,example=r["values"],aux=int(r["hit"]),
                        strict=len(valid-{""}),null=int(""in valid),examples=" ".join(sorted(valid-{""}))))
            if int(r["hit"])==31:trials.append(("six",r["values"],None))
        for family,ex,miss in trials:
            sym="qokedy"if family=="six"else ALPH
            k=key(ex,sym)
            heads=dict(family=family,example=ex)
            if family!="six":
                variants.extend(inspect_opts(rev,ix,k,idx,heads))
            for w,sites in sorted(idx.items()):
                if not set(w)<=set(k):continue
                pred=info(w,k,rev)
                trans.append(dict(**heads,reverse=rev,units=w,eva=printable(w,"ZL"),n=len(sites),word=pred,
                     inside=int(w in TEST+[FIX]),verified=int(pred in pool)))
            for i in (25,18,16,14,12,10,5,1):
                probes=[w for w in idx if set(w)<=set(k)and len(idx[w])>=i and len(w)>1]
                failed=[w for w in probes if render(w,k)not in ix.pool]
                ver.append(dict(**heads,reverse=rev,threshold=i,groups=len(probes),failed=len(failed),
                          missing=" ".join(sorted(failed)),distinct=len({render(w,k)for w in probes}),
                          positions=sum(len(idx[w])for w in probes),lost=sum(len(idx[w])for w in failed)))
        trials.clear();del ix
    assert sum(r["strict"]for r in joined)==0
    assert sum(n for (a,m),n in total_count.items())==4995126
    assert not any(not int(r["mask"])for r in larger)
    lower3=min(int(r["mask"]).bit_count()for r in larger)
    # If FIX is missing there can be an exact reading of TEST only if it
    # extends one of the six-sign solutions enumerated above.
    out=folder(out)
    save(out/"thresholds.csv",progress)
    save(out/"identities.csv",ver);save(out/"extensions.csv",variants)
    save(out/"predictions.csv",trans);save(out/"without_anchor.csv",joined)
    save(out/"minimal.csv",first+final)
    save(out/"relax.csv",cert1+cert2)
    save(out/"lower_bound.csv",[dict(mask=m,required=" ".join(words(m)))for m in lower])
    # Compact witness set sufficient to verify the global lower bound
    # without re-running C++: every subset of five misses some non-empty key.
    catalog=dict(samples)
    for x in five:
        k=key(x["values"]);way=int(x["reverse"])
        m=code(w for w in TEST if info(w,k,way)not in pool)
        catalog[way,m]=x["values"]
    compressed=smallest_clauses(masks)
    cert=[]
    for m in compressed:
        way=0 if (0,m)in catalog else 1
        cert.append(dict(mask=m,reverse=way,values=catalog[way,m]))
    save(out/"obstructions.csv",cert)
    for name in ("quadb.csv","scutsb.csv","shortsb.csv","confirm.csv","one-null.csv","target.lst","filter.csv",
                 "bound.lst","six.csv","six-rows.csv","five.csv","five-stages.csv"):
        shutil.copyfile(tmp/name,out/name)
    meta=dict(alphabet=ALPH,anchor=FIX,tests=TEST,six=SIX,nine=NINE,types=len(TEST)+1,
          subpanels=dict(first=len(step1),second=len(step2)),within_min=lower3,
          lower_without_anchor=lower[0].bit_count(),lower_with_anchor=min_size,
          lower_restricted=min(r["size"]for r in final if r["domain"]=="internal"),
          without_C=sum(int(r["aux"])&7==7 for r in joined),
          five_readings=len(five),nonempty_on_27=sum(x["strict"]for x in joined),
          one_empty=sum(int(x["n"])for x in zero if not int(x["mask"])),compressed=len(compressed))
    dump(out/"panel.json",meta)
    print({k:v for k,v in meta.items()if k not in ("tests","subpanels")},flush=True)
    return meta

def run(tmp,out,root=HOME/"resultats",shared=None):
    if shared is None:path=prepare(tmp,root)
    else:path=Path(shutil.copyfile(shared,tmp/"lexicon.txt"))
    def call(exe,*names):
        subprocess.run([exe,path,*names],check=True)
    pool=read_pool(path,root)
    call(compile_cpp("six",tmp),tmp/"six.csv",tmp/"six-rows.csv")
    call(compile_cpp("five",tmp),tmp/"five.csv",tmp/"five-stages.csv")
    call(compile_cpp("square7",tmp),tmp/"quadb.csv",tmp/"scutsb.csv",tmp/"shortsb.csv")
    expected,shots=check_cuts(tmp/"scutsb.csv",pool)
    marks={m for _,m in expected}
    (tmp/"target.lst").write_text("\n".join(map(str,cuts_1(marks))))
    exe=compile_cpp("verification7",tmp)
    (tmp/"empty.lst").touch()
    call(exe,"1","-2",tmp/"empty.lst",tmp/"one-null.csv")
    call(exe,"3","-1",tmp/"target.lst",tmp/"confirm.csv")
    check_extras(tmp/"confirm.csv",pool,marks,shots)
    (tmp/"bound.lst").write_text("\n".join(map(str,cuts_2(marks))))
    call(exe,"-1","-1",tmp/"bound.lst",tmp/"filter.csv")
    return run_analysis(tmp,root,out,pool)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out)
