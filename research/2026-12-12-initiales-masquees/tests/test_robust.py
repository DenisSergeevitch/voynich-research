import sys,unittest,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from robust import variants,ambiguity,bound
from collections import Counter

class Robust(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(set(variants("<%>or,ch.ol.[y:a]<$>")),
                         {("orch","ol","y"),("orch","ol","a"),("or","ch","ol","y"),("or","ch","ol","a")})
        width,v=ambiguity([("chey","qoy","@198;","dy","ol")],False,True)
        self.assertEqual(width,12)
        self.assertEqual(sum(v[1][0].values()),8)
        self.assertEqual(v[1][0][('1o',)],2)
        self.assertNotIn(("1y","1o"),v[2][0])
        self.assertEqual(v[2][0][("1q","1o")],1)

    def test_minimum(self):
        lines=[list(variants(s)) for s in ("oy.q[o:a]o","o,y.qo","oko,yo.chey","y.[o:a]y")]
        for mode in (False,True):
            for m in (1,2,3):
                data=[ambiguity(row,False,mode)[1][m] for row in lines]
                rows=[(v,v[0]) for v in data]
                for k,n,terms in bound(rows,m,[1,2,4,9]):
                    outcomes=[sum(cs[t] for cs in case for t in terms) for case in itertools.product(*data)]
                    self.assertEqual(n,min(outcomes))
                    for case in itertools.product(*data):
                        combined=sum(case,Counter())
                        self.assertGreaterEqual(sum(c for _,c in combined.most_common(k)),n)
