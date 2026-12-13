#!/usr/bin/env python3
"""Independent checks of the fixed-table sensitivity study. Python 3.10+, stdlib."""
import argparse
import csv
import hashlib
import html
import io
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from bisect import bisect_left
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import accumulate, combinations, product
from pathlib import Path
from statistics import median

SEVEN = "qokCedy"
ORDER = "qokCedyERltSarspmfTPFiIJnK"
CHOICES = ("", *"abcdefghilmnopqrstuxyz", *map("".join, product("iusax", repeat=2)))
BUDGETS = (3, 87, 175, 263, 351, 439)


def rows(path):
    with path.open(encoding="utf8", newline="") as handle:
        return list(csv.DictReader(handle))


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(obj):
    return digest(json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode())


def read_table(s):
    return dict(zip(ORDER, s.replace("-", "").split("."), strict=True))


def render(w, table):
    return "".join(table[u] for u in w)


def inputs(root, lexicon):
    words = lexicon.read_text(encoding="ascii").splitlines()
    skip = int(words[1]) + 3
    entries = words[skip:]
    sha = fingerprint(entries)
    assert sha == load(root / "74-bibliotheque/summary.json")["dictionary"]
    vocabulary = set(entries)
    assert len(vocabulary) == int(words[skip - 1]) == 1116639 and "" not in vocabulary
    sheets, counts = defaultdict(set), Counter()
    registry = rows(root / "31-reperes/positions.csv")
    assert len(registry) == len({(r["locus"], r["slot"]) for r in registry}) == 10732
    for row in registry:
        w = row["units"]
        sheets[w].add(row["sheet"])
        counts[w] += 1
    forms = {w: n for w, n in counts.items() if len(w) > 1 and len(sheets[w]) > 1}
    assert (len(forms), sum(forms.values())) == (826, 8790)
    assert set("".join(forms)) == set(ORDER)
    assert load(root / "86-plafond/result.json")["order"] == ORDER
    return registry, forms, vocabulary, sha


def reduced_counts(forms, silent):
    mass = Counter()
    for w, n in forms.items():
        mass[w.replace(silent, "")] += n
    assert "" not in mass
    return mass


def check_two(root, vocabulary, forms):
    """Relies on completeness of the archived six-, nine- and six-fixed-sign searches."""
    base = sorted(w for w in forms if set(w) <= set(SEVEN))
    assert len(base) == 85
    panels = load(root / "77-deux-faces/panels.json")
    six, nine = (set(panels[name]) for name in ("six", "nine"))
    assert six | nine <= set(base) and six & nine == {"qokCedy"}
    assert min(len(set(w)) for w in base) >= 2

    def missing(table, reverse):
        outputs = {w: "".join(table[u] for u in w)[::1 - 2 * reverse] for w in base}
        return {w for w in base if outputs[w] not in vocabulary}

    # Any all-positive key missing <=2 of 85 must miss a form in each panel.
    positive = rows(root / "77-deux-faces/tables.csv")
    panel_minima = {}
    for label, panel, expected in (("six", six, 69), ("nine", nine, 836)):
        losses = []
        for row in positive:
            if row["inventory"] != "expanded" or row["panel"] != label:
                continue
            table = dict(zip(SEVEN, row["values"].split("."), strict=True))
            assert row["reverse"] in ("0", "1") and all(v.isalpha() for v in table.values())
            absent = missing(table, int(row["reverse"]))
            assert not panel & absent and len(absent) == int(row["sheet_miss"])
            losses.append(len(absent))
        assert len(losses) == expected and min(losses) == 6
        panel_minima[label] = min(losses)

    # One miss would be qokCedy. For two, every possible pair has >=2
    # different signs in common. Hiding either leaves all other words legal.
    pairs = [(a, b) for a, b in combinations(base, 2) if {a, b} & six and {a, b} & nine]
    assert len(pairs) == 124 and min(len(set(a) & set(b)) for a, b in pairs) == 2
    candidates = set()
    partials = []
    for row in rows(root / "78-exceptions/tables.csv"):
        if row["inventory"] != "expanded" or int(row["sheet_miss"]) > 2:
            continue
        values = row["values"].split(".")
        assert values.pop() == "-" and values.count("-") == 1
        hole = row["variable"]
        assert SEVEN[values.index("-")] == hole
        partial = {u: v for u, v in zip(SEVEN, values, strict=True) if u != hole}
        assert row["reverse"] in ("0", "1") and all(v.isalpha() for v in partial.values())
        partials.append((int(row["reverse"]), hole, partial))
    assert len(partials) == 192
    for (r, a, x), (s, b, y) in combinations(partials, 2):
        if r == s and a != b and (x | y) == (y | x):
            full = x | y
            candidates.add((r, tuple(full[u] for u in SEVEN)))
    losses = Counter(len(missing(dict(zip(SEVEN, values, strict=True)), rev))
                     for rev, values in candidates)
    assert len(candidates) == 63 and min(losses) == 5

    # Erasing one forced silent sign before freely rendering the rest can
    # only increase the number of possible distinctions. Each subsequent
    # substitution maps identical reduced strings to identical outputs.
    stats = {}
    for u in SEVEN:
        mass = reduced_counts(forms, u)
        stats[u] = dict(distinct=len(mass), peak=max(mass.values()),
                        top113=sum(n for _, n in mass.most_common(113)))
    bound = max(x["distinct"] for x in stats.values())
    assert bound == 750
    return dict(minimum_misses_if_panel_passed=panel_minima, pairs=len(pairs),
                partial_tables=len(partials), joined=len(candidates), joined_misses=dict(sorted(losses.items())),
                silent=stats, upper_bound=bound)


