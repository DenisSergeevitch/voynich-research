import sys,itertools,unittest,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from oval_rule import Index,special,terms,render,SIGNS,diagnose

class TestOvalRule(unittest.TestCase):
    def test_literal_rule(self):
        d=dict(zip(SIGNS,SIGNS))
        self.assertEqual(special("oeodEodoodedo"),"oe@dE@doodedo")
        self.assertEqual(special("koeoy"),"koeoy")
        self.assertEqual(terms(special("CeodC"),{**d,"@":""},"C"),("","ed",""))
    def test_domains(self):
        rng=random.Random(13232)
        allvals=["".join(it)for n in range(8) for it in itertools.product("ab",repeat=n)]
        for _ in range(8):
            v={s for s in allvals if s and rng.random()<0.6}
            idx=Index(v)
            for k in range(16):
                q={j:tuple(rng.choice(["","a","b","aa","ba"])for i in range(rng.randint(2,4)))
                      for j in range(5)}
                q[0]=("","")
                match={j:{s for s in allvals if t and s.join(t) in v} for j,t in q.items()}
                n,s,h=idx.solve(q)
                direct=set.intersection(*match.values())
                self.assertEqual(s,direct)
                self.assertEqual(n,{j:len(a)for j,a in match.items()})
                def works(A):return bool(set.intersection(*(match[k]for k in A)))
                if not direct:
                    size=min(len(r)for r in h)
                    self.assertEqual(h,[r for r in itertools.combinations(q,size)if not works(r)])
                    self.assertTrue(all(works(r)for k in range(1,size)for r in itertools.combinations(q,k)))
                else:self.assertFalse(h)
    def test_long_repeat(self):
        key={s:s.lower()for s in SIGNS}
        for rev,x in itertools.product([0,1],["","ribouldingue","ere","a"]):
            temp={s:terms(special(s),{**key,"@":x},"C")for s in ("CeodC","CC","oCCy","qC")}
            source={x.join(t)for t in temp.values()}-{""}
            words=[s[::-1]if rev else s for s in source]
            ix=Index([s[::-1]if rev else s for s in words])
            d=ix.intersect(temp.values())
            if x:self.assertIn(x,d)
            else:self.assertNotIn(x,d)
            self.assertIn(x,ix.intersect([v for k,v in temp.items()if k!="CC"]))

if __name__=="__main__":unittest.main()
