"""Verify source fingerprints or explicitly download missing public inputs, without overwriting."""
from pathlib import Path
import argparse,json,subprocess,io,zipfile,time,re
from urllib.parse import urlparse
from corpus import ROOT,HOME,EXTERNAL,PREVIOUS,IVT,FNS,PINS,BOOKS,digest,dump
from extra_books import MORE
from clear import FIXED
from recipes import MEDIEVAL
from holdout import VPL
from panel import targets,CHECKS,G,R

BASE="de4f5e72ddb645c4b6a31a8dc12ba9d9d33261af"
CELSUS=("https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/"
        "669d3657637ee44fb0aed2c37dd0f95c2b062193/data/phi0836/phi002/phi0836.phi002.perseus-lat5.xml")
HOSTS={"raw.githubusercontent.com","www.voynich.nu","www.gutenberg.org","corpus.atliteg.org",
       "collections.library.yale.edu","ebible.org"}

def inputs():
    docs={}
    for l,v in targets().items():
        name="panel/"+l.split(":")[0]+"/"+v["name"]
        docs[name]=dict(url=v["url"],sha256=v["sha256"],recode=v["recode"])
    pg={k:PINS[f"pg{k}.txt"] for k in BOOKS}
    pg.update(MORE)
    pg["59047"]=FIXED["pg59047.txt"]
    for k,h in pg.items():
        docs[f"pg{k}.txt"]=dict(url=f"https://www.gutenberg.org/cache/epub/{k}/pg{k}.txt",sha256=h)
    for v in MEDIEVAL.values():
        docs[v["name"]]={k:y for k,y in v.items() if k!="name"}
    docs["celsus.xml"]=dict(url=CELSUS,sha256=FIXED["celsus.xml"])
    docs["GC2a-n.txt"]=dict(url="https://www.voynich.nu/data/GC2a-n.txt",sha256=PINS["GC2a-n.txt"])
    viewed=json.loads((HOME/"resultats/30-images/registre.json").read_text())
    for v in viewed["scans"].values():
        docs[v["id"]+".jpg"]=dict(url=v["url"],sha256=v["sha256"],source="Beinecke MS 408, "+v["label"])
    for code,(archive,payload) in VPL.items():
        docs[code+"_vpl.zip"]=dict(url=f"https://ebible.org/Scriptures/{code}_vpl.zip",sha256=archive,
                                 member=code+"_vpl.txt",member_sha256=payload)
    return docs

def archive():
    files={**CHECKS,IVT/"ZL3b-n.txt":PINS["ZL3b-n.txt"],IVT/"IT2a-n.txt":PINS["IT2a-n.txt"],
       PREVIOUS/"REGLAGES6_A.json":PINS["REGLAGES6_A.json"],PREVIOUS/"fabriquer4.py":PINS["fabriquer4.py"],
       ROOT/"voynich_phase6/data/timm_generated_text.txt":PINS["timm_generated_text.txt"],
       G/"modele_langue.py":"a1cd134b84bb2b148e23e3dbed3e5f534799d0cf13be913ae1026823e0e306e7",
       R/"repetition.py":"e6d84139011275d4bf8f1faf6eb46cf73e05134ebf8bdaa6fdba2f9a6c8c85f7",
       PREVIOUS/"BRUIT.json":"62464d5e1e4410a42a0b6d671ae3598b21b6344286b197302da996eef248c2ff",
       PREVIOUS/"batterie.py":"1b1b4812446092fa7e3f68347f23050065c6c180fbd2964dd0cf51f93ceaba72",
       PREVIOUS/"fabriquer.py":"fa24c39f664bfb509b1e95dc811e75a0ff24d790ba3db932c47da0666d63ea10",
       PREVIOUS/"fabriquer2.py":"ce783d08c1c29064c3ca3b09f05fd336ac46145a6e648cf6acfa6248725f8a1b",
       PREVIOUS/"fabriquer3.py":"98114cac6c12b276ec985f70f0192ad7fadbd21d2e9e6a7064bf0495a2ee234b",
       HOME.parent/"2026-12-26-debuts-de-ligne/debuts.py":"c6706a1d7af04e245c1e7173c5e0d20f2c5623786e19468d5f6452c98d105392",
       ROOT/"voynich_phase2/SOURCES_AND_LIMITS.json":"0f05b718f3dc656654a69e73821b525152e97fc8edb2d36ad2769aadd592c6ea",
       ROOT/"voynich_resources/yale/image_index.json":
          json.loads((HOME/"resultats/30-images/registre.json").read_text())["index_sha256"]}
    for path,h in files.items():
        if digest(path.read_bytes())!=h:
            raise ValueError("Repository file changed "+str(path))
    return {str(p.relative_to(ROOT)):h for p,h in files.items()}

def check(data,v):
    if "member" in v:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            rec=z.getinfo(v["member"])
            if rec.file_size>7000000 or digest(z.read(rec))!=v["member_sha256"]:
                raise ValueError("The actual text of this edition has changed")
        return "identical" if digest(data)==v["sha256"] else "member_only"
    if digest(data)!=v["sha256"]:
        raise ValueError("Source SHA-256 differs from the record, got "+digest(data))
    return "identical"

def retrieve(external,key,v,download):
    path=external/key
    if not path.is_relative_to(external) or ".." in Path(key).parts:
        raise ValueError(key)
    if not path.exists() and download:
        url=urlparse(v["url"])
        if url.scheme!="https" or url.netloc not in HOSTS:
            raise ValueError("Unexpected source URL")
        raw=subprocess.check_output(["curl","--fail","--show-error","--silent","--location",
                "--proto","=https","--proto-redir","=https","--max-time","90","--retry","1",v["url"]])
        if v.get("recode"):
            raw=raw.decode("latin-1").encode("utf8")
        check(raw,v)
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open("xb") as f:
            f.write(raw)
        time.sleep(.25)
    return check(path.read_bytes(),v)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--download",action="store_true",help="Download missing files only, no overwrite")
    p.add_argument("--manifest",type=Path,help="New manifest path only")
    a=p.parse_args()
    root=a.external.resolve()
    if root==ROOT or ROOT in root.parents:
        p.error("Keep reference texts outside the repository")
    m=dict(base=BASE,repo=archive(),external=inputs())
    errors=[]
    for key,v in sorted(m["external"].items()):
        try:
            status=retrieve(root,key,v,a.download)
            if status!="identical":
                print("Same VPL member, different ZIP packaging",key)
        except (OSError,ValueError,KeyError,subprocess.SubprocessError,zipfile.BadZipFile) as e:
            errors.append(key)
            print(key,str(e),flush=True)
    if errors:
        raise SystemExit(f"Missing or changed inputs: {len(errors)}")
    if a.manifest:
        if a.manifest.exists():
            raise FileExistsError(a.manifest)
        dump(a.manifest,m)
    elif json.loads((HOME/"SOURCES.json").read_text())!=m:
        raise SystemExit("Manifest mismatch")
    print("Verified",len(m["repo"]),"repository inputs and",len(m["external"]),"external inputs")

if __name__=="__main__":
    main()
