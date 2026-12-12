from pathlib import Path
import unittest,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from variants import locate
from corpus import Line

def ln(w,b=()):
    return Line("a","A1","f1r","A","1","H","P",True,tuple(w),b)

class Match(unittest.TestCase):
    def test_word(self):
        l=ln(["a",None,"e"])
        t=ln(["a","oky","e"])
        flag,v,w=locate(l,1,"o","y",t)
        self.assertEqual(flag,"aligned")
        self.assertEqual(v["value"],"k")
        self.assertEqual((v["left"],v["right"]),(1,1))
        l=ln(["a",None,"e"],(1,2))
        self.assertEqual(locate(l,1,"o","y",t)[0],"no_anchor")
        l=ln([None,None,"e"])
        self.assertEqual(locate(l,1,"o","y",t)[0],"aligned")
        self.assertEqual(locate(l,1,"a","y",t)[0],"no_frame")
        self.assertEqual(locate(l,1,"o","y",ln(["f","oky","g"]))[0],"no_anchor")

    def test_unique(self):
        l=ln(["a",None,"e"])
        t=ln(["a","oky","e","a","oty","e"])
        self.assertEqual(locate(l,1,"o","y",t)[0],"multiple")
        t=ln(["f","a","oky","e"])
        self.assertEqual(locate(l,1,"o","y",t)[0],"aligned")
        self.assertIsNone(locate(l,1,"o","y",t)[2])
        self.assertEqual(locate(ln([None,"e"]),0,"o","y",t)[0],"no_frame")
        self.assertEqual(locate(ln([None,"e"]),0,"o","y",ln(["oky","e"]))[0],"aligned")
        self.assertEqual(locate(l,1,"o","y",ln(["a","oy","e"]))[1]["value"],"")
