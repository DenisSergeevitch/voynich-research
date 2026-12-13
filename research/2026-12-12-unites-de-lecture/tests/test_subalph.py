"""Compare the constraint solver with literal product enumeration over every substring."""
import unittest,itertools,tempfile,random,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows
from inventories import export

def brute(words,lex,rev):
    allsigns=sorted(set("".join(words)))
    parts={s[i:j] for s in lex for i in range(len(s))for j in range(i+1,len(s)+1)}
    for vals in itertools.product(sorted(parts,key=len),repeat=len(allsigns)):
        table=dict(zip(allsigns,vals))
        if all("".join(table[c]for c in w)[::-1 if rev else 1] in lex for w in words):return True
    return False

def check(tmp,exe,lex,forms,n,exact=True):
    root=tmp/str(n);root.mkdir()
    path=export(root/"lex.txt",lex,["q"])
    file=root/"groups"
    with file.open("x")as f:
        for i in range(2):
            for j,w in enumerate(forms):print(j,i,len(w),*w,file=f)
    subprocess.run([exe,path,file,root/"calls.csv"],check=True)
    out=load_rows(root/"calls.csv")
    assert len(out)==2*len(forms)
    for r in out:
        w=forms[int(r["id"])];rev=int(r["reverse"]);call=int(r["solved"])
        if exact:assert bool(call)==brute(w,lex,rev),(w,lex,rev,r)
        if call:
            table=dict(zip("qokCedy",r["values"].split(".")))
            assert all(table[k]not in ("","-")for k in "".join(w))
            assert all("".join(table[k]for k in s)[::-1 if rev else 1]in lex for s in w)
    return out

class Subalphabet(unittest.TestCase):
    def test_all(self):
        rng=random.Random(9706831)
        forms=[["qok","qko","ok","koo"],["ko","qo","qk","kkq"],
               ["ko","qo","koqko"],["ko","qo","kqk","ok"],["ok","okoko","oo","k"],
               ["o","o","k","ko","kq"],["o","o","k","ko","qko"],
               ["ko","o","qokq","oqo"],["ok","oo","qqq","koqk","qqo","kq"]]
        with tempfile.TemporaryDirectory()as t:
            tmp=Path(t);exe=compile_cpp("subalph",tmp)
            small={"".join(w)for n in (1,2,3,4) for w in itertools.product("ab",repeat=n)}
            cases=[]
            for i in range(14):
                x=set(rng.sample(sorted(small),rng.randint(4,11)))
                cases+=check(tmp,exe,x,forms,i)
            self.assertEqual({r["solved"]for r in cases},{"0","1"})
            # A table with a 14 letter chunk, two colliding units, or a missing word.
            words=["qokCedy","Cedy","qokedy","dCeo","dy","qok","okeody","ok","y","Co"]
            table=dict(zip("qokCedy",["a"*14,"b","bc","a","b","c","z"]))
            raw={"".join(table[k]for k in w)for w in words}
            for i,pool in enumerate((raw,{v[::-1]for v in raw})):
                out=check(tmp,exe,pool,[words],i+14,False)
                self.assertEqual(out[i]["solved"],"1")

if __name__=="__main__":unittest.main()
