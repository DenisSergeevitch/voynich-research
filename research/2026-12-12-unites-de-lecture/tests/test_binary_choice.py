"""Validate the wildcard objective and the distinct-output bound by brute force."""
import itertools,random,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from binary_choice import Index,decompose,assemble,minimum,matching,flags,rules
from panel7 import key

class BinaryChoice(unittest.TestCase):
    def test_domains(self):
        rng=random.Random(5064)
        vocab=["".join(q)for j in range(1,6)for q in itertools.product("ab",repeat=j)]
        for rev in (0,1):
            lex=set(rng.sample(vocab,31))
            idx=Index(lex,rev)
            for n in (1,2,3):
                for mask in itertools.product(["","a","b","ab"],repeat=n):
                    got=idx.options(mask)
                    self.assertEqual(len(got),len(set(got)))
                    brute={v for v in itertools.product(["",*vocab],repeat=n-1)
                        if assemble(mask,v)[::-1 if rev else 1]in lex}
                    self.assertSetEqual(set(got),brute)
    def test_minimum(self):
        rng=random.Random(5731);values=("","i","ii","x","u","m")
        choices=list(itertools.chain.from_iterable(itertools.product(values,repeat=n)for n in (1,2)))
        for _ in range(150):
            rows=[rng.sample(choices,rng.randrange(1,7))for _ in range(rng.randrange(1,10))]
            sols=[]
            for j in range(7):
                sols=[arr for arr in itertools.combinations(sorted(values),j)
                   if all(any(set(a)<=set(arr)for a in opt)for opt in rows)]
                if sols:break
            cost,best=minimum(rows)
            self.assertEqual(cost,j)
            if j<=2:self.assertEqual(sols,best)
            else:self.assertIn(best[0],sols)
        self.assertEqual(minimum([[],[("x",)]]),(None,[]))
        self.assertEqual(minimum([[()]]),(0,[()]))
    def test_truncated_matching(self):
        rng=random.Random(12616)
        for _ in range(200):
            d={j:rng.sample("abcdef",rng.randrange(0,7))for j in range(rng.randint(1,6))}
            peak=max(len(set(x)-{None})for x in itertools.product(*[v or [None]for v in d.values()]))
            self.assertEqual(len(matching({k:v[:len(d)]for k,v in d.items()})),peak)
    def test_rule(self):
        w=["Ce","Ced","Ceyd","ye","eC","dy","CeCed"]
        code=key("i.x.i.a.-.l.m.-")
        lex={"a","ail","aml","m","a","lm","aail"}
        result=list(rules(("","i"),0,code,"e",dict.fromkeys(w,1),dict.fromkeys(w+["qe"],1),lex))
        self.assertTrue(any(r["condition"]=="right_d"and r["swap"]==0 and r["extra_miss"]==1 for r in result))
        self.assertEqual(len(flags("q",0)),36)
