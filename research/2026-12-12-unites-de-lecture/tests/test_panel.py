"""Literal all-cut and all-value oracles on small examples, not on Voynich."""
from __future__ import annotations
import sys,subprocess,tempfile,unittest
from pathlib import Path
from collections import Counter
from itertools import combinations,product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import compile_cpp,load_rows
from inventories import export
from panel7 import FIX,TEST,CORNERS,REST,EXTRA6,info,key
from certificate import readings,SIX

def part(s,n):
    for v in combinations(range(1,len(s)),n-1):
        yield tuple(s[i:j]for i,j in zip((0,)+v,v+(len(s),)))
def all_cuts(lex,anchor,nulls=0):
    use=len(anchor)-nulls.bit_count()
    for w in lex:
        for q in part(w,use):
            a=iter(q)
            yield {sym:"" if nulls>>j&1 else next(a) for j,sym in enumerate(anchor)}
def form(s,t):return "".join(t[c]for c in s)
def name(t):return ".".join([x or "-"for x in t.values()]+["-"]*(8-len(t)))
def signatures(t,terms,d):
    return sum(1<<j for j,w in enumerate(terms) if form(w,t)in d)

def produce(t,rev=False):
    return {info(w,t,rev)for w in [FIX]+TEST+EXTRA6}
def variants():
    left=dict(zip(FIX,["a","b","c","c","ee","b","d"]))
    right=dict(zip(FIX,["w","dd","r","t","c","e","d"]))
    small=dict(zip(FIX,"aaabbaa"))
    return produce(left)|produce(right,True)|produce(small)|{"aaabbb","aaab","aaa","abaab","abc","za","c","b"}

