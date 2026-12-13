"""Compare four masked drawing features to text on other physical bifolia."""
from __future__ import annotations

import argparse
import csv
import hashlib
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from labels import HERE, dump, marker, save
from length_controls import exhaustive, options, validate
from predict import Layout, similarity, slow, TOL

FILES = {
    "plan/classes.csv": "1dbc2a7a5b4359ceb521fc9c53abdfb5b2161e9a689322c56838ef4db8f5268c",
    "voisinage/key.csv": "519ed371727d74cca09ec8f912a6158f8deef6b87f07222dbb1a6023cc812a55",
    "voisinage/lecteur-A.csv": "850a1e7a119385dfca2e7d5a86b30b53b7c176198176551ddcc3fbe0215629ee",
    "voisinage/lecteur-B.csv": "acb08e465a51a4dde787c83927d2b72ede2183224928af3033464e03489c8c8e",
}
TRAITS = "HCJB"
INITIAL = {"f78r.2", "f83v.34"}


def read(file):
    path = HERE / file
    if hashlib.sha256(path.read_bytes()).hexdigest() != FILES[file]:
        raise ValueError(f"Input has changed: {file}")
    with path.open(encoding="utf8") as handle:
        return list(csv.DictReader(handle))


def collate():
    labels = [r for r in read("plan/classes.csv") if r["plan"] == "figure_device"]
    ids = {r["locus"]: r for r in read("voisinage/key.csv")}
    assert set(ids) == {r["locus"] for r in labels} and len(labels) == len(ids) == 60
    readers = {}
    for series in "AB":
        raw = read(f"voisinage/lecteur-{series}.csv")
        answers = {r["id"]: r for r in raw}
        assert len(raw) == len(answers) == 60 and set(answers) == {r[series] for r in ids.values()}
        for row in raw:
            assert all(row[t] in {"1", "0", "?"} for t in TRAITS)
            assert all(row[t] in {"1", "0"} for t in "ER") and row["note"]
        readers[series] = answers
    records = []
    for r in sorted(labels, key=lambda d: d["locus"]):
        k = ids[r["locus"]]
        a, b = (readers[s][k[s]] for s in "AB")
        obs = {t: a[t] if a[t] == b[t] else "?" for t in TRAITS}
        info = {t+"_votes": a[t]+b[t] for t in TRAITS+"ER"}
        flags = {t: max(a[t], b[t]) for t in "ER"}
        info.update(obs)
        info.update(flags)
        records.append(dict(locus=k["locus"], x=k["x"], y=k["y"], id_A=k["A"], id_B=k["B"],
                            word=r["word"], n=int(r["n"]), sheet=r["sheet"], page=r["page"],
                            hand=r["hand"], kind=r["kind"], **info))
    assert all({r["id_"+s] for r in records} == set(readers[s]) for s in "AB")
    assert all(len(marker(r["word"], "group")) == r["n"] for r in records)
    return records


def agreement(records):
    for t in TRAITS+"ER":
        c = Counter(r[t+"_votes"] for r in records)
        yield dict(feature=t, both_present=c["11"], both_absent=c["00"],
                   opposed=c["10"]+c["01"], both_unknown=c["??"],
                   one_unknown=sum(v for k,v in c.items() if k.count("?")==1),
                   flag_either_or_consensus=sum(int(r[t]=="1") for r in records))


def repetitions(records):
    for a, b in combinations(records, 2):
        if a["sheet"] == b["sheet"] or a["word"] != b["word"]:
            continue
        common = "".join(t for t in TRAITS if a[t] == b[t] == "1")
        fields = {t: a[t]+b[t] for t in TRAITS+"ER"}
        yield dict(word=a["word"], first=a["locus"], sheet_1=a["sheet"], second=b["locus"],
                   sheet_2=b["sheet"], common=common, **fields)


def strata(plan):
    restricted = defaultdict(list)
    for i, r in enumerate(plan.rows):
        restricted[r["page"],r["kind"],r["n"]].append(i)
    plan.lens = restricted
    y = exhaustive(plan)
    if y is None:
        raise ValueError("Exact enumeration limit exceeded")
    validate(plan, y)
    index = np.flatnonzero((y == plan.y).all(axis=1))
    assert len(index) == 1 and options(plan)[0] == len(y)
    y[[0,index[0]]] = y[[index[0],0]]
    return y


