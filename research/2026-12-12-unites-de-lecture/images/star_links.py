"""Audit postérieur des rattachements de f68r. Python 3.10+, sans réseau."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from functools import lru_cache
from itertools import product
from math import ceil, floor, fsum, hypot, prod
from pathlib import Path
from typing import NamedTuple

P1, P2 = "f68r1", "f68r2"
FILES = ("SOURCES.json", "etoiles-geometrie.json", "etoiles-cotees.csv",
         "etoiles-relecture.csv", "etoiles-liens.csv", "etoiles/calibration.json",
         "etoiles/drawings.csv", "etoiles-mesures.csv", "taille/measurements.csv",
         "taille/sizes.csv")
MARGIN = 25


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def affine_box(position, matrix):
    _, x, y, w, h = position
    xs, ys = [[a*u + b*v + c for u, v in product((x, x+w), (y, y+h))]
              for a, b, c in matrix]
    return [floor(min(xs)), floor(min(ys)), ceil(max(xs)), ceil(max(ys))]


class Edge(NamedTuple):
    rect: float            # Centre de l'étoile au point le plus proche de la case.
    gap: float             # Ancien critère de réserve, dépend du rayon d'affichage.
    centre: float          # Centre à centre.
    end: float             # Plus proche des milieux des deux bords verticaux.
    side: str              # G, D ou I si l'abscisse est dans celle de la case.
    half: str              # Par rapport au milieu horizontal de la case.
    dy: int                # Débordement vertical, nul si y0 <= y <= y1.


def edge(box, star, dx=0, dy=0):
    a, b, c, d = box
    x, y = int(star["x"])-dx, int(star["y"])-dy
    mx, my = (a+c)/2, (b+d)/2
    vy = max(b-y, 0, y-d)
    dist = hypot(max(a-x, 0, x-c), vy)
    return Edge(dist, dist-int(star["r"]), hypot(x-mx, y-my),
                hypot(min(abs(x-a), abs(x-c)), y-my),
                "G" if x < a else "D" if x > c else "I",
                "G" if x < mx else "D" if x > mx else "I", vy)


def inputs(src, scans):
    def load(name):
        return json.loads((src/name).read_text(encoding="utf-8"))

    hashes = {name: digest(src/name) for name in FILES}
    for name, expected in load("etoiles/calibration.json")["source"].items():
        assert hashes[name] == expected
    geom, sources = load("etoiles-geometrie.json"), load("SOURCES.json")
    rows = read_csv(src/"etoiles/drawings.csv")
    stars = {r["id"]: r for r in rows}
    assert len(rows) == len(stars) == 88
    for row in read_csv(src/"etoiles-cotees.csv"):
        assert row.items() <= stars[row["id"]].items()
    for row in read_csv(src/"etoiles-relecture.csv"):
        star = stars[row["origin"]]
        assert row["second"] == star["second"]
        assert star["first"][-1] == star["second"][-1]
        assert star["ring"] == {"Y": "1", "N": "0", "?": ""}[star["first"][-1]]
    links = read_csv(src/"etoiles-liens.csv")
    assert len(links) == len({r["id"] for r in links}) == 53
    assert {r["id"] for r in links} == {s for s in stars if stars[s]["locus"]}
    panels, boxes, declared = {}, {}, {}
    for page, start, count in ((P1, 8, 29), (P2, 7, 24)):
        spec = geom[page]
        files = ("1006196.jpg", page+".ref.jpg", page+".json")
        assert spec["empreintes"] == [sources[f]["sha256"] for f in files]
        assert [spec[k] for k in ("photo", "reperage", "carte")] == [sources[f]["url"] for f in files]
        assert spec["ajustement"]["dimensions"] == [7993, 3828]
        if scans:
            assert [digest(scans/f) for f in files] == spec["empreintes"]
            idx, pos = json.loads((scans/files[2]).read_text(encoding="utf-8"))
            for j, text, *xy in spec["items"]:
                assert idx[pos[j][0]][0] == text
                assert affine_box(pos[j], spec["matrix"]) == xy
        items = {j: (word, xy) for j, word, *xy in spec["items"]}
        used = []
        group = [r for r in links if r["locus"].startswith(page+".")]
        assert [r["locus"] for r in group] == [f"{page}.{i}" for i in range(start, start+count)]
        panels[page] = tuple(r["id"] for r in group)
        for row in group:
            a = row["id"]  # Clef du locus et identifiant de son étoile de départ.
            assert row.items() <= stars[a].items() and stars[a]["page"] == page
            ids = list(map(int, row["indices"].split()))
            used.extend(ids)
            x0, y0, x1, y1 = zip(*(items[j][1] for j in ids))
            box = boxes[a] = (min(x0), min(y0), max(x1), max(y1))
            assert box == tuple(int(stars[a][k]) for k in ("x0", "y0", "x1", "y1"))
            assert ".".join(items[j][0] for j in ids) == stars[a]["text_IT"]
            # Les réserves se reconstruisent sur le panneau entier, avant le filtre radial.
            limit = edge(box, stars[a]).gap + MARGIN
            others = {b for b in stars if stars[b]["page"] == page and b != a
                      and edge(box, stars[b]).gap < limit}
            flags = {"near-"+b for b in others}
            if edge(box, stars[a]).side == "D":
                flags.add("left")
            if len(ids) > 1:
                flags.add("pair")
            assert flags == set(row["caution"].split())
            assert row["attachment"] == ("probable" if flags else "clear")
            declared[a] = {a} | {f[5:] for f in flags if f.startswith("near-")}
        assert sorted(used) == sorted(items)
    if scans:
        print("Empreintes des cinq fichiers sources et 54 cases projetées vérifiées.")
    sizes, radius, uncertain = {}, {}, set()
    measured = {r["id"]: r for r in read_csv(src/"taille/measurements.csv")}
    for raw in read_csv(src/"etoiles-mesures.csv"):
        b = raw["id"]
        r, star = measured[b], stars[b]
        assert raw.items() <= r.items() and b not in sizes
        sizes[b] = sum(int(raw[k]) for k in ("left", "right", "top", "bottom")) / 2
        radius[b] = hypot(int(star["x"])-3510, int(star["y"])-1763)
        if raw["uncertainty"]:
            uncertain.add(b)
        assert float(r["size"]) == sizes[b] and float(r["distance"]) == round(radius[b], 4)
        assert int(r["label"]) == int(bool(star["locus"])) and r["ring"] == star["ring"]
    assert len(sizes) == 59 and sizes.keys() == {b for b in stars if stars[b]["page"] == P2}
    return stars, panels, boxes, declared, sizes, radius, uncertain, hashes


def match(groups):
    """Toutes les injections, jamais deux fois la même étoile."""
    def visit(i, chosen):
        if i == len(groups):
            yield chosen
            return
        for b in groups[i]:
            if b not in chosen:
                yield from visit(i+1, chosen+(b,))
    return list(visit(0, ()))


def wins(chosen, universe, sizes, adjustment):
    no = set(universe)-set(chosen)
    wins2 = 0
    for a, b in product(chosen, no):
        d = sizes[a]-sizes[b]-adjustment[a]-adjustment[b]
        wins2 += 2*(d > 0) + (d == 0)
    return wins2/2


def checks():
    assert match([("A", "B"), ("B",)]) == [("A", "B")]
    assert not match([("A",), ("A",)])
    sizes = {"A": 2, "B": 1, "C": 1}
    zero = dict.fromkeys(sizes, 0)
    assert wins("A", sizes, sizes, zero) == 2
    assert wins("BC", sizes, sizes, zero) == 0
    assert wins("AB", sizes, sizes, zero) == 1.5
    assert wins("B", "BC", sizes, zero) == 0.5


def run(src, out, scans):
    if not __debug__:
        raise RuntimeError("Les contrôles requièrent Python sans -O.")
    checks()
    stars, panels, boxes, declared, sizes, radius, uncertain, hashes = inputs(src, scans)
    first, pub = panels[P1], panels[P2]
    inside = tuple(sorted(b for b in sizes if radius[b] < 850))
    tight = tuple(b for b in inside if radius[b] < 800)
    assert len(inside) == 36 and set(inside)-set(tight) == {"S12"}
    assert set(pub) <= set(tight)
    zero, ten = dict.fromkeys(sizes, 0), dict.fromkeys(sizes, 10)
    adverse = {b: 20 if b in uncertain else 10 for b in sizes}
    for row in read_csv(src/"taille/sizes.csv"):
        u = {"all": sizes, "850": inside, "800": tight}[row["scope"]]
        pairs = len(pub)*(len(u)-len(pub))
        assert int(row["pairs"]) == pairs and float(row["correct"]) == wins(pub, u, sizes, zero)
        for field, adj in (("pessimistic10", ten), ("pessimistic20", adverse)):
            assert float(row[field]) == wins(pub, u, sizes, adj)/pairs

    # Vérification indépendante par la somme des rangs moyens sur les 36 étoiles.
    rank = {b: 1 + sum((sizes[k] < sizes[b]) + 0.5*(sizes[k] == sizes[b])
                        for k in inside if k != b) for b in inside}

    @lru_cache(None)
    def score(t):
        u = sum(rank[b] for b in t) - len(t)*(len(t)+1)/2
        assert u == wins(t, inside, sizes, zero)
        return u

    def changes(t):
        return [(a, b) for a, b in zip(pub, t) if a != b]

    def detail(t):
        return " ".join(f"{stars[a]['locus']}={b}" for a, b in changes(t))

    def rings(t):
        return sum(stars[b]["ring"] == "1" for b in t)

    def groups(fn):
        return [tuple(b for b in inside if fn(a, b)) for a in pub]

    first_max = max(edge(boxes[a], stars[a]).rect for a in first)
    assert first_max == 93
    cap = first_max + MARGIN

    def lateral(e, limit=cap):
        return e.side != "I" and e.dy <= MARGIN and e.rect <= limit

    one = match([tuple(sorted(declared[a])) for a in first])
    lateral_one = match([tuple(b for b in first if lateral(edge(boxes[a], stars[b]))) for a in first])
    assert one == lateral_one == [first]
    for panel in (first, pub):
        assert Counter(edge(boxes[a], stars[a]).side for a in panel) == {"G": len(panel)-1, "D": 1}
    options = groups(lambda a, b: b in declared[a])
    all_maps = match(options)
    assert set(all_maps) == {t for t in product(*options) if len(set(t)) == len(pub)}
    assert len(all_maps) == len({frozenset(t) for t in all_maps}) == 144
    assert all(set(t) <= set(tight) for t in all_maps)
    assert prod(map(len, options)) == 1152
    assert [t for t in all_maps if score(t) >= 263.5] == [pub]
    assert min(map(score, all_maps)) == 136.5

    def geometry(dx=0, dy=0):
        return {(a, b): edge(boxes[a], stars[b], dx, dy) for a in pub for b in sizes}

    def cost(g, t, field):
        return fsum(getattr(g[a, b], field) for a, b in zip(pub, t))

    def best(g, field):
        values = {t: cost(g, t, field) for t in all_maps}
        optimum = min(values.values())
        return [t for t, v in values.items() if abs(v-optimum) < 1e-8]

    g = geometry()
    fields = ("rect", "gap", "end", "centre")
    # Le plus proche pris séparément n'est pas une affectation valide.
    for field in fields:
        nearest = []
        for a, ids in zip(pub, options):
            costs = {b: getattr(g[a, b], field) for b in ids}
            assert list(costs.values()).count(min(costs.values())) == 1
            nearest.append(min(costs, key=costs.get))
        assert {b for b, n in Counter(nearest).items() if n > 1} == {"S55", "S79"}
    summary = []

    def describe(name, choices, universe=inside, adjustment=zero):
        vals = {t: wins(t, universe, sizes, adjustment) for t in choices}
        lo, hi = min(vals.values()), max(vals.values())
        n = len(pub)*(len(universe)-len(pub))
        summary.append(dict(scenario=name, maps=len(choices), sets=len({frozenset(t) for t in choices}),
                            pairs=n, low=lo, high=hi, below_half=sum(2*v < n for v in vals.values()),
                            at_half=sum(2*v == n for v in vals.values()),
                            min_ring=min(map(rings, choices)), max_ring=max(map(rings, choices)),
                            example_low=detail(min(vals, key=vals.get)),
                            example_high=detail(max(vals, key=vals.get))))

    describe("published", [pub])
    describe("declared", all_maps)
    for i in sorted({len(changes(t)) for t in all_maps}):
        describe(f"changed_{i}", [t for t in all_maps if len(changes(t)) == i])
    rules = {
        "same_side": lambda e, p: e.side == p.side,
        "same_left_flag": lambda e, p: (e.side == "D") == (p.side == "D"),
        "same_half": lambda e, p: e.half == p.half,
        "vertical_25": lambda e, p: e.dy <= MARGIN,
        "not_farther_rect": lambda e, p: e.rect <= p.rect,
        "not_farther_gap": lambda e, p: e.gap <= p.gap,
    }
    for name, test in rules.items():
        describe(name, [t for t in all_maps if all(test(g[a, b], g[a, a]) for a, b in zip(pub, t))])
    for field in fields:
        describe("min_"+field, best(g, field))
    describe("declared_800", all_maps, tight)
    describe("declared_adverse_10", all_maps, inside, ten)
    describe("declared_adverse_10_20", all_maps, inside, adverse)
    describe("rect_margin_25", match(groups(lambda a, b: g[a, b].rect < g[a, a].rect + MARGIN)))
    for limit in (110, cap, 150):
        choices = match(groups(lambda a, b: lateral(g[a, b], limit)))
        describe(f"lateral_{limit:g}", choices)
        if limit == cap:
            describe("lateral_at_most_one_right", [t for t in choices
                     if sum(g[a, b].side == "D" for a, b in zip(pub, t)) <= 1])
    rows = []
    for t in sorted(all_maps, key=lambda t: (-score(t), t)):
        pairs = list(zip(pub, t))
        rows.append(dict(changed=len(changes(t)), replacement=detail(t), wins=score(t),
                         wins_800=wins(t, tight, sizes, zero), rings=rings(t),
                         adverse_10=wins(t, inside, sizes, ten),
                         adverse_10_20=wins(t, inside, sizes, adverse),
                         max_dy=max(g[p].dy for p in pairs),
                         **{k: int(all(test(g[a, b], g[a, a]) for a, b in pairs)) for k, test in rules.items()},
                         **{k: round(cost(g, t, k), 6) for k in fields}))
    shifts = []
    for dx, dy in product((-5, 0, 5), repeat=2):
        shifted = geometry(dx, dy)
        near = groups(lambda a, b: shifted[a, b].gap < shifted[a, a].gap + MARGIN)
        extended = match(near)
        lat = match(groups(lambda a, b: lateral(shifted[a, b])))
        row = dict(dx=dx, dy=dy, near_maps=len(extended),
                   near_sets=len({frozenset(t) for t in extended}),
                   near_min=min(map(score, extended)), near_max=max(map(score, extended)),
                   lateral_maps=len(lat), lateral_min=min(map(score, lat)), lateral_max=max(map(score, lat)))
        for field in fields:
            optimum = best(shifted, field)  # Ensemble déclaré fixe pour ces colonnes.
            row["fixed_min_"+field] = min(map(score, optimum))
            row["fixed_max_"+field] = max(map(score, optimum))
        shifts.append(row)
    candidates = []
    for i, a in enumerate(pub):
        possible = {t[i] for t in all_maps}
        selected = {b for b in sizes if b in declared[a] or (b in inside and
                    (lateral(g[a, b], 150) or g[a, b].rect < g[a, a].rect + MARGIN))}
        x0, y0, x1, y1 = boxes[a]
        x = [int(stars[b]["x"]) for b in selected]
        y = [int(stars[b]["y"]) for b in selected]
        left, top = min(x0, min(x))-120, min(y0, min(y))-120
        right, bottom = max(x1, max(x))+120, max(y1, max(y))+120
        assert 0 <= left < right <= 7993 and 0 <= top < bottom <= 3828
        area = f"{left},{top},{right-left},{bottom-top}"
        for b in sorted(selected, key=lambda b: (a != b, b)):
            e = g[a, b]
            candidates.append(dict(locus=stars[a]["locus"], text_IT=stars[a]["text_IT"],
                published=a, candidate=b, size=sizes[b], radius=round(radius[b], 4),
                declared=int(b in declared[a]), inside=int(b in inside), feasible=int(b in possible),
                lateral=int(b in inside and lateral(e)), side=e.side, half=e.half, dy=e.dy,
                **{k: round(getattr(e, k), 6) for k in fields},
                yale=f"https://collections.library.yale.edu/iiif/2/1006196/{area}/full/0/default.jpg"))
    out.mkdir(parents=True)
    for name, data in (("scenarios", summary), ("affectations", rows),
                       ("candidats", candidates), ("decalages", shifts)):
        write_csv(out/(name+".csv"), data)
    with (out/"provenance.json").open("x", encoding="utf-8") as f:
        json.dump(dict(inputs=hashes, code=digest(Path(__file__)), first_panel_limit=first_max,
                       margin=MARGIN, centre=[3510, 1763], interior=850), f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"{len(all_maps)} affectations, de {rows[-1]['wins']} à {rows[0]['wins']} sur 288.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--scans", type=Path, help="Vérifier les cinq fichiers sources locaux.")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.source, args.out, args.scans)
