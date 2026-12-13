"""Bornes de répétition du Lapidario. Python 3.9+, bibliothèque standard, hors ligne."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

# Les tailles incluent la place sans inscription des Gémeaux, ajoutée après f72r2.19.
PANNEAUX = {
    "f71v":  ("Taureau", (10, 5)),
    "f72r1": ("Taureau", (10, 5)),
    "f72r2": ("Gémeaux", (5, 16, 9)),
    "f72r3": ("Cancer", (12, 11, 7)),
    "f72v2": ("Vierge", (18, 12)),
    "f72v1": ("Balance", (20, 10)),
    "f73v":  ("Sagittaire", (4, 16, 10)),
}
FICHIERS = {"ZL": "ZL3b-n.txt", "IT": "IT2a-n.txt"}
# Lecture manuelle de l'édition de la Biblioteca Virtual Miguel de Cervantes.
# Échantillon de noms de base choisis pour leurs reprises. Voir RAPPORT.md.
PIERRES = {
    "coral": {"Taureau": (11, 12)},
    "aliaza": {"Taureau": (23, 29), "Vierge": (2, 3, 4)},
    "bezaar": {"Gémeaux": (9, 10, 11)},
    "adehenich": {"Cancer": (1, 2, 3, 4, 5)},
    "calcant": {"Vierge": (10, 11)},
    "marcasita": {"Balance": (21, 22, 23)},
    "azarnech": {"Sagittaire": (12, 13)},
}
LZ = re.compile(r"^<([^.]+)\.(\d+),([@&])Lz>\s*(.*)")
UNITE = re.compile(r"(?:@\d{3};|c[kptf]h|ch|sh|[a-z?])'*")


def exiger(vraie, detail):
    if not vraie:
        raise ValueError(detail)


def charger(path):
    data = path.read_bytes()
    lines = data.decode("utf-8").splitlines()
    rows, tailles, bande = {}, defaultdict(list), 0
    for ligne in lines:
        m = LZ.match(ligne)
        if not m or m[1] not in PANNEAUX:
            continue
        page, n, marque, texte = m.groups()
        if marque == "@":
            tailles[page].append(0)
            bande += 1
        exiger(tailles[page], page)
        tailles[page][-1] += 1
        lieu = f"{page}.{n}"
        exiger(lieu not in rows, lieu)
        brut = re.sub(r"<![^>]*>|!", "", texte).strip()
        rows[lieu] = (page, bande, brut)
        if lieu == "f72r2.19":
            tailles[page][-1] += 1
            rows["f72r2.19+vide"] = (page, bande, "")
    exiger({p: tuple(v) for p, v in tailles.items()} ==
           {p: v for p, (_, v) in PANNEAUX.items()}, tailles)
    exiger(len(rows) == 180, len(rows))
    return rows, dict(sha256=hashlib.sha256(data).hexdigest(), version=lines[2])


def lectures(brut):
    """Toutes les alternatives et chaque virgule décidée indépendamment."""
    parts = re.split(r"(\[[^\[\]]*\])", brut.replace("{", "").replace("}", ""))
    choix = [p[1:-1].split(":") if p.startswith("[") else [p] for p in parts]
    for suite in product(*choix):
        morceaux = "".join(suite).split(",")
        for blancs in product(("", "."), repeat=len(morceaux)-1):
            ligne = morceaux[0] + "".join(b+s for b, s in zip(blancs, morceaux[1:]))
            yield tuple(mot for mot in ligne.split(".") if mot)


def possibilites(bruts, largeur=0):
    """None = toute valeur admissible. Les ensembles restent propres à une position."""
    if any(not s or "?" in s for s in bruts):
        return None
    options = set()
    for brut in bruts:
        for mots in lectures(brut):
            if not largeur:
                options.update(mots)
            else:
                texte = "".join(mots)
                units = tuple(UNITE.findall(texte))
                exiger("".join(units) == texte, brut)
                options.update(units[i:i+largeur] for i in range(len(units)-largeur+1))
    return options


def groupes(rows):
    result = defaultdict(list)
    for lieu, (page, bande, brut) in rows.items():
        result[PANNEAUX[page][0]].append((lieu, bande, brut))
    return result


def compter(pos):
    # Une légende peut fournir plusieurs options, mais compte une seule fois par option.
    jokers = [lieu for lieu, _, opts in pos if opts is None]
    compte = Counter(mot for _, _, opts in pos if opts is not None for mot in opts)
    maximum = max(compte.values(), default=0)
    tetes = {mot: [lieu for lieu, _, opts in pos if opts is not None and mot in opts]
             for mot in sorted(compte) if compte[mot] == maximum and maximum > 1}
    return compte, dict(jokers=jokers, maximum_hors_jokers=maximum,
                        plafond=maximum+len(jokers), ex_aequo=tetes)


def test_mots(table):
    comptes, par_signe, compat = {}, {}, {}
    for signe, pos in table.items():
        comptes[signe], par_signe[signe] = compter(pos)
    for nom, exigences in PIERRES.items():
        pool = set().union(*(comptes[s] for s in exigences))
        # Si tous les rangs requis sont couverts par des jokers, tout mot convient.
        def possible(mot):
            return all(comptes[s][mot]+len(par_signe[s]["jokers"]) >= len(rangs)
                       for s, rangs in exigences.items())
        compat[nom] = ["*"] if possible(None) else sorted(m for m in pool if possible(m))
    detail = {m: {s: comptes[s][m] for s in ("Taureau", "Vierge")}
              for m, nb in comptes["Taureau"].items() if nb >= 2}
    return dict(signes=par_signe, candidats_par_nom=compat,
                mots_repetes_taureau_hors_jokers=detail)


def fenetres(pos, taille):
    # Le sens inverse retrouve les mêmes ensembles de positions. L'ordre des signes
    # dans la légende ne change pas. Les rangs affichés sont en base 1.
    for i in range(len(pos)):
        yield [pos[(i+j) % len(pos)] for j in range(taille)]


def test_fragment(table):
    """Variante exploratoire, Vierge consécutive, Taureau sans ordre imposé."""
    taureau, bilan = compter(table["Taureau"])
    exiger(not bilan["jokers"], "Revoir le calcul des candidats du Taureau")
    vierge = table["Vierge"]
    bandes = defaultdict(list)
    for row in vierge:
        bandes[row[1]].append(row)
    out = {}
    for mode, segments in [("ordre_IVTFF_bouclé", [vierge]),
                            ("chaque_anneau_bouclé", list(bandes.values()))]:
        candidats = []
        total = 0
        for segment in segments:
            for bloc in fenetres(segment, 3):
                total += 1
                fixes = [opts for _, _, opts in bloc if opts is not None]
                exiger(fixes, "Trois jokers consécutifs")
                for chaine in sorted(set.intersection(*fixes)):
                    candidats.append(dict(lieux=[x[0] for x in bloc], unites=chaine,
                                           positions_taureau=taureau[chaine]))
        out[mode] = dict(fenetres=total, fragments=candidats,
                         possibles=sum(c["positions_taureau"] >= 2 for c in candidats))
    return out


def temoins():
    # Les positions non étudiées ont un nom artificiel différent à chaque rang.
    # Ce tableau réduit vérifie l'algorithme. Il ne reconstitue pas les roues.
    tab = defaultdict(list)
    for signe, tailles in PANNEAUX.values():
        for taille in tailles:
            bande = len(tab[signe])+1
            for _ in range(taille):
                rang = len(tab[signe])+1
                nom = next((p for p, spec in PIERRES.items() if rang in spec.get(signe, ())),
                           "x" + chr(97 + rang // 26) + chr(97 + rang % 26))
                tab[signe].append((signe+str(rang), bande, nom))
    def lire(largeur):
        return {s: [(loc, r, possibilites([v], largeur)) for loc, r, v in seq]
                for s, seq in tab.items()}
    ok = test_mots(lire(0))["candidats_par_nom"]
    exiger(all(nom in options for nom, options in ok.items()), ok)
    fragments = test_fragment(lire(3))
    exiger(all(d["possibles"] > 0 for d in fragments.values()), fragments)
    for signe, rang in [("Cancer", 5), ("Taureau", 29)]:
        loc, r, _ = tab[signe][rang-1]
        tab[signe][rang-1] = (loc, r, "zqqz")
    non = test_mots(lire(0))["candidats_par_nom"]
    exiger(not non["adehenich"] and not non["aliaza"], non)
    exiger(all(d["possibles"] == 0 for d in test_fragment(lire(3)).values()), non)
    exiger(possibilites(["o,ar,y"]) == {"o", "ar", "y", "oar", "ary", "oary"}, "virgules")
    exiger(possibilites(["[ch:a]e.oy"], 3) == {("ch","e","o"), ("a","e","o"), ("e","o","y")}, "unités")
    return dict(noms_retrouves=sorted(n for n, opts in ok.items() if n in opts),
                retrait_de_deux_occurrences=sorted(n for n in non if not non[n]),
                fragments_aliaza=fragments)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="racine du dépôt")
    parser.add_argument("--out", type=Path, required=True, help="dossier de résultats hors dépôt")
    args = parser.parse_args()
    root, dest = args.root.resolve(), args.out.resolve()
    exiger(dest != root and root not in dest.parents, "Choisir un dossier de sortie hors du dépôt")
    donnees = root / "voynich_20261028" / "data"
    sorties = dict(temoins=temoins(), sources={}, rangs_du_lapidario=PIERRES, mots={})
    editions = {}
    for code, nom in FICHIERS.items():
        editions[code], sorties["sources"][nom] = charger(donnees / nom)
    zl, it = editions["ZL"], editions["IT"]
    exiger(list(zl) == list(it), "Lieux ou ordre divergents")
    exiger(all(zl[k][:2] == it[k][:2] for k in zl), "Bandes divergentes")
    ref = groupes(zl)
    def tableau(codes, largeur):
        return {s: [(loc, band, possibilites([editions[c][loc][2] for c in codes], largeur))
                    for loc, band, _ in seq] for s, seq in ref.items()}
    for titre, codes in [("ZL", ["ZL"]), ("IT", ["IT"]), ("union", ["ZL","IT"])]:
        sorties["mots"][titre] = test_mots(tableau(codes, 0))
    for largeur in (2, 3):
        sorties[f"aliaza_{largeur}_unites"] = test_fragment(tableau(["ZL","IT"], largeur))
    gem = ref["Gémeaux"]
    sorties["gemeaux"] = {rang: dict(lieu=loc, ZL=v, IT=it[loc][2])
                           for rang, (loc, _, v) in enumerate(gem, 1) if rang in (7,8,9,10,11,19)}
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "positions.tsv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(["signe","rang","bande_globale","lieu","ZL","IT","mots_possibles"])
        for signe, seq in tableau(["ZL","IT"], 0).items():
            for i, (loc, band, opts) in enumerate(seq, 1):
                writer.writerow([signe,i,band,loc,zl[loc][2],it[loc][2],
                                 "*" if opts is None else " ".join(sorted(opts))])
    rapport = json.dumps(sorties, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (dest / "resultats.json").write_text(rapport, encoding="utf-8")
    print("179 inscriptions et 1 emplacement vide. Témoins vérifiés.")
    print("Plafond pour le Cancer", sorties["mots"]["union"]["signes"]["Cancer"]["plafond"])
    print("Mots pour les deux séries d’aliaza", sorties["mots"]["union"]["candidats_par_nom"]["aliaza"])
    for mode, r in sorties["aliaza_3_unites"].items():
        print(mode, r["fenetres"], "fenêtres,", r["possibles"], "fragments compatibles")


if __name__ == "__main__":
    main()
