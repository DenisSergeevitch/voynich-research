"""Embed one verified Yale JPEG, retaining all alternative transcriptions."""
from pathlib import Path
import argparse,csv,json,base64,hashlib
from labels import HERE

def build(base,scan,out):
    source=scan.read_bytes()
    now=hashlib.sha256(source).hexdigest()
    assert now=="4b0f31d1e08b8f026886aa599232b7dfcd33417b1eef43a44e619c3ebd21faa5"
    def read(name):
        with (base/name).open()as f:return list(csv.DictReader(f))
    rows=read("etoiles/drawings.csv")
    b={r["id"]:r for r in read("etoiles-mots/labels.csv")}
    second={r["id"]:r for r in read("taille/measurements.csv")}
    lab=[t for t in read("etoiles-mots/scores.csv")if t["source"]=="same"and t["attach"]=="clear"and
         t["minimum"]=="0"and t["permutation"]=="panel"]
    assert len(rows)==88 and len(b)==53 and len(second)==59
    assert {t["test"]:round(float(t["mean"])*100)for t in lab}==dict(length=43,dice=48,dice_adjusted=43,box=47)
    for r in rows:
        key=r["id"]
        val=b.get(key,second.get(key));assert val
        if key in second:assert float(val["size"])==float(second[key]["size"])
        r["size"]=float(val["size"])
        r["uncertain"]=val.get("uncertain",val.get("uncertainty",""))
        r["distance"]=float(second[key]["distance"]) if key in second else -1
        for a in ("x","y","x0","x1","y0","y1","r"):
            if r[a]:r[a]=int(r[a])
    template=(HERE/"star_guide.html").read_text()
    rendered=template.replace("@@ROWS@@",json.dumps(rows,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c"))
    rendered=rendered.replace("@@IMAGE@@",base64.b64encode(source).decode())
    assert "@@"not in rendered and rendered.count("data:image/jpeg")==1
    with out.open("x",encoding="utf8")as f:f.write(rendered)
    print(out,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--from-folder",type=Path,default=HERE)
    p.add_argument("--scan",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    build(a.from_folder,a.scan,a.out)
