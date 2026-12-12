"""Locate the penultimate body before a final l/r without looking at the disputed sign."""
from __future__ import annotations
from collections import Counter,defaultdict
import math
import numpy as np
from study import HOME
from ink import photo,family,band,rect

def measure_end(r,portion=.49):
    roi,contrast,white=photo(r)
    x0,y0,x1,y1=rect(r)
    h,w=roi.shape
    cut=white-portion*contrast
    n,labels,stats,cents=family(roi,cut)
    # Body of final stroke. Lower two-thirds generally contain the target.
    y,lo,hi=band(roi,cut,w-74,w,.65,13)
    xref=w-52
    candidates=[]
    for k,(x,b,dx,dy,pixels) in enumerate(stats[1:],1):
        x,b,dx,dy,pixels=map(int,(x,b,dx,dy,pixels))
        xmid=x+(dx-1)/2;ymid=b+(dy-1)/2
        if not(9<=dx<=46 and 9<=dy<=35 and pixels>=42):continue
        if abs(xmid-xref)>25 or abs(ymid-y)>21:continue
        cost=abs(xref-xmid)+.83*abs(y-ymid)+.41*abs(dy-20)+.16*abs(dx-26)
        candidates.append((cost,k,x,b,dx,dy,pixels))
    default=dict(placed=0,w=0,h=0,x=0,y=0,area=0,merit=0.,cut=round(cut,2),contrast=round(contrast,2))
    if not candidates or contrast<27:return default,None
    cost,k,x,b,dx,dy,pixels=min(candidates)
    masked=labels[b:b+dy,x:x+dx]==k
    yy,xx=np.nonzero(masked)
    # Pool counts of connected dark pixels in relative coordinates, no resampling of scans.
    cy=(yy+.5)/dy;cx=(xx+.5)/dx
    def hist(nx,ny):
        q=np.bincount((cy*ny).astype(int)*nx+(cx*nx).astype(int),minlength=nx*ny)
        return (q*(nx*ny)/(dx*dy)).tolist()
    result=dict(placed=1,w=dx,h=dy,x=x0+x,y=y0+b,area=pixels,merit=round(cost,3),
                cut=round(cut,2),contrast=round(contrast,2))
    return result,np.array(hist(6,5)+hist(4,3)+[dx/dy,pixels/(dx*dy),cx.mean(),cy.mean(),
                    np.mean((cx-.5)*(cy-.5))*8],float)

def ridge(train,test,ridge=1.):
    # Balanced class weights. The intercept is unpenalised by centering.
    X=np.array([v for v,label in train])
    y=np.array([1 if label=="a" else -1 for v,label in train])
    if min(sum(y==1),sum(y==-1))<3:return [None]*len(test)
    w=np.where(y==1,.5/(y==1).sum(),.5/(y==-1).sum())
    mu=(w@X)
    z=X-mu
    W=np.linalg.solve((z.T*w)@z+ridge*np.eye(z.shape[1]),z.T@(w*y))
    return [round(float(v),9)for v in (np.asarray(test)-mu)@W] if len(test) else []

def auc(pos,neg):
    return sum((x>y)+.5*(x==y) for x in pos for y in neg)/(len(pos)*len(neg)) if pos and neg else None

def summary(q):
    a=[v for v,c in q if c=="a"];o=[v for v,c in q if c=="o"]
    pa=sum(x>0 for x in a);po=sum(x<0 for x in o)
    return dict(a=len(a),o=len(o),correct_a=pa,correct_o=po,AUC=auc(a,o),
            balanced=(pa/len(a)+po/len(o))/2 if a and o else None)
