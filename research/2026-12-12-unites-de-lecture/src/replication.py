"""Repeat the image test on other faces and separate genuinely new bifolia."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
from itertools import chain
import argparse,hashlib
from study import HOME,REPO,EXTERNAL,EXTRA,read,dump,folder,load_rows,save,digest
from image_sources import INDEX,BOX,REF,inputs
from material import blocks
from placement import import_code,place,extract,DIGITS,GC,printable
from physical import inventory,loop_groups,loop_gate,oval_groups,compare,describe,LEVELS

BLOBS={
  "f103v": "482e46be08e4c81dbcd8df85f0414d13cdad3129",
  "f104v": "0c0df4116a92d26a2e96cb7781c0607b787c7d10",
  "f105v": "bfe22ece58a4dfd0ecf6efea1f84a9a3d388b5c3",
  "f107v": "893a5fa0af5d5f82d4c8acf375447ce4901ec32d",
  "f108v": "fc16a9d1bb0d07c0467a339f5f5a0db797dfe636",
  "f111r": "60ae718ae335fc3bec84764b684042663e49e099",
  "f111v": "8f69a00d55aa37068f5bf2fba209fa5506f9ec6e",
  "f112r": "184c1b3195d7a23d75e12ae314f8949379d91da1",
  "f112v": "2f0eb30dcca2c5b5d0e6c543b1a311d7f25c0900",
  "f113r": "f07f616c623f23dd360609adf2833b29d85d34d2",
  "f113v": "7ea271246c83631707cae583b21cb7859c7a84ef",
  "f114r": "7dee014eef40ca630a3a9176960b78b8bfd1ca4e",
  "f114v": "5d1479cc1da35ae91afec87a577a1dac23712b81",
  "f115r": "13106c3c15da3d8b86af5d9676d6ca96dbd299ef",
  "f115v": "c6a55096d258830d44ad967316158a0fb4479101",
  "f31v": "9824f98868f0488c64bc62279411a415f076384e",
  "f66r": "bf5c5b161eb1c14853cb781decdd783299c468c9",
  "f75v": "9aa029538265a6e9fe0b93506a5a9f4ef327af83",
  "f76v": "76598cb768c0a0f3f2af0bd96b64424134f1c861",
  "f78r": "6da90641555a5b51bfb27614eaa6df2765f0fa0a",
  "f79r": "1e5a3bf46f390c3fe8045eb3a578fba66dde7d10",
  "f79v": "f4fa1db042f40523718c772abfd76556c3af1da7",
  "f80r": "ee2c13730784a190f1835764f6c1c481950febe3",
  "f80v": "36b57e60f77448c069ad1fb78559b6fb2f765f41",
  "f82v": "7be8086d494e8be894a00a0c1df7c06e98bc821d",
  "f83r": "733c55f564ace597fdfe588bc68865b1d88b76ed",
  "f83v": "836ad03fe97a2d4c6e9254b8955acced430057c0",
  "f84v": "816dd9ea69b63a6835030d2ed66af07f8670fd59"
}

def universe():
    index=inputs()
    yale={"f"+s["label"]:s for s in read(INDEX) if "url" in s}
    maps=[{l.loc:l for l in chain(*blocks(k))} for k in ("ZL","IT","GC")]
    z,it,g=maps
    older={l.sheet for l in z.values() if l.page in index}
    assert len(older)==17
    seen=defaultdict(Counter)
    for loc,u in z.items():
        if u.page in index or u.page not in yale or u.group!="B" or loc not in it or loc not in g:continue
        r=it[loc];s=g[loc]
        if not len(u.words)==len(r.words)==len(s.words) or not u.breaks==r.breaks==s.breaks:continue
        for a,b,c in zip(u.words,r.words,s.words,strict=True):
            if not a or a!=b or not c:continue
            if DIGITS.fullmatch(printable(a,"ZL")) and (field:=GC.fullmatch(c)):
                seen[u.page][field[3]]+=1
    selected={k for k,v in seen.items() if v["C"] and v["cc"]}
    if selected!=set(BLOBS):raise ValueError("page selection changed")
    notes={};files={}
    for pg,b in BLOBS.items():
        name=pg+".json"
        j=(EXTRA/name).read_bytes().rstrip(b"\n")
        if hashlib.sha1(b"blob "+str(len(j)).encode()+b"\0"+j).hexdigest()!=b:
            raise ValueError("layout altered")
        ref=pg+".ref.jpg"
        v=yale[pg];native=v["url"].split("/")[-5]+".jpg"
        if digest((EXTRA/native).read_bytes())!=v["sha256"]:raise ValueError("scan changed")
        files[native]=dict(url=v["url"],sha256=v["sha256"])
        files[ref]=dict(url=REF+pg+".jpg",sha256=digest((EXTRA/ref).read_bytes()))
        files[name]=dict(url=BOX+pg+".js",sha256=digest(j),ignore_final_lf=True,blob=b)
        sh={l.sheet for l in z.values() if l.page==pg}
        assert len(sh)==1
        sheet=next(iter(sh))
        notes[pg]=dict(scan=native,reference=ref,layout=name,native_url=v["url"],sheet=sheet,
          width=v["width"],height=v["height"],native_sha256=v["sha256"],fresh=sheet not in older,
          new=True,pilot=False,eligible=dict(seen[pg]))
    return dict(files=files,notes=notes),maps

def placement(out):
    archive,maps=universe()
    if archive!=read(HOME/"REPLICATION.json"):raise ValueError("source drift")
    notes=archive["notes"]
    reg=import_code()
    stats={};slots=[];coverage=Counter()
    for pg,v in sorted(notes.items()):
        candidates,qa=place(pg,v,reg)
        stats[pg]=qa
        slots.extend(dict(**s,fresh=int(v["fresh"])) for s in extract(pg,candidates,maps,{},coverage))
    assert sum(q["boxes"] for q in stats.values())==11284
    print("placement",coverage,flush=True)
    out=folder(out);dump(out/"register.json",stats)
    save(out/"slots.csv",slots);dump(out/"counts.json",coverage)

def totals(d,pilot):
    levels=[];pairs=[]
    for name,records in d.items():
        for level in LEVELS:
            slot=[r for r in records if int(r["threshold"])==level]
            for match in ("eva","gc","length"):
                for stat in (("width","box") if match=="length" else ("gap","zero","width","box","path","light")):
                    key=dict(subset=name,threshold=level,phase="test",match=match,stat=stat)
                    p=compare(slot,match,stat)
                    pairs.extend({**key,**v}for v in p)
                    for hand in ("all","1","2","3","5"):
                        m=describe([u for u in p if hand=="all" or u["hand"]==hand])
                        levels.append(dict(**key,hand=hand,**m))
    return levels,pairs

def run(out,slots,root=HOME/"resultats"):
    pilot=inventory(root,True)
    test=[x for x in load_rows(slots/"slots.csv") if x["sample"]=="valid"]
    full=loop_groups(test)
    _,_,records,support=full
    fresh=[r for r in records if int(r["fresh"])]
    old=[r for r in records if not int(r["fresh"])]
    previous=[]
    for r in load_rows(root/"13-encre/positions.csv"):
        if r["phase"]=="test":
            r.update({k:int(r[k]) for k in ("valid","threshold","gap","zero","box","width")})
            r.update({k:float(r[k]) for k in ("path","light")})
            previous.append(r)
    data=dict(fresh=fresh,other_side=old,extension=records,pooled=previous+records)
    summaries,pairs=totals(data,pilot)
    verdict={k:loop_gate([r for r in summaries if r["subset"]==k]) for k in data}
    o,scores,initial=oval_groups(pilot+test)
    charts=[r for r in o if not int(r["pilot"])]
    # Corroborate the original pilot was identical.
    check=load_rows(root/"13-encre/training.csv")
    assert [{k:str(v) for k,v in r.items()}for r in initial]==check
    out=folder(out)
    dump(out/"gates.json",verdict)
    dump(out/"loops.json",summaries)
    save(out/"contrasts.csv",pairs);save(out/"quality.csv",support);save(out/"positions.csv",records)
    save(out/"ovals.csv",charts);save(out/"heldout.csv",scores)
    print(verdict,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write-manifest",action="store_true")
    p.add_argument("--loc",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    if a.write_manifest:dump(HOME/"REPLICATION.json",universe()[0])
    if a.loc and not a.loc.exists():placement(a.loc)
    if a.out:run(a.out,a.loc)
