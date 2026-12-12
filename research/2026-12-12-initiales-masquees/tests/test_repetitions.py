"""Independent combinatorial definitions of the two necessary conditions."""
from pathlib import Path
import sys
import random
import unittest
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))

from corpus import Line
from repeats import rawpairs,double_count,windows
from squares import tagged,max_inside,likelihood_pairs,text_squares,PERIODS


def toy(s):
    return Line("p.1","Q","p","A","1","H","L",False,tuple(s.split(".")))


class RepeatTests(unittest.TestCase):
    def test_count_windows(self):
        rng=random.Random(305)
        for s in range(65):
            seq="".join(rng.choices("aba",k=31))
            occ=text_squares(seq)
            truth=sorted((i,k) for i,k in likelihood_pairs(seq) if k in PERIODS)
            self.assertEqual(occ,truth)
            for width in range(1,len(seq)+1):
                raw=[sum(t<=i and i+2*m<=t+width for i,m in truth) for t in range(len(seq)-width+1)]
                self.assertEqual(max_inside(occ,len(seq),width),(max(raw),raw.index(max(raw))))
                if width>1:
                    n=width-1
                    counts=[double_count(seq[i:i+width]) for i in range(len(seq)-width+1)]
                    ob=windows([int(a==b) for a,b in zip(seq,seq[1:])],n)
                    self.assertEqual((ob["first"],ob["minimum"],ob["maximum"]),
                                      (counts[0],min(counts),max(counts)))

    def test_state_equality(self):
        words="y.oyyy.oyyy.oyyy.oyyy.oyyy.oya.oya"
        l=toy(words)
        st=tagged(l,"ZL","state")
        self.assertEqual(st[0],(0,"y"))
        self.assertEqual(st[-1],(0,"a"))
        self.assertEqual(st[1],(1,"o"))
        self.assertGreater(len(likelihood_pairs(st)),2)
        for j in range(10):
            rng=random.Random(j)
            cipherkey={a:rng.choice("mq") for a in sorted(set(st))}
            message="".join(cipherkey[a] for a in st)
            self.assertLessEqual(set(likelihood_pairs(st)),set(likelihood_pairs(message)))
        ex=toy("oyoy.oyoy")
        self.assertIn((0,4),likelihood_pairs(tagged(ex,"ZL","plain")))
        self.assertNotIn((0,4),likelihood_pairs(tagged(ex,"ZL","state")))
        self.assertNotIn((0,4),likelihood_pairs("ababcdcd"))

    def test_repeats(self):
        p=list(rawpairs([toy("qo.qo.o.o")],"ZL"))
        self.assertEqual([r["identical"] for r in p],[1,0,1])
        self.assertEqual([r["marker"] for r in p],[1,1,1])


if __name__=="__main__":
    unittest.main()
