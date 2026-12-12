"""Enumeration checks for segmentation and the visibility boundary."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from itertools import combinations
import math
import unittest
from boundary import cutpoints,split_at,Guided,Unspaced,Pairs,MAXLEN,path

class TestBoundary(unittest.TestCase):
    sample=[("a","bb","aa","a"),("bb","bb","a","b"),("a","a","b","a"),("b","aa","b","b")]

    def test_splits(self):
        s="abcde"
        for i in range(5):
            for k in combinations(range(1,len(s)),i):
                self.assertEqual(cutpoints(split_at(s,k)),k)
        with self.assertRaises(ValueError):
            path([],0)

    def test_prob(self):
        g=Guided(self.sample,"ab")
        for obj in (g.first,g.middle):
            self.assertAlmostEqual(sum(obj.start.values()),1.)
            for x in ("^a","bb","ba","aa"):
                self.assertAlmostEqual(sum(obj.transition(x+y) for y in "ab$"),1.)
        v="bbaaaabab"
        rows=g.table(v)
        for i,row in enumerate(rows):
            for stop,t in enumerate(row,i+1):
                m=g.middle if i else g.first
                ref=math.log(m.probability(v[i:stop]))
                if stop<len(v):
                    ref+=g.pairs.bonus.get(v[stop-1:stop+1],0.)
                self.assertAlmostEqual(ref,t)
        longer="ab"*40
        for j in split_at(longer,g.predict(longer).cuts):
            self.assertLessEqual(len(j),MAXLEN)

    def test_exact_posterior(self):
        g=Guided(self.sample,"ab")
        for s in ("a","abbaaaa","bbabaaaba","abbbbabbaab"):
            d=g.table(s)
            guess=g.predict(s)
            p={}
            for i in range(len(s)):
                for cuts in combinations(range(1,len(s)),i):
                    p[cuts]=math.exp(sum(d[j][k-j-1] for j,k in zip((0,*cuts),(*cuts,len(s)))))
            self.assertAlmostEqual(p[guess.cuts],max(p.values()))
            def first(k): return k[0] if k else len(s)
            self.assertAlmostEqual(guess.first_p,
                sum(a for k,a in p.items() if first(k)==first(guess.cuts))/sum(p.values()))

    def test_blind(self):
        def fit(splits):
            return Unspaced(["".join(v) for v in splits],"ab")
        a=fit(self.sample)
        b=fit([tuple("".join(v)) for v in self.sample])
        for s in ("aaabbbaba","abbab","ab","a","ba"*30):
            self.assertEqual(a.predict(s),b.predict(s))
            self.assertEqual(a.first_pass(s),b.first_pass(s))
        self.assertEqual(Pairs([("a","a")]).predict("aa").cuts,(1,))
        self.assertEqual(Pairs([("aa",)]).predict("aa").cuts,())


if __name__=="__main__":
    unittest.main()