class Panel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tempfile.TemporaryDirectory()
        cls.root=Path(cls.t.name)
        cls.exe={k:compile_cpp(k,cls.root) for k in ("verification7","square7","six","five","hole","frequent")}
        cls.alpha=variants()
        cls.path=export(cls.root/"test.txt",cls.alpha,["qo"])
    @classmethod
    def tearDownClass(cls):cls.t.cleanup()
    def setUp(self):
        z=tempfile.TemporaryDirectory();self.addCleanup(z.cleanup)
        self.r=Path(z.name)
    def call(self,cmd,*args):
        subprocess.run([self.exe[cmd],*args],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    def test_seven_masks(self):
        plan=self.r/"wanted"
        plan.write_text("")
        for mask in (0,1,2,8,18,33,64,68,95,126,127):
            detailed=self.r/"tables.csv";compressed=self.r/"total.csv"
            self.call("verification7",self.path,str(27),str(128+mask),plan,compressed,detailed)
            obs={(int(r["reverse"]),r["values"]):int(r["mask"])for r in load_rows(detailed)}
            self.assertEqual(len(obs),len(load_rows(detailed)))
            expected={}
            for d in (0,1):
                lex={w[::-1]if d else w for w in self.alpha}
                # If all signs are empty, the anchor cannot be in any lexicon.
                for t in (all_cuts(lex,FIX,mask) if mask!=127 else ()):
                    z=(1<<len(TEST))-1-signatures(t,TEST,lex)
                    expected[d,name(t)]=z
            self.assertEqual(obs,expected,mask)
            hist=Counter((d,x)for (d,t),x in expected.items())
            self.assertEqual(hist,{(int(r["reverse"]),int(r["mask"])):int(r["n"])for r in load_rows(compressed)})
    def test_seven_selective(self):
        plan=self.r/"wanted"
        want=[7,11,(1<<26)|5]
        plan.write_text("".join(str(v)+"\n"for v in want))
        for z in (-1,4):
            detailed=self.r/"keys";compressed=self.r/"summary"
            self.call("verification7",self.path,"2",str(z),plan,compressed,detailed)
            obs={(int(r["reverse"]),r["values"]):int(r["mask"])for r in load_rows(detailed)}
            expected={}
            for d in (0,1):
                lex={w[::-1]if d else w for w in self.alpha}
                for t in all_cuts(lex,FIX,0 if z<0 else 1<<z):
                    m=(1<<len(TEST))-1-signatures(t,TEST,lex)
                    if m.bit_count()<=2 or any(not m&q for q in want):expected[d,name(t)]=m
            self.assertEqual(obs,expected)
    def test_square(self):
        hist,full,compact=self.r/"hist",self.r/"full",self.r/"compact"
        self.call("square7",self.path,hist,full,compact)
        expected,short=Counter(),Counter()
        for d in (0,1):
            lex={w[::-1]if d else w for w in self.alpha}
            for t in all_cuts(lex,FIX):
                if all(form(w,t)in lex for w in CORNERS):expected[d,signatures(t,REST+["y"],lex)]+=1
            for t in all_cuts(lex,"ACedy"):
                if all(form(w.replace("qok","A"),t)in lex for w in CORNERS+REST[:5]):
                    short[d,min(3,len(t["A"])),int(form("ACey",t)in lex)]+=1
        self.assertTrue(short and expected)
        actual={(int(r["reverse"]),int(r["hit"])):int(r["n"])for r in load_rows(full)}
        self.assertEqual(actual,expected)
        other={(int(r["reverse"]),int(r["width"]),int(r["with_qokchey"])):int(r["n"])for r in load_rows(compact)}
        self.assertEqual(other,short)
    def test_six(self):
        out,count=self.r/"out",self.r/"n"
        self.call("six",self.path,out,count)
        expected={}
        for d in (0,1):
            lex={w[::-1]if d else w for w in self.alpha}
            for t in all_cuts(lex,"qokedy"):
                if all(form(w,t) in lex for w in TEST if "C"not in w):
                    expected[d,name(t)]=signatures(t,EXTRA6,lex)
        result=load_rows(out)
        self.assertTrue(expected)
        self.assertEqual(len(result),len(expected))
        self.assertEqual({(int(r["reverse"]),r["values"]):int(r["hit"])for r in result},expected)
    def test_five(self):
        out,count=self.r/"out",self.r/"n"
        self.call("five",self.path,out,count)
        # First cut the spelling of ykedy and try all possible remaining
        # parts from substrings.  No lexicon suffix index needed.
        expected={}
        for d in (0,1):
            lex={w[::-1]if d else w for w in self.alpha}
            allfrags={s[i:j]for s in lex for j in range(1,len(s)+1)for i in range(j)}
            for word in lex:
                for y,k,e,b,z in part(word,5):
                    if y!=z:continue
                    for c in allfrags:
                        if k+c+b+y not in lex:continue
                        for o in allfrags:
                            if o+k+e+o+b+y not in lex or c+e+o+b+y not in lex:continue
                            for q in allfrags:
                                if q+o+k+c+e+y not in lex:continue
                                t=dict(zip(FIX,(q,o,k,c,e,b,y),strict=True))
                                self.assertTrue(all(form(w,t)in lex for w in SIX[1:]))
                                expected[d,name(t)]=int(form(FIX,t) in lex)
            cf={(d,name(dict(zip(FIX,v,strict=True))))for v in readings(lex)}
            self.assertEqual(cf,{k for k in expected if k[0]==d})
        result=load_rows(out)
        self.assertTrue(expected)
        self.assertEqual(len(result),len(expected))
        self.assertEqual({(int(r["reverse"]),r["values"]):int(r["anchor"])for r in result},expected)
    def test_one_hole(self):
        known=dict(zip(FIX,"abcdeff"))
        miss=dict(zip(FIX,"tuvwxyy"))
        two=dict(zip(FIX,"lmnoprr"))
        lex=produce(known)-{form("kCdy",known)}
        lex|={s[::-1]for s in produce(miss)-{form(FIX,miss)}}
        lex|=produce(two)-{form(FIX,two),form("Cedy",two)}
        out,count=self.r/"out",self.r/"n"
        self.call("hole",export(self.r/"lex",lex,["qo"]),out,count)
        expected=set()
        for d in (0,1):
            words={w[::-1]if d else w for w in lex}
            for t in all_cuts(words,FIX):
                bad={form(w,t)for w in TEST}-words
                if len(bad)<=1:expected.add((d,"known",name(t)))
            possible={s[:j]for s in words for j in range(1,len(s))}
            for v in all_cuts(words,"qokedy"):
                z=[w for w in TEST if "C"not in w and form(w,v)not in words]
                if len(z)>1 and any(w not in ("okeody","ykedy")for w in z):continue
                for c in possible:
                    t={a:c if a=="C"else v[a]for a in FIX}
                    if form(FIX,t)in words:continue
                    misses=[form(w,t)for w in [FIX]+TEST if form(w,t)not in words]
                    if len(misses)<=2:expected.add((d,"two",name(t)))
                    if len(set(misses))==1:expected.add((d,"unknown",name(t)))
        self.assertIn((0,"known",name(known)),expected)
        self.assertIn((1,"unknown",name(miss)),expected)
        self.assertIn((0,"two",name(two)),expected)
        result=load_rows(out)
        self.assertEqual(len(result),len(expected))
        self.assertEqual({(int(r["reverse"]),r["mode"],r["values"]) for r in result},expected)
    def test_frequent_positive(self):
        # Seed labels from the statements checked independently in check_frequent.py.
        forms=("dy oky qoky oty qoty okedy qokedy otedy qotedy okEdy qokEdy otEdy qotEdy "
              "qokey okEy qokEy otEy qokCdy Cdy Ceky Cey Cedy CEdy CEy olkEdy ol qol dol "
              "qokol Col Ceol lCedy lCey Ceody").split()
        signs="qokteEdy"
        t=dict(zip(signs+"Cl",("vu","d","a","lb","ci","n","e","s","ue","ori"),strict=True))
        expected=".".join(t[c] for c in signs)
        for rev in (0,1):
            lex={info(w,t,rev)for w in forms}
            path=export(self.r/("lex"+str(rev)),lex,["qo"])
            out=self.r/"passes"
            self.call("frequent",path,self.r/"numbers",out)
            result=load_rows(out)
            self.assertIn((rev,expected,t["C"],t["l"],1),
                 [(int(r["reverse"]),r["key"],r["C"],r["l"],int(r["strict"])) for r in result])

if __name__=="__main__":unittest.main()
