"""A single-foldout cross-panel test. Neither panel is a new physical sheet."""
import argparse,csv,hashlib,json,math,random,re,sys
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from labels import HERE,parse,split,save,dump,word,marker
from predict import Layout,similarity,slow,TOL
SEED=681322
N=9999
P=("f68r1","f68r2")
def contents(name):
    with (HERE/name).open() as f:return list(csv.DictReader(f))
def verify(root):
    """Optional recomputation from frozen images and original positioning assets."""
    sys.path.insert(0,str(HERE.parent/"src"))
    from study import read,digest
    from placement import import_code
    import cv2
    reg=import_code()
    specs=json.loads((HERE/"etoiles-geometrie.json").read_text())
    for pg,d in specs.items():
        scan,ref,layout=[root/v for v in ("1006196.jpg",pg+".ref.jpg",pg+".json")]
        assert [digest(q.read_bytes())for q in [scan,ref,layout]]==d["empreintes"]
        cv2.setRNGSeed(408)
        m,q=reg.recaler(ref,scan)
        idx,pos=read(layout)
        assert np.allclose(m,d["matrix"],rtol=0,atol=1e-6)
        assert q["points"]==d["ajustement"]["points"]
        for j,w,*xy in d["items"]:
            assert idx[pos[j][0]][0]==w and list(map(int,reg.boite(pos[j],m)))==xy
def gap(x,y,r,box):
    a,b,c,d=box
    return math.hypot(max(a-x,0,x-c),max(b-y,0,y-d))-r
def atlas():
    d=json.loads((HERE/"etoiles-geometrie.json").read_text())
    drawings=contents("etoiles-cotees.csv")
    again=contents("etoiles-relecture.csv")
    assert len(drawings)==len(again)==88
    for i,row in enumerate(drawings,1):
        assert row["id"]==f"S{i:02}"
        for k in ("x","y","r"):row[k]=int(row[k])
        row["page"]=P[int(row["x"]>=2500)]
    mix=list(range(88));random.Random(665424).shuffle(mix)
    for i,r in enumerate(again):
        a=drawings[mix[i]];assert r["origin"]==a["id"]and r["id"]==f"D{i+1:02}"
        a["second"]=r["second"]
        counts=set();centres=set()
        for field in ("first","second"):
            value=a[field];assert re.fullmatch("[6-9](-[6-9])?[NY?]",value)
            counts.update(map(int,value[:-1].split("-")));centres.add(value[-1])
        a["tips"]="–".join(map(str,sorted(counts)))
        a["eight"]=int(min(counts)>=8) if min(counts)>=8 or max(counts)<=7 else ""
        a["ring"]=int(centres=={"Y"})if centres in ({"Y"},{"N"})else ""
    it,ipts=parse("IT");zl,ps=parse("ZL")
    pairs=contents("etoiles-liens.csv")
    by={a["id"]:a for a in drawings}
    coords={p:{i:(w,x0,y0,x1,y1)for i,w,x0,y0,x1,y1 in d[p]["items"]}for p in P}
    expected={f"{pg}.{i}"for pg,lo,hi in zip(P,(8,7),(37,31)) for i in range(lo,hi)}
    assert len(by)==88 and len(pairs)==len(set(a["id"]for a in pairs))==len(expected)==53
    assert {r["locus"]for r in pairs}==expected
    for a in drawings:
        a.update(locus="",indices="",attachment="none",caution="",x0="",y0="",x1="",y1="",
                 text_IT="",text_ZL="",line_IT="",line_ZL="",same="",IT="",ZL="")
    used=defaultdict(set)
    for pair in pairs:
        loc=pair["locus"];a=by[pair["id"]];pg=a["page"]
        assert loc.startswith(pg+".") and ps[pg]["Q"]+ps[pg]["B"]=="I1" and ps[pg]["H"]=="4"
        assert it[loc]["kind"]==zl[loc]["kind"]=="Ls"
        jj=list(map(int,pair["indices"].split()))
        assert not used[pg].intersection(jj);used[pg].update(jj)
        words,xs,ys,xe,ye=zip(*(coords[pg][j]for j in jj))
        assert list(words)==split(it[loc]["raw"])
        box=(min(xs),min(ys),max(xe),max(ye));x0,y0,x1,y1=box
        flags=set(pair["caution"].split())
        distance=lambda r:gap(r["x"],r["y"],r["r"],box)
        near={"near-"+v["id"] for v in drawings if v is not a and v["page"]==pg and distance(v)<distance(a)+25}
        if x1<a["x"]:near.add("left")
        if len(jj)>1:near.add("pair")
        assert flags==near and bool(flags)==(pair["attachment"]=="probable")
        w=it[loc]["simple"];z=zl[loc]["simple"]
        a.update(pair,x0=x0,y0=y0,x1=x1,y1=y1,text_IT=it[loc]["raw"],text_ZL=zl[loc]["raw"],
                 line_IT=it[loc]["line"],line_ZL=zl[loc]["line"],same=w if w==z else "",IT=w,ZL=z)
    assert all(used[pg]==set(coords[pg])for pg in P)
    return sorted(drawings,key=lambda r:(r["page"],int(r["locus"].split(".")[1])if r["locus"]else 100,r["y"],r["x"]))
