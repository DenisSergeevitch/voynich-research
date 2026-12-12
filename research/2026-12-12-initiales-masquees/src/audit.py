"""Audit key claims directly from the output rows. Uses Python's standard library."""
from pathlib import Path
import csv,hashlib,json,math,statistics,itertools
from collections import Counter,defaultdict
HOME=Path(__file__).resolve().parents[1]
BASE=HOME/"resultats"

def rows(path):
    with (BASE/path).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))

def read(path):
    return json.loads((BASE/path).read_text(encoding="utf8"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def paired(task,tr,stage):
    f=rows(f"{stage}/{tr}/{task}-forecasts.csv")
    s=rows(f"{stage}/{tr}/{task}-scores.csv")
    assert len(f)==len(s) and len(f)>0
    for a,b in zip(f,s,strict=True):
        assert all(b[k]==v for k,v in a.items())
        if task=="Q":
            assert int(b["hit_base"])==(a["hat_base"]==b["q"])
            assert int(b["hit_end"])==(a["hat_end"]==b["q"])
        else:
            for k in [k for k in a if k.endswith("_hat")]:
                assert int(b[k[:-4]+"_hit"])==(a[k]==b["y"])
    return s

def points():
    plan=read("01-inventaire/split.json")
    a,b=map(set,[plan["fit"],plan["test"]])
    assert len(a)==26 and len(b)==22 and not a&b
    assert set(plan["folio_to_sheet"].values())==a|b
    for tr in ("ZL","IT","GC"):
        s=paired("P1",tr,"03-manuscrit")
        assert all(r["sheet"] in b and plan["folio_to_sheet"][r["folio"]]==r["sheet"] for r in s)
        for role in "LP":
            part=[r for r in s if r["role"]==role]
            info=read("03-manuscrit/summary.json")[tr]["P1_"+role]
            assert len(part)==info["n"]
            for mode in ("pos","len","full"):
                assert sum(r[mode+"_hat"]==r["y"] for r in part)==info["hits"][mode]
            gap=sum(float(r["len_bits"])-float(r["full_bits"]) for r in part)
            assert math.isclose(gap/len(part),info["bits_gain"])
            if tr=="ZL" and role=="L":
                assert [sum(r[k+"_hat"]==r["y"] for r in part) for k in ("pos","len","full")]==[266,361,570]
                assert sum((r["full_hat"]==r["y"])-(r["len_hat"]==r["y"]) for r in part if r["y"]=="q")==103
                assert len(part)==1193
            if tr=="ZL" and role=="P":
                changed=[r["locus"] for r in part if r["len_hit"]!=r["full_hit"]]
                assert changed==["f23r.6","f23v.6"]
        q=paired("Q",tr,"08-q")
        direct=[r for r in q if r["kind"]=="direct"]
        n0,n1=[sum(r["hat_"+k]==r["q"] for r in direct) for k in ("base","end")]
        assert (len(direct),n0,n1)==dict(ZL=(3236,2124,2276),IT=(3923,2597,2754),GC=(3338,2211,2333))[tr]
        if tr=="ZL":
            for kind,n,delta in [("drawing",62,-14),("turn",321,-23)]:
                u=[r for r in q if r["kind"]==kind]
                assert len(u)==n and sum(int(r["hit_end"])-int(r["hit_base"]) for r in u)==delta
        if tr!="GC":
            ctx=paired("P2",tr,"03-manuscrit")
            for role in "LP":
                z=[r for r in ctx if r["role"]==role and r["designated"]=="1"]
                info=read("03-manuscrit/summary.json")[tr]["P2_"+role]
                assert len(z)==info["n"]
                delta=statistics.mean(float(r["keep_bits"])-float(r["strip_bits"]) for r in z)
                assert math.isclose(delta,info["bits_gain"]) and delta<0
    print("Point predictions, true classes, contexts, breaks and block membership agree.")

def reading():
    cases=rows("20-criteres/verdicts.csv")
    decoys=[r for r in cases if r["kind"] not in ("one","two") or r["lang"]!=r["source"]]
    assert len(cases)==104 and len(decoys)==72 and all(r["decision"]=="abstain" for r in decoys)
    expected=[("20-criteres","19-cles",95696,96044),("23-recettes","23-recettes",95527,96120),
              ("32-formules","32-formules",95998,96080)]
    for cases,detail,h,n in expected:
        rows_all=rows(cases+"/verdicts.csv")
        acc=[]
        for v in rows_all:
            if v.get("decision")=="abstain":
                continue
            assert v["kind"]==v["decision"] and v["kind"] in ("one","two")
            d=read(f'{detail}/key_records/{v["id"]}.json')["result"][v["kind"]]["accuracy"]
            acc.append(d)
        assert len(acc)==32 and sum(r["correct"] for r in acc)==h and sum(r["letters"] for r in acc)==n
    real=rows("21-lecture/verdicts.csv")
    assert len(real)==8 and all(v["decision"]=="abstain" for v in real)
    for r in real:
        e=read(f'21-lecture/key_records/{r["id"]}.json')
        ds=e["inputs"]
        assert len(ds["test_loci"])==dict(A=325,B=323)[r["group"]]
        assert not set(ds["fit_loci"])&set(ds["test_loci"])
        for method in ("one","two"):
            x=e["result"][method]
            assert x["score"]["bits"]>3.5 and x["order_gain"]<4
    marker=rows("33-role-q/verdicts.csv")
    assert len(marker)==56 and sum(r["decision"]==r["kind"] for r in marker)==28
    assert all(v["decision"]=="abstain" for v in marker if v["kind"] in ("copy","mix","alt"))
    assert sum(v["reason"]=="identical" for v in marker)==5
    assert sum(v["reason"]=="different readings" for v in marker)==4
    assert [k for k,v in read("33-role-q/gates.json").items() if v["allowed"]]==["latin-A"]
    z=read("34-q-transfert/runs/latin-A.json")
    assert z["decision"]=="abstain" and z["groups_test"]["qo"]==201
    assert z["groups_test"]["carrier_lines"]==138
    assert z["test"]["hash"]==read("21-lecture/key_records/latin-A-ZL.json")["inputs"]["test"]["hash"]
    assert all(x["score"]["bits"]>3.5 and x["order_gain"]<4 for x in z["metrics"].values())
    print("Calibration counts, held-out letters, negative controls and manuscript abstentions agree.")

def panel():
    v=rows("25-verification/confirmed.csv")
    w=rows("25-verification/witnesses.csv")
    added=rows("31-bibliotheque/comparison.csv")
    bykey={(r["page"],r["state"]):r for r in added if r["k"]=="50" and r["chars"]=="0"}
    assert len(w)==918 and len(bykey)==len(v)==36 and len(added)==144
    assert sum(int(q["lines"])for q in v if q["state"]=="0")==857
    for r in v:
        q=bykey[r["page"],r["state"]]
        assert q["width"]==r["width"] and q["guaranteed"]==r["guaranteed"]
        vals=[int(z["maximum"]) for z in w if z["letters"]==r["width"]]
        assert len(vals)==51 and max(vals)==int(r["max_reference"])==int(q["original"])
        assert int(r["exceptions"])==max(0,math.ceil((int(r["guaranteed"])-max(vals))/2))
    sw=rows("31-bibliotheque/windows.csv")
    for r in added:
        a=[q for q in sw if q["width"]==r["width"] and q["k"]==r["k"]]
        top=max(int(r["original"]),max(int(q["peak"]) for q in a))
        assert int(r["new_peak"])==top
        assert int(r["new_bound"])==max(0,math.ceil((int(r["guaranteed"])-top)/2))
    def totals(ch,state,k):
        subset=[r for r in added if (r["chars"],r["state"],r["k"])==(ch,state,k)]
        assert len(subset)==18
        return tuple(sum(int(r[c])>0 for r in subset) for c in ("prior_bound","new_bound"))
    assert totals("0","0","50")==(18,0) and totals("0","0","20")==(14,3)
    assert totals("1","0","20")==(18,18)
    checks=rows("31-bibliotheque/selected.csv")
    books=rows("31-bibliotheque/sources.csv")
    assert len(checks)==144 and len(books)==190 and len({v["locus"] for v in checks})==18
    for r in checks:
        assert int(r["opportunities"])==sum(max(0,int(q["n"])-int(r["width"])+1) for q in books)
        assert int(r["hits"])==0
    assert sum(int(v["opportunities"]) for v in checks)==2887357200
    print("Panel sizes, maxima, bounds, choices of loci and enumerated offsets agree.")

def unclear():
    before=rows("26-previsions/proposals.csv")
    locked=rows("27-previsions/proposals.csv")
    compared=rows("29-comparaison/comparison.csv")
    assert len(before)==len(locked)==len(compared)==527
    for v,w,q in zip(before,locked,compared,strict=True):
        assert all(v[k]==w[k] for k in v if not k.endswith("_score"))
        assert all(w[k]==q[k] for k in w)
        assert int(w["propose"])==(float(w["model_score"])>=.85)
        assert w["rendered"]==w["prefix"]+w["model"]+w["suffix"]
    eligible=[v for v in compared if v["status"]=="aligned"]
    high=[v for v in eligible if v["propose"]=="1"]
    assert len(eligible)==401 and len(high)==99 and sum(q["propose"]=="1"for q in compared)==126
    assert sum(q["rendered"]==q["IT_word"] for q in high)==50
    assert sum(q["rendered"]==q["IT_word"] for q in eligible)==143
    assert sum(q["choice"]==q["IT_value"] for q in eligible if q["blank"]=="0")==211
    assert sum(q["model"]==q["IT_value"] for q in eligible if q["blank"]=="0")==138
    artificial=rows("27-previsions/one_per_group.csv")
    yes=[r for r in artificial if int(r["propose"])]
    assert (len(artificial),len(yes),sum(v["model"]==v["actual"] for v in yes))==(11094,2908,2737)
    reg=read("30-images/registre.json")
    assert len(reg["items"])==19 and len(reg["scans"])==15
    assert len({v["code"] for v in reg["items"] if "code" in v})==16
    print("Masked and uncertain targets, alignment denominators, proposals and inspected locations agree.")

def replayed():
    reports=[json.loads((HOME/name).read_text()) for name in ["replay.json","replay-complement.json","replay-q.json"]]
    assert all(d["identical"] for d in reports)
    allsteps=[r for d in reports for r in d["steps"]]
    assert len(allsteps)==34 and sum(v["files"] for v in allsteps)==522
    assert [v["name"] for v in allsteps]==sorted(p.name for p in BASE.iterdir() if p.is_dir())
    for v in allsteps:
        assert not v["changed"]
        assert v["files"]==sum(a.is_file() for a in (BASE/v["name"]).rglob("*"))
    isolated=json.loads((HOME/"verification-isolee.json").read_text(encoding="utf8"))
    assert isolated["identical"] and isolated["files"]==522 and isolated["steps"]==allsteps
    print("34 reference folders, 522 replayed files. The separate restricted-input replay agrees.")

if __name__=="__main__":
    if not __debug__: raise RuntimeError("Run without -O")
    points()
    reading()
    panel()
    unclear()
    replayed()
