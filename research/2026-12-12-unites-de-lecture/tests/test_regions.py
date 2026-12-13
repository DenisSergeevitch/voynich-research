"""Compare monotone pruning and the independent suffix proof to literal cuts."""
from __future__ import annotations
import sys,tempfile,random,unittest
from itertools import combinations
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp
from regions import resolve
from inventories import export
from nine import solutions,ANCHOR,SEQUENCE
from panel7 import info,key

def expand(vals,term):
    t=dict(zip(ANCHOR,vals,strict=True))
    return "".join(t[c]for c in term)

def cuts(lex):
    for s in lex:
        for b in combinations(range(1,len(s)),6):
            yield tuple(s[i:j]for i,j in zip((0,)+b,b+(len(s),)))

class Areas(unittest.TestCase):
    def test_small(self):
        rng=random.Random(977)
        def rand(n):
            return "".join(rng.choices(ANCHOR,k=n))
        terms=list(SEQUENCE[1:])+["qok","Cedyqok","y","yyoC","qokCedyqokCedy","qokCedyq"]
        terms+=[rand(rng.randint(1,6))for i in range(10)]
        queries=[(ANCHOR,),SEQUENCE]+[(ANCHOR,s)for s in terms]
        while len(queries)<128:
            queries.append((ANCHOR,*rng.sample(terms,rng.randint(1,7))))
        assert len(queries)==128
        with tempfile.TemporaryDirectory()as td:
            tmp=Path(td);exe=compile_cpp("regions",tmp)
            for i in range(6):
                terms_here=terms if i%2 else list(SEQUENCE[1:])
                vals=tuple(rng.choice(["b","dd","c","aa","f","x"])for c in ANCHOR)
                corpus={expand(vals,s)for s in [ANCHOR]+terms_here}
                if i==4:corpus.discard(expand(vals,"dCedy"))
                if i==5:corpus={"ab","abc","b"}
                corpus.update({"aaaaaaa","aaaaaaaa","bbbbbb","abababba","d","aaaa"})
                if i%2:corpus={s[::-1]for s in corpus}
                path=export(tmp/f"corpus{i}.txt",corpus,["qo"])
                rows,_=resolve(tmp,exe,path,queries,str(i))
                assert len(rows)==256
                for rev in (0,1):
                    lex={s[::-1]for s in corpus} if rev else corpus
                    nine=set();possible=[False]*128
                    for v in cuts(lex):
                        t=dict(zip(ANCHOR,v))
                        valid={z for z in terms if "".join(t[c]for c in z)in lex}
                        if valid.issuperset(SEQUENCE[1:]):nine.add(v)
                        for j,q in enumerate(queries):
                            if not possible[j]and valid.issuperset(q[1:]):possible[j]=True
                    self.assertEqual(nine,set(solutions(lex)))
                    for r in rows:
                        if int(r["reverse"])!=rev:continue
                        j=int(r["query"])
                        self.assertEqual(possible[j],bool(r["witness"]),(i,j,rev))
                        if possible[j]:
                            k=key(r["witness"])
                            self.assertTrue(all(k.values()))
                            for word in queries[j]:
                                self.assertIn(info(word,k,rev),corpus)

if __name__=="__main__":unittest.main()
