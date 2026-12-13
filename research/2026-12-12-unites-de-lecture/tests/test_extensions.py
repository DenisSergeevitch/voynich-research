"""Independently test continuation and true word boundaries on hidden constructions."""
from __future__ import annotations
import random,sys,tempfile,unittest,subprocess
from itertools import product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows
from blocks108 import parts,values,predict,words,as_bytes
from grid import render
SIGN="qokCedyar"
FORMS="okedy qokCedy Cedy qokedy okar Cdy okar Car".split()
def build(t):return [render(w,t)for w in FORMS]

class Continuation(unittest.TestCase):
    def test_integrated(self):
        rng=random.Random(76119)
        cases=[];inp=[];reg=[];cuts=[]
        for lang,alphabet in (("dense","ab"),("open","abcdefghiklmnop")):
            for j in range(35):
                table={c:"".join(rng.choices(alphabet,k=rng.randint(1,5)))for c in SIGN}
                a,b,c,d=map(len,[table["q"],table["o"]+table["k"],table["e"]+table["d"]+table["y"],table["C"]])
                rev=j%2
                clean=build(table)
                text="prefix"+"".join(clean)+"suffix"
                ix=len(cases)
                inp.append(f"{ix} "+(text[::-1]if rev else text))
                cases.append((rev,table,text,clean,(6,a,b,c,d)))
        with tempfile.TemporaryDirectory()as td:
            tmp=Path(td);exe=compile_cpp("tandem",tmp)
            a=tmp/"in";b=tmp/"out";c=tmp/"log"
            a.write_text("\n".join(inp)+"\n")
            subprocess.run([exe,a,b,c],check=True)
            rows=load_rows(c)
            predicted={tuple(map(int,line.split()))for line in b.read_text().splitlines()}
            for i,(rev,table,s,clean,z)in enumerate(cases):
                self.assertIn((i,rev,*z),predicted)
                pos=z[0];A,B,C,D,raw=parts(s,*z)
                self.assertEqual(tuple(clean[:4]),raw)
                self.assertIn(tuple(table[c]for c in SIGN[:7]),set(values(A,B,C,D,True)))
                p=pos+sum(map(len,raw))
                level=int(rows[2*i+rev]["levels"])
                q=list(predict(s,p,B,C,D,True,1<<level))
                target=(len(table["e"]),len(table["a"]+table["r"]),tuple(map(len,clean[4:7])),1,len(clean[-1]))
                self.assertIn(target,{t[:-1]for t in q})
                fingerprint=as_bytes([6]+list(map(len,clean))+[6],len(s))
                self.assertTrue(words(pos,tuple(map(len,clean)),fingerprint))
                hurt=fingerprint.copy();hurt[p]=0
                self.assertFalse(words(pos,tuple(map(len,clean)),hurt))
    def test_all_cuts(self):
        for B,C,D,trail in [("a","bc","d","adadadadadad"),("ao","ob","b","aobaoaobao"),
                 ("abc","xyz","t","abcdefgtyzabcdeftdef"),("aa","aaa","a","a"*22),
                 ("abb","ab","","abbabbabbabb"),("","aaa","","a"*15)]:
            for pos in [True,False]:
                if pos and (len(B)<2 or len(C)<3 or not D):continue
                expected=set()
                for v in values("q",B,C,D,pos):
                    for m in range(1,len(trail)+1):
                        b=trail[:m]
                        if not b.startswith(B):continue
                        for h in range(len(B)+int(pos),m+1-int(pos)):
                            t=dict(zip(SIGN,(*v,b[len(B):h],b[h:]),strict=True))
                            gg=build(t)[4:]
                            if not all(gg[:3])or not trail.startswith("".join(gg[:3])):continue
                            nine=int(bool(gg[3])and trail.startswith("".join(gg)))
                            expected.add((tuple(t.values()),nine))
                got=list(predict(trail,0,B,C,D,pos,len(trail)))
                self.assertEqual(sum(r[-1]for r in got),len(expected))
                self.assertEqual(sum(r[-1]*r[3] for r in got),sum(z[1] for z in expected))
if __name__=="__main__":unittest.main()
