"""Inspect the interval between three low curves on unchanged Yale scans."""
from __future__ import annotations
import math
from pathlib import Path
from functools import lru_cache
import cv2
import numpy as np
from study import HOME,read,load_rows,digest
from image_sources import native
from ink import band,rect

@lru_cache(maxsize=1)
def archive():
    from pages_b import all_notes
    return all_notes()|read(HOME/"BARS.json")["notes"]

@lru_cache(maxsize=2)
def raster(pg):
    row=archive()[pg]
    p=native(row)
    if digest(p.read_bytes())!=row["native_sha256"]:raise ValueError("scan")
    img=cv2.imread(str(p),cv2.IMREAD_GRAYSCALE)
    assert img.shape==(row["height"],row["width"])
    img.setflags(write=False)
    return img

def where(r,dx=0,dy=0):
    a,b,c,d=rect(r)
    x=a+dx;y=b+dy
    w=c-a;h=d-b
    img=raster(r["page"])
    assert x>=0 and y>=0 and x+w<=img.shape[1]and y+h<=img.shape[0]
    zone=img[y:y+h,x:x+w]
    black,white=np.percentile(zone,[3,80])
    contrast=float(white-black)
    left={"qok":106,"qot":112,"ok":73,"ot":78,"k":40,"t":48}[r["prefix"]]
    right={"dy":64,"y":35}[r["suffix"]]
    s=w/(left+right+66)
    mid=round((left+33)*s)
    dark=(white-zone)/max(1,contrast)
    return dark,x,y,s,mid,contrast
def inventory(root=HOME/"resultats"):
    return load_rows(root/"42-traverses/locations.csv")

def dev(root=HOME/"resultats"):
    return [r for r in inventory(root) if r["part"]=="fit"and r["group"]=="B"]

def regions(r,dx=0,dy=0,cut=.49):
    m,x,y,s,c,contrast=where(r,dx,dy)
    h,w=m.shape
    center,lo,hi=band(-m,-cut,c-30,c+30,.63,13)
    # Identify the rightmost of two tall stems to the left. Fit their
    # spacing and both vertical strokes first. No indication of the side
    # of the crossbar enters this operation.
    ink=m>cut
    score=np.convolve(ink[lo:hi].sum(axis=0),[.1,.2,.4,.2,.1],mode="same")
    high=ink[max(0,center-39):center+5].sum(axis=0)
    vert=np.convolve(high,[.1,.2,.4,.2,.1],mode="same")
    goal=c-45*s
    centers=np.arange(max(5,c-76),c-20)
    sep=15 if r["prefix"][-1]=="k"else 19
    ids=centers[:,None]-np.arange(8,27)
    first=vert[np.clip(ids,0,w-1)]-.46*np.abs(np.arange(8,27)-sep)
    first[ids<0]=-100
    pair=vert[centers]+.8*first.max(axis=1)-.38*np.abs(centers-goal)
    stem=centers[pair.argmax()]
    a0=stem+round(20*s)
    # Average anchor from the stems with a weaker one from both sides of the box.
    b0=round(.74*(a0+23*s)+.26*(c-2))
    spacing=round(23*s)
    def peak(mid,tol,slope):
        q=np.arange(max(5,mid-tol),min(w-6,mid+tol)+1)
        return int(q[np.argmax(score[q]-slope*np.abs(q-mid))])
    b=peak(b0,11,.36)
    a=peak(round(.60*(b-spacing)+.40*a0),8,.33)
    d=peak(b+spacing,8,.33)
    ys,xs=np.nonzero(m[lo:hi,a-4:d+6]>cut)
    if len(ys)<15:
        base=center
    else:base=lo+round(float(np.median(ys)))
    return m,x,y,s,c,contrast,center,base,int(a),int(b),int(d),score

def measure(r,dx=0,dy=0,cut=.49):
    m,x,y,s,c,contrast,center,base,a,b,d,signal=regions(r,dx,dy,cut)
    merged={}
    ml=(a+b)//2;mr=(b+d)//2
    def features(z,width):
        h,w=m.shape
        lo=max(0,base-16)
        hi=min(h,base)
        half=max(5,min(10,round(.35*width)))
        dark=m[lo:hi,z-half:z+half+1]
        if not dark.size:raise ArithmeticError("empty window")
        best=dark[:,0]
        for j in range(1,dark.shape[1]):
            best=np.minimum(dark[:,j],np.maximum.reduce([np.r_[best[0],best[:-1]],best,np.r_[best[1:],best[-1]]]))
        path=float(best.max())
        bridge=np.percentile(dark.max(axis=0),10)
        core=np.clip(dark,0,1).mean(axis=1)
        level=np.convolve(core,[.25,.5,.25],mode="valid").max()
        tr=np.clip(dark,0,1)
        xx=np.arange(tr.shape[1]);hh=tr.shape[0]
        lines=[]
        for delta in (-.29,-.16,0.,.16,.29):
            shape=np.rint((xx-half)*delta).astype(int)
            iy=np.arange(0,hh)[:,None]+shape
            v=np.where((iy<0)|(iy>=hh),0,tr[np.clip(iy,0,hh-1),xx])
            vals=.55*v.mean(axis=1)+.45*np.convolve(v.mean(axis=1),[.25,.5,.25],mode="same")
            lines.append(float(vals.max()))
        gap=1-float((dark.max(axis=0)>cut).mean())
        return dict(level=level,path=path,bridge=bridge,line=max(lines),support=1-gap)
    left=features(ml,b-a)
    right=features(mr,d-b)
    ob=dict(w=m.shape[1],h=m.shape[0],scale=round(s,4),contrast=round(contrast,2),mid=x+c,
            a=x+a,b=x+b,d=x+d,base=y+base,middle=y+center,peak=round(min(signal[a],signal[b],signal[d]),3),
            left=x+ml,right=x+mr)
    for k in left:
        ob["left_"+k]=round(float(left[k]),5)
        ob["right_"+k]=round(float(right[k]),5)
        ob[k]=round(float(right[k]-left[k]),5)
    return ob
