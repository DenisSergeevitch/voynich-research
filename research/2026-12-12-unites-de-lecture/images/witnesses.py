"""Give the raw passages behind the proposed joins. Never compare encodings as EVA."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import os
from pathlib import Path
import re

from labels import ROOT, FILE, SHA, save
from successor import corpus

TARGETS = ("oral", "ychor", "sor", "sokol")
GAPS = ("f87v.13", "f87v.15", "f2r.3", "f22v.10", "f36r.5", "f26r.8")
MORE = ("f22v.1", "f78r.11", "f82v.33", "f105r.16", "f96v.10", "f106r.9", "f86v5.20")
SOURCES = {
    "GC": ("GC2a-n.txt", "b09570cb6c993bc2d87134d115e60a978650a8a6495483ddbb1f6005a586096f"),
    "CD": ("CD2a-n.txt", "edc18e6de699c50d575925d4f469685ccbbe22c9755b9b8a3b002f83253cbde5"),
    "FG": ("FG2a-n.txt", "a1460a05ff610a406e62b4095a8f8e88c04653c1ef4aa5ad6428ddb1ac01fe06"),
}


def raw_lines():
    refs = Path(os.environ.get("VOYNICH_REFS", ROOT.parent/"sources-voynich-2026-12-12"))
    more = Path(os.environ.get("VOYNICH_MORE", ROOT.parent/"sources-unites-2026-12-12"))
    sources = {k: (FILE[k], SHA[k]) for k in ("ZL", "IT")}
    for code, (filename, signature) in SOURCES.items():
        sources[code] = ((refs if code == "GC" else more)/filename, signature)
    for code, (path, signature) in sources.items():
        content = path.read_bytes()
        if sha256(content).hexdigest() != signature:
            raise ValueError(path.name)
        seen = Counter()
        for number, line in enumerate(content.decode("latin1").splitlines(), 1):
            m = re.match(r"<(f\w+\.\w+),(.{3})>\s*(.*)$", line)
            if not m or m[1] not in GAPS + MORE or m[2].startswith("!"):
                continue
            yield dict(source=code, file=path.name, line=number, locus=m[1], kind=m[2], raw=m[3])
            seen[m[1]] += 1
        for locus in GAPS + MORE:
            if not seen[locus]:
                yield dict(source=code, file=path.name, line="", locus=locus, kind="", raw="")


def run(out):
    rows, _ = corpus()
    matches = [row for row in rows if row["word"] in TARGETS]
    assert all(row["place"] == "initial" for row in matches if row["word"] == "ychor")
    assert Counter(row["word"] for row in matches)["ychor"] == 8
    lines = list(raw_lines())
    assert all(r["line"] for r in lines if r["source"] in ("IT", "ZL"))
    out.mkdir(parents=True, exist_ok=False)
    save(out/"passages.csv", lines)
    save(out/"occurrences.csv", matches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    run(parser.parse_args().out)
