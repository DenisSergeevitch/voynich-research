"""Pinned inputs and conservative IVTFF parsing for masked initial experiments."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
import string
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
ROOT = HOME.parents[1]
PREVIOUS = HOME.parent / "2026-12-19-fabrication"
EXTERNAL = ROOT.parent / "sources-voynich-2026-12-12"
IVT = ROOT / "voynich_20261028" / "data"
BOOKS = ("52484", "120", "14155", "17989")
PINS = {
    "ZL3b-n.txt": "bf5b6d4ac1e3a51b1847a9c388318d609020441ccd56984c901c32b09beccafc",
    "IT2a-n.txt": "7f27a8b0feed8f6de0a99900df6bf912dd1d295c38e5f830bac8b41c3f536fb5",
    "GC2a-n.txt": "b09570cb6c993bc2d87134d115e60a978650a8a6495483ddbb1f6005a586096f",
    "pg52484.txt": "b51a398da257709bfd2c0007e42980935751276cdca4178d738fa4c92f799ae6",
    "pg120.txt": "5bc08275eacea8640b1aa185c645283bb8c564d7b23df6b03437d229b4fc6ebd",
    "pg14155.txt": "93f0a2259dbaf5fde6e7b96adc22346d52f80eb1e9319336c8381a045efe40cd",
    "pg17989.txt": "9ea7a8b127a9dfa36de0b0cf9c2e26293beea5c37a0fc988fb9308b63160f282",
    "timm_generated_text.txt": "75e3bab72b7b9104d43efa048a17d53986df8f54088f9b4a2a9c9fb578c1bce2",
    "REGLAGES6_A.json": "6087cf0e6d199e0e5ab4d0689871f7ab8cd8b5ac5c35acba381af9e74da49b83",
    "fabriquer4.py": "6a9a418a8d18fcefaad6f938cda119f0e89487e6054dbfb49707c574eacd5d31",
}
FNS = {"ZL": "ZL3b-n.txt", "IT": "IT2a-n.txt", "GC": "GC2a-n.txt"}
MULTI = {"cth":"T", "ckh":"K", "cph":"P", "cfh":"F", "ch":"C", "sh":"S",
         "iii":"J", "ii":"I", "eee":"R", "ee":"E"}
EXPAND = {ord(v): k for k,v in MULTI.items()}
TOK = re.compile("|".join(MULTI) + "|[a-z]")
PAGE = re.compile(r"^<(f\w+)>\s+<!(.*?)>")
LINE = re.compile(r"^<(f\w+)\.(\w+),(.)(\w\w)>\s*(.*)")
HAND = re.compile(r"<@H=(.)>")
META = re.compile(r"\$(.)=(.)")
TRS = ("ZL", "IT", "GC", "ZL-char", "IT-char")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_pin(p):
    raw = Path(p).read_bytes()
    if digest(raw) != PINS[p.name]:
        raise ValueError(f"SHA-256 mismatch for {p.name}, {digest(raw)}")
    return raw


def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True,
                               allow_nan=False) + "\n", encoding="utf8")


def write_csv(path, rows, header=None):
    rows = list(rows)
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=header or list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def alphabet(tr):
    if tr == "GC":
        return string.ascii_letters + string.digits
    return string.ascii_lowercase + ("".join(MULTI.values()) if tr in ("ZL","IT") else "")


def to_units(w, tr):
    if not w:
        return None
    if tr == "GC":
        return w if re.fullmatch(r"[A-Za-z0-9]+", w) else None
    if not re.fullmatch(r"[a-z]+", w):
        return None
    if tr.endswith("-char"):
        return w
    return "".join(MULTI.get(c, c) for c in TOK.findall(w))


def printable(w, tr):
    if w is None:
        return ""
    return w.translate(EXPAND) if tr in ("ZL", "IT") else w


def book_words(folder, number):
    raw = read_pin(Path(folder) / ("pg" + str(number) + ".txt")).decode("utf-8-sig")
    body = re.split(r"^\*\*\* (?:START|END).*?\*\*\*\s*$", raw, flags=re.M)
    if len(body) != 3:
        raise ValueError("Invalid Gutenberg delimiters")
    text = "".join(c for c in unicodedata.normalize("NFKD", body[1].lower())
                   if not unicodedata.combining(c))
    return re.findall("[a-z]+", text)


@dataclass(frozen=True, slots=True)
class Line:
    loc: str
    sheet: str
    page: str
    group: str
    hand: str
    section: str
    role: str  # P = paragraph, L = continuation
    opener: bool
    words: tuple[str | None, ...]
    breaks: tuple[int, ...] = ()  # right token index at a drawing gap

    @property
    def folio(self):
        return re.sub(r"^f([0-9]+)[rv].*$", r"f\1", self.page)

    @property
    def first(self):
        return self.words[0]

    @property
    def target(self):
        return len(self.words) >= 2 and bool(self.first) and len(self.first) >= 2

    def pair(self, i):
        return (0 <= i < len(self.words) - 1 and i+1 not in self.breaks
                and bool(self.words[i]) and bool(self.words[i+1]))

    def interiors(self):
        return (w for w in self.words[1:-1] if w)


def split_fields(s, tr, policy="strict"):
    """Never join the two sides of an invalid slot. Breaks are flags, not words."""
    s = HAND.sub("", re.sub(r"<![^>]*>", "", s)).strip()
    s = s.removeprefix("<%>").removesuffix("<$>")
    if s.endswith("/"):
        raise ValueError("Wrapped line unsupported")
    if policy == "split":
        s = s.replace(",", ".")
    elif policy == "join":
        s = s.replace(",", "")
    elif policy != "strict":
        raise ValueError(policy)
    # One ambiguous square or curly bracket field cannot release its internal dots.
    s = re.sub(r"\[[^\]]*\]|\{[^}]*\}", "?", s)
    pieces = re.split(r"(<->|<~>|\.)", s)
    words = tuple(to_units(w, tr) for w in pieces[::2])
    breaks = tuple(i for i, sep in enumerate(pieces[1::2],1) if sep != ".")
    return words, breaks


def read_ivt(tr, external=EXTERNAL, policy="strict"):
    base = tr.split("-")[0]
    f = (Path(external) if base=="GC" else IVT) / FNS[base]
    data = read_pin(f).decode("latin1")
    lines = []
    seen = set()
    metadata, page = {}, None
    first = True
    counters = Counter()
    for row in data.splitlines():
        p = PAGE.match(row)
        if p:
            page, encoded = p.groups()
            metadata = dict(META.findall(encoded))
            first = True
            continue
        m = LINE.match(row)
        if not m:
            if row.startswith("<") and "P0>" in row:
                raise ValueError("Unparsed " + row[:25])
            continue
        name, pos, _, kind, body = m.groups()
        if page != name:
            raise ValueError("Page mismatch " + row[:25])
        tag = HAND.search(body)
        if tag:
            if re.sub("<%>|<![^>]*>", "", body[:tag.start()]).strip():
                raise ValueError("Mid-line hand change")
            metadata["H"] = tag[1]
        if kind != "P0":
            continue
        opener, first = first, False
        counters["P0"] += 1
        loc = f"{name}.{pos}"
        if loc in seen:
            raise ValueError("Duplicate " + loc)
        seen.add(loc)
        if metadata.get("L") not in ("A", "B"):
            counters["out_no_currier"] += 1
            continue
        if metadata.get("H") not in tuple("12345"):
            counters["out_no_hand"] += 1
            continue
        words, breaks = split_fields(body, tr, policy)
        role = "P" if body.startswith("<%>") else "L"
        if ("<%>" in body) != (role=="P"):
            raise ValueError("Unexpected paragraph marker")
        line = Line(loc, metadata["Q"] + metadata["B"], name, metadata["L"],
                    metadata["H"], metadata["I"], role, opener, words, breaks)
        lines.append(line)
        counters["fields"] += len(words)
        counters["invalid_fields"] += words.count(None)
        counters["drawing_gaps"] += len(breaks)
        if len(words) < 2:
            counters["out_single_field"] += 1
        elif not line.first:
            counters["out_uncertain_start"] += 1
        elif len(line.first) < 2:
            counters["out_one_unit"] += 1
        else:
            counters[f"targets_{role}"] += 1
            counters[f"pairs_{role}"] += int(line.pair(0))
    if counters["P0"] != sum(v for k,v in counters.items() if k.startswith(("out_", "targets_"))):
        raise ValueError("Coverage accounting error")
    return lines, dict(counters)


def split_plan(corpora):
    by_folio, by_quire = defaultdict(set), defaultdict(set)
    for lines in corpora.values():
        for l in lines:
            by_folio[l.folio].add(l.sheet)
            by_quire[l.sheet[0]].add(l.sheet)
    if any(len(s)!=1 for s in by_folio.values()):
        raise ValueError("Folio in multiple sheets")
    key = lambda b: digest(("MS408-initial-v1|" + b).encode())
    reserve = set()
    for q, sheets in sorted(by_quire.items()):
        order = sorted(sheets, key=key)
        if len(order)>1:
            reserve.update(order[::3])
        elif int(key(order[0]),16)%3 == 0:
            reserve.add(order[0])
    return reserve, {k:next(iter(v)) for k,v in sorted(by_folio.items())}


def load_corpus(external=EXTERNAL, policy="strict"):
    all_lines, counts = {}, {}
    for tr in TRS:
        all_lines[tr], counts[tr] = read_ivt(tr, external, policy)
    reserve, mapping = split_plan(all_lines)
    return all_lines, reserve, counts, mapping


def describe(lines):
    return dict(lines=len(lines), pages=len(set(l.page for l in lines)),
                folios=len(set(l.folio for l in lines)), sheets=len(set(l.sheet for l in lines)),
                fields=sum(len(l.words) for l in lines),
                legible=sum(sum(w is not None for w in l.words) for l in lines),
                targets={r:sum(l.target and l.role==r for l in lines) for r in ("P","L")},
                pairs={r:sum(l.target and l.role==r and l.pair(0) for l in lines) for r in ("P","L")})


def inventory(folder, out):
    corpora, reserve, counts, mapping = load_corpus(folder)
    plan = {"test":sorted(reserve), "fit":sorted(set(mapping.values())-reserve),
            "folio_to_sheet":mapping, "sources":PINS,
            "book_sizes":{b:len(book_words(folder,b)) for b in BOOKS}}
    stats = {}
    for tr, lines in corpora.items():
        standard = {("fit","test")[int(l.sheet in reserve)]:None for l in lines}
        if len(standard)!=2:
            raise ValueError("Missing fold")
        stats[tr] = dict(extraction=counts[tr], **{
            name:describe([l for l in lines if (l.sheet in reserve)==test])
            for test, name in ((True,"test"),(False,"fit"))})
    dump(out / "split.json", plan)
    dump(out / "inventory.json", stats)
    return stats


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--external", type=Path, default=EXTERNAL)
    arg.add_argument("--out", type=Path, required=True)
    args = arg.parse_args()
    res = inventory(args.external, args.out)
    for k,v in res.items():
        print(k, v["extraction"]["P0"],v["fit"]["targets"],v["test"])
