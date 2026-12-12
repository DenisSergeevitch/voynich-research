"""Rescue the unique context missed by the monotone global alignment on f86v3."""
from __future__ import annotations
from study import EXTRA,read,load_rows,save,folder,dump,HOME
from placement import bypage,import_code
import numpy as np

def run(dest,root=HOME/"resultats"):
    raw=root/"29-traces"
    p="f86v3";locus=p+".17"
    regs=read(raw/"register.json");lines=read(raw/"lines.json");rows=load_rows(raw/"positions.csv")
    miss=[r for r in rows if not r["id"]]
    assert len(miss)==1 and (miss[0]["locus"],miss[0]["slot"])==(locus,"2")
    i,r=read(EXTRA/(p+".json"));w=[i[v[0]][0]for v in r]
    a,b=bypage(p)
    j=a.index((locus,2))
    assert w.count(b[j])==b.count(b[j])==1 and b[j]=="qokchey"
    h=w.index(b[j])
    left=right=0
    while j>left and h>left and b[j-left-1]==w[h-left-1]:left+=1
    while j+right+1<len(b)and h+right+1<len(w)and b[j+right+1]==w[h+right+1]:right+=1
    assert (left,right)==(47,45)
    block=1+left+right
    # Do not alter the first-pass files. Extend the registration for only this line.
    mat=np.array(regs[p]["affine"]);reg=import_code()
    aligned={}
    for m in range(j-left,j+right+1):
        if a[m][0]!=locus:continue
        z=m+h-j
        aligned[str(a[m][1])]=dict(number=z,word=w[z],box=reg.boite(r[z],mat),block=block)
    assert [t["word"]for t in aligned.values()]==lines[locus]["readings"]["IT"]["groups"]
    k=aligned["2"]
    miss[0].update(id=h,block=block,**dict(zip(("x0","y0","x1","y1"),k["box"])))
    for x in rows:x["method"]="unique_local" if x["locus"]==locus else "initial"
    out=folder(dest)
    dump(out/"match.json",dict(page=p,source_index=j,target_index=h,left=left,right=right,registered=aligned))
    save(out/"positions.csv",rows)
    return rows
if __name__=="__main__":
    import sys
    run(sys.argv[1])
