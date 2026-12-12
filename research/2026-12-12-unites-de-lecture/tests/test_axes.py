import sys,itertools,random,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from axes import active,blocks_in,collapsed,SIGNS,LABELS,render
class TestAxes(unittest.TestCase):
    def test_collision(self):
        for values in [("a","o","k","t","e","b","a","y"),
                       ("a","","","a","","a","a","b"),
                       ("a","","k","t","e","ee","e","e"),
                       ("a","a","a","ab","b","bb","a","a"),
                       ("a","o","a","aa","a","aa","a","b")]:
            truth=dict(zip(SIGNS,values))
            v={render(w,truth)for w in LABELS}
            self.assertIn(truth,list(active(blocks_in(v))))
    def test_collapsed(self):
        for a,b in [("k","e"),("t","e"),("k","ee")]:
            values=("q","o","k",a,"e",b,"d","y")
            key=dict(zip(SIGNS,values))
            words={render(w,key)for w in LABELS}
            self.assertIn(key,list(collapsed(blocks_in(words))))
    def test_coverage(self):
        # On the one-letter alphabet all words up to length 8 form an oracle
        # for unrestricted non-empty, possibly identical, expansions.
        d={"a"*k for k in range(1,9)}
        b=blocks_in(d)
        observed={tuple(len(m[c])for c in SIGNS) for m in itertools.chain(active(b),collapsed(b))
                  if all(m.values())}
        expected=set()
        for v in itertools.product(range(1,4),repeat=8):
            q,o,k,t,e,f,h,y=v
            if q+o+max(k,t)+max(e,f)+h+y<=8:expected.add(v)
        self.assertEqual(observed,expected)
if __name__=="__main__":unittest.main()
