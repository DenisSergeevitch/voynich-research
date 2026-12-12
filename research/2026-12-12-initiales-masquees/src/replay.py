"""Rerun the study in a clean directory and compare every file with its reference."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import platform
import numpy
from corpus import EXTERNAL,HOME

# Historical versions reproduce two intentionally retained, superseded steps.
# Only a byte-identical source is executed. No checkout or mutation of src.
FIXES={
    26:("uncertain",
        "            available=a-self.per[held][key]\n            return available if available.any() else None",
        "            return a-self.per[held][key]",
        "43384cb3e79d262f0b57f4b487c1a674e38cb0ecb4dc5006f4eb7e4ff3ba6f99"),
    28:("variants",
        """        # The contested ZL field is missing by design. A complete PAIR would reject all cases.
        left=(j>0 and j not in l.breaks and target.pair(i-1) and l.words[j-1]==target.words[i-1])
        right=(j+1<len(l.words) and j+1 not in l.breaks and target.pair(i) and l.words[j+1]==target.words[i+1])""",
        """        left=j>0 and l.pair(j-1) and target.pair(i-1) and l.words[j-1]==target.words[i-1]
        right=j+1<len(l.words) and l.pair(j) and target.pair(i) and l.words[j+1]==target.words[i+1]""",
        "a1059705d855ea71c1f2ea18a12983a1058bb82434030c6b0d2641ad0e548162")}
STEPS="""corpus calibration manuscript simulate diagnose qdata qcal qrun qrun spacecal
conflicts spacing spacing repeats squares constraints hidden key_controls key_controls transfer
transfer limits recipes robust recount uncertain uncertain variants variants
plates holdout formula marker marker""".split()
PARAM={9:"--simulate",13:"--simulate",18:"--mode pilot",19:"--mode final",
       20:"--base @19",21:"--base @19 --gates @20",23:"--base @19",
       24:"--previous @22",25:"--base @24",28:"--initial @26 --locked @27",29:"--initial @26 --locked @27",
       32:"--base @19",33:"--base @19",34:"--base @19 --gate @33"}
REF=HOME/"resultats"

def files(folder):
    return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}

def history(n,folder):
    name,updated,initial,digest=FIXES[n]
    code=(HOME/"src"/(name+".py")).read_text(encoding="utf8")
    if code.count(updated)!=1:
        raise ValueError(name+" no longer matches its historical baseline")
    data=code.replace(updated,initial).encode("utf8")
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError("Historical hash mismatch")
    script=folder/(name+"_historical.py")
    script.write_bytes(data)
    return script

def replay(root,external,start,end):
    dest={n:next(REF.glob(f"{n:02d}-*")).name for n in range(1,len(STEPS)+1)}
    info=dict(python=platform.python_version(),numpy=numpy.__version__,machine=platform.machine(),
              compiler=subprocess.check_output([os.environ.get("CXX","c++"),"--version"],text=True).splitlines()[0],
              hash_seed=0,steps=[])
    env=dict(os.environ,PYTHONHASHSEED="0",PYTHONDONTWRITEBYTECODE="1",PYTHONPATH=str(HOME/"src"))
    for n in range(start,end+1):
        name=STEPS[n-1]
        script=history(n,root) if n in FIXES else HOME/"src"/(name+".py")
        params=[str(root/dest[int(item[1:])]) if item.startswith("@") else item
                for item in PARAM.get(n,"").split()]
        if n==31:
            params+=["--base",str(root)]
        if n!=7:
            params.extend(["--external",str(external)])
        out=root/dest[n]
        if out.exists():
            raise FileExistsError(out)
        t=time.monotonic()
        with (root/f"{n:02d}.log").open("x") as log:
            proc=subprocess.run([sys.executable,"-B",str(script),"--out",str(out)]+params,
                                cwd=HOME,env=env,stdout=log,stderr=subprocess.STDOUT)
        if proc.returncode:
            print((root/f"{n:02d}.log").read_text()[-2400:],flush=True)
            proc.check_returncode()
        old,new=files(REF/dest[n]),files(out)
        differences={p:[old.get(p),new.get(p)] for p in sorted(set(old)|set(new)) if old.get(p)!=new.get(p)}
        info["steps"].append(dict(name=dest[n],files=len(old),changed=differences,
                              script_sha256=hashlib.sha256(script.read_bytes()).hexdigest()))
        print(f"{dest[n]}  {time.monotonic()-t:.1f}s  {len(old)} files  {len(differences)} differences",
              list(differences)[:4],flush=True)
    info["identical"]=all(not s["changed"] for s in info["steps"])
    info["files"]=sum(s["files"] for s in info["steps"])
    return info

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--external",type=Path,default=EXTERNAL)
    p.add_argument("--work",type=Path,help="New or partially populated work folder, distinct from the reference outputs")
    p.add_argument("--start",type=int,default=1)
    p.add_argument("--end",type=int,default=len(STEPS))
    p.add_argument("--report",type=Path,help="Write a new machine-readable comparison")
    a=p.parse_args()
    if not 1<=a.start<=a.end<=len(STEPS):
        p.error("invalid step range")
    if a.report and a.report.exists():
        p.error("Report exists")
    if a.work:
        w=a.work.resolve()
        if w==HOME or HOME in w.parents:
            p.error("Work outside the reference project")
        w.mkdir(exist_ok=True,parents=True)
        info=replay(w,a.external.resolve(),a.start,a.end)
    else:
        with tempfile.TemporaryDirectory(prefix="verify-voynich-") as folder:
            info=replay(Path(folder),a.external.resolve(),a.start,a.end)
    if a.report:
        with a.report.open("x",encoding="utf8") as f:
            json.dump(info,f,indent=2,sort_keys=True)
            f.write("\n")
    print("Files",info["files"],"byte-identical",info["identical"])
    return 0 if info["identical"] else 1

if __name__=="__main__":
    sys.exit(main())
