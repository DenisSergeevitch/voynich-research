"""Read fixed references, check every candidate and test slots 6 through 9 on f108r."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
from itertools import accumulate,combinations,chain
from math import comb
import subprocess,argparse,csv
from study import HOME,folder,dump,read,load_rows,save,digest,compile_cpp
from lexicons import each_original
from siena import books
from sequences import ud_sentences

def references(root):
    for r,raw,a,b in each_original(root):
        yield "library",r["index"],r["language"],a,b
    for code,d in books().items():
        yield "ALIM",str(code),"latin",d["words"],d["split"]
    for k in sorted(read(HOME/"EXTENSION.json")["files"]):
        if k.endswith(".conllu"):
            for j,a in enumerate(ud_sentences(k),1):
                yield "UD",f"{k}#{j}","latin"if "la_"in k else "italien",a,a

def generate(tmp,root):
    path=tmp/"books.txt";registry=[];bound=tmp/"limits.txt"
    with path.open("x") as f,bound.open("x")as g:
        for j,(kind,ref,language,u,v)in enumerate(references(root)):
            text="".join(u)
            assert text=="".join(v) and text and text.isascii() and text.isalpha()
            print(j,text,file=f)
            print(" ".join(str(len(x))for x in u),file=g)
            print(" ".join(str(len(x))for x in v),file=g)
            registry.append(dict(id=j,section=kind,reference=ref,language=language,n=len(text),
                            standard=len(u),split=len(v),sha256=digest(text.encode())))
    return path,bound,registry

def as_bytes(lens,n):
    b=bytearray(n+1)
    for i in accumulate(lens,initial=0):b[i]=1
    assert b[0]==b[n]==1
    return b
def words(pos,widths,b):
    if not b[pos]:return False
    for size in widths:
        if not b[pos+size]or b.count(1,pos+1,pos+size):return False
        pos+=size
    return True

def start(tmp,path,bound,exe):
    output=tmp/"locations.txt";log=tmp/"counts.csv"
    subprocess.run([exe,path,output,log],check=True)
    return output,load_rows(log)

def lengths(n,k,positive):
    if positive:return comb(n-1,k-1)if n>=k else 0
    return comb(n+k-1,k-1)

def values(A,B,C,D,positive):
    n=1 if positive else 0
    if len(A)<n or len(D)<n:return
    for i in range(n,len(B)-n+1):
        for j in range(n,len(C)-2*n+1):
            for h in range(j+n,len(C)-n+1):
                yield A,B[:i],B[i:],D,C[:j],C[j:h],C[h:]

def predict(s,end,B,C,D,positive,limit):
    # Terms 6 and 8 coincide with Y=okar. Their separation is G=chdy.
    # Term 9 has the exact suffix ar of Y, after a known ch. Term 7 uses
    # the suffix dy of C, so a single split gives e and all remaining d,y.
    n=int(positive)
    if not s.startswith(B,end):return
    for j in range(n,len(C)-2*n+1):
        g=D+C[j:]
        if not g:continue
        lo=max(1,len(B)+2*n)
        hi=min(limit,(len(s)-end-len(g))//2)
        # limit is strictly above every possible length of a repeated block,
        # by equality classes in the compiled index.
        for m in range(lo,hi+1):
            stop=end+2*m+len(g)
            if not s.startswith(g,end+m):continue
            y=s[end:end+m]
            if not s.startswith(y,end+m+len(g)):continue
            f=y[len(B):]
            tail=D+f
            ninth=int(bool(tail)and s.startswith(tail,stop))
            ways=lengths(len(B),2,n)*lengths(len(C)-j,2,n)*lengths(len(f),2,n)
            assert ways>0
            yield j,len(f),(m,len(g),m),ninth,len(tail),ways

def parts(s,pos,a,b,c,d):
    x=s[pos:pos+b+c];l=s[pos+len(x):pos+len(x)+a+b]
    z=s[pos+len(x)+len(l):pos+len(x)+len(l)+d+c]
    A=l[:a];B=l[a:];C=x[b:];D=z[:d]
    assert (len(A),len(B),len(C),len(D))==(a,b,c,d)
    raw=(B+C,A+B+D+C,D+C,A+B+C)
    span="".join(raw)
    assert all(raw)and s[pos:pos+len(span)]==span
    return A,B,C,D,raw

def analyse(tmp,output,path,bound,log,registry):
    index=defaultdict(list)
    with output.open()as f:
        for line in f:
            j,rev,*z=map(int,line.split());index[j,rev].append(tuple(z))
    stats=Counter();frag=[];extended=[];by_level=Counter()
    with path.open()as file,bound.open()as sizes:
        for j,line in enumerate(file):
            num,t=line.split()
            assert int(num)==j and registry[j]["sha256"]==digest(t.encode())
            n=len(t)
            limits=[as_bytes(map(int,next(sizes).split()),n)for _ in (0,1)]
            for rev in (0,1):
                l=log[2*j+rev]
                assert (int(l["book"]),int(l["reverse"]))==(j,rev)
                locations=index[j,rev]
                assert len(locations)==len(set(locations))==int(l["hits"])
                s=t[::-1]if rev else t
                masks=[b[::-1]if rev else b for b in limits]
                for z in sorted(locations):
                    pos,a,b,c,d=z
                    A,B,C,D,raw=parts(s,*z)
                    widths=tuple(map(len,raw))
                    end=pos+sum(widths)
                    minzeros=int(a==0)+max(2-b,0)+max(3-c,0)+int(d==0)
                    npos=lengths(b,2,True)*lengths(c,3,True)*int(bool(a and d))
                    choices=lengths(b,2,False)*lengths(c,3,False)
                    assert npos>0 if minzeros==0 else npos==0
                    whole,split=(int(words(pos,widths,h))for h in masks)
                    distinct=len(set(raw));diverse=0
                    for vals in values(A,B,C,D,False):
                        if len(set(vals))==7:diverse+=1
                    low,high=(n-end,n-pos)if rev else (pos,end)
                    item=dict(id=len(frag)+1,book=j,reverse=rev,origin=low,stop=high,
                          A=a,B=b,C=c,D=d,length=end-pos,distinct=distinct,shortest=minzeros,
                          keys=choices,all_written=npos,all_distinct=diverse,standard=whole,split=split)
                    ext=Counter()
                    for u,v,w,ninth,length,ways in predict(s,end,B,C,D,False,1<<int(l["levels"])):
                        h=end+sum(w)
                        final=h+length*ninth
                        # Number of assignments to nonempty individual signs.
                        yes=int(a>0 and d>0 and u>0)*lengths(b,2,True)*lengths(c-u,2,True)*lengths(v,2,True)
                        assert ways>=yes>=0
                        ext[8]+=ways;ext[9]+=ways*ninth
                        standard8,split8=(int(words(pos,widths+w,mask))for mask in masks)
                        standard9,split9=(ninth and int(words(pos,widths+w+(length,),mask))for mask in masks)
                        extended.append(dict(id=item["id"],e=u,ar=v,eighth=1,ninth=ninth,ways=ways,
                               standard8=standard8,split8=split8,standard9=standard9,split9=split9,
                               written=yes,stop=final if not rev else n-final))
                    item.update(through8=ext[8],through9=ext[9])
                    frag.append(item)
                    for name in ("every",registry[j]["section"]):
                        for kind,valid in (("no_spaces",True),("standard",whole),("split",split)):
                            if valid:
                                stats[name,kind,rev,minzeros,distinct]+=1
    assert sum(int(d["hits"])for d in log)==len(frag)and len(log)==2*len(registry)
    agg=[dict(collection=k[0],mode=k[1],reverse=k[2],least_silent=k[3],distinct=k[4],
              events=n)for k,n in sorted(stats.items())]
    return frag,extended,agg

def run(tmp,out,root=HOME/"resultats"):
    exe=compile_cpp("tandem",tmp)
    path,bound,reg=generate(tmp,root)
    result,log=start(tmp,path,bound,exe)
    f,x,z=analyse(tmp,result,path,bound,log,reg)
    stats=dict(documents=len(reg),letters=sum(int(t["n"])for t in reg),events=len(f),
               squares=sum(int(i["squares"])for i in log),mirrors=sum(int(i["mirrors"])for i in log),
               minimum=min(r["shortest"]for r in f),positive=sum(r["all_written"]for r in f),
               distinct7=sum(r["all_distinct"]for r in f),distinct4=sum(r["distinct"]==4 for r in f),
               split=sum(r["split"]for r in f),standard=sum(r["standard"]for r in f),
               through8=sum(r["through8"]>0 for r in f),through9=sum(r["through9"]>0 for r in f),
               max_length=max(r["length"]for r in f))
    out=folder(out)
    for name,rows in (("references",reg),("coverage",log),("hits",f),("summary",z),("extensions",x)):
        save(out/(name+".csv"),rows,columns=list(rows[0])if rows else ["id"])
    dump(out/"results.json",stats)
    print(stats,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tmp",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out)
