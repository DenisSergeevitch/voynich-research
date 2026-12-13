"""Compare prefix shortcuts with direct enumeration of every split on small examples."""
from __future__ import annotations
import itertools,subprocess,sys,unittest,tempfile,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows
from budgets import data
from inventories import export

def literal(lex,words):
    out=set()
    for s in lex:
        for q in itertools.combinations(range(1,len(s)),5):
            val=tuple(s[i:j]for i,j in zip((0,)+q,q+(len(s),)))
            t=dict(zip("qokCdy",val))
            if all("".join(t[c]for c in w)in lex for w in words):out.add(val)
    return out

class E(unittest.TestCase):
    def test_both(self):
        gen=random.Random(90431)
        words=[w for w,r in data().items()if r[1]and "e"not in w]
        self.assertEqual(len(words),33)
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp);exe=compile_cpp("without_e",d)
            spec=d/"sample";spec.write_text("\n".join(words)+"\n")
            for n in range(16):
                k={c:gen.choice(("a","x","x","or","ii","b","i"))for c in "qokCdy"}
                lex={"".join(k[c]for c in w)for w in words}
                if n%4==3:lex.discard("".join(k[c]for c in words[2]))
                lex|={"a","b","ar","ab","aa","or","i","e"}
                if n%2:lex={v[::-1]for v in lex}
                tables=d/f"t{n}"
                subprocess.run([exe,export(d/f"p{n}",lex,["q"]),spec,tables],check=True,stdout=subprocess.DEVNULL)
                rows=load_rows(tables)
                for rev in (0,1):
                    got=[tuple(v for v in r["values"].split(".")if v!="-")for r in rows if int(r["reverse"])==rev]
                    self.assertEqual(len(got),len(set(got)))
                    self.assertEqual(set(got),literal({s[::-1]for s in lex}if rev else lex,words))
                    if n%4!=3 and rev==n%2:self.assertIn(tuple(k.values()),got)

if __name__=="__main__":unittest.main()