def synthetic():
    """A constructed balanced case. Recompute the ranking for every state."""
    rows = []
    for i in range(4):
        for j in range(4):
            rows.append(dict(page=str(i), sheet=str(i), first=j%2, kind=str(j//2), n=5,
                             locus=f"{i}.{j}", word="abcde" if j%2 else "pqrst"))
    plan = Layout(rows)
    y = strata(plan)
    assert len(y) == 2**8
    seq = [tuple(r["word"]) for r in rows]
    positive = plan.evaluate(y, similarity(seq), matched=True)[0]
    flat = plan.evaluate(y, similarity([seq[0]] * len(seq)), matched=True)[0]
    assert positive[0] == 1 and np.all(flat == .5)
    assert np.count_nonzero(positive >= 1-TOL) == 2
    return dict(positions=len(rows), assignments=len(y), planted=1., as_good=2, all_equal=.5)


def mix(records, trait, drop):
    pages = defaultdict(list)
    for r in records:
        if r[trait] == "?" or r["sheet"] == drop:
            continue
        if drop == "initial" and r["locus"] in INITIAL:
            continue
        if drop == "residue" and (r["E"] == "1" or r["R"] == "1"):
            continue
        pages[r["page"]].append(dict(r, first=int(r[trait])))
    return [r for p in sorted(pages) if len({q["first"] for q in pages[p]}) == 2
            for r in pages[p]]


def evaluate(records, trait, drop):
    rows = mix(records, trait, drop)
    supports = len({r["sheet"] for r in rows})
    base = dict(feature=trait, drop=drop, positions=len(rows), mixed_sheets=supports,
                scoring_sheets=0, pairs=0, same_kind=0, assignments=0, wins="", losses="", ties="",
                auc="", as_good="", p_exact="", mean_null="", support=False, above_half_all=False)
    if supports < 2:
        return base, []
    plan = Layout(rows)
    y = strata(plan)
    base["assignments"] = len(y)
    seq = [marker(r["word"], "group") for r in rows]
    result = plan.evaluate(y, similarity(seq), matched=True, detail=True)
    if result is None:
        return base, []
    z, leaves, _, pairs, scores = result
    _, reference = slow(rows, seq, y[0])
    np.testing.assert_allclose(scores, reference, rtol=0, atol=TOL)
    assert all(r["n1"] == r["n2"] for r in pairs)
    by_loc = {r["locus"]: r for r in rows}
    for r in pairs:
        r.update(feature=trait, drop=drop, same_kind=by_loc[r["first"]]["kind"] == by_loc[r["second"]]["kind"])
    counts = Counter(r["value"] for r in pairs)
    better = int(np.count_nonzero(z >= z[0]-TOL))
    base.update(scoring_sheets=len(leaves), pairs=len(pairs), same_kind=sum(r["same_kind"] for r in pairs),
                wins=counts[1.], losses=counts[0.], ties=counts[.5],
                auc=round(float(z[0]),10), as_good=better, p_exact=round(better/len(y),10),
                mean_null=round(float(np.mean(z)),10),
                support=len(leaves)>=3 and len(pairs)>=10 and len(y)>=80,
                above_half_all=all(float(v[0])>.5+TOL for v in leaves.values()))
    return base, pairs


def run(out):
    proof = synthetic()
    records = collate()
    tables, pairs = [], []
    for t in TRAITS:
        for drop in ("none", "M2", "M4", "initial", "residue"):
            summary, details = evaluate(records, t, drop)
            tables.append(summary)
            pairs.extend(details)
    out.mkdir(parents=True, exist_ok=False)
    save(out/"features.csv", records)
    save(out/"agreement.csv", list(agreement(records)))
    save(out/"repeats.csv", list(repetitions(records)))
    save(out/"scores.csv", tables)
    save(out/"pairs.csv", pairs)
    dump(out/"control.json", proof)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    run(p.parse_args().out)
