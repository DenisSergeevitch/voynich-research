"""Cross-check the closing report against archived results, without running any scientific search."""
from collections import Counter
import csv
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "2026-12-12-initiales-masquees" / "resultats"


def rows(name):
    with (HERE / name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def data(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def check_masking():
    out = data(PREV / "03-manuscrit/summary.json")["ZL"]["P1_L"]
    assert (out["n"], out["hits"]["len"], out["hits"]["full"]) == (1193, 361, 570)
    for k in ("20-criteres", "23-recettes", "32-formules"):
        attempts = rows(PREV / k / "verdicts.csv")
        chosen = [r for r in attempts if r["decision"] != "abstain"]
        assert len(chosen) == 32 and all(r["decision"] == r["kind"] for r in chosen)
    real = rows(PREV / "21-lecture/verdicts.csv")
    assert len(real) == 8 and all(r["decision"] == "abstain" for r in real)
    assert data("resultats/83-passages/summary.json")["distinct"] == 263201
    q = data(PREV / "08-q/ZL/results.json")["exact"]
    assert (q["n"], q["strata"]) == (2074, 237)
    assert [round(q[k]*100, 1) for k in ("rate_y", "rate_other")] == [63.5, 31.8]
    repeated = data(PREV / "11-contradictions/collisions.json")["ZL+IT"]["test"]
    assert (repeated["repeated_cells"], repeated["contradictions"]) == (37, 7)
    examples = rows(PREV / "11-contradictions/ZL+IT-test.csv")
    assert {(r["locus"],r["previous"],r["observed"]) for r in examples
            if r["page"] == "f76r" and r["base"] == "okeey"} == {
                ("f76r.16", "qokeey", "okeey"), ("f76r.19", "qokeey", "qokeey")}
    gates = data(PREV / "33-role-q/gates.json")
    assert {g for g,v in gates.items() if v["allowed"]} == {"latin-A"}
    tested = rows(PREV / "34-q-transfert/verdicts.csv")
    assert len(tested) == 1 and tested[0]["id"] == "latin-A" and tested[0]["decision"] == "abstain"


def check_routes():
    root = "grille/etalonnage/"
    meta = data(root + "checks.json")
    assert checksum(HERE / "grille/PLAN.md") == meta["plan"]
    assert checksum(HERE / "grille/routes.py") == meta["procedure"]
    assert checksum(PREV / "01-inventaire/split.json") == meta["split"]
    assert meta["threshold"] == .1 and not meta["timm"]["positive"]
    passages = rows(root + "messages.csv")
    assert len(passages) == len({r["digest"] for r in passages}) == 24
    for book in meta["books"]:
        loc = sorted((int(r["first"]), int(r["train"]) + int(r["test"]))
                     for r in passages if r["book"] == book)
        assert len(loc) == 12 and loc[0][0] == 10000
        assert all(i + n == j for (i, n), (j, _) in zip(loc, loc[1:]))
    trials = rows(root + "recovery.csv")
    routes = {d + str(w) for d in "FI" for w in range(2, 13)}
    assert len(trials) == 600
    for m in passages:
        sample = [r for r in trials if all(r[k] == m[k] for k in ("plan", "book", "case"))]
        assert len(sample) == 25
        assert {r["truth"] for r in sample} == routes | {"plain", "shuffled", "markov"}
        for r in sample:
            if r["truth"] in routes:
                assert r["selected"] == r["truth"] and float(r["delta"]) >= meta["threshold"]
                assert r["positive"] == "True"
            else:
                assert r["positive"] == "False"
    admitted = rows(root + "gates.csv")
    assert len(admitted) == 88 and all(r["admit"] == "True" for r in admitted)
    scores = rows("grille/manuscrit/all.csv")
    loci = rows("grille/manuscrit/loci.csv")
    summary = rows("grille/manuscrit/summary.csv")
    assert len(summary) == 4 and len(loci) == 4290
    assert not {r["sheet"] for r in loci if r["part"] == "fit"} & {
        r["sheet"] for r in loci if r["part"] == "test"}
    for r in summary:
        assert r["selected"] == "plain" and r["positive"] == "False"
        for part in ("fit", "test"):
            assert int(r[part+"_signs"]) == sum(int(s["n"]) for s in loci
                                                if s["plan"] == r["plan"] and s["part"] == part)
        alternatives = [s for s in scores if s["plan"] == r["plan"] and s["rule"] != "plain"]
        assert len(alternatives) == 22 and {s["rule"] for s in alternatives} == routes
        assert max(float(s["delta_fit"]) for s in alternatives) < 0
        assert max(float(s["delta_test"]) for s in alternatives) < -.78
        assert max(alternatives, key=lambda s: float(s["delta_test"]))["rule"] == "I2"


def check_sensitivity():
    keys = rows("echelles/release/tables.csv")
    assert [int(r["distinct"]) for r in keys if r["missing_types"] == "0"] == [113, 113]
    assert any((r["missing_types"], r["missing_mass"], r["distinct"]) == ("1", "3", "128")
               for r in keys)
    blocks = rows("echelles/release/controls.csv")
    assert len(blocks) == 627 and len({r["fixed_sha256"] for r in blocks}) == 601
    assert min(int(r["own_unique"]) for r in blocks) == 566
    assert min(int(r["fixed_unique"]) for r in blocks) == 1087
    assert {r["fixed_n"] for r in blocks} == {"8790"}
    assert max(int(r["fixed_113"]) for r in blocks) == 5934
    assert max(int(r["own_113"])/int(r["own_n"]) for r in blocks) == 6597/9067


def check_features():
    features = rows("images/voisinage/mesures/features.csv")
    assert len(features) == len({r["locus"] for r in features}) == 60
    assert Counter(r["J"] for r in features) == {"1": 22, "0": 36, "?": 2}
    assert sum(r["E"] == "1" for r in features) == 16
    assert [(r["locus"], r["H"], r["C"], r["J"], r["E"])
            for r in features if r["word"] == "okchdy"] == [
                ("f78r.2", "0", "1", "1", "1"), ("f83v.34", "1", "1", "1", "1")]
    groups = {}
    for r in features:
        groups.setdefault(r["word"], set()).add(r["sheet"])
    assert {w for w, s in groups.items() if len(s) > 1} == {"otedy", "okchdy"}
    scores = {r["feature"]: r for r in rows("images/voisinage/mesures/scores.csv")
              if r["drop"] == "none"}
    assert {k for k, s in scores.items() if s["support"] == "True"} == {"B"}
    result = scores["B"]
    assert [int(result[k]) for k in ("as_good", "assignments", "wins", "pairs")] == [35,192,8,19]
    assert float(result["auc"]) == .5 and isclose(float(result["p_exact"]), 35/192)
    assert data("images/voisinage/mesures/control.json") == {
        "positions": 16, "planted": 1., "all_equal": .5, "assignments": 256, "as_good": 2}
    labels = next(r for r in rows("images/mesures/results.csv")
                  if r["plan"] == "figure_device" and r["method"] == "length")
    perms = next(r for r in rows("images/mesures/decision.csv") if r["plan"] == "figure_device")
    assert int(perms["possible_permutations"]) == 2250
    assert isclose(float(labels["p_exact"]), 449 / 2250)
    stems = [r for r in rows("images/multiples/windows.csv")
             if r["whole"] == "1" and r["status"] == "ok"]
    assert len(stems) == 19 and sum(int(r["length"]) > 9 for r in stems) == 15
    assert all(int(r["outside"]) == 0 for r in stems)
    joined = next(r for r in rows("images/controle-jonction/training.csv") if r["requested"] == "0.1")
    assert (joined["passed"], joined["tests"]) == ("16", "500")
    root = next(r for r in rows("images/grandes-plantes/features.csv")
                if (r["word"], r["feature"], r["style"], r["mode"]) == ("dam","root","strict","both"))
    assert [int(root[k]) for k in ("tp","yes","fp","no","excluded")] == [1,19,12,36,30]


def check_diagrams():
    stars = rows("images/rattachements/affectations.csv")
    values = [float(r["wins"]) for r in stars]
    assert (len(values), min(values), max(values), sum(v < 144 for v in values)) == (144,136.5,263.5,2)
    assert [r["changed"] for r in stars if float(r["wins"]) == max(values)] == ["0"]
    tests = data("images/lapidaire/resultats/resultats.json")
    assert len(tests["temoins"]["noms_retrouves"]) == 7
    assert tests["temoins"]["retrait_de_deux_occurrences"] == ["adehenich", "aliaza"]
    assert tests["rangs_du_lapidario"]["adehenich"]["Cancer"] == [1,2,3,4,5]
    result = tests["mots"]["union"]
    assert result["signes"]["Cancer"]["plafond"] == 4
    assert len(result["signes"]["Cancer"]["jokers"]) == 2
    assert {k for k, words in result["candidats_par_nom"].items() if not words} == {"adehenich", "aliaza"}


def check_ovals():
    comparisons = [r for r in rows("lectures/mesures/controls.csv") if
                   (r["subset"],r["context"],r["method"],r["filter"]) == ("control","any","main","basic")]
    fields = ("total","compatible","readable","comparable","agreement","both_changed")
    assert [sum(int(r[k]) for r in comparisons) for k in fields] == [1820,1486,1204,1132,1064,1]
    ratings = rows("lectures/avis/calibration.csv")
    for reader in ("B", "D"):
        group = [r for r in ratings if r["series"] == reader and r["measure"] == "D"]
        assert [sum(int(r[k]) for r in group) for k in ("same","abstain","total")] == [20,2,22]
    cases = rows("lectures/avis/decisions.csv")
    regions = rows("lectures/cartes/regions.csv")
    assert len(cases) == len(regions) == len({r["code"] for r in cases}) == 34
    assert {r["code"] for r in regions} == {r["code"] for r in cases}
    assert [(r["read_G"], r["internal"]) for r in sorted(cases, key=lambda r:r["uid"])
            if r["uid"].startswith("f106r.45.")] == [("oo", "o"), ("aa", "?")]


def check_replay():
    """Verify every archived output digest against the detached run, independently of its driver."""
    log = data("replay-01-88.json")
    assert log["references"] == "digests" and log["changed"] == []
    assert log["through"] == len(log["stages"]) == 88 and log["files"] == 667
    assert {d.name for d in (HERE/"resultats").iterdir() if d.is_dir()} == {
        s["label"] for s in log["stages"]}
    for s in log["stages"]:
        assert not s["different"]
        root = HERE/"resultats"/s["label"]
        files = {str(p.relative_to(root)): checksum(p) for p in root.rglob("*") if p.is_file()}
        assert len(files) == s["actual"] == s["expected"]
        raw = json.dumps(files, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()
        assert sha256(raw).hexdigest() == s["expected_hash"] == s["hash"]
    for name, h in log["scripts"].items():
        assert checksum(HERE/"src"/name) == h


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    for check in (check_masking, check_routes, check_sensitivity, check_features,
                  check_diagrams, check_ovals, check_replay):
        check()
        print("OK", check.__name__)
