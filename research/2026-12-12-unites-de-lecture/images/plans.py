"""Freeze paired, page-controlled study sets before any class prediction."""
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import argparse,json
from labels import HERE,ROOT,parse,FAM,family,eligible,marker,dump,save

BEFORE=HERE.parents[1]/"2026-11-18-racines-fourchues"
PROVENANCE={
    "images/CLE.json":"e94e7fb5f2d7f89db4b7bc5b4c63cf326f6fd7c133f9a0010aed7dd6607cca47",
    "RESULTATS.json":"4f7507a41e902252d7a916f7454b5ecb50d683e595f6dbbb5acecfdc8eea9f7b",
    "images/PROVENANCE.json":"798c13e837154a3b33816cc15f6285f411469178162bc26a4ee6694aa1e9eeae"}
def load(name):
    data=(BEFORE/name).read_bytes()
    if name in PROVENANCE:assert sha256(data).hexdigest()==PROVENANCE[name]
    return json.loads(data)
def by_locus():
    return {x["locus"]:x for x in eligible(family(kinds=(*FAM,"L0","La")),"joined")}
def physical(loc,kind,y,x,unit=""):
    return dict(locus=loc,kind=kind,first=int(y),page=x["page"],sheet=x["bifolio"],hand=x["hand"],
          section=x["section"],word=x["word"],n=len(marker(x["word"],"group")),unit=unit)
def check_panels():
    key=load("images/CLE.json");source=load("images/PROVENANCE.json")
    marks=json.loads((HERE/"releve-masque.json").read_text())
    assert set(key)==set(marks)==set(source)
    visual={};meta={};prior=[(load("votes/A-"+str(q)+".json")|load("votes/B-"+str(q)+".json")) for q in (1,2)]
    manifest=json.loads((ROOT/"voynich_resources/yale/image_index.json").read_text())
    native={f["url"]:f["sha256"] for f in manifest}
    for label,pos in key.items():
        p=source[label];rows=pos["rangs"]
        assert native[p["url"]]==p["sha256_original"]
        assert sha256((BEFORE/"images"/label[0]/(label+".jpg")).read_bytes()).hexdigest()==p["sha256_carte"]
        assert [len(t) for t in rows]==[len(v[0]) for v in marks[label]]
        local=Counter()
        for rank,frags in enumerate(rows):
            for j,number in enumerate(frags):
                q=marks[label][rank][0][j]
                assert q in "BRFX" and number not in visual
                local[q]+=1
                visual[number]=dict(code=label,page=pos["page"],row=rank+1,slot=j+1,visible=q,oid=p["oid"],
                         previous="".join(v[label][rank][j] for v in prior))
        meta[label]=dict(page=pos["page"],counts=dict(local),oid=p["oid"],checked_sha=p["sha256_carte"])
    assert len(visual)==135
    return visual,meta

def plans():
    z,pages=parse("ZL")
    data=by_locus()
    results=defaultdict(list)
    for l,x in data.items():
        k=x["kind"]
        if k in ("Lc","Lf") and x["section"]=="P":
            results["plant_vessel"].append(physical(l,k,k=="Lf",x))
        if k in ("Lt","Ln") and x["section"]=="B":
            results["figure_device"].append(physical(l,k,k=="Ln",x))
        if k in ("L0","La","Ls") and x["section"] in ("A","C"):
            results["star_other"].append(physical(l,k,k=="Ls",x))
    visual,meta=check_panels();lines=[]
    for old in load("RESULTATS.json")["fragments"]:
        g=old["fragment"];v=visual[g]
        assert v["page"]==old["page"] and v["row"]==old["rang"] and list(v["previous"])==old["votes"]
        memo=old["attache"];locs=old["loci"]
        loc=locs[0] if len(locs)==1 else ""
        good=loc in data and data[loc]["kind"]=="Lf"
        x=data[loc] if good else None
        reason=("unattached" if memo=="non_attribuee" else "multiple loci" if len(locs)!=1 else
             "word unavailable" if not good else "contested" if memo!="ordre_documente" else "strict")
        e=pages[v["page"]]
        line=dict(fragment=g,**v,physical=e["Q"]+e["B"],loci=" ".join(locs),attachment=memo,
            eligible=reason,word=x["word"] if good else "")
        lines.append(line)
        if reason not in ("strict","contested"):continue
        matches={"base_leaf":v["visible"] in "BR" if v["visible"]!="X" else None,
          "bare_leaf":v["visible"]=="R" if v["visible"] in "RF" else None,
          "fork_other":v["previous"]=="YY" if v["previous"] in ("SS","MM","YY")else None}
        for label,y in matches.items():
            if y is None:continue
            rec=physical(loc,x["kind"],y,x,g)
            if reason=="strict":results[label].append(rec)
            results[label+"_incl_discussed"].append(rec)
    return results,lines,meta
def inventory(out):
    data,lines,meta=plans();plansinfo={}
    for k,seq in data.items():
        assert len({x["locus"] for x in seq})==len(seq)
        rows=sorted(seq,key=lambda r:r["locus"])
        groups=defaultdict(Counter)
        for w in rows:groups[w["page"]][w["first"]]+=1
        mixed={p for p,r in groups.items() if r[1] and r[0]}
        good=[r for r in rows if r["page"] in mixed]
        counts=Counter(r["first"]for r in rows);sheets=sorted({w["sheet"] for w in good})
        assert len({w["hand"] for w in good})<=1
        plansinfo[k]=dict(first=counts[1],second=counts[0],eligible_mixed=len(good),
           by_page={p:[q[1],q[0]]for p,q in groups.items()},mixed=sorted(mixed),
           pages=len(groups),sheets=sheets,testable=len(sheets)>=2,records=good)
    out.mkdir(parents=True)
    save(out/"botanical.csv",lines)
    save(out/"classes.csv",[dict(plan=k,**x) for k,seq in data.items() for x in seq])
    dump(out/"plans.json",plansinfo)
    dump(out/"coverage.json",dict(visual_counts=Counter(r["visible"] for r in lines),
        strict_counts=Counter(r["visible"] for r in lines if r["eligible"]=="strict"),
        exclusions=Counter(r["eligible"] for r in lines),provenance=PROVENANCE,panels=meta))
    for k,r in plansinfo.items():print(k,r["first"],r["second"],r["eligible_mixed"],r["sheets"],r["mixed"])
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    inventory(p.parse_args().out)
