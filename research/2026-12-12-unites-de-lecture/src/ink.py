"""Pixel measurements from unmodified images. Never export a rewritten facsimile."""
from __future__ import annotations
from itertools import groupby
from functools import lru_cache
from pathlib import Path
from collections import Counter
import math
import numpy as np
import cv2
from study import HOME,EXTRA,EXTERNAL,load_rows,read,digest
from image_sources import native

cv2.setNumThreads(1)
@lru_cache(maxsize=2)
def raster(page):
    notes=read(HOME/"IMAGES.json")["notes"]
    row=notes[page] if page in notes else read(HOME/"REPLICATION.json")["notes"][page]
    path=native(row)
    if digest(path.read_bytes())!=row["native_sha256"]:raise ValueError(page)
    img=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
    assert list(img.shape)==[row["height"],row["width"]]
    img.setflags(write=False)
    return img

def inventory(root,pilot):
    return [r for r in load_rows(root/"12-localisation/slots.csv")
          if (pilot is None or int(r["pilot"])==int(pilot)) and r["sample"] in ("valid","query")]

def rect(r):return tuple(int(r[k]) for k in ("x0","y0","x1","y1"))

def photo(r):
    y=raster(r["page"])
    x0,y0,x1,y1=rect(r)
    if not 0<=x0<x1<=y.shape[1] or not 0<=y0<y1<=y.shape[0]:
        raise ValueError("Outside image")
    roi=y[y0:y1,x0:x1]
    black,white=np.percentile(roi,[3,80])
    contrast=float(white-black)
    return roi,contrast,float(white)

def family(roi,threshold):
    n,labels,stats,centroid=cv2.connectedComponentsWithStats((roi<threshold).astype("uint8"),8)
    return n,labels,stats,centroid

def band(roi,threshold,start,finish,portion,half):
    n=roi.shape[0];h,w=roi.shape
    ink=(roi[:,max(0,start):min(finish,w)]<threshold)
    score=ink.sum(axis=1)
    where=np.arange(max(0,int(h*portion-.24*h)),min(h,int(h*portion+.24*h+1)))
    weights=np.convolve(score,np.ones(min(2*half+1,n)),mode="same")
    pos=int(where[np.argmax(weights[where]-.22*(finish-start)*np.abs(where-portion*h))])
    return (pos,max(0,pos-half),min(h,pos+half+1))

def blanks(v):
    return max((len(list(g)) for k,g in groupby(v) if k),default=0)

def measure(r,portion=.49):
    # No branch here on the c/cc/C category, nor the length of the target reading.
    roi,contrast,white=photo(r)
    x0,y0,x1,y1=rect(r)
    h,w=roi.shape
    cut=white-portion*contrast
    prefix,suffix=r["context"].split(".")
    a={"qok":108,"qot":108,"ok":64,"ot":64,"k":39,"t":39}[prefix]
    b={"dy":64,"y":36}[suffix]
    mm=(a+21)/(a+42+b)
    mid=round(w*mm)
    # Follow the lower body of the glyphs rather than the high ascenders.
    y,lo,hi=band(roi,cut,mid-30,mid+29,.635,13)
    vals=(roi[lo:hi]<cut)
    vert=vals.sum(axis=0)
    possible=range(max(4,mid-13),min(w-5,mid+14))
    # Column gap around the putative contact between the two strokes.
    signal=(vert<=1)
    mn=max(0,mid-11);mx=min(w,mid+12)
    gap=blanks(signal[mn:mx])
    support=max(vert[mn-10:mid],default=0)>3 and max(vert[mid:mx+10],default=0)>3
    # Darkest horizontal contact path between two neighborhoods.
    lim=roi[lo:hi,mn:mx].astype(float)
    darkness=(white-lim)/max(contrast,1.)
    path=darkness[:,0]
    for j in range(1,darkness.shape[1]):
        best=np.maximum.reduce([np.r_[path[0],path[:-1]],path,np.r_[path[1:],path[-1]]])
        path=np.minimum(best,darkness[:,j])
    clr=darkness.max(axis=0)
    ywin=roi[lo:hi]
    win=min(24,int(w*.14))
    band_left=int(max(0,mid-win));band_right=int(min(w-1,mid+win))
    a0=np.flatnonzero(vert[:max(0,w//3)]>2)
    b0=np.flatnonzero(vert[2*w//3:]>2)
    width=int(b0.max()+2*w//3-a0.min()+1) if len(a0) and len(b0) else -1
    return dict(contrast=round(contrast,2),cut=round(cut,2),box=w,width=width,
              m=x0+mid,y=y0+y,left=x0+mn,right=x0+mx,top=y0+lo,bottom=y0+hi,
              gap=gap,zero=blanks(vert[mn:mx]==0),support=int(support),
              path=round(float(path.max()),4),light=round(float(min(clr)),4),
              flux=round(float(np.quantile(clr,.2)),4),
              air=int(np.count_nonzero(signal[band_left:band_right])),
              joined=int(gap==0),valid=int(support and contrast>=27 and width>0))
