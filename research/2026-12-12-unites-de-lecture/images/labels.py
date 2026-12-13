"""Audit image label lines and literal common elements without a dictionary."""
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import argparse,csv,re,json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DATA=ROOT/"voynich_20261028"/"data"
STAR=HERE.parents[1]/"2026-11-18-mots-des-images/etoiles/sources.tsv"
FILE={"IT":DATA/"IT2a-n.txt","ZL":DATA/"ZL3b-n.txt","stars":STAR}
SHA={"IT":"7f27a8b0feed8f6de0a99900df6bf912dd1d295c38e5f830bac8b41c3f536fb5",
     "ZL":"bf5b6d4ac1e3a51b1847a9c388318d609020441ccd56984c901c32b09beccafc",
     "stars":"ee81656d12f9ccc637bdfb21ad84ce3baeba6e4deb7f1a42894fa0013fa33699"}
FAM=("Lf","Lc","Ln","Lt","Ls","Lz")
SIGN=re.compile(r"c[kptf]h|ch|sh|[a-z]")
LOC=re.compile(r"<(f\w+)\.(\d+\w*),(.)([A-Z]\w)>\s*(.*)")
PAGE=re.compile(r"<(f\w+)>\s+<!(.*)>")
def read(src):
    data=FILE[src].read_bytes()
    assert sha256(data).hexdigest()==SHA[src]
    return data.decode("latin-1").splitlines()

def split(text):
    clean=re.sub(r"<![^>]*>", "", text).replace("<->",".")
    return clean.translate(str.maketrans("","","{}!")).strip(".").split(".")

def word(text):
    a=split(text)
    return a[0] if len(a)==1 and re.fullmatch("[a-z]+",a[0]) else ""

def parse(src):
    inv={};pages={}
    for n,line in enumerate(read(src),1):
        p=PAGE.fullmatch(line)
        if p:pages[p[1]]=dict(re.findall(r"\$(\w)=(\w+)",p[2]));continue
        m=LOC.fullmatch(line)
        if not m:continue
        page,num,pos,kind,raw=m.groups()
        if pos=="!":continue
        item=page+"."+num
        assert item not in inv and page in pages
        inv[item]=dict(line=n,page=page,pos=pos,kind=kind,raw=raw.strip(),simple=word(raw.strip()))
    return inv,pages

def family(src="strict",kinds=FAM):
    it,_=parse("IT");zl,pages=parse("ZL")
    rows=[]
    for loc in dict.fromkeys([*zl,*it]):
        z=zl.get(loc,{});a=it.get(loc,{})
        if z.get("kind") not in kinds and a.get("kind") not in kinds:continue
        page=loc.split(".")[0];p=pages.get(page,{})
        same=z.get("kind")==a.get("kind")
        sure=same and z.get("simple") and z["simple"]==a.get("simple")
        if src=="strict":
            chosen=z.get("simple") if sure else ""
            flag=("ok" if sure else "type or coverage" if not same else
                  "multiple or unclear" if not z.get("simple") or not a.get("simple") else "different")
            kind=z.get("kind",a.get("kind"))
        else:
            single={"IT":a,"ZL":z}[src]
            kind=single.get("kind")
            if kind not in kinds:continue
            chosen=single.get("simple","");flag="ok" if chosen else "multiple or unclear"
        rows.append(dict(locus=loc,page=page,kind=kind,section=p.get("I","?"),hand=p.get("H","?"),
            bifolio=p.get("Q","?")+p.get("B","?"),lang=p.get("L","?"),
            zloc=z.get("pos",""),iloc=a.get("pos",""),zk=z.get("kind",""),ik=a.get("kind",""),
            zl=z.get("raw",""),it=a.get("raw",""),zl_line=z.get("line",""),it_line=a.get("line",""),
            word=chosen,reason=flag))
    return rows

def group_loci():
    # IVTFF format table 8: + by itself means 'below', not 'continuation'.
    rows=read("ZL")
    assert any("Text near nymphs treated as two-word labels"in r for r in rows)
    here=next(i for i,l in enumerate(rows) if "Text near nymphs treated as two-word labels" in l)
    assert any(x.startswith("<f75v.") for x in rows[here:here+50])
    z,_=parse("ZL")
    assert all("<!72>" in z["f99r."+str(i)]["raw"] for i in (6,7))
    groups=[("f75v."+str(j),"f75v."+str(j+1)) for j in range(18,38,2)]+[("f99r.6","f99r.7")]
    for a,b in groups:
        assert z[b]["pos"]=="+" and z[a]["kind"]==z[b]["kind"]
    return groups

