"""Check that the two position sources are kept separate even after a unanimous call."""
from __future__ import annotations
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import HOME,read,load_rows
from two_origins import iou,report,change
from oval_errors import doubles

class Origins(unittest.TestCase):
    def test_iou(self):
        self.assertEqual(iou((20,1,30,4),(20,1,30,4)),1.)
        self.assertEqual(iou((4,0,8,4),(4,2,8,4)),.5)
        self.assertIsNone(iou((4,0,8,4),None))
        self.assertEqual(iou((0,0,7,7),(7,5,8,8)),0.)
        self.assertAlmostEqual(iou((0,0,8,8),(5,4,9,8)),12/68)

    def test_agreement(self):
        root=HOME/"resultats"
        r=load_rows(root/"70-origines/calls.csv")
        for x in r:
            if x["strict"]:
                self.assertTrue(float(x["iou"])>=.5 and x["branch"]=="31")
                self.assertEqual(x["strict"],x["central"])
                self.assertEqual(x["previous"],x["stable"])
                self.assertEqual(x["n"],"17")
        d={x["id"]:x for x in r}
        self.assertEqual(d["f106r.45.w2"]["strict"],"")
        self.assertEqual(d["f106r.45.w3"]["strict"],"a")
        self.assertFalse(any(x["strict"]for x in r if x["branch"]=="58"))

    def test_occurrences(self):
        root=HOME/"resultats"
        z=change(root)
        self.assertEqual(z,read(root/"70-origines/impact.json"))
        self.assertEqual(z["change"]["multi_two_sheets"]["types"],826)
        self.assertEqual(sum(r["after"]for r in z["omit"].values()),93)
        rows=load_rows(root/"69-stabilite/calls.csv")
        pairs,what=doubles(root,rows)
        self.assertEqual(what,read(root/"69-stabilite/impact.json"))
        self.assertEqual([(r["locus"],r["slot"])for r in pairs if r["variant"]!=r["original"]],[("f106r.45",2)])

if __name__=="__main__":unittest.main()
