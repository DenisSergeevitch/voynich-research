"""Check withheld-page predictions against fixed o/a positions. No model is refit."""
from collections import Counter, defaultdict
import argparse
import csv
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY / "images"))
from labels import parse, save, dump

SHA = {
    "68-initiales/register.csv": "806ad0741e0002b1f63056cb908b10fdeb29aa099aed661078babaf24fbaf177",
    "69-stabilite/calls.csv": "c20dddc2a0c57f7c861ead0bb6bfcb718496ce6539064b1a2491f4ec9ebe32b4",
    "69-stabilite/doubles.csv": "8ada3fd503b13c269567a284a14eeacad007e334d58c16d35e47de1f935e387d",
    "70-origines/calls.csv": "fd83ae59b654bea3f9f08e254e3aaad001c5589ad8c0b54b266105b6c92d93bf",
}
OCR = "d95c265a224b0215c7f24c04ea55f90f3364ce557c1caae23d1f669b8c9b48b9"
SOURCE = "https://ai-muse.eu/data/voynich/ai-muse-voynich-lines.jsonl"
CREDIT = "AI-MUSE (E42 S.r.l.)"


def table(name):
    p = STUDY / "resultats" / name
    if sha256(p.read_bytes()).hexdigest() != SHA[name]:
        raise ValueError(str(p))
    with p.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def corpus(path):
    if sha256(path.read_bytes()).hexdigest() != OCR:
        raise ValueError("AI-MUSE source version has changed")
    pack = defaultdict(list)
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        row = json.loads(line)
        if row["kind"] != "P":
            continue
        for loc in row["loci"]:
            pack[loc].append(dict(row, line=n))
    return pack


def zero(a, b):
    return a == b or (len(a) > 1 and {a[:1], b[:1]} == {"a","o"} and a[1:] == b[1:])


def prefix(a, b):
    dist = [list(range(len(b)+1))]
    for i, w in enumerate(a):
        line = [i+1]
        for j, t in enumerate(b):
            line.append(min(dist[i][j]+int(not zero(w,t)), dist[i][j+1]+1, line[-1]+1))
        dist.append(line)
    return dist


@lru_cache(maxsize=6000)
def align(a, b):
    """All co-optimal assignments per reference position. -1 is a deletion."""
    da = prefix(a, b)
    db = prefix(a[::-1], b[::-1])
    cost = da[-1][-1]
    options = []
    for i, w in enumerate(a):
        tail = db[len(a)-1-i]
        here = {j for j, t in enumerate(b)
                if da[i][j]+int(not zero(w,t))+tail[len(b)-j-1] == cost}
        if any(da[i][j]+1+tail[len(b)-j] == cost for j in range(len(b)+1)):
            here.add(-1)
        assert here
        options.append(frozenset(here))
    return tuple(options)


def brute(a, b):
    """Exhaust all minimum-cost paths on tiny examples, without edit tables."""
    best = len(a)+len(b)+1
    seen = []
    def visit(i, j, cost, record):
        nonlocal best, seen
        if cost > best:
            return
        if i == len(a) and j == len(b):
            if cost < best:
                best, seen = cost, []
            seen.append(record)
            return
        if i < len(a):
            visit(i+1, j, cost+1, record+[-1])
        if j < len(b):
            visit(i, j+1, cost+1, record)
        if i < len(a) and j < len(b):
            visit(i+1, j+1, cost+int(not zero(a[i], b[j])), record+[j])
    visit(0, 0, 0, [])
    return tuple(frozenset(path[i] for path in seen) for i in range(len(a)))


def check():
    assert not zero("o","a") and not zero("oka","akae") and zero("aib","oib")
    assert align(("an","on"),("on",)) == ({-1,0},{-1,0})
    assert align(("an","an"),("on","an")) == ({0},{1})
    assert align(("az","on","an"),("ak","az","on","an")) == ({1},{2},{3})
    strings = [s for n in range(4) for s in product(("on","an","z"), repeat=n)]
    for a,b in product(strings, repeat=2):
        assert align(a,b) == brute(a,b)
    return len(strings)**2


def normalized(raw):
    # Keep the two rank systems separate. Punctuation inside an IVTFF
    # comment is unrelated to spaces. Require an intact reference token.
    text = re.sub(r"<![^>]*>|<@[^>]*>|<%>|<\$>","",raw)
    text = text.translate(str.maketrans("","","{}!"))
    columns = re.split(r"<[~-]>|\.", text)
    tokens = []
    for idx, col in enumerate(columns, 1):
        for k, piece in enumerate(col.split(",")):
            if piece:
                tokens.append((idx, k+1, piece, "," in col))
    return tokens


def eligible(entry):
    if entry["matching"] != "position":
        return "similarity"
    if not re.fullmatch("fold[0-9]", entry["transcribed_by"]):
        return "ensemble"
    if len(entry["loci"]) != 1:
        return "multi"
    if not entry["counted"] or entry["misaligned"]:
        return "rejected"
    if entry["half_line"]:
        return "half"
    return "ok"


def assign(row, pos, target):
    a = tuple(row["zl_text"].split())
    b = tuple(row["machine_transcription"].split())
    if not 0 <= pos < len(a) or a[pos] != target:
        return "rank", "", "", False
    exp = align(a, b)
    possible = exp[pos]
    if len(possible) != 1:
        return "ambiguous", "", "", False
    j = next(iter(possible))
    if j == -1:
        return "deleted", "", "", False
    if len(target)<2 or target[0] not in "ao" or not zero(target,b[j]):
        return "different", "", j+1, False
    flanks = all((exp[pos+d] == {j+d} and 0 <= j+d < len(b)
                  and zero(a[pos+d],b[j+d])) if 0 <= pos+d < len(a)
                 else not 0 <= j+d < len(b) for d in (-1,1))
    return "read", b[j][0], j+1, flanks


