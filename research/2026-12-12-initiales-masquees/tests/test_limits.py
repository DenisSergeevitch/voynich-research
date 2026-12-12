from pathlib import Path
import random,sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from limits import *

class Limits(unittest.TestCase):
    def test_naive(self):
        rng=random.Random(132)
        with tempfile.TemporaryDirectory() as tmp:
            exe=build(tmp,"concentration")
            for raw in ["aaaaaaaabaaabababaabbaaa","abcdefghilhabcdefghilaaa","aaaabaaaaaaaabaaaa",
                        *["".join(rng.choices(LETTRES[:a],k=59)) for a in (2,3,7,22)]]:
                widths={5,9,13,len(raw)}
                pat={i:template(rng.choices(range(5),k=i+4)) for i in range(12)}
                peaks,best=process(exe,raw,widths,pat)
                for n in widths:
                    for m in KS:
                        counts=[Counter(grams(raw[i:i+n],m)) for i in range(len(raw)-n+1)]
                        for k in KS[m]:
                            v=[sum(a for _,a in r.most_common(k)) for r in counts]
                            score,offset=peaks[n,m,k]
                            self.assertEqual(score,max(v))
                            self.assertEqual(v[offset],score)
                for i,seq in pat.items():
                    w=len(seq)
                    fits=[modal_reading(seq,raw[j:j+w]) for j in range(len(raw)-w+1)]
                    self.assertEqual(best[i],(min(fits),fits.index(min(fits)),fits.count(min(fits))))

    def test_algebra(self):
        rng=random.Random(99)
        for _ in range(30):
            stream=[[(rng.randrange(2),rng.choice("abcdef")) for _ in range(23)] for j in range(4)]
            key={x:rng.choice("xyz") for x in sum(stream,[])}
            plain=[[(0,key[x]) for x in row] for row in stream]
            a=top(stream)
            b=top(plain)
            self.assertTrue(all(b[v]["total"]>=a[v]["total"] for v in a))
            altered=[list(row) for row in plain]
            for i in range(6):
                altered[rng.randrange(4)][rng.randrange(23)]=(0,rng.choice("qwe"))
            c=top(altered)
            self.assertTrue(all(c[v]["total"]+6*v[0]>=a[v]["total"] for v in a))
        self.assertGreater(top([[(0,"x")]*4])[1,1]["total"],
                           top([[(0,x) for x in "abba"]])[1,1]["total"])
