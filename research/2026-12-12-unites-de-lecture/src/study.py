"""Common paths, immutable additions and conservative UTF-8 output."""
from __future__ import annotations
import csv,hashlib,json,os,sys,subprocess
from pathlib import Path

HOME=Path(__file__).resolve().parents[1]
REPO=HOME.parents[1]
OLD=HOME.parent/"2026-12-12-initiales-masquees"
PRIOR=OLD/"resultats"
BASE="51cf69b7fd611487ced00f781998b89057142e44"
EXTERNAL=Path(os.environ.get("VOYNICH_REFS",REPO.parent/"sources-voynich-2026-12-12")).resolve()
EXTRA=Path(os.environ.get("VOYNICH_MORE",REPO.parent/"sources-unites-2026-12-12")).resolve()
sys.path.insert(0,str(OLD/"src"))

DATA={
    "transcr.html":("https://www.voynich.nu/transcr.html","57f8aaf6b1cdd6a292361b3a94e723f8fb14f0960b2cb349acee142fbadb19a5"),
    "CD2a-n.txt":("https://www.voynich.nu/data/CD2a-n.txt","edc18e6de699c50d575925d4f469685ccbbe22c9755b9b8a3b002f83253cbde5"),
    "FG2a-n.txt":("https://www.voynich.nu/data/FG2a-n.txt","a1460a05ff610a406e62b4095a8f8e88c04653c1ef4aa5ad6428ddb1ac01fe06"),
    "FSG.txt":("https://www.voynich.nu/hist/reeds/FSG.txt","657186f63f55be64b49f1b0dbd8429c24ca5d2b6a0bfa1720792cea938e75676"),
    "voynich_orig.txt":("https://www.voynich.nu/hist/rand/voynich_orig.txt","5c9608ac55cc75c92711b717814637bfe9c4dafd6104962f7f56886f99dd9490"),
    "historia.html":("https://www.thelatinlibrary.com/abelard/historia.html","68dc077bf2ff9994d5019c01aac9f29c06a6a21607336182dd383719d2a0405e"),
    "pg47565.txt":("https://www.gutenberg.org/cache/epub/47565/pg47565.txt","f19da3456f317315f4554177ff3cfea45838aceb40c39b0bac5b043625bb39cf")
}

def digest(b):
    return hashlib.sha256(b).hexdigest()

def fingerprint(x):
    return digest(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(",",":"),
                             allow_nan=False).encode())

def extra(name,encoding="utf8"):
    raw=(EXTRA/name).read_bytes()
    if digest(raw)!=DATA[name][1]:
        raise ValueError("Different version of "+name)
    return raw.decode(encoding)

def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))

def load_rows(path):
    with Path(path).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))

def dump(path,x):
    with Path(path).open("x",encoding="utf8") as f:
        json.dump(x,f,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)
        f.write("\n")

def save(path,rows,columns=None):
    data=list(rows)
    with Path(path).open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=columns or list(data[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(data)

def folder(path):
    path=Path(path)
    path.mkdir(exist_ok=False,parents=True)
    return path

def compile_cpp(src,dest,options=("-O3","-fno-fast-math")):
    exe=Path(dest)/src
    if exe.exists():
        raise FileExistsError(exe)
    subprocess.run([os.environ.get("CXX","c++"),"-std=c++17",*options,
                    "-Wall","-Wextra","-Wpedantic",str(HOME/"src"/(src+".cpp")),"-o",str(exe)],check=True)
    return exe