def score(t, rev, words, forms, budget, source):
    out = {w: render(w, t)[::1 - 2 * rev] for w in forms}
    mass = Counter()
    for w, v in out.items():
        mass[v] += forms[w]
    assert "" not in mass and sum(mass.values()) == 8790
    missed = sorted(w for w, v in out.items() if v not in words)
    lost = sum(forms[w] for w in missed)
    assert lost <= budget
    return dict(budget=budget, reverse=rev, distinct=len(mass), missing_mass=lost,
                missing_types=len(missed), missing_outputs=len(mass.keys() - words),
                known_outputs=len(mass.keys() & words), peak=max(mass.values()),
                top113=sum(n for w, n in mass.most_common(113)),
                values=".".join(t[c] or "-" for c in ORDER),
                method=source, missing=" ".join(missed))


def improve(table, vocabulary, by_sign, forms, budget, order, cycles, global_move):
    """Local search. Ties keep the first choice. Empty complete words are forbidden."""
    for _ in range(cycles):
        outputs = {w: render(w, table) for w in forms}
        cost = sum(n for w, n in forms.items() if outputs[w] not in vocabulary)
        initial = table
        best = len(set(outputs.values())), -cost
        selected = table
        for c in order:
            other = {v for w, v in outputs.items() if c not in w}
            fixed_cost = cost - sum(n for w, _, n in by_sign[c] if outputs[w] not in vocabulary)
            pieces = [([render(part, table) for part in parts], n) for _, parts, n in by_sign[c]]
            for value in CHOICES:
                loss = fixed_cost
                gain = set()
                for chunks, n in pieces:
                    word = value.join(chunks)
                    if not word:
                        break
                    gain.add(word)
                    if word not in vocabulary:
                        loss += n
                        if loss > budget:
                            break
                else:
                    trial = len(other | gain), -loss
                    if trial > best:
                        best = trial
                        selected = table | {c: value}
            if not global_move and selected is not table:
                table = selected
                cost = -best[1]
                for w, _, n in by_sign[c]:
                    outputs[w] = render(w, table)
        table = selected
        if table is initial:
            break
    return table


def witnesses(root, vocabulary, forms):
    by_sign = {c: [(w, w.split(c), forms[w]) for w in sorted(forms, key=lambda w: (-forms[w], w)) if c in w]
               for c in ORDER}
    baseline = {int(r["reverse"]): read_table(r["sample"]) for r in rows(root / "86-plafond/summary.csv")}
    originals = [score(t, rev, vocabulary, forms, 0, "stage_86") for rev, t in sorted(baseline.items())]
    assert len(originals) == 2 and all(r["distinct"] == 113 for r in originals)
    simple = []
    for rev, c, v, b, expected in [(0, "S", "s", 3, 128), (1, "K", "xx", 2, 116)]:
        t = baseline[rev] | {c: v}
        r = score(t, rev, vocabulary, forms, b, "one_change")
        assert r["missing_mass"] == b and r["missing_types"] == 1 and r["distinct"] == expected
        missing, value = (("sSedy", "lsi") if rev == 0 else ("SEKy", "ixxxi"))
        assert r["missing"] == missing and render(missing, t)[::1 - 2 * rev] == value
        simple.append(r)
    winners = {}

    def consider(t, rev, b, method):
        r = score(t, rev, vocabulary, forms, b, method)
        if b not in winners or (r["distinct"], -r["missing_mass"]) > (
                winners[b]["distinct"], -winners[b]["missing_mass"]):
            winners[b] = r

    # Track 1 starts at the explicit three-position counterexample.
    t = baseline[0] | {"S": "s"}
    for b in BUDGETS:
        t = improve(t, vocabulary, by_sign, forms, b, ORDER, 12, True)
        consider(t, 0, b, "best_single_move")
    # Four more tracks start afresh at the two published optima.
    for rev, start in sorted(baseline.items()):
        lex = {w[::-1] for w in vocabulary} if rev else vocabulary
        for order in (ORDER, ORDER[::-1]):
            t = start
            for b in BUDGETS:
                t = improve(t, lex, by_sign, forms, b, order, 4, False)
                consider(t, rev, b, "sweep_forward" if order == ORDER else "sweep_backward")
    assert winners[3]["values"] == simple[0]["values"]
    return originals + simple + [winners[b] for b in BUDGETS if b > 3]


