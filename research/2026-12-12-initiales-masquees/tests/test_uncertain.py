from pathlib import Path
import unittest,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from uncertain import *

class Uncertainty(unittest.TestCase):
    def test_sheet_exclusion(self):
        first=Line("a","A1","a","A","1","H","P",True,("qoly","oky","ody"))
        second=Line("b","A2","b","A","1","H","P",True,("daly","oky","ody"))
        other=Line("b2","A2","b","A","1","H","L",False,("daly","yky","oCy"))
        m=Model([first,second,other])
        x=Model([first])
        for l in (first,second,other):
            for j,w in enumerate(l.words):
                for i,t in enumerate(w):
                    q=make(l,j,w[:i],w[i+1:])
                    a=m.forecast(q,"A2")
                    b=x.forecast(q)
                    self.assertTrue(np.array_equal(a,b))
                    self.assertTrue(all(abs(p.sum()-1)<1e-9 for p in a))

    def test_mask(self):
        m=Line("a","A1","a","A","1","H","P",True,("qoly",None,"ody"),(1,))
        self.assertEqual(make(m,1,"","oky").prev,"?")
        self.assertEqual(make(m,2,"","dy").prev,"?")
        self.assertEqual(raw_slots("<%>qoly<->[q:o]oky.ody<$>"),["qoly","[q:o]oky","ody"])
        self.assertEqual(raw_slots("<%>qoly.{qo.ky}.ody<$>"),["qoly","#","ody"])
