"""Consecutive drawing interruptions in strict ZL/IT prose. Descriptive, post hoc."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import os
from pathlib import Path
import re

from across import getlines, words
from labels import FILE, ROOT, SHA, dump, save
from successor import raw_data, tokens
from witnesses import SOURCES

# The first rule is the one used for pairs in across.py. Others relax it.
RULES = {
    "sheet": "sheet hand lang n shape first last",
    "hand": "hand lang n shape first last",
    "position": "n shape first last",
    "shape": "n shape",
    "total": "n length first last",
}
FOCUS = {"sor", "sokol", "sorchy"}
SHAPES = {"1+1+1", "1+2+2"}


def prose(view="both"):
    """For aligned lines use only the fields that agree, never close a missing slot."""
    files, pages = raw_data()
    sources = ("ZL", "IT") if view == "both" else (view,)
    for loc, first in files[sources[0]].items():
        rows = [files[src].get(loc, {}) for src in sources]
        if not all(r.get("kind") == "P0" for r in rows):
            continue
        parsed = [tokens(r["raw"], "strict") for r in rows]
        if len({(len(ws), cuts) for ws, cuts in parsed}) != 1:
            continue
        page = first["page"]
        p = pages[page]
        fields = [xs[0] if len(set(xs)) == 1 else ""
                  for xs in zip(*(v[0] for v in parsed), strict=True)]
        signs = [re.findall(r"<([~-])>", r["raw"]) for r in rows]
        breaks = {i: "".join(b) for i, *b in zip(parsed[0][1], *signs, strict=True)}
        yield (dict(locus=loc, page=page, sheet=p["Q"] + p["B"], hand=p.get("H", "?"),
                    lang=p.get("L", "?"), section=p["I"]), fields, breaks)


def runs(breaks):
    """Return half-open ranges. A doubtful adjoining cut precludes maximality."""
    for k in breaks:
        if k - 1 in breaks:
            continue
        end = k + 1
        while end in breaks:
            end += 1
        if end - (k - 1) >= 3:
            yield k - 1, end


def join(fields):
    if not all(fields):
        return "unreadable", "", ""
    signs = [words(w) for w in fields]
    joined = "".join(fields)
    if words(joined) != tuple(s for group in signs for s in group):
        return "changed_sign", "", ""
    return "ok", joined, "+".join(str(len(g)) for g in signs)


def span(line, i, j, ext):
    info, fields, cuts = line
    parts = fields[i:j]
    status, word, shape = join(parts)
    internal = [cuts.get(k, ".") for k in range(i + 1, j)]
    if any("~" in b for b in internal):
        status = "uncertain_cut"
    refs = sorted(ext.get(word, ())) if status == "ok" else []
    return dict(**info, slot=i+1, end=j, n=j-i, first=int(i == 0), last=int(j == len(fields)),
                whole=int(i not in cuts and j not in cuts), before=cuts.get(i, "."),
                after=cuts.get(j, "."), cuts=" ".join(internal), status=status,
                parts="+".join(w or "?" for w in parts), shape=shape,
                length=len(words(word)) if word else "", joined=word,
                outside=len(refs) if status == "ok" else "", sheets=" ".join(refs))


def gap_windows(lines, ext):
    for line in lines:
        info, fields, breaks = line
        for start, end in runs(breaks):
            for n in range(3, end - start + 1):
                for i in range(start, end - n + 1):
                    yield dict(**span(line, i, i+n, ext), run_start=start+1, run_end=end)


def spaces(lines, n, ext):
    for line in lines:
        _, fields, cuts = line
        for i in range(len(fields) - n + 1):
            if any(k in cuts for k in range(i, i+n+1)):
                continue
            row = span(line, i, i+n, ext)
            if row["status"] == "ok":
                yield row


def key(row, rule):
    return tuple(row[k] for k in RULES[rule].split())


def compare(candidates, ordinary, n):
    """A given control counts only once within one summary row."""
    trials = [r for r in candidates if r["n"] == n and r["status"] == "ok"]
    base = [r for r in ordinary if r["n"] == n]
    strata = {}
    for rule in RULES:
        bins = defaultdict(list)
        for r in base:
            bins[key(r, rule)].append(r)
        strata[rule] = bins
        for r in candidates:
            if r["n"] == n:
                r["controls_" + rule] = (len(bins.get(key(r, rule), ()))
                                         if r["status"] == "ok" else "")
    for name, group in (("all", trials), ("whole", [r for r in trials if r["whole"]]),
                        ("partial", [r for r in trials if not r["whole"]]),
                        ("starts_s", [r for r in trials if r["parts"].startswith("s+")]),
                        ("without_s", [r for r in trials if "s" not in r["parts"].split("+")]),
                        ("all_short", [r for r in trials if max(map(int, r["shape"].split("+"))) <= 2])):
        if not group:
            continue
        for rule, bins in strata.items():
            matched = [r for r in group if r["controls_" + rule]]
            keys = {key(r, rule) for r in matched}
            peers = [u for k in keys for u in bins[k]]
            yield dict(n=n, subset=name, rule=rule, candidates=len(group),
                       any_before=sum(r["outside"] >= 1 for r in group),
                       two_before=sum(r["outside"] >= 2 for r in group),
                       matched=len(matched), strata=len(keys), controls=len(peers),
                       any_matched=sum(r["outside"] >= 1 for r in matched),
                       two_matched=sum(r["outside"] >= 2 for r in matched),
                       any_controls=sum(r["outside"] >= 1 for r in peers),
                       two_controls=sum(r["outside"] >= 2 for r in peers))


def s_rows(lines, ext):
    """Census of standalone s. Also record up to four following signs, ignoring spaces."""
    for line in lines:
        info, fields, cuts = line
        for i, w in enumerate(fields):
            if w != "s":
                continue
            if i + 1 == len(fields):
                kind = "end"
            elif i + 1 in cuts:
                kind = "gap" if cuts[i+1] == "--" else "uncertain"
            elif i in cuts or i + 2 in cuts:
                kind = "touching"
            else:
                kind = "space"
            following = []
            for u in fields[i+1:]:
                if not u:
                    break
                following.append(u)
                if sum(len(words(v)) for v in following) >= 4:
                    break
            signs = [s for v in following for s in words(v)]
            pair = span(line, i, i+2, ext) if kind != "end" else {}
            yield dict(**info, slot=i+1, previous_cut=cuts.get(i, ""), kind=kind,
                       following="+".join(following), four="".join(signs[:4]) if len(signs) >= 4 else "",
                       pair=pair.get("joined", ""), pair_outside=pair.get("outside", ""))


def traces(lines, targets):
    """Exact spans with whole end groups. Separately label longer groups at the right."""
    prefixes = {w[:i] for w in targets for i in range(1, len(w)+1)}
    for info, fields, cuts in lines:
        for i in range(len(fields)):
            value = ""
            for k in range(i, len(fields)):
                if not fields[k]:
                    break
                prior = value
                value += fields[k]
                found = [value] if value in targets else []
                found.extend(t for t in ("sokol", "sorchy")
                             if len(prior) < len(t) < len(value) and value.startswith(t))
                if found and join(fields[i:k+1])[0] == "ok":
                    for target in found:
                        if words(value)[:len(words(target))] != words(target):
                            continue
                        yield dict(**info, slot=i+1, end=k+1, target=target,
                                   kind="complete" if value == target else "prefix",
                                   parts="+".join(fields[i:k+1]),
                                   cuts=" ".join(cuts.get(b, ".") for b in range(i+1, k+1)),
                                   before=cuts.get(i, "."), after=cuts.get(k+1, "."))
                if value not in prefixes:
                    break


def individual_controls(all_lines, ext):
    """An exact length match in just one source, or a locally identical alternative."""
    aligned = {info["locus"]: fields for info, fields, _ in all_lines}
    for view in ("both", "ZL", "IT"):
        lines = all_lines if view == "both" else prose(view)
        for info, fields, cuts in lines:
            for i in range(len(fields)-2):
                parts = fields[i:i+3]
                status, word, shape = join(parts)
                if status != "ok" or shape not in SHAPES:
                    continue
                if any(k in cuts for k in range(i+1, i+3)):
                    category = "interrupted"
                elif i in cuts or i+3 in cuts:
                    category = "touching"
                else:
                    category = "ordinary"
                shared = aligned.get(info["locus"])
                reason = ("line_not_aligned" if shared is None else
                          "groups_differ" if shared[i:i+3] != parts else "concordant")
                others = sorted(set(ext.get(word, ())) - {info["sheet"]})
                delim = " ".join(cuts.get(k, ".") for k in (i+1, i+2))
                yield dict(view=view, **info, slot=i+1, first=int(i == 0), last=int(i+3 == len(fields)),
                           category=category, parts="+".join(parts), shape=shape, cuts=delim,
                           status=reason, joined=word, outside_other=len(others),
                           other_sheets=" ".join(others))


def local_overlap(controls):
    """A local overlap is a diagnostic only. No attempt to realign the full line."""
    views = defaultdict(set)
    def signature(r):
        return tuple(r[k] for k in ("locus", "first", "last", "category", "parts", "cuts"))
    for r in controls:
        if r["view"] != "both":
            views[signature(r)].add(r["view"])
    for r in controls:
        r["shared_local"] = int(r["view"] == "both" or len(views[signature(r)]) == 2)
    return {r["joined"] for r in controls if r["shared_local"] and r["status"] != "concordant"}


def raw_passages(loci):
    """As in witnesses.py, retain each alphabet. Never pool its counts with EVA."""
    refs = Path(os.environ.get("VOYNICH_REFS", ROOT.parent/"sources-voynich-2026-12-12"))
    more = Path(os.environ.get("VOYNICH_MORE", ROOT.parent/"sources-unites-2026-12-12"))
    files = {v: (FILE[v], SHA[v]) for v in ("ZL", "IT")}
    for src, (name, signature) in SOURCES.items():
        files[src] = ((refs if src == "GC" else more)/name, signature)
    for src, (path, signature) in files.items():
        content = path.read_bytes()
        if sha256(content).hexdigest() != signature:
            raise ValueError(path.name)
        seen = set()
        for n, line in enumerate(content.decode("latin1").splitlines(), 1):
            m = re.match(r"<(f\w+\.\w+),(.{3})>\s*(.*)$", line)
            if m and m[1] in loci and not m[2].startswith("!"):
                seen.add(m[1])
                yield dict(source=src, file=path.name, line=n, locus=m[1], kind=m[2], raw=m[3])
        for loc in sorted(loci - seen):
            yield dict(source=src, file=path.name, line="", locus=loc, kind="", raw="")


def validate(gaps, base, controls, s, matches, main):
    """Regression checks on these frozen sources, not preregistered predictions."""
    ok = [r for r in gaps if r["status"] == "ok"]
    assert Counter(r["n"] for r in ok) == {3: 29, 4: 8}
    assert Counter(r["n"] for r in ok if r["whole"]) == {3: 11, 4: 8}
    assert Counter(r["n"] for r in base) == {3: 2713, 4: 1779}
    assert not any(r["outside"] for r in base)
    assert {(r["locus"], r["joined"], r["outside"]) for r in ok if r["outside"]} == {
        ("f26r.8", "sokol", 1), ("f36r.5", "sor", 9)}
    assert all(not r["whole"] and not r["controls_shape"] for r in ok if r["outside"])
    assert not any(x["category"] == "ordinary" and x["view"] == "both" for x in controls)
    assert {(x["locus"], x["joined"], x["outside_other"]) for x in controls
            if x["shared_local"] and x["status"] != "concordant"} == {
        ("f26r.9", "sdydy", 0), ("f101r.2", "rorol", 1), ("f111v.18", "olr", 2)}
    assert [(x["matched"], x["controls"]) for x in main
            if x["rule"] == "sheet" and x["subset"] == "all"] == [(3, 6), (0, 0)]
    assert len([x for x in s if x["kind"] == "gap" and x["section"] == "H"]) == 14
    assert {x["locus"] for x in s if x["kind"] == "gap" and x["section"] != "H"} == {
        "f88r.26", "f99v.10"}
    assert {x["locus"] for x in matches if x["parts"] == "s+or" and x["cuts"] == "."} == {
        "f51r.15", "f54r.3", "f96r.4"}
    assert {x["locus"] for x in matches if x["target"] == "sokol" and x["kind"] == "prefix"} == {
        "f88r.26", "f99v.10"}


def run(out):
    herb, _, ext, excluded = getlines()
    aligned = list(prose())
    assert herb == [({k: v for k, v in info.items() if k != "section"}, fields, cuts)
                    for info, fields, cuts in aligned if info["section"] == "H"]
    gaps = list(gap_windows(herb, ext))
    sizes = sorted({row["n"] for row in gaps})
    ordinary = [r for n in sizes for r in spaces(herb, n, ext)]
    tests = [r for n in sizes for r in compare(gaps, ordinary, n)]
    lengths = Counter(len(words(w)) for w in ext)
    lengths2 = Counter(len(words(w)) for w, refs in ext.items() if len(refs) >= 2)
    for r in gaps:
        for name, pool in (("types_once", lengths), ("types_twice", lengths2)):
            r[name] = pool[r["length"]] if r["status"] == "ok" else ""
    s = list(s_rows(aligned, ext))
    controls = list(individual_controls(aligned, ext))
    targets = {r["joined"] for r in gaps if r["status"] == "ok"}
    assert FOCUS <= targets
    more = local_overlap(controls)
    targets.update(more)
    matches = list(traces(aligned, targets))
    # Include all substrings with two or more whole parts at the two named loci.
    pieces = [span(line, i, i+n, ext) for line in herb
              if line[0]["locus"] in {"f26r.8", "f36r.5"}
              for start, end in runs(line[2]) for n in range(2, end-start+1)
              for i in range(start, end-n+1)]
    loci = {r["locus"] for r in gaps + controls}
    loci.update(r["locus"] for r in matches if r["target"] in FOCUS | more)
    loci.update(r["locus"] for r in s if r["kind"] in ("gap", "uncertain") or r["previous_cut"])
    passages = list(raw_passages(loci))
    validate(gaps, ordinary, controls, s, matches, tests)
    inventory = dict(
        status="exploratory_after_inspection", rules=RULES, aligned_P0=len(aligned),
        aligned_H=len(herb), excluded_sheets=sorted(excluded),
        types_once_by_length=lengths, types_twice_by_length=lengths2,
        raw_runs=Counter(r["n"] for r in gaps if r["whole"]),
        windows={n: Counter(r["status"] for r in gaps if r["n"] == n) for n in sizes},
        ordinary_H=Counter(r["n"] for r in ordinary),
        s_before_gap=Counter(r["section"] for r in s if r["kind"] == "gap"),
        sources={**{k: SHA[k] for k in ("ZL", "IT")}, **{k: v[1] for k, v in SOURCES.items()}})
    out.mkdir(parents=True, exist_ok=False)
    dump(out/"inventory.json", inventory)
    for name, rows in (("windows", gaps), ("spaces", ordinary), ("comparisons", tests),
                       ("s", s), ("shapes", controls), ("traces", matches), ("pieces", pieces),
                       ("passages", passages)):
        save(out/(name+".csv"), rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
