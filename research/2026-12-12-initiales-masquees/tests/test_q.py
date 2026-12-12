"""Checks independent of manuscript findings."""
from pathlib import Path
from dataclasses import replace
from itertools import combinations
import unittest
import sys
import math
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))

from corpus import Line,split_fields
from qdata import extract,take
from qleft import qpred,qscore,qi,exact,Model,keys
from qright import right,NextModel,overlap,conditional,predict_next


def line(i,s,page=1,role="L",tr="ZL"):
    w,b=split_fields(s,tr)
    p="f"+str(page)+"r"
    return Line(p+"."+str(i),str(page),p,"B","2","T",role,False,w,b)


class TestQ(unittest.TestCase):
    def test_qpairs(self):
        a,b=extract([line(1,"qo.qod.?o.o.ok.dy<->qotee.b,o.otee.o"),
                line(2,"qo.y.qo<~>o"), line(3,"oq","1","P"),line(5,"o"),
                line(6,"o",2)],"ZL")
        self.assertEqual([e.kind for e in a],
          ["direct","direct","drawing","direct","turn","direct","drawing","paragraph"])
        self.assertEqual(a[2].x.base,"otE")
        self.assertEqual(a[2].previous,"dy")
        self.assertIsNone(a[2].following)
        self.assertIsNone(a[5].following)
        self.assertEqual(a[4].previous_loc,"f1r.1")
        self.assertEqual((a[7].x.base,a[7].q),("oq",0))
        self.assertEqual(b["unpaired_inside"],2)
        self.assertEqual(b["unpaired_start"],3)
        self.assertEqual(b["triplets"],1)
        self.assertEqual(take(a,triples=True)[0].following,"dy")
        c,_=extract([line(1,"2c9.4oh.oh.oc.99",tr="GC")],"GC")
        self.assertEqual((c[0].x.end,c[0].x.base,c[0].q),("9","oh",1))
        self.assertEqual(len(take(c,triples=True)),3)

    def test_invariance(self):
        a,_=extract([line(i,"doy.qotal.ar.ol.r") for i in range(1,21)],"ZL")
        b,_=extract([line(1,"doy.otal.s",2)],"ZL")
        c,_=extract([line(1,"doy.qotal.ar",2)],"ZL")
        self.assertEqual(qpred(a,b),qpred(a,c))
        self.assertEqual(b[0].x,c[0].x)
        with self.assertRaises(ValueError):
            qpred(a,a)
        with self.assertRaises(ValueError):
            Model([replace(a[0],kind="drawing")])
        self.assertNotEqual(qscore(qpred(a,b),b),qscore(qpred(a,c),c))
        m=NextModel(a,"ZL")
        for p,r in zip(m.predict(right(b[0])),m.predict(right(replace(b[0],following="Other")))):
            np.testing.assert_array_equal(p,r)
            np.testing.assert_allclose(p.sum(axis=1),1)
        with self.assertRaises(ValueError):
            predict_next(a,a,"ZL")

    def test_rates(self):
        a,_=extract([line(i,"y.qo.a") for i in range(1,21)]+
                    [line(i,"d.o.a") for i in range(21,41)],"ZL")
        b,_=extract([line(1,"y.qo.a",2),line(2,"d.o.a",2)],"ZL")
        d=qpred(a,b)
        self.assertEqual(d[0]["p_base"],.5)
        self.assertEqual(d[0]["hat_base"],0)
        self.assertAlmostEqual(d[0]["p_end"],1/(1+(15/35)**.7))
        self.assertAlmostEqual(d[1]["p_end"],1-d[0]["p_end"])
        s=qi(qscore(d,b))
        self.assertEqual(s["end"]["hits"],2)
        self.assertEqual(s["base"]["hits"],1)
        self.assertEqual(s["difference"],1)
        self.assertEqual(s["p"],.5)

    def test_exact(self):
        def element(b,x,t):
            return dict(base=b,last=0,group="A",hand="1",section="B",prev_y=x,q=t)
        one=[element("o",x,x) for x in (1,1,0,0)]
        two=[element("ot",x,x) for x in (1,0,0)]
        only=[element("oh",1,x) for x in (1,0)]
        other=[element("of",x,0) for x in (1,1,0)]
        t=exact(one+two+only)
        self.assertAlmostEqual(t["p"],1/18)
        self.assertAlmostEqual(t["difference"],1)
        self.assertEqual(t["n"],7)
        self.assertEqual(t["observed"],3)
        self.assertAlmostEqual(t["expected"],4/3)
        self.assertAlmostEqual(exact(one+two+other)["p"],1/18)
        self.assertEqual(exact(other)["p"],1)
        self.assertEqual(exact(only)["p"],1)
        one[0]["q"]=0
        self.assertAlmostEqual(exact(one+two+only)["p"],1/6)

    def test_permutations(self):
        ends=list("abbcaab")
        labels=np.zeros((35,7),dtype=np.int8)
        raw=[]
        for i,v in enumerate(combinations(range(7),3)):
            labels[i,list(v)]=1
            raw.append(sum(((x in v)==(y in v)) and ends[x]==ends[y]
                           for x,y in combinations(range(7),2)))
        score,p=overlap(labels,ends)
        np.testing.assert_allclose(score,(np.asarray(raw)-np.mean(raw))/7,atol=1e-14)
        self.assertAlmostEqual(score.mean(),0)
        self.assertEqual(p,6)
        rows=[dict(group="A",hand=1,section="T",base="o",previous_end="y",
                     q=i%2,first="ab"[i%2],last="n") for i in range(20)]
        result=conditional(rows,"ZL",499,12)
        self.assertEqual(result["holm"]["last"],1)
        self.assertLess(result["holm"]["first"],.05)
        self.assertEqual(conditional(rows[:2],"ZL",99)["holm"]["first"],1)


if __name__=="__main__":
    unittest.main()
