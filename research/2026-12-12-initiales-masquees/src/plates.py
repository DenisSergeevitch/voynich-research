"""Catalogue of inspected Yale regions. No image conversion and no transcript changes."""
from pathlib import Path
import json,csv,argparse
from corpus import FNS,IVT,ROOT,EXTERNAL,HOME,digest,read_pin,dump

# Locus, ZL field (1-based), window x y w h, horizontal limits for the central line,
# and descriptive observations only. Coordinates in pixels of Yale full/full/0.
CASES=[
 ("f1r.14",8,(1630,1693,728,160),(1937,2077),
  "Une marque sombre recouvre le milieu du groupe. Une partie des traits subsiste de chaque côté. Lecture médiane non tranchée."),
 ("f1r.24",2,(426,2608,704,185),(595,718),
  "En début de ligne, une bande verticale claire et des traits très pâles compliquent la séparation des deux premiers groupes. Repère approximatif."),
 ("f6r.13",2,(397,1246,710,161),(735,982),
  "Trois groupes près de la feuille verte. Le deuxième commence par un trait descendant. Le raccord est trop peu net pour arbitrer la forme."),
 ("f23r.6",1,(180,745,710,171),(304,455),
  "Le groupe initial, en retrait sous la ligne précédente, comporte deux hautes hastes voisines puis une suite basse. Mêmes signes transcrits par ZL et IT au premier groupe."),
 ("f23v.6",1,(563,797,710,173),(696,887),
  "Deux longues hastes dans le premier groupe et petite élévation à droite. Ressemblance avec le recto, sans preuve que les deux emplois aient le même sens."),
 ("f25r.5",4,(891,608,896,173),(1180,1366),
  "Au milieu de la ligne, deux groupes courts de profil semblable se touchent presque. Les deux groupes qui les encadrent présentent chacun des hastes."),
 ("f52r.6",5,(870,751,710,174),(1133,1328),
  "Le groupe précédant la dernière forme à gauche du dessin débute par deux traces basses, sur un fond verdâtre. Leur liaison est difficile à juger."),
 ("f75r.38",3,(368,2620,1392,209),(921,1129),
  "Cinq groupes de profil très voisin, suivis d’un sixième plus court avant la bordure verte. Les petits traits internes diffèrent. Le nombre exact de boucles relève des transcriptions."),
 ("f76r.16",5,(722,875,710,169),(1018,1166),
  "Après un groupe avec un signe descendant à gauche, le suivant commence par un petit anneau. Pas de descente comparable immédiatement à gauche de ce dernier."),
 ("f76r.19",4,(620,984,710,168),(888,1067),
  "Le groupe repéré et celui de gauche commencent tous deux par un signe descendant suivi d’une boucle. Un locus marginal sépare les numéros de lignes P0 dans la transcription."),
 ("f82r.4",5,(784,556,710,181),(1196,1372),
  "Objet vertical bleu et rouge entre les groupes. Le groupe situé à droite commence par une boucle. Cette rupture le distingue des enchaînements continus."),
 ("f82r.17",2,(252,1515,710,177),(510,716),
  "Sur une ligne continue, un trait descend nettement à gauche de la boucle du deuxième groupe. La forme du groupe précédent diffère de celle de la ligne 4."),
 ("f103r.1",5,(825,118,710,171),(1091,1249),
  "La première ligne traverse un fond vert. Une boucle suivie d’un petit trait oblique est perceptible au début du groupe. L’encre est plus pâle que dans les groupes voisins. Attribution non tranchée."),
 ("f105r.4",8,(1555,612,710,178),(1812,2011),
  "Au début du groupe, un petit tracé de gauche relie une longue descente et une boucle. Compatible avec le premier choix de ZL, déjà présent avant le test. Le trait s’étend vers la ligne inférieure."),
 ("f106r.29",1,(271,1966,1504,206),(357,529),
  "La troisième des cinq lignes du paragraphe étoilé qui commence en 27 est visible. IT saute le numéro 29. L’image confirme la présence de la ligne, sans arbitrage signe par signe."),
 ("f107r.3",2,(228,265,710,176),(486,636),
  "Ligne se terminant avant le prochain paragraphe étoilé. Un trait très fin surmonte le début du deuxième groupe. La différence entre les lectures de ZL et IT est conservée."),
 ("f108r.43",1,(194,2617,710,179),(367,566),
  "Groupe au début de la ligne, entre deux lignes plus pâles. La petite forme basse avant le signe final est empâtée. Lecture intérieure incertaine."),
 ("f116r.10",1,(119,694,710,164),(228,390),
  "Une grande zone brune verticale masque le milieu du premier groupe. La restitution exacte de ce qui manque ne se vérifie pas sur ce scan."),
 ("f116r.12",1,(124,801,710,172),(224,378),
  "Une zone brune oblique traverse le premier groupe. La partie visible ne permet pas de confirmer le signe sous la zone opaque."),
]
# Interleaved easy and difficult prompts. Only the opaque code is printed.
ORDER=["f76r.16","f1r.14","f52r.6","f116r.10",
       "f23v.6","f105r.4","f108r.43","f82r.17",
       "f1r.24","f107r.3","f6r.13","f76r.19",
       "f103r.1","f82r.4","f116r.12","f23r.6"]

