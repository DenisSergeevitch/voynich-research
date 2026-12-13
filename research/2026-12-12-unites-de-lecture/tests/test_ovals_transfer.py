"""Check masking, fore-edge location, held-out groups, votes and abstention."""
from __future__ import annotations
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import HOME,load_rows
from contours import traced,signal,scores,describe
from first_oval import scan_first,probes,token_model

class OvalsTransfer(unittest.TestCase):
    def test_pixels(self):
        # Non-square strip. The offset and the stride both matter.
        a=np.full((62,132),222,dtype=np.uint8)
        a[10:26,12:36]=20
        a[14:22,15:32]=222
        a[10:26,77:91]=20
        points=list(np.flatnonzero(a.ravel()==20))
        box=(12,10,36,26)
        t=traced([p for p in points if p%132<50],132,box)
        raw=signal(a,box,(2,0,112,57),49,0,0)
        for x,y in zip(t,raw):np.testing.assert_array_equal(x,y)
        self.assertEqual(tuple(scan_first(a,(2,0,112,57),49)[0][0][1:]),box)
        self.assertEqual(scan_first(a*0,(2,0,112,57),49),([],"contrast"))
        self.assertIsNone(describe([],[],10,10))

    def test_disjoint(self):
        bank=[]
        for i in range(20):
            cat="a"if i%2 else "o"
            feat=np.array([1+i,1+i%2,1+i%3],float)
            bank.append((dict(category=cat,sheet=str(i//4),hand=i%3,word="me"if i>14 else "other"),(feat,feat)))
        x=dict(category="a",sheet="0",hand=0,word="me")
        vals=scores(bank,[(x,bank[9][1])])
        self.assertEqual({r['scope']:(r['n_a']+r['n_o'],r['seen']) for r in vals},
            {"sheet":(16,1),"hand":(13,1),"sheet_word":(11,0)})
        look=[dict(**x,id="a",set="control",suffix="e"),
              dict(id="b",category="o",set="control",suffix="f",sheet="1")]
        guess=token_model(look,[dict(**look[0],level=49,dx=0,dy=0,scope="sheet",prediction="a")])[0]
        self.assertEqual((guess["novel"],guess["text"]),(1,"o"))

    def test_vote(self):
        it=[dict(id="a",set="probe",word="okain",gc="ahan")]
        base=dict(id="a",dx=0,dy=0,level=49,scope="sheet",shape=-1,prediction="o")
        rows=[dict(base,dx=i)for i in range(17)]
        self.assertEqual(probes(it,rows,True)[0]["eligible"],"o")
        self.assertFalse(probes(it,rows,False)[0]["eligible"])
        self.assertFalse(probes(it,rows[:16],True)[0]["eligible"])
        rows[-1]["prediction"]="a"
        self.assertFalse(probes(it,rows,True)[0]["eligible"])

    def test_register(self):
        q=HOME/"resultats"
        train=load_rows(q/"67-contours/training.csv")
        u={r["id"]for r in train}
        self.assertEqual(len({(r["id"],r["index"])for r in train}),149)
        self.assertNotIn("G2",{r["sheet"]for r in train})
        rows=load_rows(q/"68-initiales/register.csv")
        tests=[r for r in rows if r["set"]=="control"]
        self.assertEqual(len({r["id"]for r in tests}),1820)
        self.assertFalse({r["id"]for r in tests}&u)
        self.assertTrue(all(r["gc"][0]==r["word"][0]for r in tests))
        self.assertFalse(any(r["word"].startswith("ak")for r in tests))

if __name__=="__main__":unittest.main()
