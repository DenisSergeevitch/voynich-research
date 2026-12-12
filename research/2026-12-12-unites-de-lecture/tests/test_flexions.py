import sys,itertools,unittest,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from flexions import candidates,query,narrowing
from axes import active,collapsed,blocks_in
from grid import render,SIGNS,LABELS
class TestFlexions(unittest.TestCase):
    def test_competing_generators(self):
        rng=random.Random(419892)
        extra=["dy","kEdy","kedy","okeody","oky","oty","qoky","qoty","tedy"]
        for i in range(30):
            vals=tuple(rng.choice(("a","b","ab","ba","aaa","cab"))for c in SIGNS)
            truth=dict(zip(SIGNS,vals))
            forms={render(w,truth)for w in list(LABELS)+extra}
            q=list(candidates(forms))
            self.assertIn(vals,q)
            self.assertEqual(len(q),len(set(q)))
            rows=blocks_in(forms)
            expected={tuple(k[s]for s in SIGNS)for k in itertools.chain(active(rows),collapsed(rows))
                      if all(k.values())}
            self.assertEqual(set(q),expected)
            g,t=query(vals)
            self.assertEqual(g,tuple(render(w,truth)for w in LABELS))
            self.assertEqual(t,tuple(render(w,truth)for w in extra))
    def test_length_four(self):
        for n in range(6,10):
            alphabet={"x"*j for j in range(4,n+1)}
            poss={tuple(len(x)for x in c)for c in candidates(alphabet)}
            expected=set()
            for v in itertools.product(range(1,n-4),repeat=8):
                q,o,k,t,e,f,d,y=v
                if q+o+max(k,t)+max(e,f)+d+y<=n:expected.add(v)
            self.assertEqual(poss,expected)
    def test_subsets(self):
        obs={0:1,1:2,2:4,3:7,14:99,511:5,467:3}
        self.assertEqual(narrowing(obs),[sum(v for t,v in obs.items()if t&m==m)for m in range(512)])
if __name__=="__main__":unittest.main()