def catalog(folder):
    index=ROOT/"voynich_resources/yale/image_index.json"
    yale={"f"+s["label"]:s for s in json.loads(index.read_text()) if "url" in s}
    scans={}
    lines={}
    for tr,fn in FNS.items():
        path=(folder if tr=="GC" else IVT)/fn
        raw=read_pin(path).decode("latin1").splitlines()
        lines[tr]={row[1:].split(",",1)[0]:dict(line=n,raw=row)
                   for n,row in enumerate(raw,1) if row.startswith("<f") and "," in row.split(">",1)[0]}
    items=[]
    source=HOME/"resultats/29-comparaison/comparison.csv"
    with source.open(encoding="utf8") as f:
        proposals={(q["locus"],int(q["slot"])):q for q in csv.DictReader(f)}
    for loc,slot,bounds,span,observation in CASES:
        pg=loc.split(".")[0]
        row=yale[pg]
        i=row["url"].split("/iiif/2/")[1].split("/")[0]
        if pg not in scans:
            if digest((folder/(i+".jpg")).read_bytes())!=row["sha256"]:
                raise ValueError("Yale digest mismatch "+pg)
            scans[pg]={k:row[k] for k in ("label","url","width","height","sha256","original_tiff_url")}
            scans[pg]["id"]=i
        x,y,w,h=bounds
        if not (0<=x<span[0]<span[1]<x+w<=row["width"] and 0<=y<y+h<=row["height"]):
            raise ValueError(loc)
        record=dict(locus=loc,page=pg,ZL_slot=slot,xywh=bounds,span=span,observation=observation,
                    texts={tr:db.get(loc) for tr,db in lines.items()})
        if loc in ORDER:
            record["code"]=f"R{ORDER.index(loc)+1:02}"
        if (loc,slot) in proposals:
            r=proposals[(loc,slot)]
            record["model"]={k:r[k] for k in ("ZL_word","rendered","model_score","propose","status","IT_word")}
        if record["texts"]["ZL"] is None or (record["texts"]["IT"] is None)!=(loc=="f106r.29"):
            raise ValueError("Unexpected transcription gap "+loc)
        items.append(record)
    if len(scans)!=15 or len({s.get("code") for s in items if s.get("code")})!=16:
        raise ValueError("Wrong presentation inventory")
    return dict(source="Yale University, Beinecke Rare Book and Manuscript Library, MS 408",
            index_sha256=digest(index.read_bytes()),observations="Lecture visuelle après consultation des transcriptions. Aucune adjudication indépendante.",
            coordinates="Pixels à partir de l’angle supérieur gauche du JPEG Yale original. Fenêtre x, y, largeur, hauteur. Repères horizontaux approximatifs sur la ligne centrale, sauf f1r.24 très effacé.",
            scans=scans,items=items,forecast_source_sha256=digest(source.read_bytes()))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    dump(a.out/"registre.json",catalog(a.external))
