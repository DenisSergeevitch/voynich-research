from __future__ import annotations
import unittest,sys,random
from pathlib import Path
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from free_anchor import FIX,solve
def brute(lex):
    # Tiny binary example. Every possible value is an internal subword
    # short enough to leave 5 letters for the other units in a containing form.
    words=["Ceokey","dCedy","okCo","qokedy","yCedy"]
    def render(t,w):return "".join(t[z]for z in w)
    for v in product(("a","b","ab","aa","bb","ba"),repeat=7):
        t=dict(zip(FIX,v,strict=True))
        if all(render(t,w)in lex for w in words):
            yield v,render(t,"Ceo")in lex,render(t,"Coky")in lex
class Unanchored(unittest.TestCase):
    def test_oracle(self):
        # Six-unit qokedy bounds q, o, k, e, d, y by two letters, while
        # five-unit yCedy may admit three for C. Ceokey also has six units.
        wordlist="Ceokey dCedy okCo qokedy yCedy Ceo Coky".split()
        rng=random.Random(170)
        alpha={"a","b","ba","bbaa","abbbbb","babbbb","aaaaaaa"}
        for index in range(16):
            vals=[rng.choice("ab")for _ in range(7)]
            vals[index%7]+=rng.choice("ab")if index%7 not in (4,6,5) else ""
            t=dict(zip(FIX,vals))
            for w in wordlist:
                if len(w)>=5 or rng.random()<.5:alpha.add("".join(t[c]for c in w))
        assert max(map(len,alpha))<=7
        self.assertEqual(sorted(brute(alpha)),sorted(solve(alpha)))
    def test_long(self):
        words="Ceokey dCedy okCo qokedy yCedy Ceo Coky".split()
        a=("long","om","ks","barre","bel","ith","ya")
        t=dict(zip(FIX,a))
        terms={"".join(t[z]for z in w)for w in words}
        self.assertIn((a,True,True),list(solve(terms)))

if __name__=="__main__":unittest.main()