def query(lines, zl, loc, slot, target, part=None):
    data = dict(status="absent", line="", ref_index="", ocr_index="", ocr="", both_flanks=0,
                illegible="", model="")
    candidates = lines.get(loc, [])
    if not candidates:
        return data
    if len(candidates)!=1:
        data["status"]="several"
        return data
    row = candidates[0]
    status = eligible(row)
    data.update(line=row["line"], illegible=int(row["illegible"]), model=row["transcribed_by"], status=status)
    if status != "ok":
        return data
    tokens = normalized(zl[loc]["raw"])
    if len(tokens) != len(row["zl_text"].split()):
        data.update(status="segments")
        return data
    match = [i for i,(s,k,w,weak) in enumerate(tokens)
             if slot == s and (part == k if part is not None else not weak) and w==target]
    if len(match) != 1:
        data.update(status="source")
        return data
    pos = match[0]
    status, pred, j, flanks = assign(row, pos, target)
    data.update(ref_index=pos+1, ocr_index=j, ocr=pred, both_flanks=int(flanks), status=status)
    return data


def compare(lines, zl):
    v69 = {r["id"]:r for r in table("69-stabilite/calls.csv")}
    v70 = {r["id"]:r for r in table("70-origines/calls.csv")}
    assert set(v69) == set(v70)
    for r in table("68-initiales/register.csv"):
        if r["set"] == "omitted":
            continue
        uid, w = r["id"], r["word"]
        a, b = v69[uid], v70[uid]
        assert a["set"] == r["set"] == b["set"] and a["word"] == w == b["word"]
        loc, slot = uid.rsplit(".w",1)
        status = query(lines, zl, loc, int(slot), w)
        yield dict(id=uid, subset=r["set"], page=r["page"], sheet=r["sheet"],
                   hand=r["hand"], word=w, ref=w[0], gc=r["gc_initial"],
                   main=a["primary"], stable=a["stable"], alternate=b["new"], safe=b["strict"], **status)


def measure(seq, subset, context, method, test):
    ref = [q for q in seq if q["subset"] == subset and q["word"][1:].startswith(context)]
    if context == "kain":
        ref = [q for q in ref if q["word"][1:] == "kain"]
    for label in "ao":
        data = [q for q in ref if q["ref"] == label]
        adv = [q for q in data if q["ocr"] and (test=="basic"
                or (test=="flanks" and q["both_flanks"]) or (test=="legible" and q["illegible"]==0))]
        both = [q for q in adv if q[method] in {"a","o"}]
        agree = [q for q in both if q["ocr"] == q[method]]
        yield dict(subset=subset, context=context or "any", method=method, filter=test, ref=label,
                   total=len(data), compatible=sum(q["status"] in ("segments","source","rank","ambiguous",
                           "deleted","different","read") for q in data),
                   readable=len(adv), ocr_changed=sum(q["ocr"]!=label for q in adv),
                   comparable=len(both), contour_changed=sum(q[method]!=label for q in both),
                   agreement=len(agree), both_changed=sum(q["ocr"]!=label for q in agree),
                   sheets=len({q["sheet"] for q in both}))


def doubles(lines, zl):
    for row in table("69-stabilite/doubles.csv"):
        loc, slot, w = row["locus"], int(row["slot"]), row["word"]
        pair = [query(lines,zl,loc,k,w) for k in (slot,slot+1)]
        yield dict(locus=loc, slot=slot, word=w, eligible=int(w[0] in "ao" and len(w)>1),
                   first=pair[0]["status"], second=pair[1]["status"],
                   pair="".join(q["ocr"] or "?" for q in pair), contour=row["unanimous"])


def rare(lines, zl, pages):
    it, _ = parse("IT")
    for loc, r in zl.items():
        if r["kind"] != "P0":
            continue
        alt = normalized(it[loc]["raw"]) if loc in it else []
        for i,(slot,k,w,weak) in enumerate(normalized(r["raw"])):
            if not re.fullmatch("ak[a-z]*", w):
                continue
            p = pages[r["page"]]
            ok = i < len(alt) and alt[i][2] == w and len(alt) == len(normalized(r["raw"]))
            yield dict(locus=loc, slot=slot, piece=k, weak=int(weak), word=w, sheet=p["Q"]+p["B"],
                       hand=p.get("H","?"), it_same_split_and_rank=int(ok),
                       **query(lines,zl,loc,slot,w,k))


def run(path,out):
    checked = check()
    lines = corpus(path)
    zl, pages = parse("ZL")
    data = list(compare(lines, zl))
    assert sum(r["subset"]=="control" for r in data)==1820
    stats = []
    for mode in ("basic", "legible", "flanks"):
        for context in ("","k","kain"):
            for method in ("main","stable","alternate","safe"):
                stats.extend(measure(data,"control",context,method,mode))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"positions.csv", data)
    save(out/"controls.csv", stats)
    save(out/"doubles.csv", list(doubles(lines,zl)))
    save(out/"rare.csv", list(rare(lines,zl,pages)))
    dump(out/"audit.json",dict(credit=CREDIT, source=SOURCE, sha256=OCR, exhaustive=checked,
          controls=Counter(r["status"] for r in data if r["subset"]=="control"), inputs=SHA))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ocr", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run(args.ocr, args.out)
