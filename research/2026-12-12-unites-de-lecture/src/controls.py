"""Read-only generators of matched hidden messages, copy and order controls."""
from __future__ import annotations
import json,random,itertools,math
from pathlib import Path
from collections import Counter,defaultdict
from dataclasses import dataclass
from functools import lru_cache
from study import HOME,REPO,PRIOR,read,dump,save,folder,fingerprint
from material import LANGS,LENGTH,TARGET,passages,blocks,group,rows
from clear import LETTRES
from hidden import as_lines,sizes,head
from corpus import read_pin,to_units
from boundary import clean
from simulate import sim_data,generator_module

POS=("L","N","D","M","T")
NEG=("alt","scramble","foreign")
EXPAND={"CV":12,"VC":12,"CVC":8,"CCV":4}
NUL={"L":0,"N":2,"D":0,"M":2,"T":1}
SYMBOLS="abcdefghijklmnopqrstuvwxyzABCDE"
assert len(SYMBOLS)==31

def shape(s):
    return "".join("V" if c in "aeiou" else "C" for c in s)

def vocabulary(ref):
    hist=Counter()
    words=Counter(w for texts in ref.values() for w in texts)
    for w,f in words.items():
        for n in (2,3):
            for j in range(len(w)-n+1):
                hist[w[j:j+n]]+=f
    groups={key:[] for key in EXPAND}
    for w in sorted(hist,key=lambda t:(-hist[t],t)):
        key=shape(w)
        if key in groups and len(groups[key])<EXPAND[key]:
            groups[key].append(w)
    if any(len(groups[k])!=m for k,m in EXPAND.items()):raise ValueError("Language coverage")
    return groups

def vocabularies(refs):
    return {lang:vocabulary(z) for lang,z in refs.items()}

def uid(name):
    return int(fingerprint(["MS408.r1",name])[:14],16)

def layout(size):
    a,b=blocks("ZL")
    train=group(a,b,"A" if size=="short" else "B")[0]
    return sizes([l.words for l in train])

def make_key(family,lang,size,vocab,seed):
    rng=random.Random(seed)
    values=list(LETTRES)+[""]*NUL[family]
    if family in ("D","M"):
        values+=rng.sample(vocab["CV"],2)+rng.sample(vocab["VC"],2)
    if family=="T":
        values += [rng.choice(vocab[k]) for k in EXPAND]
    size0=29 if size=="short" else 31
    common="ei uatsrnmocdlp".replace(" ","") if lang=="latin" else "eaoitlnrcusdm"
    values+=rng.sample(common,size0-len(values))
    rng.shuffle(values)
    return dict(zip(SYMBOLS[:size0],values,strict=True))

def encode(lines,table,rng):
    rev=defaultdict(list)
    for k,v in table.items():rev[v].append(k)
    result=[]
    for words in lines:
        c=[]
        for w in words:
            i=0
            while i<len(w):
                if rev.get("") and rng.random()<.105:
                    c.append(rng.choice(rev[""]))
                for n in (3,2):
                    if i+n<=len(w) and w[i:i+n] in rev and rng.random()<.86:
                        break
                else:n=1
                c.append(rng.choice(rev[w[i:i+n]]))
                i+=n
        result.append("".join(c))
    if apply(result,table)!=["".join(ws) for ws in lines]:
        raise ValueError("Encoder lost text")
    return result

def apply(lines,key):
    return ["".join(key.get(c,"?") for c in row) for row in lines]

def stats(rows):
    text="".join(rows)
    return dict(signs=len(text),types=len(set(text)),lines=len(rows),sha256=fingerprint(rows),
                top=max(Counter(text).values())/len(text),short=sum(len(x)<5 for x in rows))

@dataclass
class Sample:
    tag:str
    lang:str
    size:str
    origin:str
    kind:str
    fit:list
    test:list
    key:dict|None=None
    gold:list|None=None
    @property
    def positive(self):
        return self.kind in POS
    def header(self):
        return dict(id=self.tag,lang=self.lang,size=self.size,origin=self.origin,kind=self.kind,
                    fit=stats(self.fit),test=stats(self.test),key_hash=fingerprint(self.key) if self.key else "",
                    heldout_truth_hash=fingerprint(self.gold) if self.gold else "")

def encrypted(dataset,vocabulary):
    geometry={s:layout(s) for s in LENGTH}
    for tag,(meta,a,b) in sorted(dataset.items()):
        lang=meta["lang"]
        size=meta["size"]
        fit,test=[as_lines(ws,geometry[size],random.Random(uid([tag,"lines",j]))) for j,ws in enumerate([a,b])]
        for family in POS:
            name=tag+"-"+family
            key=make_key(family,lang,size,vocabulary[lang],uid(name))
            first,second=[encode(ws,key,random.Random(uid([name,j]))) for j,ws in enumerate((fit,test))]
            yield Sample(name,lang,size,meta["author"],family,first,second,key,test)
            if family=="M":
                other=next(k for k in LANGS if k!=lang)
                yield Sample(tag+"-foreign",other,size,meta["author"],"foreign",first,second)
                rng=random.Random(uid([name,"shift"]))
                axes=list(key)
                rng.shuffle(axes)
                subst=dict(zip(axes,axes[1:]+axes[:1]))
                def alternate(x):
                    return ["".join(c if i%2==0 else subst[c] for i,c in enumerate(s)) for s in x]
                yield Sample(tag+"-alt",lang,size,meta["author"],"alt",alternate(first),alternate(second))
                # Permute each plaintext line, keep its original vector of word sizes.
                def disorder(src):
                    out=[]
                    for line in src:
                        letters=list("".join(line))
                        rng.shuffle(letters)
                        x=iter(letters)
                        out.append(["".join(itertools.islice(x,len(w))) for w in line])
                    return encode(out,key,rng)
                yield Sample(tag+"-scramble",lang,size,meta["author"],"scramble",disorder(fit),disorder(test))

def fake(series):
    original=blocks("ZL")
    for seed in ((611720,) if series=="pilot" else (611730,611740)):
        a,b,info=sim_data(*original,seed,generator_module())
        for size in LENGTH:
            g="A" if size=="short" else "B"
            def crop(block,n):
                return ["".join(l) for l in head([r.words for r in block if r.group==g and clean(r)],n)]
            f,t=crop(a,LENGTH[size]),crop(b,TARGET)
            for lang in LANGS:
                yield Sample(f"{lang}-{size}-{seed}-copy",lang,size,"v6","copy",f,t)
    if series=="final":
        data=read_pin(REPO/"voynich_phase6/data/timm_generated_text.txt").decode()
        text=[tuple(to_units(w,"ZL") for w in row.split()) for row in data.splitlines()
              if row.strip() and not row.startswith("#")]
        assert all(all(l) for l in text)
        for size in LENGTH:
            f=["".join(r) for r in head([l for i,l in enumerate(text) if i//29%3],LENGTH[size])]
            t=["".join(r) for r in head([l for i,l in enumerate(text) if not i//29%3],TARGET)]
            for lang in LANGS:
                yield Sample(f"{lang}-{size}-timm",lang,size,"Timm","timm",f,t)

def samples(series,manifest=HOME/"resultats/02-materiel"):
    ref,data=passages(series,manifest)
    vocab=vocabularies(ref)
    cases=list(encrypted(data,vocab))+list(fake(series))
    if len({r.tag for r in cases})!=len(cases): raise ValueError("Repeated case")
    return ref,vocab,cases
