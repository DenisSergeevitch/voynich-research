"""Rebuild the study without access via the usual paths to any output from it."""
from __future__ import annotations
import argparse,os,subprocess,sys,shutil
from pathlib import Path
from study import HOME,OLD,REPO,PRIOR,EXTERNAL,EXTRA,digest,read,dump,folder
from reproduction import ARTIFACTS,manifest
from inputs import audit

PREREQS="""01-inventaire/split.json 11-contradictions/ZL+IT-test.csv 17-passages/passages.json
19-cles/snapshot.json 29-comparaison/comparison.csv 30-images/registre.json
31-bibliotheque/sources.csv 33-role-q/passages.json""".split()

def sources():
    files={REPO/key for key in read(HOME/"SOURCES.json")["repo"]}
    files.update(PRIOR/x for x in PREREQS)
    files.update(HOME/(name+".json") for name in
        "SOURCES IMAGES REPLICATION SOLITARY EXTENSION WITNESS FREQUENT PAGES_B ALIM BARS LATIN".split())
    refs=HOME/"references/allen-2026-11-22"
    files.update(refs/f for f in ("receipt.json","register.json.gz","traced.json.gz"))
    for root in (HOME,OLD):
        files.update(x for x in (root/"src").iterdir() if x.suffix in {".py",".cpp",".hpp"})
    return {str(p.relative_to(REPO)):digest(p.read_bytes())for p in sorted(files)}

def stage(out):
    audit()
    dest=folder(out/"voynich-research")
    home=dest/HOME.relative_to(REPO)
    files=sources()
    for name,h in files.items():
        q=dest/name
        q.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(REPO/name,q)
        if digest(q.read_bytes())!=h:raise ValueError(name)
    dump(out/"files.json",files)
    assert not (home/"resultats").exists()
    for base,key,name in ((EXTERNAL,"external","sources-voynich-2026-12-12"),(EXTRA,"additional","sources-unites-2026-12-12")):
        for f in read(HOME/"SOURCES.json")[key]:
            path=out/name/f
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(base/f,path)
    dump(out/"reference.json",{title:manifest(HOME/"resultats"/title)for title in ARTIFACTS})
    return home

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True,help="new directory outside the repository")
    p.add_argument("--jobs",type=int,choices=(1,2,3,4),default=2)
    p.add_argument("--prepare-only",action="store_true")
    a=p.parse_args()
    path=a.out.resolve()
    if path.is_relative_to(REPO):raise SystemExit("Use an output directory outside the repository")
    home=stage(folder(path))
    print("STAGED",home,flush=True)
    if a.prepare_only:return
    env={k:v for k,v in os.environ.items() if k not in
         {"VOYNICH_MORE","VOYNICH_REFS","PYTHONPATH","PYTHONHOME"}}
    env.update(PYTHONHASHSEED="0",OPENBLAS_NUM_THREADS="1",VECLIB_MAXIMUM_THREADS="1")
    subprocess.run([sys.executable,"-B","src/reproduction.py","--out",str(path/"run"),
              "--reference",str(path/"reference.json"),"--jobs",str(a.jobs)],cwd=home,check=True,env=env)

if __name__=="__main__":main()
