import sys,itertools,unittest,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from grid import families,pairs,grids,render,LABELS,SIGNS,corners
class TestGrid(unittest.TestCase):
    def test_planted(self):
        # Different widths, an omitted base, a common prefix, repeated e, or no Y.
        for vals in [("abracadabra","o","k","t","e","ee","d","y"),
                     ("q","","k","t","","e","d","y"),
                     ("q","a","","t","b","v","d",""),
                     ("c","c","k","t","e","a","c","y"),
                     ("q","","","f","th","ss","ing",""),
                     ("z","abc","ef","eg","q","x","d","g")]:
            m=dict(zip(SIGNS,vals))
            w={render(s,m) for s in LABELS}
            self.assertEqual(len(w),16)
            possible=list(grids(families(w)))
            self.assertIn(m,possible)
            self.assertEqual(list(grids(families(w-{min(w)}))),[])
            for k in possible:self.assertEqual({render(s,k)for s in LABELS},w)
    def test_collisions(self):
        d=dict(zip(SIGNS,("a","","a","aa","a","aaa","a","b")))
        forms={render(s,d)for s in LABELS}
        self.assertLess(len(forms),16)
        self.assertEqual(list(grids(families(forms))),[])
    def test_quartets(self):
        # Independent construction from short words: choose a prefix, two endings,
        # require the four words actually be present and distinct.
        rng=random.Random(851)
        possible=["".join(t)for n in range(5)for t in itertools.product("ab",repeat=n)]
        for r in range(8):
            words=set(rng.sample(possible[1:],23))
            candidates=families(words)
            observed={(q,b,d,y)for(q,d,y),lst in candidates.items()for b in lst}
            expected=set()
            for w in words:
                for pre in possible[1:]:
                    if pre+w not in words:continue
                    for j in range(len(w)+1):
                        b,y=w[:j],w[j:]
                        for d in possible[1:]:
                            if b+d+y not in words or pre+b+d+y not in words:continue
                            if len({w,pre+w,b+d+y,pre+b+d+y})==4:expected.add((pre,b,d,y))
            self.assertEqual(expected,observed)
    def test_factoring(self):
        bases={"","a","b","aa","bb","aba","ba","ab","bba","baa","aaa"}
        observed=set(pairs(bases))
        possible=["".join(t)for n in range(4)for t in itertools.product("ab",repeat=n)]
        expected=set()
        for h,k in itertools.combinations(sorted(possible),2):
            for u,v in itertools.combinations(sorted(possible),2):
                words={h+u,k+u,h+v,k+v}
                if len(words)==4 and words<=bases:expected.add((h,k,u,v))
        self.assertEqual(expected,observed)
if __name__=="__main__":unittest.main()
