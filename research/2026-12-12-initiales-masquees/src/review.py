"""Join two independent, local worksheet exports by code, without consulting an answer key."""
import argparse,csv,hashlib,json,re
from pathlib import Path
from collections import Counter

FORM="MS408-R-20261212-v1"
EXPECT=[f"R{i:02}" for i in range(1,17)]
LEVELS={"","Forte","Moyenne","Faible","Illisible","Mal situé"}

def load(path):
    raw=Path(path).read_bytes()
    if len(raw)>100000:
        raise ValueError("Oversized worksheet")
    doc=json.loads(raw.decode("utf-8-sig"))
    if doc["fiche"]!=FORM:
        raise ValueError("Different form")
    values={}
    for v in doc["observations"]:
        if set(v)!={"id","lecture","confiance","note"} or not all(type(q)==str for q in v.values()):
            raise ValueError("Invalid fields")
        if v["id"] in values or v["confiance"] not in LEVELS:
            raise ValueError("Duplicate ID or invalid confidence")
        values[v["id"]]=v
    if sorted(values)!=EXPECT:
        raise ValueError("Incomplete set of item identifiers")
    return hashlib.sha256(raw).hexdigest(),str(doc.get("code","")).strip(),values

def clear_answer(x):
    return x["confiance"] in {"Forte","Moyenne"} and bool(re.fullmatch(r"[a-z]+",x["lecture"].strip()))

def compare(a,b):
    rows=[]
    for i in EXPECT:
        x,y=a[i],b[i]
        if "Mal situé" in (x["confiance"],y["confiance"]):
            result="repère à revoir"
        elif not x["confiance"] or not y["confiance"]:
            result="incomplet"
        elif not clear_answer(x) or not clear_answer(y):
            result="indécidable"
        elif x["lecture"].strip()==y["lecture"].strip():
            result="accord littéral"
        else:
            result="désaccord"
        rows.append(dict(id=i,etat=result,lectures=[x,y]))
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("first",type=Path)
    p.add_argument("second",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    h1,c1,u=load(a.first)
    h2,c2,v=load(a.second)
    if h1==h2 or (c1 and c2 and c1.casefold()==c2.casefold()):
        p.error("Two distinct exports and different reader codes required when supplied")
    out=a.out.resolve()
    root=Path(__file__).resolve().parents[3]
    if root in out.parents or out==root:
        p.error("Store private reader records outside the repository")
    rows=compare(u,v)
    result=dict(fiche=FORM,sources=[h1,h2],independance="à documenter séparément",
          bilan=Counter(r["etat"] for r in rows),observations=rows)
    with out.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
        f.write("\n")
    print(dict(result["bilan"]))

if __name__=="__main__":
    main()
