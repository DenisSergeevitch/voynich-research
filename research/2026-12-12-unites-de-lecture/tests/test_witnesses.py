import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import witnesses as w
from dataclasses import replace
from corpus import Line

class Readings(unittest.TestCase):
    def test_both_alphabets(self):
        for fg,cd,eva in [("4ODCCG","4OFCC9","qokeey"),("HZAN","QAN","cthain"),
                          ("8AM","8AM","daiin"),("SORG","ZOR9","shory"),("FG","V9","fy"),
                          ("FZ","Y","cfh"),("DZ","X","ckh"),("AR","AR","ar")]:
            self.assertEqual(w.glyphs(fg,"FG"),eva)
            self.assertEqual(w.glyphs(cd,"CD"),eva)
        self.assertIsNone(w.glyphs("Z","FG"))
        self.assertIsNone(w.glyphs("?O","CD"))
        self.assertEqual(w.glyphs("0","CD"),"iiir")
    def test_masked_alignment(self):
        l=Line("x","A1","f1r","A","1","T","L",True,("ol",None,"or"))
        a=w.Old("x","P0",2,"",("OE","8","OR"),("ol","d","or"),(),"")
        self.assertEqual(w.locate(l,1,a),("aligned",(1,1,1)))
        self.assertEqual(w.locate(l,1,replace(a,words=("ol",None,"or"))),("unreadable",(1,1,1)))
        self.assertEqual(w.locate(l,1,replace(a,words=("ol","d","q","or")))[0],"multiple")
        self.assertEqual(w.locate(l,1,replace(a,words=("ol","d","or","n")))[0],"aligned")
        self.assertEqual(w.locate(l,1,replace(a,words=("a","d","p")))[0],"no_anchor")
        self.assertEqual(w.locate(l,1,replace(a,breaks=(1,2)))[0],"no_anchor")
        self.assertEqual(w.locate(replace(l,breaks=(1,)),1,replace(a,breaks=(2,)))[0],"no_anchor")
        self.assertEqual(w.locate(l,1,a,"Cc")[0],"layout")
        self.assertEqual(w.locate(l,1,None)[0],"absent")
    def test_headers(self):
        for tag in w.MAP:
            a=w.parse(tag)
            self.assertIn("f1r.1",a)
            self.assertEqual(a["f1r.1"].words[-1],"sholdy")
            self.assertIn("f1r.1",w.trace(tag,a)[0])

if __name__=="__main__":
    unittest.main()
