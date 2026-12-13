"""Exact scores, masked predictors and exhaustive small completions."""
from __future__ import annotations
import itertools,random,tempfile,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import EXTERNAL,compile_cpp
from anticipate import predictors
from twentysix import Index,Domains,suffix_groups,joined
from diversity import maximise
from material import streams
from controls import vocabularies
from solver import Language,solve,Setting

class Optimisation(unittest.TestCase):
    def test_solver(self):
        # In check mode C++ compares local and full scores at every proposal
        # of the first variable-width sweep. Python re-scores every saved key.
        refs,_=streams(EXTERNAL)
        with tempfile.TemporaryDirectory() as folder:
            exe=compile_cpp("mixed",Path(folder))
            lang=Language(folder,"latin",refs["latin"],vocabularies(refs)["latin"])
            rng=random.Random(708593)
            for n in (6,13,25):
                lines=["".join(rng.choices("abcdefghijklmnopqrstuvwxyz"[:n],k=rng.randrange(3,41)))
                       for _ in range(13)]
                got=solve(exe,lang,lines,Setting(starts=1,empty_sweeps=3,expanded_sweeps=3),check=True)
                self.assertEqual([r["stage"]for r in got["runs"]],["base","empty","expanded"])
    def test_hidden(self):
        r=dict(stem="qokdy",prev="qokdy",width=7,slot=4,section="H",hand="2",role="mid",
               units="qokedy",post="qokedy",added=1)
        for model in ("edges","stem","stem_e","length","stem_width","stem_width_e"):
            for b in ("q","frame"):
                self.assertEqual(predictors(r,b,model),predictors({**r,"post":"y"},b,model))
            self.assertEqual(predictors(r,"prefix",model),
                             predictors({**r,"post":"okedy"},"prefix",model))
        for model in ("stem","tail","tail_q","initials"):
            self.assertEqual(predictors(r,"e",model),
                             predictors({**r,"units":"qokdy","added":0},"e",model))
        self.assertNotEqual(predictors(r,"e","tail"),predictors({**r,"post":"qr"},"e","tail"))
        self.assertEqual(predictors(r,"e","tail"),predictors({**r,"post":"okedy"},"e","tail"))
        self.assertIn("x1=r",predictors({**r,"post":"qr"},"e","tail"))
        self.assertTrue(all("postq"not in feature for feature in predictors(r,"e","tail")))
    def test_maximum(self):
        rng=random.Random(169832)
        parts=[("",""),("a",""),("","b"),("","a",""),("b","a"),("ab",""),("","a")]
        values=["","a","b","ab","aa","bb","ba","aba","bab"]
        for _ in range(120):
            variables={i:(rng.sample(parts,rng.randint(1,4)),rng.sample(values,rng.randint(1,6)))
                       for i in range(rng.randint(1,4))}
            known=set(rng.sample(values,rng.randint(1,4)))
            cap=len(known)+sum(len(x[0])for x in variables.values())
            def score(table):
                return len(known|{table[i].join(q)for i,(shapes,v) in variables.items()for q in shapes})
            optimum=max(score(t)for t in itertools.product(*(q[1]for q in variables.values())))
            for fast in (True,False):
                best,t=maximise(known,variables,cap,shortcut=fast)
                self.assertEqual(best,optimum)
                self.assertEqual(score(t),optimum)
                self.assertEqual(maximise(known,variables,cap,optimum,shortcut=fast),(optimum,None))
        v={i:([("","")],[str(h)for h in range(20)])for i in range(4)}
        best,t=maximise({"0"},v,5)
        self.assertEqual((best,len(set(t.values()))),(5,4))
    def test_suffixes(self):
        rng=random.Random(7725)
        values=["".join(p) for n in range(4)for p in itertools.product("ab",repeat=n)]
        all_words={s for s in values if s}
        for j in range(18):
            pool={s for s in sorted(all_words) if rng.random()<.81}
            h={k:((rng.choice("ab"),""),) for k in ("n","i","I","K","in","In","Jn")}
            t={"C":rng.choice(["","a"]),"a":rng.choice(["","b"])}
            if j==0:
                pool=all_words
                t={"C":"","a":""}
            db=Domains(Index(pool))
            groups=list(suffix_groups(db,h,t))
            counts=joined(groups)
            items=[(x,b,c,n,k)for n,b,a,u,v in groups for x,c,k in itertools.product(a,u,v)]
            narrow=values[:7]
            def ok(tag,val):
                return all(val.join(shape)in pool for shape in h[tag])
            expect=set()
            for n in narrow:
                if not ok("n",n):continue
                allowed=lambda bit:[x for x in narrow if ok(bit,x)and ok(bit+"n",x+n)]
                for x,b in itertools.product(allowed("i"),allowed("I")):
                    for c in narrow:
                        if not ok("Jn",c+n):continue
                        for k in narrow:
                            if ok("K",k) and t["C"]+k+t["a"]+b+n in pool:expect.add((x,b,c,n,k))
            self.assertEqual(len(items),len(expect))
            self.assertEqual(set(items),expect)
            self.assertEqual(counts[0],len(expect))
            self.assertEqual(counts[1],sum(b==i*2 and c==i*3 for i,b,c,n,k in expect))
            if expect:self.assertEqual(sum(v==""for v in counts[2].values()),min(x.count("")for x in expect))

if __name__=="__main__":unittest.main()
