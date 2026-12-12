import itertools,random,sys,tempfile,unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from line_match import *

def brute(pat,text):
    # Independent direct enumeration of complete length vectors from each start.
    result={}
    for lev in (0,1,2):
        f=pat.line if lev==2 else pat.core
        keys=sorted(set(f))
        for v in itertools.product(range(4),repeat=len(keys)):
            n=v.count(0)
            if n>3:continue
            lengths=dict(zip(keys,v))
            width=lambda s:sum(lengths[c] for c in s)
            a,b,c=map(width,(pat.x,pat.y,pat.w))
            prefix=width(pat.prefix) if lev==2 else 0
            for j in range(len(text)-width(f)+1):
                p=j+prefix+a+c
                tag=lev,p,a,b,c
                if n>=result.get(tag,100):continue
                if lev==0:
                    if text[j:j+a]==text[p+2*b:p+2*b+a] and text[p:p+b]==text[p+b:p+2*b]:
                        result[tag]=n
                else:
                    d={};s=j
                    for u in f:
                        h=text[s:s+lengths[u]];s+=lengths[u]
                        if h!=d.setdefault(u,h):break
                    else:
                        result[tag]=n
    return result

class EquationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.exe=compile_cpp("equations",Path(cls.tmp.name))
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def test_direct_exhaustion(self):
        ps=[Pattern("cube","ab","acd","","d","dc"),
            Pattern("shared","aab","bca","add","","cd"),
            Pattern("empty","axb","adz","","",""),
            Pattern("ends","abc","bda","","db","da"),
            Pattern("both","ab","cd","","","")]
        patterns={p.name:p for p in ps}
        rng=random.Random(102764)
        texts=["a","aaaaaaaaaa","baabbabbaaabb",
               "".join(rng.choices("aacb",k=16)),"abacabadabacaba"]
        observed={}
        counts=Counter();summary=Counter()
        for r in compute(self.exe,patterns,texts,True):
            prefix=r["book"],r["reverse"],r["case"],r["level"]
            tag=prefix+(r["yy_offset"],r["x"],r["y"],r["w"])
            stat=prefix+(r["min_empty"],)
            if r["kind"]=="E":
                self.assertNotIn(tag,observed)
                observed[tag]=r["min_empty"]
                counts[stat]+=1
            else:
                summary[stat]+=r["count"]
        expected={}
        for i,text in enumerate(texts):
            for d in (0,1):
                for pat in ps:
                    expected.update({(i,d,pat.name)+k:v for k,v in brute(pat,text[::-1] if d else text).items()})
        self.assertEqual(summary,counts)
        self.assertEqual(observed,expected)
    def test_real_line_positives(self):
        pats=patterns()
        rng=random.Random(320761)
        cases=[];goals={}
        for p in pats.values():
            for k in range(4):
                for rep in range(5):
                    signs=sorted(set(p.line))
                    key={s:"".join(rng.choices("abcde",k=rng.randint(1,3))) for s in signs}
                    for s in rng.sample(signs,k):key[s]=""
                    calc=lambda s:"".join(key[x] for x in s)
                    text=calc(p.line)
                    target=(len(cases),rep%2,p.name,len(calc(p.prefix+p.x+p.w)),
                            len(calc(p.x)),len(calc(p.y)),len(calc(p.w)))
                    cases.append(text[::-1] if rep%2 else text)
                    goals[target]=k
        for v in compute(self.exe,pats,cases,True):
            if v["kind"]!="E" or v["level"]!=2:continue
            tag=tuple(v[k] for k in ("book","reverse","case","yy_offset","x","y","w"))
            if tag in goals and v["min_empty"]<=goals[tag]:
                goals.pop(tag)
        self.assertEqual(goals,{})
