from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from study import HOME,PRIOR,read,load_rows

class Provenance(unittest.TestCase):
    def test_landmark_indices(self):
        out=HOME/"resultats/01-releves"
        rows=load_rows(out/"landmarks.csv")
        self.assertEqual(len(rows),33)
        for a,b in zip(rows[:19],read(PRIOR/"30-images/registre.json")["items"],strict=True):
            self.assertEqual((a["locus"],int(a["slot"])),(b["locus"],b["ZL_slot"]))
            if b.get("model"):
                self.assertEqual(a["ZL"],b["model"]["ZL_word"])
        for a,b in zip(rows[19:],load_rows(PRIOR/"11-contradictions/ZL+IT-test.csv"),strict=True):
            self.assertEqual((a["locus"],a["slot"],a["ZL"]),(b["locus"],b["slot"],b["observed"]))