@lru_cache(maxsize=125000)
def normalize(raw):
    text = unicodedata.normalize("NFD", raw.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = text.replace("æ", "ae").replace("œ", "oe").replace("ß", "ss")
    text = text.replace("w", "uu").replace("j", "i").replace("k", "c").replace("v", "u")
    return "".join(c for c in text if c in "abcdefghilmnopqrstuxyz")


def celsus_text(element):
    tag = element.tag.split("}")[-1]
    if tag in ("note", "head", "sic", "del", "figure"):
        return ""
    if tag == "foreign":
        return " "
    return (element.text or "") + "".join(celsus_text(child) + (child.tail or "") for child in element)


def documents(sources, external, more, docs):
    """Rebuild only the 88 documents represented in stage 88, independently of project imports."""
    def checked(name, extra=False):
        data = ((more if extra else external) / name).read_bytes()
        assert digest(data) == sources["additional" if extra else "external"][name]["sha256"], name
        return data

    for code in ("ita1885", "latVUC"):
        with zipfile.ZipFile(io.BytesIO(checked(code + "_vpl.zip"))) as archive:
            text = archive.read(code + "_vpl.txt").decode("utf-8-sig")
        books = defaultdict(list)
        for line in text.splitlines():
            name, _, body = line.split(" ", 2)
            books[name].append(body)
        for name, body in sorted(books.items()):
            if (code, name) in docs:
                yield (code, name), "\n".join(body)

    for source, name in sorted(docs):
        if source in ("ita1885", "latVUC"):
            continue
        if source == "ALIM":
            assert name == "213"
            body = ET.fromstring(checked("alim-213.xml", True)).find(".//{*}body")
            fields = [q for q in body.iter() if q.tag.split("}")[-1] in ("p", "l")]
            clean = []
            for j, q in enumerate(fields):
                text = "".join(q.itertext()).strip()
                if j == 0 or 10 <= j <= 62 or text.isupper():
                    continue
                clean.append(re.sub(r"\[[^]]*\]", " ", text))
            raw = " ".join(clean)
        elif source == "extra" and name == "abelard":
            text = checked("historia.html", True).decode()
            raw = " ".join(html.unescape(q.strip()) for q in re.findall(r"<p>(.*?)</p>", text, re.I | re.S)
                           if "<table" not in q.lower() and not q.strip().isupper())
        elif source == "extra" and name == "boccaccio":
            lines = checked("pg47565.txt", True).decode("utf-8-sig").splitlines()
            raw = " ".join(t for t in lines[106:9725] if not t.strip().isupper()
                           and not t.strip().startswith("[Nota: Lez.") and not t.strip().isdigit())
        elif name == "latin:celsus":
            body = ET.fromstring(checked("celsus.xml")).find(".//{*}body")
            raw = " ".join(celsus_text(p) for p in body.findall(".//{*}p"))
        elif name == "italien:59047":
            text = checked("pg59047.txt").decode()
            raw = re.split(r"^\*\*\* (?:START|END).*?\*\*\*\s*$", text, flags=re.M)[1]
        else:
            assert source == "original"
            lang, file = name.split(":")
            text = checked(f"panel/{lang}/{file}.txt").decode("utf8", errors="ignore")
            tokens = (m for m in re.finditer(r"\S+", text) if normalize(m.group()))
            for _ in range(401):
                start = next(tokens).start()
            raw = text[start:]
        yield (source, name), raw


def cumulative(counts):
    return list(accumulate(sorted(counts.values(), reverse=True), initial=0))


def comparison(root, refs, extra, zl, registry, forms):
    sources = load(root.parent / "SOURCES.json")
    physical = zl.read_bytes()
    assert digest(physical) == sources["repo"]["voynich_20261028/data/ZL3b-n.txt"]
    order = {m.group(1): i for i, m in enumerate(re.finditer(r"^<(f\w+\.\w+),", physical.decode("latin1"), re.M))}
    ordered = sorted(registry, key=lambda r: (order[r["locus"]], int(r["slot"])))
    mask = [i for i, r in enumerate(ordered) if r["units"] in forms]
    sheets = [r["sheet"] for r in ordered]
    baseline = load(root / "55-echelle/mask.json")
    assert fingerprint(mask) == baseline["positions_sha256"]
    assert fingerprint(sheets) == baseline["sheets_sha256"]
    assert (len(mask), len(sheets)) == (8790, 10732)
    fixed = rows(root / "88-echelle/passages.csv")
    repeated = [r for r in rows(root / "55-echelle/passages.csv") if r["mode"] == "recurring"]

    def key(row):
        return row["source"], row["name"], row["convention"], int(row["offset"])

    main = {key(r): r for r in fixed}
    other = {key(r): r for r in repeated}
    assert main.keys() == other.keys() and len(main) == len(fixed) == len(repeated) == 627
    docs = {k[:2] for k in main}
    assert len(docs) == 88
    original = cumulative(forms)
    erased = [cumulative(reduced_counts(forms, c)) for c in SEVEN]
    results = []
    for (source, name), raw in documents(sources, refs, extra, docs):
        for mode in ("standard", "split"):
            tokens = raw.split() if mode == "standard" else re.findall(r"[^\W\d_]+", raw)
            words = [w for w in map(normalize, tokens) if w]
            width = len(sheets)
            for start in range(0, len(words) - width + 1, width):
                code = (source, name, mode, start)
                m, r = main.pop(code), other.pop(code)
                chunk = words[start:start + width]
                seen = {}
                recurring = {w for w, s in zip(chunk, sheets, strict=True) if seen.setdefault(w, s) != s}
                own = [w for w in chunk if w in recurring]
                x = [chunk[i] for i in mask]
                assert (fingerprint(x), fingerprint(own)) == (m["sha256"], r["sha256"]), code
                t, h = cumulative(Counter(x)), cumulative(Counter(own))
                u = len(t) - 1
                assert (len(x), u, t[113]) == (int(m["n"]), int(m["unique"]), int(m["covered"]))
                assert (len(own), len(h) - 1, h[49]) == (int(r["n"]), int(r["unique"]), int(r["covered"]))

                def gap(v):
                    count = len(v) - 1
                    head = max(a - b for a, b in zip(v, t))
                    # j is the number of most frequent target words considered.
                    # More than count head words cannot improve the second bound.
                    reserve = u - count + max(bisect_left(v, t[j]) - j for j in range(count + 1))
                    return max(head, reserve)

                results.append(dict(source=source, name=name, convention=mode, offset=start,
                                    fixed_n=len(x), fixed_unique=u, fixed_113=t[113],
                                    fixed_750=t[750], fixed_826=t[826],
                                    fixed_min_errors=gap(original),
                                    fixed_min_errors_with_silence=min(gap(v) for v in erased),
                                    fixed_sha256=m["sha256"], own_n=len(own), own_unique=len(h) - 1,
                                    own_113=h[113], own_outside=len(own) - h[113],
                                    own_fraction=h[113] / len(own), own_sha256=r["sha256"]))
    assert not main and not other
    results.sort(key=key)
    best = max(results, key=lambda r: r["own_fraction"])
    return results, dict(blocks=len(results), documents=len(docs),
                         distinct_fixed_streams=len({r["fixed_sha256"] for r in results}),
                         fixed_min_unique=min(r["fixed_unique"] for r in results),
                         fixed_best_113=max(r["fixed_113"] for r in results),
                         fixed_best_750=max(r["fixed_750"] for r in results),
                         fixed_best_826=max(r["fixed_826"] for r in results),
                         fixed_min_errors=min(r["fixed_min_errors"] for r in results),
                         fixed_min_errors_with_silence=min(r["fixed_min_errors_with_silence"] for r in results),
                         own_range_n=[min(r["own_n"] for r in results), max(r["own_n"] for r in results)],
                         own_range_unique=[min(r["own_unique"] for r in results), max(r["own_unique"] for r in results)],
                         own_at_most_826=sum(r["own_unique"] <= 826 for r in results),
                         own_best_block=list(key(best)), own_best_113=best["own_113"],
                         own_best_n=best["own_n"], own_best_fraction=best["own_fraction"],
                         own_median_fraction=median(r["own_fraction"] for r in results),
                         own_min_outside=min(r["own_outside"] for r in results))


def save(path, records):
    with path.open("x", encoding="utf8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def run(study, lexicon, external, more, zl, out):
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = study / "resultats"
    registry, forms, vocabulary, sha = inputs(root, lexicon)
    bounds = check_two(root, vocabulary, forms)
    keys = witnesses(root, vocabulary, forms)
    del vocabulary
    products, scale = comparison(root, external, more, zl, registry, forms)
    result = dict(order=ORDER, dictionary=sha, bounds=bounds, control=scale)
    out.mkdir(parents=True, exist_ok=False)
    save(out / "tables.csv", keys)
    save(out / "controls.csv", products)
    (out / "summary.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("study", "lexicon", "external", "more", "zl", "out"):
        parser.add_argument("--" + arg, required=True, type=Path)
    print(json.dumps(run(**vars(parser.parse_args())), indent=2, sort_keys=True))
