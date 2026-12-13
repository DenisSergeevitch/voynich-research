"""A literal tabulation of positive and empty-block solutions on small texts."""
from __future__ import annotations
import sys, tempfile, unittest, random, subprocess
from pathlib import Path
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows

def oracle(s):
    out=set()
    n=len(s)
    # Choose the four lengths from total length, with no square indexing.
    for a in range(n//2+1):
        for b in range((n-2*a)//3+1):
            for c in range((n-2*a-3*b)//4+1):
                for d in range((n-2*a-3*b-4*c)//2+1):
                    if not(b+c and d+c):continue
                    nx=b+c;ny=a+b+c+d;nz=c+d;nw=a+b+c
                    m=nx+ny+nz+nw
                    for i in range(n-m+1):
                        x=s[i:i+nx]
                        y=s[i+nx:i+nx+ny]
                        z=s[i+nx+ny:i+m-nw]
                        w=s[i+m-nw:i+m]
                        A=y[:a];B=x[:b];C=x[b:];D=z[:d]
                        if y==A+B+D+C and z==D+C and w==A+B+C:
                            out.add((i,a,b,c,d))
    return out

def planted(A,B,C,D):
    return B+C+A+B+D+C+D+C+A+B+C
def actual(exe,tmp,s):
    inp=tmp/"input";path=tmp/"output";log=tmp/"details"
    inp.write_text("".join(str(j)+" "+t+"\n"for j,t in enumerate(s)))
    subprocess.run([exe,inp,path,log],check=True)
    rows=load_rows(log)
    groups={(j,r):set()for j in range(len(s))for r in (0,1)}
    with path.open()as f:
        for line in f:
            j,r,*z=map(int,line.split())
            groups[j,r].add(tuple(z))
    for row in rows:
        j=int(row["book"]);rev=int(row["reverse"])
        assert len(groups[j,rev])==int(row["hits"])
    return groups

class Tandems(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.dir=Path(cls.tmp.name);cls.exe=compile_cpp("tandem",cls.dir)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_all(self):
        texts=["".join(t)for n in range(1,10)for t in product("ab",repeat=n)]
        rng=random.Random(6589)
        texts.extend("".join(rng.choices("abc",k=n))for n in range(10,27)for _ in range(5))
        texts+=["a"*25,"bob"*8,"abba"*5,"bbbabababaaa",planted("a","aa","aaa","a"),
                planted("r","od","cde","t"),planted("","px","ab",""),planted("aab","ax","","i")]
        got=actual(self.exe,self.dir,texts)
        for (i,r),values in got.items():
            s=texts[i][::-1]if r else texts[i]
            self.assertEqual(oracle(s),values,s)
    def test_large(self):
        rng=random.Random(4903)
        trials=[];expected=[]
        for i in range(100):
            lengths=[rng.randint(1,75)for _ in range(4)]
            a,b,c,d=lengths
            words=["".join(rng.choices("abcde",k=n))for n in lengths]
            s="zz"+planted(*words)+"xxx"
            trials.append(s[::-1]if i%2 else s)
            expected.append((2,a,b,c,d))
        got=actual(self.exe,self.dir,trials)
        for i,z in enumerate(expected):self.assertIn(z,got[i,i%2])

if __name__=="__main__":unittest.main()
