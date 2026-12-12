from pathlib import Path
import sys,random,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from marker import *

class Switch(unittest.TestCase):
    def test_syntax(self):
        self.assertEqual([tokenize("qoee",h)for h in ("N","D","L")],["oee","~ee","qoee"])
        self.assertEqual(tokenize("qoaa","S")[2],tokenize("qoaa","S")[1])
        self.assertNotEqual(tokenize("qoaa","S")[2],"a")
        for w in ["q","oqo","qqo","qda","do","o","qo"]:
            for h in PRIORITY:
                t=tokenize(w,h)
                if w!="qo":
                    self.assertEqual(t,w)
                else:
                    self.assertTrue(t)
    def test_oracle(self):
        for lang,g,i,h in product(LANGS,"AB",range(2),PRIORITY):
            key=family(lang,g,i,11873+i)
            plain=[(key[0]*6+LETTRES*12,),("a",),("q",),("it",)]
            c,gold=encode(plain,h,key,g,random.Random(145))
            self.assertTrue(stats(c)["qo"])
            r=score(c,gold,gold)
            self.assertEqual(r["accuracy"],1)
            self.assertEqual(r["carrier_accuracy"],1)
            for ws,units in zip(rendered(c,h),gold):
                self.assertEqual(list(map(len,ws)),list(map(len,units)))
    def test_shapes(self):
        test=[("qoabc","oabc","qo")]
        truth=[("abcd","efgh","i")]
        pred=[("abcc","efgh","ii")]
        v=score(test,truth,pred)
        self.assertEqual((v["total"],v["hits"],v["carriers"],v["carrier_hits"],v["carrier_length_errors"]),(9,7,5,3,1))
    def test_abstain(self):
        m={k:dict(score=dict(bits=3.1),order_gain=4.1,letters=3000,missing_letters=0,
            carrier_cost=3,clear_sha256=k)for k in PRIORITY}
        self.assertEqual(adjudicate(m,19)[0],"abstain")
        self.assertEqual(adjudicate(m,20)[0],"abstain")
        m["L"]["carrier_cost"]=2.9
        self.assertEqual(adjudicate(m,20)[0],"L")
        m["D"]["carrier_cost"]=2.91
        self.assertEqual(adjudicate(m,20)[0],"abstain")
        m["D"]["clear_sha256"]="L"
        self.assertEqual(adjudicate(m,20)[0],"D")

if __name__=="__main__":
    unittest.main()
