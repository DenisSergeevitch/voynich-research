"""Issue the public reading sheet with direct links or checked, unchanged Yale excerpts."""
import argparse
import base64
import csv
from hashlib import sha256
import json
from pathlib import Path

from cards import order, HERE, STUDY, H, W
from alignment import save


def region(r):
    return f'https://collections.library.yale.edu/iiif/2/{r["oid"]}/{r["x"]},{r["y"]},{W},{H}/full/0/default.jpg'


def fix(folder,scan_dirs,out):
    """Check each independently served JPEG against its full scan; no resampling."""
    import cv2
    import numpy as np
    records=[]
    cv2.setNumThreads(1)
    for r in order("V"):
        pg = r["oid"]+".jpg"
        path = next((p/pg for p in scan_dirs if (p/pg).is_file()),None)
        if not path or sha256(path.read_bytes()).hexdigest()!=r["sha256"]:
            raise ValueError(pg)
        x,y=r["x"],r["y"]
        whole=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
        assert whole.shape==(r["height"],r["width"])
        image = folder/("fiche"+r["code"]+".jpg")
        excerpt=cv2.imread(str(image),cv2.IMREAD_GRAYSCALE)
        displayed=whole[y:y+H,x:x+W]
        assert excerpt.shape==displayed.shape==(H,W)
        rho=float(np.corrcoef(excerpt.flatten(),displayed.flatten())[0,1])
        assert rho>.95
        records.append(dict(code=r["code"], sha256=sha256(image.read_bytes()).hexdigest(),
                            correlation=round(rho,5), region=region(r)))
    save(out, records)


def markdown():
    cards=order("V")
    top="""# MS 408 · 34 fragments to read / 34 fragments à observer

**Look at the small sign in the middle.** No knowledge of the script is needed. Record the shape before proposing a reading. The order conceals the folios. The expected answers are stored separately. If you know a fragment, flag it.

**Regardez le petit signe au centre.** On peut participer sans connaître le système de transcription. Notez la forme avant de proposer une lecture. Les pages sont mélangées. Signalez les fragments que vous reconnaissez.

[Download the interactive form / Télécharger la fiche interactive](https://github.com/alxbouchard/voynich-research/raw/refs/heads/main/research/2026-12-12-unites-de-lecture/lectures/atelier.html) · [Blank CSV / Tableau vierge](answers.csv)

Open the downloaded HTML in a browser. It loads images directly from Yale, then exports your answers locally as JSON. No answers are submitted. You can also use the pictures below with the blank CSV.

Ouvrez le fichier HTML téléchargé dans un navigateur. Les images viennent de Yale. Les réponses restent sur votre appareil. Le bouton de la fiche enregistre un fichier JSON. Le tableau vierge permet aussi de travailler avec les images ci-dessous.

| Field | Record 1 for yes, 0 for no, ? for uncertain | Noter 1 pour oui, 0 pour non, ? en cas de doute |
|---|---|---|
| F | Does the small body form a fully closed loop? | Le corps forme-t-il une boucle complètement fermée ? |
| D | Does a descending stroke extend beyond the body on the right? A plain outline is insufficient. | Un trait descend-il à droite en débordant du corps ? Le contour seul ne suffit pas. |
| G | Optional EVA reading, or ? | Transcription EVA facultative, ou ? |
| M | Is the framing wrong? | Le cadrage est-il mauvais ? |
| R | Did you recognise the fragment? | Avez-vous reconnu le fragment ? |
| note | Optional description of the visible stroke | Description facultative du trait |

Do not consult previous answers during the test. If you share a file, remove personal details. Please describe the method used and any prior exposure. A model run should include its training sources and split by physical bifolio.

Gardez les réponses antérieures fermées pendant l’exercice. Avant tout partage, retirez les données personnelles et précisez la méthode et les éventuelles lectures préalables. Pour un modèle, indiquez les données d’apprentissage et la répartition par bifeuillet physique.

"""
    blocks=[]
    for r in cards:
        u=region(r)
        blocks.append(f'<img src="{u}" width="164" alt="{r["code"]}"><br><strong>{r["code"]}</strong>')
    return (top+"|  |  |  |  |\n|:---:|:---:|:---:|:---:|\n"+
            "".join("| "+" | ".join((blocks+["",""])[i:i+4])+" |\n" for i in range(0,len(cards),4))+
            "\nPhotographs / Photographies · [Beinecke Rare Book and Manuscript Library, Yale University, MS 408](https://collections.library.yale.edu/catalog/2002046). "+
            "Uniform 82 × 76 pixel windows. The JPEG regions served by Yale can differ slightly from the full image. "+
            "Fenêtres uniformes de 82 × 76 pixels. La compression des détails peut différer légèrement de celle de la page.\n")


def build(out, images=None):
    if out.exists():
        raise FileExistsError(out)
    template=(HERE/"workshop.template").read_text(encoding="utf-8")
    if images:
        if out.resolve().is_relative_to(STUDY.parents[1].resolve()):
            raise ValueError("Keep the embedded image version outside git")
        with (HERE/"cartes/regions.csv").open() as file:
            check={r["code"]:r for r in csv.DictReader(file)}
    items=[]
    for r in order("V"):
        key=r["code"]
        if images:
            image=(images/("fiche"+key+".jpg")).read_bytes()
            if sha256(image).hexdigest()!=check[key]["sha256"] or check[key]["region"]!=region(r):
                raise ValueError(key)
            src="data:image/jpeg;base64,"+base64.b64encode(image).decode("ascii")
        else:
            src=region(r)
        items.append([key,src])
    assert template.count("@@ITEMS@@")==1
    out.write_text(template.replace("@@ITEMS@@",json.dumps(items,separators=(",",":"))),encoding="utf-8")


def public(out):
    out.mkdir(parents=True,exist_ok=False)
    build(out/"atelier.html")
    (out/"ESSAI.md").write_text(markdown(),encoding="utf-8")
    save(out/"answers.csv", [dict(code=r["code"],F="",D="",G="",M="",R="",note="") for r in order("V")])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--images",type=Path)
    p.add_argument("--verify",type=Path,nargs="+",metavar="SCAN_DIR")
    args=p.parse_args()
    if args.verify and args.images:fix(args.images,args.verify,args.out)
    elif args.verify:p.error("Provide the region directory using --images")
    elif args.images:build(args.out,args.images)
    else:public(args.out)
