import sys,unittest,itertools,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from material import *
from controls import *
from metrics import edit,key_score,word_score
from solver import encode_ids,amounts

class ReadingTests(unittest.TestCase):
    def test_no_learning_overlap(self):
        data=read(HOME/"resultats/02-materiel/passages.json")
        self.assertTrue(all(d["accepted"] for d in data["cases"].values()))
        self.assertFalse(any(x["width"]==80 for x in data["overlaps"]))
        for tr in ('ZL','IT'):
            a,b=blocks(tr)
            for k,(g,h,n) in STRATA.items():
                u,v,w=group(a,b,k)
                self.assertTrue(set(x.sheet for x in u+w).isdisjoint(x.sheet for x in v))
                self.assertLess(sum(map(len,rows(u[:-1]))),LENGTH[n])
                self.assertGreaterEqual(sum(map(len,rows(u))),LENGTH[n])
                self.assertTrue(all(z.group==g and (h is None or z.hand==h) for z in u+v+w))
    def test_overlaps(self):
        rng=random.Random(204)
        for k in (2,5,20,40):
            for _ in range(50):
                a="".join(rng.choices("abd",k=130))
                b="".join(rng.choices("bcd",k=110))
                n=rng.randint(2*k-2,2*k+1)
                i=rng.randrange(len(a)-n)
                j=rng.randrange(len(b)-n)
                b=b[:j]+a[i:i+n]+b[j+n:]
                expected=any(a[i:i+2*k] in b for i in range(len(a)-2*k+1))
                self.assertEqual(intersection(a,b,k*2),expected)
                self.assertEqual(find_ref(ref_index([a],k),[a],b,k) is not None,expected)
    def test_encodings(self):
        q={"CV":["ta","to"],"VC":["et","in"],"CVC":["tan"],"CCV":["che"]}
        r=[["tan","che","tin","ton","etto","test"]]*60
        for kind in POS:
            k=make_key(kind,"latin","short",q,5534)
            self.assertEqual(len(k),29)
            self.assertEqual(sum(not x for x in k.values()),NUL[kind])
            g=encode(r,k,random.Random(5836))
            self.assertEqual(apply(g,k),["".join(w) for w in r])
            self.assertEqual(key_score(g,k,k,r)["unit_accuracy"],1)
            if kind in ("M","N","T"): self.assertGreater(amounts(g,k)["empty"],5)
    def test_unknowns_are_not_empty(self):
        g=["ABCD","CEBF"]
        truth={"A":"","B":"au","C":"d","D":"s","E":"tem","F":"i"}
        pred={"A":"","B":"au","C":"d","D":"s","E":"tem"}
        d=key_score(g,pred,truth,[["au","ds"],["d","tem","aui"]])
        self.assertEqual((d["missing"],d["edit_distance"],d["exact_lines"]),(1,1,1))
        self.assertEqual((d["true_null"],d["exact_expand"],d["exact_triple"]),(1,3,1))
    def test_edit_and_spans(self):
        self.assertEqual(edit("a","ab"),1)
        self.assertEqual(edit("ab","a"),1)
        self.assertEqual(edit("","abc"),3)
        self.assertEqual(edit("kitten","sitting"),3)
        d=word_score([["abc","de"],["a","b"]],[["ab","cde"],["a","bc"]])
        self.assertEqual((d["correct_words"],d["boundary_hits"]),(1,1))
        self.assertEqual(d["word_recall"],.25)
    def test_ids(self):
        a,t=encode_ids(["qqo","aa","qb"])
        self.assertEqual(a,["a","b","o","q"])
        self.assertEqual(t,"3 3 2\n0 0\n3 1\n")
    def test_initializer_sync(self):
        from study import OLD
        source=(OLD/"src/key_search.cpp").read_text().split('int main(')[0].strip()
        self.assertEqual((HOME/"src/initializer.hpp").read_text().split('\n',1)[1].strip(),source)

if __name__=="__main__":unittest.main()