def band(n):return 1 if n<=4 else 2 if n<=6 else 3
def layout(records):
    # The old code's leave-one-sheet-out mechanism is applied at panel level here.
    # The "sheet" field is local to this call and never interpreted as a true bifolio.
    return Layout([dict(locus=loc,page=pg,sheet=pg,first=v,n=band(len(w)),word="".join(w)) for pg,loc,w,v in records])
def checks():
    groups=[(p,p+str(i),tuple(("abc" if i%2 else "uvw")*(1+(i//3))),i%2)
              for p in P for i in range(6)]
    design=layout(groups)
    ans={}
    for name,words,v in (("separated",[r[2]for r in groups],1.),("identical",[tuple("abc")]*len(groups),.5)):
        fast=design.evaluate(design.y[None,:],similarity(words))[0].item()
        slow_v,_=slow(design.rows,words,design.y)
        assert fast==v==slow_v
        ans[name]=fast
    return ans
def first_read(r,src):
    if src=="same":
        a,b=first_read(r,"IT"),first_read(r,"ZL")
        return a if a==b else ""
    return word(split(r["text_"+src])[0])
def blocks(seq):
    return {w[i:i+n]for w in [seq]for n in (1,2,3)for i in range(len(w)-n+1)}
def analyse(out):
    calibration=checks()
    all_rows=atlas()
    panel_count=[];records=[];fragments=[];results=[];pairings=[];ordering=[]
    for pg in P:
        for tag in ("all","marked","not-marked","clear"):
            part=[r for r in all_rows if r["page"]==pg and (tag=="all" or
                   tag=="marked" and r["locus"]or tag=="not-marked" and not r["locus"]or
                   tag=="clear" and r["attachment"]=="clear")]
            panel_count.append(dict(panel=pg,set=tag,n=len(part),strict=sum(bool(q["same"])for q in part),
                      ring=sum(q["ring"]==1 for q in part),no_ring=sum(q["ring"]==0 for q in part),
                      ring_unclear=sum(q["ring"]=="" for q in part),eight=sum(q["eight"]==1 for q in part),
                      lower=sum(q["eight"]==0 for q in part),tips_unclear=sum(q["eight"]==""for q in part)))
    for trait in ("ring","eight"):
        for sure in (True,False):
            selected=[a for a in all_rows if a["locus"]and a[trait]!="" and (not sure or a["attachment"]=="clear")]
            for src in ("same","IT","ZL"):
                key=dict(trait=trait,link="clear"if sure else "all",source=src)
                entries=[(r["page"],r["locus"],marker(r[src],"group"),r[trait])for r in selected if r[src]]
                aux=[(r["page"],r["locus"],marker(first_read(r,src),"group"),r[trait])for r in selected if first_read(r,src)]
                table=Counter((p,v)for p,loc,w,v in entries)
                row=dict(**key,n=len(entries),yes1=table[P[0],1],no1=table[P[0],0],yes2=table[P[1],1],no2=table[P[1],0],
                         auc_1="",auc_2="",mean="",exceed_panel="",p_panel="",exceed_band="",p_band="",passed="")
                if min(table[p,v]for p in P for v in (1,0))>=2:
                    design=layout(entries)
                    features=[r[2]for r in entries]
                    kernel=similarity(features)
                    slow_avg,slow_scores=slow(design.rows,features,design.y)
                    v,leaves,dt,pairs,scores=design.evaluate(design.y[None,:],kernel,detail=True)
                    assert abs(v[0]-slow_avg)<TOL and np.max(abs(scores-slow_scores))<TOL
                    row.update(auc_1=float(leaves[P[0]][0]),auc_2=float(leaves[P[1]][0]),mean=float(v[0]))
                    for item in pairs:
                        item.pop("sheet");pairings.append(dict(**key,**item))
                    for (pg,loc,w,y),score in zip(entries,scores):
                        ordering.append(dict(**key,panel=pg,locus=loc,word="".join(w),yes=y,score=round(float(score),12)))
                    rng=np.random.default_rng(SEED)
                    for which in ("panel","band"):
                        labs=design.samples(rng,N,which=="band")
                        counts=0
                        for i in range(0,N+1,400):
                            batch,_=design.evaluate(labs[i:i+400],kernel)
                            counts+=int(np.sum(batch>=row["mean"]-TOL))
                        row["exceed_"+which]=counts-1
                        row["p_"+which]=counts/(1+N)
                    row["passed"]=int(min(row["auc_1"],row["auc_2"])>.5 and max(row["p_panel"],row["p_band"])<=.025)
                results.append(row)
                for p in P:
                    vals=[[w for q,loc,w,v in aux if q==p and v==label]for label in (1,0)]
                    trials=[(len(a)>len(b))+.5*(len(a)==len(b))for a in vals[0]for b in vals[1]]
                    ok=min(map(len,vals))>=2
                    records.append(dict(**key,panel=p,yes=len(vals[0]),no=len(vals[1]),longer=sum(trials)if ok else "",
                                             pairs=len(trials),rate=sum(trials)/len(trials)if ok else ""))
                if src=="same":
                    tabs={(p,y):Counter(b for pg,l,w,v in entries if pg==p and v==y for b in blocks(w))for p in P for y in (1,0)}
                    for b in sorted(set().union(*tabs.values()),key=lambda f:(len(f),f)):
                        fragments.append(dict(**key,feature=".".join(b),yes1=tabs[P[0],1][b],no1=tabs[P[0],0][b],
                                               yes2=tabs[P[1],1][b],no2=tabs[P[1],0][b]))
    out.mkdir(parents=True)
    for f,t in (("drawings",all_rows),("panels",panel_count),("tests",results),("length",records),
                ("fragments",fragments),("rank",ordering),("pairs",pairings)):
        if t:save(out/(f+".csv"),t)
    dump(out/"calibration.json",dict(checks=calibration,seed=SEED,randomizations=N,folds=P,bifolio="I1",
         source={q.name:hashlib.sha256(q.read_bytes()).hexdigest()for q in sorted(HERE.glob("etoiles-*.*"))
                 if q.name in {"etoiles-cotees.csv","etoiles-relecture.csv","etoiles-geometrie.json","etoiles-liens.csv"}}))
    for r in panel_count:print(r)
    for r in results:print(r)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--check-geometry",type=Path)
    opts=p.parse_args()
    if opts.check_geometry:verify(opts.check_geometry)
    analyse(opts.out)
