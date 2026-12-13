"""Exact set equality, not only satisfiability. Independent of C++ segmentation."""
import itertools,random,tempfile,sys,unittest,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp
from inventories import export
from wildcards import enumerate_all,matches,SpanIndex
from panel7 import key,ALPH
from without_y import Flexible

def exhaustive(lex,words,rev):
    signs=sorted(set("".join(words)))
    vals=sorted({w[i:j] for w in lex for i in range(len(w))for j in range(i+1,len(w)+1)})
    for arr in itertools.product(vals,repeat=len(signs)):
        tab=dict(zip(signs,arr))
        if all("".join(tab[c]for c in w)[::-1 if rev else 1]in lex for w in words):
            yield ".".join(tab.get(c,"-")for c in ALPH+"-")

class Lists(unittest.TestCase):
    def test_all_assignments(self):
        rng=random.Random(709031)
        with tempfile.TemporaryDirectory()as name:
            tmp=Path(name);exe=compile_cpp("all_subkeys",tmp)
            groups=dict(a=["qok","ko","oo"],b=["qk","ok","qq"],c=["ok","kq","oqo","q"],
                        d=["ko","o","kq","qoo"],e=["ok","o","okok"],f=["q","o","oo","qo","qk"])
            candidates=["".join(v)for i in range(1,5)for v in itertools.product("ab",repeat=i)]
            for j in range(6):
                lex=set(rng.sample(candidates,12))
                path=export(tmp/f"d{j}.txt",lex,["q"])
                rows,_=enumerate_all(exe,path,tmp,str(j),groups)
                got={(r["id"],int(r["reverse"]),r["values"])for r in rows}
                expected={(label,rev,key)for label,words in groups.items()for rev in (0,1)
                  for key in exhaustive(lex,words,rev)}
                self.assertSetEqual(got,expected)

    def test_free_unit_against_regex(self):
        rng=random.Random(516)
        candidates=["".join(v)for i in range(1,7)for v in itertools.product("ab",repeat=i)]
        for _ in range(5):
            lex=set(rng.sample(candidates,14))
            for rev in (0,1):
                idx=Flexible(lex,rev)
                fast=SpanIndex(lex,rev)
                for wild in "qok":
                    table={c:""if wild==c else rng.choice(["a","ba","b","aa"])for c in "qok"}
                    for n in range(1,6):
                        for seq in itertools.product("qok",repeat=n):
                            word="".join(seq)
                            reg=re.compile("".join(".*"if c==wild else table[c]for c in word))
                            possibilities={w for w in lex if reg.fullmatch(w[::-1]if rev else w)}
                            s=matches(word,wild,table,idx,lex,rev)
                            self.assertTrue(s in possibilities if possibilities else not s)
                            self.assertEqual(s,matches(word,wild,table,fast,lex,rev))
