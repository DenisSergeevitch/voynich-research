import sys,itertools,unittest,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from two_lines import emit,anchors,places,fits,left_fits,separate,bounds
class TestTransfer(unittest.TestCase):
    def test_fabricated(self):
        # Artificial messages only. The known symbol 'a' is silent.
        key=dict(a="",b="t",c="ex",d="t")
        msg="foxtext"+"/"+"text"+"/"+"textgoes"
        line="abcd"
        self.assertEqual(msg[8:12],emit(line,key))
        right="abcdeh"
        left="jabcd"
        head,m,tail=anchors(right,key)
        self.assertEqual(head,"text")
        self.assertEqual(tail,"")
        span=(8,12)
        opts=[]
        for y in places(msg,head):
            for z,k in fits(msg,y+len(head),m,tail,key):
                if not separate(span,(y,z)) or z-y!=8 or "/" in msg[y:z]:continue
                for a,b,full in left_fits(msg,left,k,[span,(y,z)]):
                    if (a,b)!=(0,7):continue
                    self.assertEqual(emit(left,full),msg[a:b])
                    self.assertEqual(emit(right,full),msg[y:z])
                    opts.append((y,z,full["e"],full["h"]))
        self.assertIn((13,21,"go","es"),opts)
        self.assertFalse(any(separate((i,i+4),(0,4)) for i in places("text","text")))
    def test_scan(self):
        self.assertEqual(list(places("aaaa","aa")),[0,1,2])
        self.assertTrue(separate((1,4),(4,6)))
        self.assertFalse(separate((2,5),(1,6)))
        self.assertEqual(bounds(1,8,9,True),(1,8))
        self.assertEqual(bounds(2,4,9,True),(5,7))
        self.assertEqual(list(fits("g",0,"x","g",dict(a="",b="",c=""))),[])
    def test_enumerator_independent(self):
        rng=random.Random(1536)
        for i in range(55):
            msg="".join(rng.choices("ab",k=9))
            key={"a":rng.choice(["","ab","b"]),"r":"","z":""}
            pattern=rng.choice(["uxu","uaxu","xauu","xx","a","auu","zux"])
            t=rng.choice(["","ab"])
            start=rng.randrange(4)
            actual={(z,tuple(sorted(k.items())))for z,k in fits(msg,start,pattern,t,key)}
            expected=set()
            v=sorted(set(pattern)-key.keys())
            vals=["".join(q) for n in range(4) for q in itertools.product("ab",repeat=n)]
            for parts in itertools.product(vals,repeat=len(v)):
                d=dict(key,**dict(zip(v,parts)))
                if list(d.values()).count("")>3:continue
                u=emit(pattern,d)+t
                if msg.startswith(u,start):expected.add((start+len(u),tuple(sorted(d.items()))))
            self.assertEqual(actual,expected)
if __name__=="__main__":unittest.main()
