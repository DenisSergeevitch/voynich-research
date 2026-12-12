"""Prospective control cases for the exact-length verifier, never the historical MS."""
from __future__ import annotations
import argparse,random
from pathlib import Path
from study import HOME,read,dump,folder,save,fingerprint
from material import material,extract,intersection,find_ref,ref_index
from controls import make_key,uid,vocabularies,POS,as_lines,layout,encode,apply
from verifier import design,recover,reveal,check_lengths,sizes_of,Incompatible,verify,assess

OFFSETS={"celsus":360000,"artusi":360000,"abelard":61100,"boccaccio":300000}
LANG={"celsus":"latin","abelard":"latin","artusi":"italien","boccaccio":"italien"}

def triplets(manifest):
    refs,tech,seen=material()
    table=read(manifest/"passages.json")
    for tag,rec in table["cases"].items():
        for side in ("fit","test"):
            q=rec[side]
            w,_=extract(tech[rec["author"]],q["start"],q["chars"])
            assert fingerprint(w)==rec[side+"_hash"]
            seen[tag+"-"+side]="".join(w)
    model={k:"".join(v) for d in refs.values() for k,v in d.items()}
    parts=list(model.values())
    idx=ref_index(parts)
    registry={};texts={}
    shapes=layout("short")
    for author,start in OFFSETS.items():
        texts[author]=[]
        for side,t,n in (("fit",0,4300),("check",4600,1400),("test",6300,1600)):
            offset=10800 if author=="abelard" and side=="fit" else start+t
            w,u=extract(tech[author],offset,n)
            s="".join(w)
            collisions=[k for k,y in seen.items() if intersection(s,y,80)]
            if collisions:raise ValueError((author,side,collisions))
            match=find_ref(idx,parts,s)
            ident=author+"-"+side
            seen[ident]=s
            rows=as_lines(w,shapes,random.Random(uid(["lengths-1",author,"layout",side])))
            assert "".join("".join(v) for v in rows)==s
            registry[ident]=dict(author=author,side=side,sha256=fingerprint(rows),meta=u,
                   model_match=match,lines=len(rows),passage_matches=collisions)
            texts[author].append(rows)
    return texts,registry,vocabularies(refs)

def generate(texts,vocab):
    for author,z in texts.items():
        lang=LANG[author]
        for role in POS:
            key=make_key(role,lang,"short",vocab[lang],uid(["lengths-1",author,"key",role]))
            cipher=[encode(rows,key,random.Random(uid(["lengths-1",author,"encode",role,j]))) for j,rows in enumerate(z)]
            plain=[["".join(line) for line in part] for part in z]
            assert [apply(t,key) for t in cipher]==plain
            yield author+"-"+role,key,cipher,plain

def bad(lines):
    c="a" if lines[0][0]!="a" else "b"
    return [c+lines[0][1:],*lines[1:]]

def audit(tag,truth,cipher,plain):
    signs,check,test=cipher
    gold,ans,target=plain
    d=design(signs)
    base,sites=d["base"],d["anchors"]
    words=[signs[i] for i in base]
    lengths=[len(gold[i]) for i in base]
    x=[signs[i] for i in sites]
    clear=[gold[i] for i in sites]
    m=sizes_of(words,lengths)
    assert m=={s:len(truth[s]) for s in d["symbols"]}
    check_lengths(signs,list(map(len,gold)),m)
    result=recover(list(zip(x,clear,strict=True)),m)
    assert result=={k:truth[k] for k in m}
    def verdict(l=lengths,p=clear,h=ans,y=test):
        try:
            r=verify(words,l,list(zip(x,p,strict=True)),check,h,y)
        except Incompatible as ex:return str(ex)
        if r["key"]!=result:raise ArithmeticError("incorrect success")
        return "admitted"
    def width_only(lines,labels):
        try:
            check_lengths(lines,list(map(len,labels)),m)
            return True
        except Incompatible:return False
    test_unknown=sum(c not in m for s in test for c in s)
    ok=verdict()
    if ok=="admitted":
        assert reveal(test,result)==target
        if test_unknown:raise ArithmeticError
    return dict(id=tag,role=tag[-1],entries=len(truth),signs=len(m),base=len(base),fit_lines=len(signs),
            letters_given=len("".join(clear)),anchors=len(sites),base_letters=sum(lengths),
            fit_letters=sum(map(len,gold)),check_letters=sum(map(len,ans)),test_letters=sum(map(len,target)),
            not_observed="".join(sorted(set(truth)-set(m))),unknown_check=sum(c not in m for s in check for c in s),
            unknown_test=test_unknown,widths_verified=int(width_only(check,ans)),widths_final=int(width_only(test,target)),
            widths_same_change=int(width_only(check,bad(ans))),widths_plus_one=int(width_only(check,["a"+ans[0],*ans[1:]])),
            actual=ok,bad_basis=verdict(l=[lengths[0]+1,*lengths[1:]]),
            bad_crib=verdict(p=bad(clear)),bad_length=verdict(h=[ans[0]+"a",*ans[1:]]),
            bad_letter=verdict(h=bad(ans)),missing=verdict(y=["~"+test[0],*test[1:]]),
            same_size_final=int(width_only(test,bad(target))),bad_final_detected=int(ok=="admitted" and reveal(test,result)!=bad(target)),
            key_hash=fingerprint(truth),cipher_hash=fingerprint(cipher),target_hash=fingerprint(target),
            base_ids=" ".join(map(str,base)),anchor_ids=" ".join(map(str,sites)))

def run(destination,manifest=HOME/"resultats/02-materiel"):
    texts,reg,v=triplets(manifest)
    records=[audit(*args) for args in generate(texts,v)]
    out=folder(destination)
    save(out/"scores.csv",records)
    dump(out/"triplets.json",reg)
    print(len(records),"checks",sum(x["actual"]=="admitted" for x in records),"read in full")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
