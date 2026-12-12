import sys,tempfile,unittest,random
from itertools import accumulate,product
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from constraints import build,template,search,SHAPES,groups
from corpus import Line

def naive(words,cap,pat):
    s="".join(words)
    boundary={0,*accumulate(map(len,words))}
    out={}
    for shape,i,x,y in product(SHAPES,range(len(s)),range(1,cap+1),range(1,cap+1)):
        X=s[i:i+x]
        j=i+x*shape.index("Y")
        Y=s[j:j+y]
        parts=[X if k=="X" else Y for k in shape]
        if len(X)!=x or len(Y)!=y or not s.startswith("".join(parts),i):
            continue
        full={i,*accumulate(map(len,parts),initial=i)}<=boundary
        out.setdefault((shape,x,y,int(X==Y),int(full)),[]).append(i)
    matches={}
    for k,v in pat.items():
        widths=[]
        for i in range(len(s)):
            key={}
            width=0
            for u,w in zip(v,s[i:]):
                if key.setdefault(u,w)!=w:
                    break
                width+=1
            widths.append(width)
        matches[k]=dict(matched=max(widths),offset=widths.index(max(widths)),n=widths.count(len(v)))
    return {k:(len(v),v[0]) for k,v in out.items()},matches

class Equality(unittest.TestCase):
    def test_exhaustive(self):
        gen=random.Random(41133)
        data=["amo te te amo","amo amo te te amo","abc bc bc abc abc","a aa aaaa aa aaa a"]
        data+=["".join(gen.choices("ab ",k=37)) for _ in range(14)]
        p={i:template(k) for i,k in enumerate(("a","ab","abcabb","aaaa","abba","abcadbbe","aabba"))}
        with tempfile.TemporaryDirectory() as tmp:
            exe=build(tmp)
            for raw in data:
                words=raw.split()
                expected,rows=naive(words,6,p)
                motifs,got=search(exe,words,p,6)
                gotm={(r["shape"],r["x"],r["y"],r["equal"],r["all_boundaries"]):(r["n"],r["offset"]) for r in motifs}
                self.assertEqual(gotm,expected)
                self.assertEqual(got,rows)

    def test_state(self):
        l=Line("a","a","a","A","?","?","L",False,("qy","qy","qoy","qoy","qy"))
        self.assertEqual(groups(l,"ZL","state",True),[(0,"qy"),(1,"qy"),(1,"oy"),(1,"oy"),(1,"qy")])
        self.assertEqual(template(groups(l,"ZL","state")),template("abc cb".replace(" ","")))
        self.assertEqual(template(groups(l,"ZL","plain")),template("xxyyx"))
