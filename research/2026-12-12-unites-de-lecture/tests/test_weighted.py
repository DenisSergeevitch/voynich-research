"""Independent Cartesian-product oracle for weighted nonempty tables."""
from __future__ import annotations
import tempfile,sys,unittest,itertools,random,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows
from inventories import export

A="qokCedy"
def cuts(s,n):
    for b in itertools.combinations(range(1,len(s)),n-1):
        yield tuple(s[i:j]for i,j in zip((0,)+b,b+(len(s),)))

def actual(exe,tmp,lex,weights,caps):
    folder=tmp
    src=export(folder/"letters.txt",lex,["qo"])
    q=folder/"query.txt";table=folder/"table.csv";counts=folder/"counts.csv"
    q.write_text(" ".join(map(str,caps))+"\n"+"".join(s+" "+" ".join(map(str,z))+"\n"for s,z in weights.items()))
    subprocess.run([exe,src,q,table,counts],check=True)
    rows=load_rows(table)
    assert sum(int(r["accepted"])for r in load_rows(counts))==len(rows)
    observed={(int(r["reverse"]),tuple(r["values"].split(".")[:-1])):
          tuple(int(r[t])for t in ("frequent","sheet","all"))for r in rows}
    assert len(observed)==len(rows)
    return observed

def oracle(lex,weights,caps):
    expected={}
    for rev in (0,1):
        words={w[::-1] if rev else w for w in lex}
        right={p[1:]:set()for w in words for p in cuts(w,4)}
        for w in words:
            for p in cuts(w,4):right[p[1:]].add(p[0])
        for w in words:
            for q,o,k,e,d,y in cuts(w,6):
                for c in right.get((e,d,y),()):
                    t=(q,o,k,c,e,d,y)
                    key=dict(zip(A,t,strict=True))
                    failed=[r for s,r in weights.items() if "".join(key[u]for u in s)not in words]
                    cost=tuple(sum(r[i]for r in failed)for i in range(3))
                    if any(x<=b for x,b in zip(cost,caps,strict=True)):expected[rev,t]=cost
    return expected

class TestBudget(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=tempfile.TemporaryDirectory()
        cls.exe=compile_cpp("weighted",Path(cls.d.name))
    @classmethod
    def tearDownClass(cls):cls.d.cleanup()
    def test_random(self):
        fields="dy Cedy qokedy qoky Cdy Cey qokCedy qokCdy oky okedy qey qo okeody qok Ced dyCedy Cokedy oCdy qoCy".split()
        rng=random.Random(371664)
        for rep in range(10):
            caps=(2,6,11)
            ws={s:((13,13,13)if s in ("Cedy","qokedy")else tuple(rng.randrange(6)for _ in caps))for s in fields}
            rev=rep%2
            v=tuple("".join(rng.choices("abc",k=1+(rep%4==3 and j in (0,3,6))))for j in range(7))
            t=dict(zip(A,v,strict=True))
            lookup=lambda s:"".join(t[c]for c in s)[::-1 if rev else 1]
            lex={lookup(s)for s in fields if s not in ("okeody","Ced")}
            lex.update("".join(rng.choices("abc",k=rng.randrange(1,9)))for _ in range(14))
            with tempfile.TemporaryDirectory() as name:
                got=actual(self.exe,Path(name),lex,ws,caps)
            expect=oracle(lex,ws,caps)
            self.assertIn((rev,v),expect)
            self.assertEqual(got,expect)
    def test_dense(self):
        lex={"".join(p) for n in range(1,8) for p in itertools.product("ab",repeat=n)}
        ws={s:(2,4,6)for s in ("Cedy","qokedy","qokCedy","qokCdy","kedy","okok","Ceody","Cey","yCok")}
        caps=(1,2,5)
        with tempfile.TemporaryDirectory() as name:
            got=actual(self.exe,Path(name),lex,ws,caps)
        self.assertEqual(got,oracle(lex,ws,caps))
        self.assertEqual(len(got),256)
if __name__=="__main__":unittest.main()
