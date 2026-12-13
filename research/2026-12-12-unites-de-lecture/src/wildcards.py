"""Enumerate every fixed part of a table in which one unit may emit anything."""
from __future__ import annotations
from pathlib import Path
from collections import Counter,defaultdict
import argparse,subprocess
from study import HOME,load_rows,save,dump,folder,compile_cpp
from panel7 import key,info,ALPH
from more_letters import sets
from budgets import data
from without_y import Flexible,contains
from grid import render
from inventories import export,series

class SpanIndex(Flexible):
    """Preserve first-witness order for *literal* by searching disjoint words."""
    def __init__(self,pool,rev):
        super().__init__(pool,rev)
        self.joined="|".join(self.a)
    def lookup(self,pieces):
        if len(pieces)!=3 or pieces[0] or pieces[-1]or not pieces[1]:
            return super().lookup(pieces)
        if pieces in self.cache:return self.cache[pieces]
        mid=pieces[1]
        assert mid.isalpha()and mid.isascii()
        i=self.joined.find(mid)
        if i<0:z=""
        else:
            low=self.joined.rfind("|",0,i)+1
            high=self.joined.find("|",i+len(mid))
            z=self.joined[low:None if high<0 else high]
        self.cache[pieces]=z
        return z

def enumerate_all(exe,path,tmp,label,todo):
    file=tmp/(label+"-query.txt")
    keys=tmp/(label+"-keys.csv")
    counts=tmp/(label+"-sizes.csv")
    with file.open("x") as f:
        for rev in (0,1):
            for var,words in todo.items():print(var,rev,len(words),*words,file=f)
    subprocess.run([exe,path,file,keys,counts],check=True)
    rows=load_rows(keys);log=load_rows(counts)
    assert len(log)==2*len(todo)
    assert len(set(tuple(r.values())for r in rows))==len(rows)
    expected={(r["id"],r["reverse"]):int(r["count"])for r in log}
    assert Counter((r["id"],r["reverse"])for r in rows)==Counter(expected)
    print(label,expected,flush=True)
    return rows,log

def matches(w,letter,t,index,pool,rev):
    if letter not in w:
        q=info(w,t,rev)
        return q if q in pool else ""
    pieces=tuple(render(s,t)for s in w.split(letter))
    match=index.lookup(pieces)
    if match:
        assert contains(match,pieces)
        output=match[::-1]if rev else match
        assert output in pool
        return output
    return ""

def evaluate(tag,pool,rows,ws,base):
    ans=[];claimed=[]
    for rev in (0,1):
        flex=SpanIndex(pool,rev)
        for j,r in enumerate(rows,1):
            if int(r["reverse"])!=rev:continue
            wild=r["id"]
            t=key(r["values"])
            assert {u for u in ALPH if not t[u]}=={wild}
            fixed={w:info(w,t,rev)for w in ws if wild not in w}
            assert set(fixed[w]for w in base[wild])<=pool
            predictions={w:matches(w,wild,t,flex,pool,rev)for w in ws}
            row=dict(inventory=tag,id=j,variable=wild,reverse=rev,values=r["values"],
                distinct_signs=len(set(t.values()))-1,letters="".join(sorted(set("".join(t.values())))),
                fixed_types=len(base[wild]),fixed_distinct=len({fixed[w]for w in base[wild]}))
            for label,i in (("sheet",1),("all",2)):
                fail=[w for w,ranks in ws.items() if ranks[i]and not predictions[w]]
                row[label+"_miss"]=len(fail)
                row[label+"_lost"]=sum(ws[w][i]for w in fail)
                row[label+"_fails"]=" ".join(fail)
                row[label+"_fixed"]=sum(wild not in w for w in fail)
            row["pair"]=int(bool(predictions["qokCedy"] and predictions["qokeCedy"]))
            row["overlap"]=" ".join(v or "-" for v in (predictions[w]for w in ("qokCedy","qokeCedy","kedy")))
            ans.append(row)
            if row["sheet_miss"]==0 or (wild=="y"and row["pair"] and tag=="plus"):
                for w,y in predictions.items():
                    claimed.append(dict(inventory=tag,id=j,variable=wild,units=w,repeat=ws[w][1],
                        n=ws[w][2],pattern="*".join(render(s,t)for s in w.split(wild)),sample=y))
        print(tag,rev,len(ans),len(flex.cache),flush=True)
        del flex
    return ans,claimed

def run(tmp,out,root=HOME/"resultats",source=None):
    pools=sets(source,root)
    pools=dict(new=pools["plus"]-{"ferare"},**pools)
    ws=data()
    subsets={c:[w for w,r in ws.items()if c not in w and r[1]]for c in ALPH}
    base_path=export(tmp/"new.txt",pools["new"],series(root)[0])
    exe=compile_cpp("all_subkeys",tmp)
    counts=[];tables=[];shown=[];summary=[]
    for tag,pool in pools.items():
        active={"new":"ey","plus":"y","expanded":ALPH}[tag]
        todo={k:subsets[k]for k in active}
        rows,log=enumerate_all(exe,base_path if tag=="new"else source/(tag+".txt"),tmp,tag,todo)
        counts.extend(dict(inventory=tag,**r)for r in log)
        if tag=="new":
            for k,title in (("y","72-finale"),("e","73-courbe")):
                earlier={(r["reverse"],r["values"])for r in load_rows(root/title/"keys.csv")if r["inventory"]==tag}
                assert earlier=={(r["reverse"],r["values"])for r in rows if r["id"]==k}
        ans,claimed=evaluate(tag,pool,rows,ws,subsets)
        tables.extend(ans);shown.extend(claimed)
        for c in active:
            part=[r for r in ans if r["variable"]==c]
            for level in ("sheet","all"):
                eligible=[r for r in part if not r[level+"_fixed"]]
                good=[r for r in part if not r[level+"_miss"]]
                summary.append(dict(inventory=tag,variable=c,scope=level,fixed=len(eligible),
                    reverse=sum(r["reverse"]for r in eligible),pair=sum(r["pair"]for r in eligible),
                    exact=len(good),exact_reverse=sum(r["reverse"]for r in good),
                    max_unit_values=max((r["distinct_signs"]for r in good),default=""),
                    best_loss=min((r[level+"_lost"]for r in eligible),default=""),
                    minimum=min((r[level+"_miss"]for r in eligible),default="")))
    out=folder(out)
    for name,arr in (("log",counts),("tables",tables),("samples",shown),("summary",summary)):save(out/(name+".csv"),arr)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("tmp","out","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(folder(a.tmp),a.out,source=a.source)
