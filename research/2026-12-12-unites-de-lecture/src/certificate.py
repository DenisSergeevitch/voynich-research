"""Check the smallest inconsistency without compiling or importing the main study.

The local spelling file, not an online dictionary, defines the universe.  The
only other inputs are two small CSV files of witnesses; *all* their hits are
re-evaluated.  The C++ lists of candidates are not inputs to this proof.
"""
import argparse
from bisect import bisect_left, bisect_right
from csv import DictReader
from hashlib import sha256
from itertools import combinations
import json
from math import comb
from pathlib import Path

SYMBOLS = "qokCedy"
OTHER = """qokCdy Cedy Cdy dy qokedy Cey qoky qokey Ceody Ceky okedy oky
           Cody Cy qokCey ykedy okCey okCedy kCedy okey kedy Ceo dCedy kCdy
           ody okeody qokCy""".split()
SIX = "qokCedy Ceody qokCey ykedy kCdy okeody".split()
PANEL = [SYMBOLS] + OTHER
SOURCE = Path(__file__).resolve().parents[1] / "resultats" / "32-sept"
SHA = "8bebd5970f43089a76f1abc159b15683f18dfe849290c900f6b58b970f62f3d1"

def fingerprint(x):
    return sha256(json.dumps(x, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()

def inventory(path):
    lines = path.read_text("ascii").splitlines()
    offset = int(lines[1]) + 3
    words = lines[offset:]
    if int(lines[offset-1]) != len(words) or fingerprint(words) != SHA:
        raise ValueError("Wrong dictionary or order")
    return words

def readings(lex):
    """All functions satisfying the five constraints other than qokchedy."""
    backward = sorted(word[::-1] for word in lex)
    def left(tail):
        # s is a proper prefix of the reversed spelling, so the added
        # material after s must be nonempty. The alphabet lies in a..z.
        s = tail[::-1]
        j = bisect_right(backward, s)
        for idx in range(j, bisect_left(backward, s + "{", j)):
            yield backward[idx][len(s):][::-1]
    for word in lex:                          # o k e o d y
        for m in range(1, (len(word)-4)//2 + 1):
            o = word[:m]
            j = word.find(o, m+2, len(word)-2)
            while j != -1:
                ke, dy = word[m:j], word[j+m:]
                for y0 in range(1, len(dy)):
                    d, y = dy[:y0], dy[y0:]
                    if y + ke + dy not in lex: # y k e d y
                        continue
                    for b in range(1, len(ke)):
                        k, e = ke[:b], ke[b:]
                        for c in left(e + o + dy): # ch e o d y
                            if k + c + dy in lex:  # k ch d y
                                for q in left(o + k + c + e + y):
                                    yield (q, o, k, c, e, d, y)
                # Even overlapping second occurrences have to be visited.
                j = word.find(o, j+1, len(word)-2)

def evaluate(values, reverse, panel, lex):
    assert len(values) == len(SYMBOLS)
    assert all(x.isalpha() and x.isascii() and x.islower() for x in values)
    table = dict(zip(SYMBOLS, values))
    result = {}
    for form in panel:
        raw = "".join(table[c] for c in form)
        result[form] = raw[::-1] if reverse else raw
    return result, {g for g, word in result.items() if word not in lex}

def minimality(lex, path, expanded=False):
    """Positive witnesses for every five-subset, including those missing the anchor."""
    covers = [0] * len(PANEL)
    n = 0
    with path.open(newline="") as f:
        for i, row in enumerate(DictReader(f)):
            rev = int(row["reverse"])
            data = row["values"].split(".")
            assert rev in (0, 1) and data.pop() == "-"
            _, failed = evaluate(data, rev, PANEL, lex)
            mask = sum(1 << OTHER.index(z) for z in failed if z != SYMBOLS)
            if expanded:
                assert not (mask & ~int(row["mask"]))
            else:
                assert int(row["mask"]) == mask
            for j, g in enumerate(PANEL):
                if g not in failed:
                    covers[j] |= 1 << i
            n += 1
    total = 0
    for subset in combinations(range(len(PANEL)), 5):
        common = (1 << n) - 1
        for j in subset:
            common &= covers[j]
        if not common:
            raise AssertionError("No positive witness: " + str(subset))
        total += 1
    assert total == comb(28,5)
    return dict(witnesses=n, all_five_subsets=total)

def verify(words, base=SOURCE):
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled")
    lex = set(words)
    assert len(lex) == len(words)
    assert len(PANEL) == len(set(PANEL)) == 28
    bounds = minimality(lex, base / "obstructions.csv")
    tables, leaveout = [], {}
    counts = []
    for direction in (0, 1):
        current = {w[::-1] for w in words} if direction else lex
        candidates = list(readings(current))
        assert len(candidates) == len(set(candidates))
        passed = 0
        for values in candidates:
            predictions, failed = evaluate(values, direction, SIX, lex)
            assert failed <= {SYMBOLS}
            passed += not failed
            tables.append((direction,) + values)
        counts.append(dict(reverse=direction, first_five=len(candidates), all_six=passed))
        assert passed == 0
    assert [r["first_five"] for r in counts] == [1306, 68]
    # Supply one example per relaxed condition, verified from scratch.
    with (base / "relax.csv").open(newline="") as f:
        omit = [(SYMBOLS, 0, "a.u.s.a.t.r.o.-")] + [
            (r["relax"], int(r["reverse"]), r["example"]) for r in DictReader(f)
            if r["step"] == "any_with_anchor" and r["domain"] == "any" and
               int(r["tests"]) == sum(1 << OTHER.index(w) for w in SIX[1:])]
    for g, rev, encoded in omit:
        values = encoded.split(".")
        assert values.pop() == "-" and rev in (0,1)
        prediction, failed = evaluate(values, rev, SIX, lex)
        assert failed == {g} and g not in leaveout
        leaveout[g] = dict(values=values, reverse=rev, outputs=prediction)
    assert set(leaveout) == set(SIX)
    return dict(symbols=SYMBOLS, panel=PANEL, six=SIX, dictionary=len(words),
                spellings_sha256=fingerprint(words), counts=counts, positive=bounds,
                tables_sha256=fingerprint(sorted(tables)), minimum=6, leaveout=leaveout)

def run(path, dest, root=None):
    words = inventory(path)
    result = verify(words, root / "32-sept" if root else SOURCE)
    dest.mkdir(parents=True)
    with (dest / "certificate.json").open("x", encoding="ascii") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(result["counts"], result["positive"], "minimum", result["minimum"], flush=True)
    return result

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inventory", type=Path, required=True, help="lexicon.txt produced by inventories.py")
    cli.add_argument("--out", type=Path, required=True, help="new directory")
    a = cli.parse_args()
    run(a.inventory, a.out)
