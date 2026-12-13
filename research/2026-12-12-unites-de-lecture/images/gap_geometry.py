"""Match line breaks to native scan coordinates. Omit lexical content in outputs."""
from __future__ import annotations
import argparse,sys,json,re,hashlib
from collections import Counter,defaultdict
from pathlib import Path
from difflib import SequenceMatcher
from random import Random
from labels import HERE,save,dump,parse
from successor import raw_data,tokens
from artefacts import checked
sys.path.insert(0,str(HERE.parent/"src"))
from study import read
from placement import import_code,bypage

def inventory():
    files,pages=raw_data()
    out={};coverage={}
    for edition,byloc in files.items():
        ls=[t for t in byloc.values()if pages[t["page"]].get("I")=="H" and t["kind"]=="P0"]
        coverage[edition]={"panels":len(set(t["page"]for t in ls)),
               "lines":len(ls),"breaks":sum(len(tokens(t["raw"],"strict")[1])for t in ls)}
    for loc,a in files["ZL"].items():
        pg=a["page"];m=pages[pg];b=files["IT"].get(loc,{})
        if m.get("I")!="H" or a["kind"]!="P0" or b.get("kind")!="P0":continue
        u,r=tokens(a["raw"],"strict");v,s=tokens(b["raw"],"strict")
        if len(u)!=len(v) or r!=s:continue
        for k,i in enumerate(r):
            assert 0<i<len(u)
            left=u[i-1] if u[i-1]==v[i-1] else ""
            right=u[i] if u[i]==v[i] else ""
            key=loc+"#"+str(i)
            out[key]=dict(key=key,page=pg,sheet=m["Q"]+m["B"],hand=m.get("H","?"),currier=m.get("L","?"),
                    locus=loc,cut=i,words=len(u),other_breaks=len(r)-1,
                    wave="".join(re.findall(r"<([~-])>",a["raw"])[k]+re.findall(r"<([~-])>",b["raw"])[k]),
                    left=left,right=right,borders=int(bool(left))+int(bool(right)))
    return out,coverage

def locate(pg,row,root,reg,pins):
    for n in (pg+".ref.jpg",pg+".json",row["scan"]):
        checked(n,(root/n).read_bytes(),pins[n])
    reg.cv2.setRNGSeed(408)
    m,qa=reg.recaler(root/(pg+".ref.jpg"),root/row["scan"])
    assert qa["dimensions"]==row["dimensions"] and qa["erreur_p95_pixel"]<12
    idx,pos=read(root/(pg+".json"))
    names=[idx[t[0]][0] for t in pos]
    loci,words=bypage(pg)
    boxes=[reg.boite(t,m)for t in pos]
    aligned={}
    for b in SequenceMatcher(None,words,names,autojunk=False).get_matching_blocks():
        for k in range(b.size):
            i=b.a+k;j=b.b+k
            assert words[i]==names[j]
            aligned[loci[i]]=dict(number=j,coords=boxes[j],size=b.size)
    summary=dict(page=pg,scan=row["scan"],points=qa["points"],p95=round(qa["erreur_p95_pixel"],3),
        transform=[[round(float(n),9)for n in r]for r in m],boxes=len(pos),it=len(words),aligned=len(aligned))
    return dict(summary=summary,aligned=aligned,boxes=boxes,names=names)

