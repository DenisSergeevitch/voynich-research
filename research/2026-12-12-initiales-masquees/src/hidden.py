"""Precommitted letter recovery controls. No optimizer or language model here."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
from itertools import accumulate
import bisect,json,random,argparse
from clear import books,LETTRES,TECH
from corpus import EXTERNAL,load_corpus,digest,dump,to_units
from boundary import clean
from simulate import generator_module,sim_data

SCRIPTS=("ZL","ZL-char")
FAMILIES=("one","two","alt","mixed")
TRAIN={"A":4800,"B":8000}
TEST=3000
ENC_ALPHABET="yabcdefghijklmnopqrstuvwxzABCDE" # unique, cipher symbols have no EVA values except y
assert len(ENC_ALPHABET)==31 and len(set(ENC_ALPHABET))==31


def sha(obj):
    return digest(json.dumps(obj,separators=(",",":"),ensure_ascii=False,sort_keys=True).encode())


def streams(folder):
    raw=books(folder)
    texts={k:raw.pop(k) for k in TECH}
    ref={lang:{k:ws for k,ws in raw.items() if k.startswith(lang+":")} for lang in ("latin","italien")}
    return ref,texts


def intersection(a,b,n=80):
    if n%2: raise ValueError("Even n")
    # A common n-string contains a whole half-width chunk aligned in a.
    # Call on small iterables only. Full verification follows a match.
    k=n//2
    for i in range(0,len(a)-k+1,k):
        j=b.find(a[i:i+k])
        while j>=0:
            left=min(i,j,k)
            right=min(len(a)-i,len(b)-j,n)
            if any(a[i-h:i-h+n]==b[j-h:j-h+n] for h in range(max(0,n-right),left+1)):
                return True
            j=b.find(a[i:i+k],j+1)
    return False


def ref_index(refs,k=40):
    vectors=defaultdict(list)
    for b,s in enumerate(refs):
        for i in range(0,len(s)-k+1,k):
            vectors[s[i:i+k]].append((b,i))
    return vectors


def find_ref(index,refs,s,k=40):
    for j in range(len(s)-k+1):
        for b,i in index.get(s[j:j+k],()):
            a=refs[b]
            left=min(k,i,j)
            right=min(len(a)-i,len(s)-j,2*k)
            for h in range(max(0,2*k-right),left+1):
                if s[j-h:j-h+2*k]==a[i-h:i-h+2*k]:
                    return b,i-h,j-h
    return None


def extract(words,offset,length):
    prefix=list(accumulate(map(len,words),initial=0))
    i=bisect.bisect_left(prefix,offset)
    if i>=len(words) or prefix[i]+length>prefix[-1]:
        raise ValueError("Request ends beyond technical work")
    j=bisect.bisect_left(prefix,prefix[i]+length)
    return words[i:j],dict(start=prefix[i],end=prefix[j],word=i,n=j-i,chars=prefix[j]-prefix[i])


def plan(ref,texts):
    labels=[name for refs in ref.values() for name in refs]
    bodies=["".join(words) for refs in ref.values() for words in refs.values()]
    chunks=ref_index(bodies)
    hist={}
    data={}
    audit={}
    for mode in ("pilot","final"):
        for src in TECH:
            lang=src.split(":")[0]
            offsets=([30000,90000] if lang=="latin" else [90000,25000]) if mode=="pilot" else [170000,245000,320000,395000]
            for i,offset in enumerate(offsets):
                g="AB"[i//(len(offsets)//2)]
                tag=f"{mode}-{lang}-{g}{1+i%(len(offsets)//2)}"
                problems=[]
                for shift in range(4):
                    a=offset+9000*shift
                    b=a+(30000 if mode=="pilot" else 31000)
                    fit,info=extract(texts[src],a,TRAIN[g])
                    hold,other=extract(texts[src],b,TEST)
                    u="".join(fit)
                    v="".join(hold)
                    bad=[]
                    for part,x in [("fit",u),("transfer",v)]:
                        match=find_ref(chunks,bodies,x)
                        if match:
                            bad.append(dict(part=part,ref=labels[match[0]],ref_offset=match[1],offset=match[2]))
                        for old,z in hist.items():
                            if intersection(x,z):
                                bad.append(dict(part=part,previous=old))
                    if intersection(u,v):
                        bad.append(dict(part="fit",previous="transfer"))
                    if bad:
                        problems.append(dict(shift=shift,reason=bad))
                        continue
                    hist[tag+"-fit"]=u
                    hist[tag+"-test"]=v
                    data[tag]=(fit,hold)
                    audit[tag]=dict(source=src,group=g,fit=info,test=other,shift=shift,discarded=problems,
                        fit_hash=sha(fit),test_hash=sha(hold),common80=False)
                    break
                else:
                    audit[tag]=dict(source=src,group=g,discarded=problems,failed=True)
    return data,dict(cases=audit,reference_checks={k:dict(chars=len(u),hash=digest(u.encode()))
                      for k,u in zip(labels,bodies)})


def subset(lines,reserve,g):
    tr=[l for l in lines if l.group==g and clean(l)]
    fit=[l.words for l in tr if l.sheet not in reserve]
    test=[l.words for l in tr if l.sheet in reserve]
    return fit,test


def sizes(lines):
    return [sum(map(len,line)) for line in lines]


def head(lines,n):
    total=0
    out=[]
    for row in lines:
        out.append(tuple(row))
        total+=sum(map(len,row))
        if total>=n:
            return out
    raise ValueError("Insufficient length")


def as_lines(words,targets,rng):
    total=sum(map(len,words))
    rows=[]
    pos=0
    while pos<len(words):
        size=rng.choice(targets)
        start=pos
        k=0
        while pos<len(words) and (k<max(5,size) or total-k<5):
            n=len(words[pos])
            if k>=5 and k+n-size>size-k and total-k>=5:
                break
            k+=n
            pos+=1
        if pos<=start:
            raise AssertionError("Empty line")
        total-=k
        rows.append(tuple(words[start:pos]))
    assert total==0 and min(sizes(rows))>=5
    return rows


def keygen(lang,g,tr,rng):
    extra=(7 if g=="A" else 9) if tr=="ZL" else 0
    common="ei uatsrnmocdlp".replace(" ","") if lang=="latin" else "eaoitl nrcusdm".replace(" ","")
    active=rng.sample("aeiu" if lang=="latin" else "aeio",2)
    tables=[]
    for trigger in active:
        letters=list(LETTRES.replace(trigger,""))
        letters+=rng.sample(common.replace(trigger,""),extra)
        rng.shuffle(letters)
        tables.append(dict(zip(ENC_ALPHABET,trigger+"".join(letters))))
    return tables


def state(i,line,mode):
    if mode=="alt":
        return i%2
    return int(mode=="two" and i>0 and line[i-1].endswith("y"))


def encrypt(lines,tables,g,kind,rng):
    rev=[]
    for tab in tables:
        options=defaultdict(list)
        for a,b in tab.items():
            options[b].append(a)
        rev.append(options)
    out=[]
    plain=[]
    for words in lines:
        line=[]
        v="".join(words)
        if kind=="mixed":
            letters=list(v)
            rng.shuffle(letters)
            v="".join(letters)
        plain.append(v)
        i=0
        while i<len(v):
            code=state(len(line),line,"two" if kind=="mixed" else kind)
            cap=rng.randint(4,8)
            w=""
            while i<len(v) and len(w)<cap:
                w+=rng.choice(rev[code][v[i]])
                i+=1
                if len(w)>=2 and w[-1]=="y" and (g=="B" or rng.random()<.60):
                    break
            line.append(w)
        out.append(tuple(line))
    return out,plain


def token_stream(lines,method):
    return [[str(state(i,ws,method))+t for i,w in enumerate(ws) for t in w] for ws in lines]


def oracle(cipher,tables,kind):
    return ["".join(tables[int(k[0])][k[1:]] for k in row)
            for row in token_stream(cipher,"two" if kind=="mixed" else kind)]


def geometry(lines):
    stat=Counter(t for row in token_stream(lines,"two") for t in row)
    sg=Counter(x[-1] for x in stat.elements())
    return dict(hash=sha(lines),lines=len(lines),groups=sum(map(len,lines)),letters=stat.total(),
       glyphs=len(sg),states=len(stat),after_y=sum(n for t,n in stat.items() if t[0]=="1")/stat.total(),
       max_frequency=max(sg.values())/stat.total(),singletons=sum(v==1 for v in stat.values()))


def cases(mode):
    i=1212810 if mode=="pilot" else 1212900
    for lang in ("latin","italien"):
        for g in "AB":
            for r in range(1,2 if mode=="pilot" else 3):
                for tr in SCRIPTS:
                    yield f"{mode}-{lang}-{g}{r}",lang,g,tr,i
                    i+=1


def hide(data,meta,train_sizes,kind):
    tag,lang,g,tr,seed=meta
    rng=random.Random(seed*100+FAMILIES.index(kind))
    fit,hold=data[tag]
    gold=[as_lines(ws,train_sizes,random.Random(seed*100+60+i)) for i,ws in enumerate((fit,hold))]
    tables=keygen(lang,g,tr,rng)
    versions=[]
    for rows in gold:
        cipher,plain=encrypt(rows,tables,g,kind,rng)
        if oracle(cipher,tables,kind)!=plain:
            raise AssertionError("Control mismatch")
        versions.append(cipher)
    truth=None if kind=="mixed" else gold[1]
    return versions,truth,dict(name=tag,script=tr,kind=kind,seed=seed,key_sha256=sha(tables if kind!="one" else tables[:1]),
            fit=geometry(versions[0]),test=geometry(versions[1]),clear_test=sha(truth) if truth else None)


def negative(lines,reserve,tr,g):
    a,b,_=sim_data([l for l in lines if l.sheet not in reserve],
                   [l for l in lines if l.sheet in reserve],1212980,generator_module())
    def recode(rows,n):
        from corpus import printable
        return head([tuple(to_units(printable(w,"ZL"),tr) for w in l.words)
                 for l in rows if clean(l) and l.group==g],n)
    return recode(a,TRAIN[g]),recode(b,TEST)


def run(folder,out):
    if out.exists():
        raise FileExistsError("Fresh output directory required")
    out.mkdir(parents=True)
    ref,texts=streams(folder)
    data,audit=plan(ref,texts)
    dump(out/"passages.json",audit)
    for k,v in audit["cases"].items():
        print(k,v.get("shift"),v.get("fit",{}).get("chars"),v.get("test",{}).get("chars"),v.get("discarded"))
    if len(data)!=12:
        raise ValueError("Some cases failed")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    run(args.external,args.out)
