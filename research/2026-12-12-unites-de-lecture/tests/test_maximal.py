"""Check each of six orientations / silent codes against unconstrained cut oracles."""
from __future__ import annotations
import sys, tempfile, subprocess, unittest, random
from pathlib import Path
from itertools import combinations
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows
from panel7 import FIX,info,key
from inventories import export
from proofs import shortest

def cuts(lex,bits):
    signs=[c for i,c in enumerate(FIX)if not(bits>>i&1)]
    for w in lex:
        for b in combinations(range(1,len(w)),len(signs)-1):
            x=dict.fromkeys(FIX,"")
            x.update(zip(signs,[w[i:j]for i,j in zip((0,)+b,b+(len(w),))],strict=True))
            yield x

def hits(t,ws,d):
    return sum(1<<j for j,w in enumerate(ws)if info(w,t,0)in d)

class Maximal(unittest.TestCase):
    def test_subsets(self):
        rng=random.Random(8734)
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td);exe=compile_cpp("maximal",tmp)
            panels=["qokCdy Cedy qokedy Cdy Ceo Ceokey okCo".split(),
                    "okCey Cey yCey okCd qokeCy qokedy qody CCdy Cdy".split()]
            path=tmp/"panels.txt";path.write_text("\n".join(str(len(p))+" "+" ".join(p)for p in panels))
            for k in range(4):
                lex={"ab","b","a","aaaaaa","aaa","aa","aaaaaaa","bbbbbbb","abaaba","abbabba"}
                for bits in (0,8,16):
                    t={s:""if bits>>i&1 else rng.choice(("a","b","ab","c"))for i,s in enumerate(FIX)}
                    lex.update(info(w,t,k%2)for w in (panels[0]+panels[1]+[FIX])if rng.random()<.7 or w==FIX)
                src=export(tmp/(str(k)+".txt"),lex,["qo"])
                raw=tmp/"raw.csv"
                subprocess.run([exe,src,path,raw,tmp/"log.csv"],check=True)
                rows=load_rows(raw)
                for bits in (0,8,16):
                    for rev in (0,1):
                        pool={w[::-1]for w in lex} if rev else lex
                        options=list(cuts(pool,bits))
                        for j,p in enumerate(panels):
                            result=set()
                            for r in rows:
                                if tuple(int(r[a])for a in ("silent","reverse","panel"))!=(bits,rev,j):continue
                                g=key(r["example"])
                                self.assertIn(info(FIX,g,0),pool)
                                self.assertEqual(int(r["hit"]),hits(g,p,pool))
                                result.add(int(r["hit"]))
                            masks={hits(t,p,pool)for t in options}
                            self.assertEqual({m for m in masks if not any(m!=n and m&n==m for n in masks)},result)
                            full=(1<<len(p))-1
                            misses=[q for q in range(1+full)if not any(q&t==q for t in masks)]
                            expected={q for q in misses if q.bit_count()==min(map(int.bit_count,misses))}
                            self.assertEqual(set(shortest([full^m for m in result])),expected)

if __name__=="__main__":unittest.main()
