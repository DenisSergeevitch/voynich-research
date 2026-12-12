import sys,json,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from review import compare,load,EXPECT,FORM

def mock():
    return {i:dict(id=i,lecture="abc",confiance="Forte",note="") for i in EXPECT}

class Worksheet(unittest.TestCase):
    def test_conservative(self):
        a,b=mock(),mock()
        b["R01"]["lecture"]="w"
        b["R02"]["lecture"]="abc?"
        b["R03"]["confiance"]="Faible"
        b["R04"]["confiance"]="Mal situé"
        b["R05"]["confiance"]=""
        b["R06"]["confiance"]="Illisible"
        self.assertEqual([r["etat"] for r in compare(a,b)][:7],[
             "désaccord","indécidable","indécidable","repère à revoir","incomplet","indécidable","accord littéral"])
    def test_validation(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"worksheet.json"
            d=dict(fiche=FORM,observations=list(mock().values()))
            f.write_text(json.dumps(d))
            self.assertEqual(load(f)[2],mock())
            d["observations"][-1]=d["observations"][0]
            f.write_text(json.dumps(d))
            with self.assertRaises(ValueError):
                load(f)

if __name__=="__main__":unittest.main()