def boundary(r,art):
    t=art["aligned"];loc=r["locus"];i=r["cut"]
    a=t.get((loc,i));b=t.get((loc,i+1))
    meta=dict(b0=None,b1=None,block=None,y=None,dy=None,left_x=None,right_x=None,width=None)
    if not a or not b:return "missing",meta
    meta.update(b0=a["number"],b1=b["number"],block=min(a["size"],b["size"]))
    if b["number"]!=a["number"]+1:return "non-adjacent",meta
    if meta["block"]<3:return "short",meta
    l=a["coords"];h=b["coords"];y0=(l[1]+l[3])//2;y1=(h[1]+h[3])//2
    meta.update(y=(y0+y1)//2,dy=y1-y0,left_x=l[2],right_x=h[0],width=h[0]-l[2])
    if abs(y1-y0)>82:return "separated",meta
    if meta["width"]<58:return "narrow",meta
    return "place",meta

def gallery(arts):
    from gallery import REGIONS,MARK,SPECIAL,KNOWN,split
    files,_=raw_data()
    rows=[]
    for loc,(p,x,y,w,h) in sorted(REGIONS.items()):
        pg=loc.split(".")[0];ss=arts[pg];slot=SPECIAL.get(loc,0)+1
        word=split(files["IT"][loc]["raw"])[slot-1]
        ref=ss["aligned"].get((loc,slot))
        if ref:
            box=ref["coords"];block=ref["size"];n=ref["number"]
            assert ss["names"][n]==word
        else:
            block=0
            hits=[j for j,(l,t,r,b) in enumerate(ss["boxes"]) if x*2<=l+r<=2*(x+w)
                        and y*2<=t+b<=2*(y+h)and ss["names"][j]==word]
            assert len(hits)==1,(loc,hits)
            n=hits[0];box=ss["boxes"][n]
        assert ss["summary"]["scan"]==KNOWN[p]+".jpg"
        assert 2*x<=box[0]+box[2]<=2*(x+w) and 2*y<=box[1]+box[3]<=2*(y+h)
        f=MARK.get(loc)
        rows.append(dict(locus=loc,rank=slot,IT=word,block=block,layout=n,x0=box[0],y0=box[1],x1=box[2],y1=box[3],
                   dx=round((box[0]+box[2]-f[0]-f[2])/2,1) if f else None,
                   dy=round((box[1]+box[3]-f[1]-f[3])/2,1) if f else None))
    return rows

def main(root,out):
    spec=read(HERE/"panneaux.json")
    pins=read(HERE/"SOURCES.json")
    data,coverage=inventory()
    assert set(t["page"]for t in data.values() if t["borders"])=={pg for pg,s in spec.items()if s["gaps"]}
    out.mkdir(parents=True)
    reg=import_code();arts={};failed=[]
    for pg,s in spec.items():
        try:arts[pg]=locate(pg,s,root,reg,pins)
        except Exception as err:
            print("Error",pg,s["scan"],type(err).__name__,str(err)[:120],flush=True)
            failed.append(pg)
    if failed:raise ValueError(failed)
    gallery_rows=gallery(arts)
    save(out/"planches.csv",gallery_rows)
    dump(out/"maps.json",{pg:{"boxes":v["boxes"],"summary":v["summary"]}for pg,v in arts.items()})
    places=[];use=[]
    for key,item in data.items():
        if not item["borders"]:reason,details="unknown",{x:None for x in ("b0","b1","block","y","dy","left_x","right_x","width")}
        else:reason,details=boundary(item,arts[item["page"]])
        row={k:v for k,v in item.items() if k not in ("left","right")}
        places.append(dict(**row,status=reason,**details))
        if reason=="place":use.append(key)
    Random(2138871).shuffle(use)
    code={key:f"V{i:03}" for i,key in enumerate(use,1)}
    for v in places:v["blind"]=code.get(v["key"],"")
    save(out/"boundaries.csv",places)
    stats=dict(base=coverage,matched=len(places),total=dict(Counter(t["status"]for t in places)),
        both=dict(Counter(t["status"]for t in places if t["borders"]==2)),usable_panels=len(set(a["page"]for a in places if a["blind"])),
        maps=len(arts),min_inliers=min(a["summary"]["points"]for a in arts.values()),
        max_error=max(a["summary"]["p95"]for a in arts.values()))
    dump(out/"stats.json",stats);print(json.dumps(stats))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scans",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    main(a.scans,a.out)
