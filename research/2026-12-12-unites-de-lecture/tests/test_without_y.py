"""Independent enumeration using okchd and qo, then cheo. Verify variable strings exactly."""
from __future__ import annotations
import re,sys,unittest,tempfile,itertools,subprocess,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows
from without_y import BASE,contains,Flexible
from inventories import export

def literal(lex):
    found=set()
    for s in lex:
        for i,j,l in itertools.combinations(range(1,len(s)),3):
            o,k,c,d=s[:i],s[i:j],s[j:l],s[l:]
            if o+k not in lex or c+d not in lex:continue
            for b in lex:
                if not b.endswith(o)or len(b)<=len(o):continue
                q=b[:-len(o)]
                for p in lex:
                    if len(p)<=len(c+o)or not p.startswith(c)or not p.endswith(o):continue
                    e=p[len(c):-len(o)]
                    v=q,o,k,c,e,d
                    t=dict(zip("qokCed",v))
                    if all("".join(t[a]for a in w)in lex for w in BASE):found.add(v)
    return found

class Y(unittest.TestCase):
    def test_masks(self):
        rng=random.Random(91687)
        for i in range(8):
            raw={"".join(rng.choices("abc",k=rng.randint(1,10)))for j in range(100)}
            idx=Flexible(raw,i%2)
            for j in range(170):
                bits=tuple("".join(rng.choices("abc",k=rng.randint(0,3)))for t in range(rng.randint(2,6)))
                expected={v for v in idx.a if re.fullmatch(".*".join(bits),v)}
                visible={v for v in idx.a if contains(v,bits)}
                self.assertEqual(visible,expected)
                word=idx.lookup(bits)
                if word:self.assertIn(word,expected)
                else:self.assertFalse(expected)
        self.assertFalse(contains("aba",("ab","ba")))
        self.assertTrue(contains("abba",("ab","ba")))

    def test_keys(self):
        rng=random.Random(983)
        with tempfile.TemporaryDirectory() as t:
            tmp=Path(t);exe=compile_cpp("without_y",tmp)
            for i in range(24):
                k=dict(zip("qokCed",[rng.choice(["a","b","xx","cd","e","a"])for _ in range(6)]))
                raw={"".join(k[c]for c in s)for s in BASE}
                if i%4==0:raw.remove("".join(k[c]for c in "kCeo"))
                raw.update(["a","b","abc","cab","ab","aaa","aab","babc","aa"])
                if i%2:raw={w[::-1]for w in raw}
                a=export(tmp/f"p{i}",raw,["e"]);b=tmp/f"k{i}"
                subprocess.run([exe,a,b],check=True,stdout=subprocess.DEVNULL)
                tab=load_rows(b)
                for rev in (0,1):
                    got=[tuple(r["values"].split(".")[:6])for r in tab if r["reverse"]==str(rev)]
                    self.assertEqual(len(got),len(set(got)))
                    self.assertEqual(set(got),literal({w[::-1]for w in raw}if rev else raw))
                    if i%4 and rev==i%2:self.assertIn(tuple(k.values()),got)

if __name__=="__main__":unittest.main()
