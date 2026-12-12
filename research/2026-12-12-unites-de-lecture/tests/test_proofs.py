import sys,unittest,itertools,tempfile,subprocess,random
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from proofs import shortest,smallest_clauses,compile_cpp,load_rows
from inventories import export
from grid import render,SIGNS,LABELS

Q=LABELS+("dy","kEdy","kedy","okeody","oky","oty","qoky","qoty","tedy","y","qokeody")
def evaluate(vals,words):
    key=dict(zip(SIGNS,vals,strict=True))
    return sum(1<<i for i,w in enumerate(Q)if render(w,key)not in words)

def tag(vals):
    a,b,k,t,e,f,d,y=vals
    return int(k==t)+2*int(e==f)+4*int(2*e==f)
class TestProofs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base=Path(cls.tmp.name)
        cls.exe=compile_cpp("near",cls.base)
    def profiles(self,pool):
        with tempfile.TemporaryDirectory()as d:
            f=Path(d)
            a=export(f/"in.txt",pool,Q)
            subprocess.run([self.exe,a,f/"x.csv",f/"p.csv"],check=True,stdout=subprocess.DEVNULL)
            ct={}
            for r in load_rows(f/"x.csv"):
                v=tuple(r["example"].split("."))
                orient=int(r["reverse"])
                words={w[::-1]for w in pool}if orient else pool
                m=evaluate(v,words)
                self.assertEqual((m,tag(v)),(int(r["failed"]),int(r["tag"])))
                k=orient,m,tag(v)
                self.assertNotIn(k,ct)
                ct[k]=int(r["n"])
            return ct
    def test_against_naive(self):
        # If at most one grid label is absent, some complete six-unit
        # word uses each sign except possibly one occurrence of k/t or
        # e/E, which also have two such slots. With max length six all
        # values are therefore exactly one character.
        rng=random.Random(91723)
        words=["".join(s)for width in (4,5,6)for s in itertools.product("ab",repeat=width)]
        vals=list(itertools.product("ab",repeat=8))
        for i in range(8):
            pool={w for w in words if rng.random()<.76}
            expected=Counter()
            for rev in (0,1):
                ps=pool if not rev else {w[::-1]for w in pool}
                for v in vals:
                    m=evaluate(v,ps)
                    if (m&65535).bit_count()<=1:expected[rev,m,tag(v)]+=1
            self.assertEqual(self.profiles(pool),expected)
    def test_each_missing_slot(self):
        v=("aaa","ol","f","tu","u","uu","dio","zzz")
        grid={w:render(w,dict(zip(SIGNS,v)))for w in Q}
        self.assertEqual(len(set(grid.values())),len(grid))
        for j,w in enumerate(LABELS):
            data=set(grid.values())-{grid[w]}
            self.assertIn((0,1<<j,tag(v)),self.profiles(data))
    def test_hitting_sets(self):
        rng=random.Random(567432)
        for _ in range(40):
            sets=[rng.randrange(128)for _ in range(rng.randrange(20))]
            hits=[a for a in range(128)if all(a&z for z in sets)]
            size=min(map(int.bit_count,hits),default=0)
            self.assertEqual(tuple(m for m in hits if m.bit_count()==size),shortest(sets))
            self.assertEqual(shortest(sets),shortest(smallest_clauses(sets)))

if __name__=="__main__":unittest.main()
