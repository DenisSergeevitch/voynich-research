"""Fast offline checks of the two reports against the released detailed tables.

Only the Python standard library is used. This is not the exhaustive rerun.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
R, I = HERE/"resultats", HERE/"images"


def rows(folder, name):
    with (folder/name).open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def doc(folder, name):
    return json.loads((folder/name).read_text(encoding="utf-8"))


def check_solver():
    scores = {r["id"]: r for r in rows(R, "04-validation/scores.csv")}
    decisions = list(rows(R, "05-decision/decisions.csv"))
    assert len(decisions) == len(scores) == len({r["id"] for r in decisions}) == 140
    assert set(scores) == {r["id"] for r in decisions}
    yes = [r for r in decisions if r["positive"] == "True"]
    no = [r for r in decisions if r["positive"] == "False"]
    assert (len(yes), len(no)) == (80, 60)
    assert sum(r["admitted"] == "True" for r in yes) == 79
    assert all(r["admitted"] == "False" for r in no)
    known = [scores[r["id"]] for r in yes]
    assert {r["kind"] for r in known} == set("LDNMT")
    assert sum(r["all_exact"] == "True" for r in known) == 43
    assert [sum(int(r[k]) for r in known) for k in ("exact_lines", "word_lines", "lines")] == [8272, 4687, 8390]
    actual = list(rows(R, "06-transfert/scores.csv"))
    assert len(actual) == 15 and all(r["admitted"] == "False" for r in actual)
    assert doc(R, "06-transfert/account.json") == dict(n=15, closed=4, redundant=1, admitted=[])


def check_tables():
    registry = list(rows(R, "31-reperes/positions.csv"))
    assert len(registry) == len({(r["locus"], r["slot"]) for r in registry}) == 10732
    counts = Counter(r["units"] for r in registry)
    sheets = defaultdict(set)
    for r in registry:
        sheets[r["units"]].add(r["sheet"])
    keep = {k: n for k, n in counts.items() if len(k) > 1 and len(sheets[k]) >= 2}
    assert len(keep) == 826 and sum(keep.values()) == 8790
    res = doc(R, "86-plafond/result.json")
    second = {r["reverse"]: r for r in rows(R, "87-controle/counts.csv")}
    totals = list(rows(R, "86-plafond/counts.csv"))
    assert sum(int(r["total"]) for r in totals) == res["total"] == 1080069881387701315795450197
    assert min(int(r["min_nulls"]) for r in totals) == res["nulls"] == 2
    assert {r["reverse"]: r["total"] for r in totals} == {k: v["total"] for k, v in second.items()}
    # Recompute both lower-bound witnesses directly from the exported values and B registry.
    examples = list(rows(R, "86-plafond/example.csv"))
    models = list(rows(R, "86-plafond/summary.csv"))
    assert len(models) == 2 and {r["reverse"] for r in models} == {"0", "1"}
    for row in models:
        way = row["reverse"]
        t = dict(zip(res["order"], row["sample"].replace("-", "").split("."), strict=True))
        assert len(t) == 26
        ex = [r for r in examples if r["reverse"] == way]
        assert len(ex) == len(keep) and {r["group"]:int(r["n"]) for r in ex} == keep
        for r in ex:
            raw = "".join(t[u] for u in r["group"])
            assert raw and (raw[::-1] if way == "1" else raw) == r["output"]
        assert len({r["output"] for r in ex}) == int(row["maximum"]) == int(second[way]["maximum"]) == res["maximum"] == 113
    refs = list(rows(R, "88-echelle/passages.csv"))
    assert len(refs) == 627 and min(int(r["unique"]) for r in refs) == 1087
    assert max(int(r["covered"]) for r in refs) == 5934
    assert len({(r["source"], r["name"]) for r in refs}) == 88
    assert len({r["sha256"] for r in refs}) == 601
    assert min(refs, key=lambda r:int(r["unique"])) == max(refs, key=lambda r:int(r["covered"]))
    rec = [r for r in rows(R, "55-echelle/passages.csv") if r["mode"] == "recurring"]
    assert len(rec) == 627 and sum(int(r["unique"]) <= 826 for r in rec) == 98
    assert [f(int(r[k]) for r in rec) for k in ("unique","n") for f in (min,max)] == [566,1299,6392,9930]
    assert all(int(r["n"]) == int(r["covered"]) + int(r["omitted"]) == 8790 for r in refs)
    hits = list(rows(R, "83-passages/matched.csv"))
    assert len({r["phrase"] for r in hits}) == 1583
    assert {int(r["size"]) for r in hits} == {2, 3}
    assert len({r["phrase"] for r in hits if r["size"] == "3"}) == 14
    b = [r for r in rows(R, "84-voisinage/tests.csv") if r["primary"] == "1" and r["locus"] in ("f84v.22", "f106r.2")]
    assert {r["phrase"] for r in b} == {"si sia sia", "xi xii xiii"}
    assert all(r["left_status"] == r["right_status"] == "excluded" for r in b)


def check_labels():
    labels = list(rows(I, "inventaire/lines.csv"))
    assert len(labels) == 719
    assert sum(bool(r["word"]) for r in labels) == 449
    blocked = {loc for pair in doc(I, "inventaire/inventory.json")["joined"] for loc in pair}
    chosen = [r for r in labels if r["locus"] not in blocked and r["word"]]
    assert len(chosen) == 430
    for family, n, unique in [("Ln",29,28),("Lt",31,30),("Lf",130,124),
                               ("Lc",21,21),("Ls",48,48),("Lz",171,151)]:
        words = [r["word"] for r in chosen if r["kind"] == family]
        assert (len(words),len(set(words))) == (n,unique)
    stars = list(rows(I,"etoiles/drawings.csv"))
    assert len(stars) == len({r["id"] for r in stars}) == 88
    assert Counter((r["page"],bool(r["locus"])) for r in stars) == {
        ("f68r1",True):29,("f68r2",True):24,("f68r2",False):35}
    at = next(r for r in stars if r["locus"] == "f68r1.26")
    assert at["same"] == "otor"
    boxes = doc(I, "regions.json")["regions"]
    assert len(boxes) == 26 and boxes["f68r1.26"]["xywh"] == [266,1773,279,210]
    for source in ("raw_it","raw_zl"):
        assert boxes["f68r1.1"][source]["raw"].split(".")[6] == boxes["f68r1.26"][source]["raw"] == "otor"
    pairs = list(rows(I, "mesures/pairs.csv"))
    for plan, n, hits in [("figure_device",63,41),("plant_vessel",214,90)]:
        s = [r for r in pairs if r["plan"] == plan and r["method"] == "free"]
        assert len(s) == n and sum(float(r["value"]) for r in s) == hits
    suite = list(rows(I, "suite/all.csv"))
    for style, n in [("strict",32),("separate",39)]:
        subset = [r for r in suite if r["style"] == style and r["view"] == "both"
                  and r["stem"] == "okchdy" and r["sheet"] not in ("M2","M4") and r["following"]]
        assert len(subset) == n and not any(r["following"] == "qokedy" for r in subset)
    mentions = list(rows(I, "robustesse/cases.csv"))
    for view, hit in [("strict",12), ("separate",15), ("edge",15)]:
        s = [r for r in mentions if r["view"] == view and r["section"] == "B"]
        assert len(s) == 60 and sum(int(r["total"]) > 0 for r in s) == hit


def check_gaps():
    places = [r for r in rows(I,"jonctions/locations.csv") if r["used_main"] == "1"]
    groups = defaultdict(list)
    fields = "sheet hand lang left_n right_n first last".split()
    for r in places:
        groups[tuple(r[k] for k in fields)].append((int(r["gap"]),int(r["exact"])))
    assert sum(int(r["gap"]) for r in places) == 229 and len(places) == 229 + 592
    assert sum(int(r["gap"])*int(r["exact"]) for r in places) == 2
    expected = sum(Fraction(sum(a for a,b in g)*sum(b for a,b in g),len(g)) for g in groups.values())
    assert expected == Fraction(39,14)
    assert {r["joined"] for r in places if r["gap"] == r["exact"] == "1"} == {"oral","ychor"}


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    for check in (check_solver, check_tables, check_labels, check_gaps):
        check()
        print("OK",check.__name__)


if __name__ == "__main__":
    main()
