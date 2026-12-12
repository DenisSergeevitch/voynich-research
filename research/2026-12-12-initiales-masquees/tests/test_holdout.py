import sys,tempfile,unittest,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from holdout import Counter,LETTRES,pairwise,build,run_one

class Holdout(unittest.TestCase):
    def test_compare(self):
        rng=random.Random(6580)
        with tempfile.TemporaryDirectory() as tmp:
            exe=build(tmp,"holdout")
            cases=["aaaaaaaaa","axzaxzabcd",LETTRES*5]
            cases+=["".join(rng.choices(LETTRES[:d],k=218)) for d in (1,2,5,8,22)]
            for text in cases:
                widths={n:(n//2,5*n//8) for n in (3,14,35,87,len(text),len(text)+1)}
                seq={0:[1,2,3,1,2,3],1:[1,1,1],2:[1,2,3],3:[2,1,2,3],4:[0]*300}
                for i in range(5,15):
                    seq[i]=rng.choices(range(4),k=i-1)
                eq,counts=run_one(exe,text,seq,widths)
                for j,y in seq.items():
                    data=[text[i:i+len(y)] for i in range(len(text)-len(y)+1)]
                    ok=[a for a,v in enumerate(data) if len(set(zip(y,v)))==len(set(y))]
                    self.assertEqual(eq[j],(len(data),len(ok),ok[0] if ok else -1))
                for n,(a,b) in widths.items():
                    d=[Counter(pairwise(text[i:i+n])) for i in range(len(text)-n+1)]
                    for k,t in [(20,a),(50,b)]:
                        v=[sum(x for _,x in c.most_common(k)) for c in d]
                        if v:
                            self.assertEqual(counts[n,k],(len(v),sum(x>t for x in v),max(v),v.index(max(v))))
                        else:
                            self.assertNotIn((n,k),counts)

if __name__=="__main__":
    unittest.main()
