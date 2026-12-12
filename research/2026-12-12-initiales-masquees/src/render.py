"""Render self-contained reports with the unmodified JPEG files in SVG viewports."""
from pathlib import Path
from base64 import b64encode
from html import escape
from datetime import date
import json,csv,argparse,re
from corpus import HOME,EXTERNAL,digest
from plates import catalog
ROOT=HOME/"presentation"
FILES=HOME/"resultats"

def load(p):
    return (ROOT/p).read_text(encoding="utf8")

def records(path):
    with (FILES/path).open(encoding="utf8") as f:
        return list(csv.DictReader(f))

def documents(folder):
    db=catalog(folder)
    if json.loads(json.dumps(db))!=json.loads((FILES/"30-images/registre.json").read_text()):
        raise ValueError("Image source or catalog changed")
    byloc={v["locus"]:v for v in db["items"]}
    bycode={v["code"]:v for v in db["items"] if "code" in v}
    scans=db["scans"]
    for kind in ["resultats","relecture"]:
        mapping={}
        blind=kind=="relecture"
        t=load(kind+".html").replace("{{CSS}}",load("style.css"))
        def picture(loc):
            item=byloc[loc]
            pg=item["page"]
            code=mapping.setdefault(pg,"v"+str(len(mapping)+1))
            x,y,w,h=item["xywh"]
            # Keep horizontal anchors fixed, centering the intended row for the reading sheet.
            y+={"f23r.6":-30,"f103r.1":19,"f1r.24":-6}.get(loc,0)
            a,b=item["span"]
            label="Détail photographique "+(item["code"] if blind else loc)
            return f'''<div class="plate">
              <div class="ticks" style="margin-left:{100*(a-x)/w:.4f}%;width:{100*(b-a)/w:.4f}%"></div>
              <svg role="img" aria-label="{escape(label)}" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}">
               <use href="#{code}"></use></svg></div>'''
        if blind:
            cards=[]
            for i,(code,obj) in enumerate(sorted(bycode.items())):
                card=load("item.html").replace("{{ID}}",code).replace("{{PHOTO}}",picture(obj["locus"]))
                cards.append(card)
            pages=[]
            for j in range(4):
                s=load("feuille.html").replace("{{PAGE}}",str(j+1)).replace("{{CARDS}}","".join(cards[j*4:j*4+4]))
                pages.append(s)
            t=t.replace("{{PAGES}}","\n".join(pages))
        else:
            t=re.sub(r"{{IMG ([a-z0-9.]+)}}",lambda m:picture(m[1]),t)
            t=re.sub(r"{{URL (f[0-9]+[rv])}}",lambda m:scans[m[1]]["url"],t)
            # All values for the interactive table, including the original 51.
            data=records("31-bibliotheque/comparison.csv")
            columns=("page","width","k","chars","state","guaranteed","original","latVUC_best",
                     "ita1885_best","latVUC_locus","ita1885_locus","new_peak","new_bound","prior_bound")
            values=[]
            for q in data:
                values.append({k:(int(q[k]) if q[k].isdigit() else q[k]) for k in columns})
            t=t.replace("{{DATA}}",json.dumps(values,ensure_ascii=False).replace("<","\\u003c"))
            t=t.replace("{{TABLE}}","".join(
                f'<tr><th scope="row">{v["page"]}</th><td>{v["width"]}</td><td>{v["guaranteed"]}</td>'
                f'<td>{v["original"]}</td><td>{v["new_peak"]}</td><td>{v["prior_bound"]}</td><td>{v["new_bound"]}</td></tr>'
                for v in values if (v["chars"],v["state"],v["k"])==(0,0,50)))
        definitions=[]
        for pg,code in mapping.items():
            v=scans[pg]
            src=(folder/(v["id"]+".jpg")).read_bytes()
            assert digest(src)==v["sha256"]
            definitions.append(f'<image id="{code}" width="{v["width"]}" height="{v["height"]}" '
                      f'href="data:image/jpeg;base64,{b64encode(src).decode("ascii")}"></image>')
        t=t.replace("{{JPEG}}","".join(definitions))
        if "{{" in t:
            raise ValueError("Unresolved template field "+t[t.find("{{"):t.find("{{")+70])
        yield f"Voynich-{kind}-2026-12-12.html",t

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    for name,value in documents(a.external):
        with (a.out/name).open("x",encoding="utf8") as f:
            f.write(value)
        print(name,len(value))
