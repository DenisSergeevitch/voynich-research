"""Small contrived inputs and structural invariants only."""
from pathlib import Path
import itertools
import math
import sys
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import corpus as c
import calibration as a
import evaluate as ev
import models as m


def demo(i,word="she",neighbor="has",role="L",gap=False):
    return c.Line("l"+str(i), f"X{i}","p"+str(i),"A","1","T",role,False,
                  (word,neighbor,"as","art"), (1,) if gap else ())


class Tests(unittest.TestCase):
    def test_boundaries(self):
        s="<%>kchsy.chydaiin.ol<->o,l,tchey.char.cfhar,am<$>"
        w,b=c.split_fields(s,"ZL")
        self.assertEqual(b,(3,))
        self.assertEqual(w,("kCsy","CydaIn","ol",None,"Car",None))
        self.assertEqual(c.printable(w[1],"ZL"),"chydaiin")
        self.assertEqual(c.split_fields("a.b<~>c.d","ZL")[1],(2,))
        self.assertEqual(c.split_fields("a.b<~>c.d","ZL")[0],("a","b","c","d"))
        self.assertEqual(c.split_fields("a.b,c.d","IT","join")[0],("a","bc","d"))
        self.assertEqual(c.split_fields("a.b,c.d","IT","split")[0],("a","b","c","d"))
        self.assertEqual(c.split_fields("k[o:e].so?.q{ch}ar.y.@229;d.k,a.aa.<!foo.>bc", "ZL")[0],
                         (None,None,None,"y",None,None,"aa","bc"))
        self.assertFalse(demo(1,gap=True).pair(0))
        self.assertFalse(demo(1,neighbor=None).pair(0))
        self.assertFalse(demo(1,neighbor=None).pair(1))
        self.assertTrue(demo(1,neighbor=None).pair(2))
        self.assertFalse(demo(1,word=None).target)
        self.assertFalse(demo(1,word="a").target)
        self.assertFalse(demo(1).pair(-1))

    def test_parser(self):
        lines,n=c.read_ivt("ZL")
        d={l.loc:l for l in lines}
        self.assertEqual(n["P0"],3885)
        self.assertEqual(d["f115r.1"].hand,"2")
        self.assertEqual(d["f115r.12"].hand,"2")
        self.assertEqual(d["f115r.13"].hand,"3")
        self.assertEqual(d["f115r.14"].hand,"3")
        self.assertEqual(d["f1v.1"].breaks,(3,))
        self.assertFalse(d["f1v.1"].pair(2))
        self.assertEqual(d["f1v.1"].role,"P")
        self.assertEqual(d["f1v.2"].role,"L")
        self.assertEqual(d["f1v.1"].folio,"f1")
        self.assertEqual(d["f1v.1"].sheet,d["f1r.1"].sheet)
        self.assertEqual(d["f1v.1"].sheet,d["f8r.1"].sheet)
        self.assertEqual(c.to_units("2c9","GC"),"2c9")
        self.assertIsNone(c.to_units("2c9","ZL"))
        self.assertEqual(c.to_units("cthiin","ZL"),"TIn")
        self.assertEqual(c.to_units("cthiin","ZL-char"),"cthiin")
        self.assertIsNone(c.to_units("ot?","GC"))

    def test_mask_invariance(self):
        train=[demo(i,"per" if i%4 else "fer","one" if i%5 else "two") for i in range(50)]
        t1=demo(90,"per","one")
        t2=demo(90,"ker","other")
        self.assertEqual(m.initial_q(t1),m.initial_q(t2))
        self.assertEqual(m.context_q(t1),m.context_q(demo(90,"per","two")))
        im=m.InitialModel(train,c.alphabet("ZL"))
        for dist in im.predict(m.initial_q(t2)):
            self.assertAlmostEqual(float(sum(dist)),1.)
            self.assertTrue((dist>0).all())
        self.assertEqual(ev.make_predictions(train,[t1],"plain")[2]["initial_points"],
                         ev.make_predictions(train,[t2],"plain")[2]["initial_points"])
        self.assertEqual(ev.make_predictions(train,[t1],"plain")[2]["context_points"],
                         ev.make_predictions(train,[demo(90,"per","two")],"plain")[2]["context_points"])
        with self.assertRaises(ValueError):
            ev.make_predictions(train,[train[0]],"plain")

    def test_conditional_mass(self):
        train=[demo(i,"tap","hi" if i%2 else "xi") for i in range(10)]
        train.append(demo(12,neighbor=None))
        cm=m.ContextModel(train)
        self.assertNotIn(None,cm.vocab)
        for test in ("hi","no","zn","thi","ya","art","has","tap"):
            q=m.context_q(demo(40,test))
            for row in cm.predict(q):
                p={w:row.prob(w) for w in sorted(cm.vocab)}
                self.assertAlmostEqual(sum(p.values())+row.prob("?"),1.)
                self.assertEqual(max(p,key=p.get),row.best)
                self.assertEqual(row.prob("unheard"),row.prob("?"))
        self.assertFalse(cm.pairs.get(("s","L","A","she")))

    def test_test(self):
        for data in ([1,1,1],[-1.,3.,2.,4.,0],[0.,0.,0.],[-.35,.2,.4,.35]):
            p=sum(sum(a*b for a,b in zip(data,signs))>=sum(data)-1e-12 for signs
                  in itertools.product((-1,1),repeat=len(data)))/2**len(data)
            self.assertEqual(ev.sign_test(data),p)
        self.assertEqual(ev.holm({"A":.02,"B":.03}),{"A":.04,"B":.04})

    def test_layout_and_split(self):
        v="az baba aba bab de la casa x a la salamandre".split()*680
        for fam in a.FAMS:
            for layout in ("fixed","width"):
                train,w,test,key,truth=a.prepare(v,layout,fam,90)
                self.assertEqual(sum(len(l.words) for l in train+w+test),len(v))
                self.assertEqual(len(train)%36,0)
                self.assertEqual(len(w)%36,0)
                self.assertEqual(len(test)+len(train)+len(w),len(truth))
                for line in test:
                    if fam in ("prefix","conditioned","reordered","copy"):
                        self.assertEqual(line.first[1:],truth[line.loc][0])
                    elif fam=="unchanged":
                        self.assertEqual(line.first,truth[line.loc][0])
                    else:
                        self.assertEqual(line.first[1:],truth[line.loc][0][1:])


if __name__=="__main__":
    unittest.main()
