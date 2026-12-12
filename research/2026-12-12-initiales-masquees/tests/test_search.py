import unittest,sys,random,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from hidden import *
from search import *
from constraints import build

class Blind(unittest.TestCase):
    def test_intersections(self):
        gen=random.Random(312)
        for n in (6,10,80):
            for r in range(45):
                a="".join(gen.choices("abcd",k=4*n))
                b="".join(gen.choices("abcd",k=n*3))
                if r%2:
                    i=gen.randrange(n)
                    j=gen.randrange(n)
                    b=b[:j]+a[i:i+n]+b[j+n:]
                expected=any(a[i:i+n] in b for i in range(len(a)-n+1))
                self.assertEqual(intersection(a,b,n),expected)
                self.assertEqual(find_ref(ref_index([a],n//2),[a],b,n//2)!=None,expected)
        self.assertTrue(intersection("a"*80,"b"+"a"*80))
        self.assertFalse(intersection("a"*79,"a"*80))

    def test_encryption(self):
        for tr in SCRIPTS:
            for g in "AB":
                for kind in FAMILIES:
                    rng=random.Random(723)
                    gold=[(LETTRES,LETTRES[::-1]),("io","sono","andato")]
                    tables=keygen("italien",g,tr,rng)
                    coded,s=encrypt(gold,tables,g,kind,rng)
                    self.assertEqual(oracle(coded,tables,kind),s)
                    if kind!="mixed":
                        self.assertEqual(s,["".join(row) for row in gold])
                    if tr=="ZL-char":
                        self.assertEqual(len(tables[0]),22)
                    self.assertNotEqual(tables[0]["y"],tables[1]["y"])

    def test_frozen(self):
        self.assertEqual(apply([("xy","x"),("x",)],"two",{"0x":"a","0y":"b"}),["ab?","a"])
        p=score_text([("a","bcd"),("a?","ef")],[("ab","cd"),("ab","ef")])
        self.assertEqual(p["correct"],7)
        self.assertEqual(p["words"],4)
        self.assertEqual(p["exact_words"],1)
        self.assertEqual(p["full_lines"],0)
        self.assertEqual(p["f1"],.5)

    def test_real_training(self):
        ref={"x":["acqua","non","aqua","uero","fiume","acqua","corre"]*3}
        training=[("aac","cde","ef","gb"),("eb","caa","serf")]*3
        with tempfile.TemporaryDirectory() as tmp:
            model=Path(tmp)/"m"
            lp,h=lm_build(ref,model)
            exe=build(tmp,"key_search")
            settings=dict(starts=2,penalty=2.,sweeps=(9,8,9,10))
            key,r=recover(exe,model,lp,training,"two",settings)
            k,second=recover(exe,model,lp,training,"two",settings)
            self.assertEqual(k,key)
            self.assertEqual(r,second)
            self.assertEqual(len(r["optimization"]),2)
            self.assertEqual(r["optimization"][r["winner"]]["objective"],
                             max(q["objective"] for q in r["optimization"]))
            score=logscore(["aaaaa","a?bbccc","aaaa"],lp)
            self.assertEqual(score["n"],4)
            self.assertEqual(score["missing"],2)
