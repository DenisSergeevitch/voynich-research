"""The crib verifier should both recover and decline, never guess."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from verifier import assess

class Blanks(unittest.TestCase):
    def setUp(self):
        self.fit=["ab","bc","b","abc","a","ca"]
        self.truth={"a":"","b":"e","c":"str"}
        self.emit=lambda s:"".join(self.truth[c]for c in s)
        proposal=assess({"fit":self.fit})
        self.assertEqual(proposal["state"],"design")
        self.sample=dict(fit=self.fit,lengths=[len(self.emit(self.fit[i])) for i in proposal["base"]],
                         anchors=[self.emit(self.fit[i])for i in proposal["anchors"]],
                         check=["bbca","cac"],check_plain=["eestr","strstr"],test=["cab","bcac","a"])
    def test_recovery(self):
        f=assess({k:self.sample[k] for k in ("fit","lengths")})
        self.assertEqual(f["state"],"widths_only")
        self.assertEqual(f["sizes"],{"a":0,"b":1,"c":3})
        got=assess(self.sample)
        self.assertEqual(got,dict(state="conditional",sizes=f["sizes"],key=self.truth,
                                  output=["stre","estrstr",""]))
    def test_ambiguity(self):
        for bad in [None,"",[],{},dict(fit=[]),dict(fit=["ab","ba","abab"]),dict(fit=["a*"]),
                    dict(fit=["ab","a?"],lengths=[1,2]),dict(fit=["a"],lengths=[4])]:
            self.assertEqual(assess(bad)["state"],"abstain",bad)
        for key in ("fit","check","check_plain","test","lengths"):
            self.assertEqual(assess({k:v for k,v in self.sample.items() if k!=key})["state"],"abstain",key)
        for change in [dict(lengths=[1,2]),dict(lengths=None),dict(lengths=[True,2,1]),
                       dict(lengths=["a"]),dict(check_plain=["eestr","sXrstr"]),
                       dict(check_plain=["eestr","strst"]),dict(test=["cad"]),
                       dict(check=["bd","cac"]),dict(anchors=["st?"]),
                       dict(anchors=[]),dict(test=["a b"]),dict(check_plain=["ee99"]) ]:
            self.assertEqual(assess({**self.sample,**change})["state"],"abstain",change)

if __name__=="__main__":unittest.main()
