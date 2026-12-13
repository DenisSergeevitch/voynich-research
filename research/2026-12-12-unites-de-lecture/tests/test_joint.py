"""Literal partitions in a toy union with exact compound and erased controls."""
from __future__ import annotations
import sys,unittest,subprocess,itertools,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import load_rows,compile_cpp
from inventories import export

terms="Cdy Co Coky Vd Vdy Vo Vody Vokey Vy dVdy okCd okCo okVy okedy qody qokVdy qokVy qokedy qokey yVdy yVy".split()
sig="qokCedyV"
def decode(w,t):return "".join(t[c]for c in w)
def generated(t):return {decode(w,t)for w in terms}

def oracle(lex):
    ex={}
    for j,f in enumerate(terms):
        if f in ("Co","qokey"):
            ex[f]={s[:i] if f=="Co" else s[3:i]for s in lex
                   for i in range(1 if f=="Co"else 4,len(s))}
    # e is between at least 3 letters and 1. Enumerate aligned substrings.
    ex["qokey"]={s[i:j]for s in lex for i in range(3,len(s)-1)for j in range(i+1,len(s))}
    words=set()
    for s in lex:
        for b in itertools.combinations(range(1,len(s)),5):
            t=dict(zip("qokVdy",[s[i:j]for i,j in zip((0,)+b,b+(len(s),))]))
            if any(decode(f,t)not in lex for f in terms if not set(f)&{"C","e"}):continue
            pairs=itertools.product(ex["Co"],ex["qokey"])
            for c,e in itertools.chain([("",t["V"]),(t["V"],"")],pairs):
                t.update(C=c,e=e)
                if generated(t)<=lex:
                    m=0 if not c else 1 if not e else 2
                    words.add((m,".".join(t[z] or "-"for z in sig)))
    return words

class Joint(unittest.TestCase):
    def test_toy(self):
        with tempfile.TemporaryDirectory()as td:
            tmp=Path(td);exe=compile_cpp("joint",tmp)
            for i in (0,1):
                lex={"abc","ab","c","abcdefgh","aaaaaaaa","aaaa","aaaaa","aa","aaa","a","aaaaaa"}
                for v in [("pre","x","u","bb","i","ax","m","t"),
                          ("in","a","u","","ee","d","zz","ee"),
                          ("x","o","k","c","","d","u","c")]:
                    lex.update(generated(dict(zip(sig,v))))
                if i:lex={s[::-1]for s in lex}
                path=export(tmp/f"p{i}",lex,["qo"])
                f=tmp/"res"
                subprocess.run([exe,path,f],stdout=subprocess.PIPE,check=True)
                raw=load_rows(f)
                for rev in (0,1):
                    w={s[::-1]for s in lex} if rev else lex
                    predicted=[(int(r["model"]),r["values"])for r in raw if int(r["reverse"])==rev]
                    self.assertEqual(len(set(predicted)),len(predicted))
                    self.assertEqual(oracle(w),set(predicted))

if __name__=="__main__":unittest.main()
