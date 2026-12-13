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
    # central stroke of three curves. Allow a small displacement of its body.
    dist=np.arange(w)-c
    vert=(m[lo:hi]>cut).sum(axis=0)
    score=np.convolve(vert,np.array([.1,.2,.4,.2,.1]),mode="same")
    def peak(mid,tol,slope):
        q=np.arange(max(0,mid-tol),min(w,mid+tol+1))
        return q[np.argmax(score[q]-slope*np.abs(q-mid))]
    spacing=round(23*s)
    b=peak(c-3,11,.44)
    a=peak(b-spacing,8,.36)
    d=peak(b+spacing,8,.36)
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
