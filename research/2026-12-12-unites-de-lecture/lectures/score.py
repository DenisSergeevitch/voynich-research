"""Check masked judgements and evaluate the frozen trait rule, including abstentions."""
import argparse
import csv
from collections import Counter
from pathlib import Path
import json
from alignment import HERE, save, dump
from cards import order

CARD = HERE/"cartes"
KEY = "MS408-V1"


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def lookup(series, data):
    keys=order(series)
    assert [{k:str(v) for k,v in r.items()} for r in keys] == rows(CARD/(series+".csv"))
    by_id={r["code"]:r for r in data}
    if len(data)!=len(by_id) or set(by_id)!={r["code"] for r in keys}:
        raise ValueError("Expected all 34 distinct codes")
    result={}
    for key in keys:
        r=by_id[key["code"]]
        if not all(r.get(k) in {"0","1","?",""} for k in "FDMR") or type(r.get("G")) is not str:
            raise ValueError("Invalid answer")
        result[key["uid"]]=r
    return result


def coded(r,k):
    t=r[k].strip()
    if r["M"]=="1":
        return "?"
    if k=="D":
        return {"0":"o","1":"a"}.get(t,"?")
    if k=="G":
        return t if t in {"o","a"} else "?"
    raise ValueError(k)


def analyse(books):
    cases=order("V")
    stats=[]
    passed={}
    for series,data in books.items():
        ok=True
        for measure in ("D","G"):
            for group,ref,n,need in (("paired","a",8,7),("paired","o",8,7),("local","",6,5)):
                selected=[r for r in cases if r["group"]==group and r["transcription"].startswith(ref)]
                votes=[(r["transcription"][0],coded(data[r["uid"]],measure)) for r in selected]
                assert len(votes)==n
                agreed=sum(a==b for a,b in votes)
                missing=sum(b=="?" for a,b in votes)
                if measure=="D":
                    ok &= agreed>=need
                stats.append(dict(series=series,measure=measure,group=group,ref=ref,total=n,
                       same=agreed,opposed=n-agreed-missing,abstain=missing,
                       required=need if measure=="D" else ""))
        passed[series]=ok
    report=[]
    for k in cases:
        key=k["uid"]
        data=[b[key] for b in books.values()]
        ref=k["transcription"]
        if key=="f113v.47.w7":
            ref=ref.split(",")[1]
        detail=dict(code=k["code"],uid=key,group=k["group"],ref=ref[0],
                    order=" ".join(d["code"] for d in data))
        for tag in "FDMR":
            detail[tag]="".join(r[tag] or "-" for r in data)
        for tag in "DG":
            observed=[coded(r,tag) for r in data]
            detail["read_"+tag]="".join(observed)
            if tag=="D":
                detail["internal"]=observed[0] if (len(set(observed))==1 and all(passed.values())
                                    and all(d["R"]!="1" for d in data)) else "?"
        report.append(detail)
    return stats,report,passed


def run(out, submitted=None):
    if submitted:
        raw=json.loads(submitted.read_text(encoding="utf8"))
        if raw["study"]!=KEY:
            raise ValueError("Unknown series")
        books={"V":lookup("V",raw["answers"])}
    else:
        books={s:lookup(s,rows(CARD/("lecture-"+s+".csv"))) for s in "BD"}
    marks, report, passed=analyse(books)
    # Never export user notes or untrusted strings into a CSV.
    out.mkdir(parents=True,exist_ok=False)
    save(out/"calibration.csv",marks)
    save(out/"decisions.csv",report)
    dump(out/"summary.json",dict(passes=passed,
         probes=Counter(r["internal"] for r in report if r["group"]=="probe"),
         aim="graphic classification only", source="V" if submitted else "B and D, internal AI"))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--submitted",type=Path)
    a=p.parse_args()
    run(a.out,a.submitted)