def eligible(records,view):
    merged=set(k for pair in group_loci() for k in pair)
    blocked=set(merged)
    for a,b in zip(records,records[1:]):
        if b["zloc"]!="+" and b["iloc"]!="+":continue
        if a["page"]==b["page"] and a["kind"]==b["kind"]:
            blocked.update((a["locus"],b["locus"]))
    ignore={"lines":set(),"joined":merged,"without_vertical_neighbours":blocked}[view]
    return [r for r in records if r["word"] and r["locus"] not in ignore]

def marker(w,style):
    if style=="eva":return tuple(w)
    out=tuple(SIGN.findall(w));assert "".join(out)==w
    return out

def pieces(seq):
    return set(seq[a:b] for a in range(len(seq)) for b in range(a+1,len(seq)+1))

def common(data,style,view):
    top=[];detail=[]
    counts=defaultdict(Counter)
    for x in data:
        values=pieces(marker(x["word"],style));kind=x["kind"]
        for q in values:
            counts[kind][q]+=1
    for k in FAM:
        rows=[r for r in data if r["kind"]==k]
        n=len(rows)
        whole=Counter(r["word"] for r in rows)
        tab=counts[k]
        for l in [0,1,2,3,4]:
            options=whole if l==0 else {g:v for g,v in tab.items() if min(len(g),4)==l}
            high=max(options.values(),default=0)
            best=sorted(g for g in options if options[g]==high)
            examples=["".join(g) if l==0 else ".".join(g) for g in best]
            top.append(dict(view=view,units=style,kind=k,length=("full" if l==0 else str(l) if l<4 else "4+"),
                   n=n,pages=len({r["page"] for r in rows}),bifolios=len({r["bifolio"] for r in rows}),
                   unique=len(whole),max=high,n_tied=len(best),examples=" ".join(examples)))
        for q,c in sorted(tab.items(),key=lambda a:(len(a[0]),a[0])):
            others=sum(counts[j][q] for j in FAM if j!=k)
            detail.append(dict(view=view,units=style,kind=k,feature=".".join(q),length=len(q),
                 n=n,in_class=c,others=others,total_other=len(data)-n,
                 **{f"at_{j}":counts[j][q] for j in FAM}))
    return top,detail

def stars():
    rows=[r for r in csv.DictReader(read("stars"),delimiter="\t") if r["page"]in ("f68r1","f68r2")]
    assert len(rows)==53 and all(r["locator"]=="@" for r in rows)
    ans={}
    for src in ("H","ZL","IT"):
        fresh=parse(src)[0] if src!="H" else None
        words=[]
        for r in rows:
            loc=r["page"]+"."+r["num"]
            if fresh:
                assert fresh[loc]["kind"]=="Ls"
                if src=="ZL":assert fresh[loc]["raw"]==r["ZL"]
            w=split(fresh[loc]["raw"] if fresh else r[src])
            if len(w)==1 and re.fullmatch(r"(?:[a-z]|@[0-9]{3};)+",w[0]):words.append(w[0])
        ans[src]=dict(total=len(rows),single=len(words),different=len(set(words)),maximum=max(Counter(words).values()))
    assert (ans["H"]["single"],ans["ZL"]["single"])==(52,51)
    return ans

def save(p,rows):
    with p.open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader();w.writerows(rows)
def dump(p,a):
    with p.open("x",encoding="utf8") as f:
        json.dump(a,f,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False);f.write("\n")
def run(out):
    data=family();tables=[];detail=[]
    for view in ("lines","joined","without_vertical_neighbours"):
        rows=eligible(data,view)
        for style in ("group","eva"):
            v,dt=common(rows,style,view);tables+=v;detail+=dt
    check=stars()
    out.mkdir(parents=True)
    save(out/"lines.csv",data)
    save(out/"maxima.csv",tables)
    save(out/"substrings.csv",detail)
    dump(out/"inventory.json",dict(stars=check,sha256=SHA,joined=group_loci(),
         formula="Each contiguous substring counts at most once per label",exclusions=Counter(r["reason"] for r in data)))
    print(check)
    for t in tables[:30]:print(t["kind"],t["length"],t["max"],t["n"],t["examples"][:30])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    run(p.parse_args().out)
