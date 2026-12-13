"""Run every experiment in an empty directory and byte-compare the products."""
from __future__ import annotations
import argparse,gc,importlib,sys,os,subprocess,platform,time
from pathlib import Path
from study import HOME,folder,dump,fingerprint,digest,read
from inputs import audit
ARTIFACTS="""01-releves 02-materiel 03-pilote 04-validation 05-decision 06-transfert
07-equations 08-imprimes 09-rangs 10-longueurs 11-restitution 12-localisation
13-encre 14-reperage 15-repetition 16-voisins 17-deux-lignes 18-cle-figee
19-seize-formes 20-isoles 21-confusions 22-flexions 23-suites 24-cas-decisifs
25-ecarts 26-ovale 27-frequents 28-familles 29-traces 30-depliant 31-reperes
32-sept 33-confirmation 34-certificat 35-effacements 36-concurrence 37-lacune
38-sienne 39-vocabulaire 40-extension 41-calage 42-traverses 43-residus 44-douze
45-cote 46-insertion 47-copie 48-cadres 49-lignes
50-predire 51-remplacements 52-limites 53-alphabet 54-plafond 55-echelle 56-controle
57-frequences 58-releve-externe 59-suites 60-regions 61-conflits 62-sans-ancre
63-deux-pages 64-sources 65-suite-continue 66-double 67-contours 68-initiales
69-stabilite 70-origines 71-exceptions 72-finale 73-courbe 74-bibliotheque
75-suite-latine 76-ouvert 77-deux-faces 78-exceptions 79-index 80-graphies 81-valeurs
82-segmentation 83-passages 84-voisinage 85-nuls 86-plafond 87-controle 88-echelle""".split()
CALLS="""witnesses material trials.batch decision.validate ~ book_trial.transfer line_match print_audit
line_rank crib_test transcribe placement physical replication.placement replication neighbors two_lines
closed grid solitary axes flexions sequences exhibits proofs oval_rule strong family trace7 fold
pages_b panel7 check_frequent certificate deletions competing lacuna siena
coverage survival shifts bars remainders twelve side single_e contexts decompose within_line
anticipate substitute null_limits twentysix diversity word_scale recount26
budgets external_map passages7 regions local_proof free_anchor joint provenance blocks108 repeated_block
contours first_oval oval_errors two_origins subalph without_y without_e library_expansion
library_stream more_letters panel_expansion wildcards contents_index word_support binary_choice
separation passage_expansion continuations census expanded26 cross_expansion expanded_scale""".split()
assert len(ARTIFACTS)==len(CALLS)
def manifest(src):
    return {str(p.relative_to(src)):digest(p.read_bytes())for p in sorted(src.rglob("*"))if p.is_file()}
def compare(d,title,reference=None):
    actual=manifest(d)
    expected=manifest(HOME/"resultats"/title) if reference is None else reference[title]
    if not expected:raise ValueError("Missing expected results for "+title)
    diff=sorted(k for k in set(actual)|set(expected)if actual.get(k)!=expected.get(k))
    return dict(label=title,actual=len(actual),expected=len(expected),hash=fingerprint(actual),
                 expected_hash=fingerprint(expected),different=diff)

def driver(path,jobs,start=1,stop=None,reference=None):
    if not __debug__:raise SystemExit("Never disable assertions")
    import cv2,numpy
    stop=stop or len(ARTIFACTS)
    if not 1<=start<=stop<=len(ARTIFACTS)or start==5:raise ValueError("Invalid stage range")
    sources=audit()
    root=path/"resultats"
    temp=path/"work"
    environment=dict(system=platform.system(),arch=platform.machine(),python=platform.python_version(),
         opencv=cv2.__version__,numpy=numpy.__version__,compiler=subprocess.check_output(
         [os.environ.get("CXX","c++"),"--version"],text=True).splitlines()[0],jobs=jobs)
    if start==1:
        folder(path);folder(root);folder(temp)
    for k in range(start-1):
        if compare(root/ARTIFACTS[k],ARTIFACTS[k],reference)["different"]:
            raise ValueError("Unverified input stage "+ARTIFACTS[k])
    data={j:root/t for j,t in enumerate(ARTIFACTS,1)}
    def scratch(j):return folder(temp/f"{j:02d}")
    def capture(j):
        c=compare(data[j],ARTIFACTS[j-1],reference)
        print("CHECK",j,c["actual"],len(c["different"]),c["different"][:8],flush=True)
        return c
    results=[]
    for stage in range(start,stop+1):
        j=stage;module=CALLS[j-1]
        if module!="~":
            print("REPLAY",ARTIFACTS[j-1],time.strftime("%H:%M:%S",time.gmtime()),flush=True)
            name,_,fun=module.partition(".")
            mod=importlib.import_module(name)
            run=getattr(mod,fun or "run")
            dest=data[j]
            if j in (1,2,9,14):run(dest)
            elif j==3:run(scratch(j),dest,"pilot",mod.PILOT,(),data[2],jobs)
            elif j==4:run(scratch(j),dest,data[5],data[2],jobs)
            elif j==6:run(scratch(j),dest,data[2],data[4],data[5])
            elif j==7:run(scratch(j),dest,data[1])
            elif j==8:run(scratch(j),dest,root)
            elif j==10:run(dest,data[2])
            elif j==11:run(dest,data[1])
            elif j==15:run(dest,data[14],root)
            elif j in (25,39,65,79):run(scratch(j),dest,root)
            elif j==26:run(scratch(j),dest,root,temp/"25")
            elif j in (27,33):
                from panel7 import read_pool
                run(dest,root,read_pool(temp/"25"/"lexicon.txt",root))
            elif j==34:run(temp/"25"/"lexicon.txt",dest,root)
            elif j in (28,32,35,36,37,38,40,43,44,52,53,54,56,57,60,61,62,63,66,71,72,73,74):
                run(scratch(j),dest,root,temp/"25"/"lexicon.txt")
            elif j in (75,76,77,78,80,81,83,85,86,87):run(scratch(j),dest,root,temp/"74")
            else:run(dest,root)
            gc.collect()
        results.append(capture(j))
    if start!=1:
        results=[compare(data[j],ARTIFACTS[j-1],reference)for j in range(1,start)]+results
    errors=[r["label"]for r in results if r["different"]]
    meta=dict(sources=sources,environment=environment,stages=results,
        references="digests" if reference is not None else "files",
        scripts={k:v for k,v in manifest(HOME/"src").items()if k.endswith((".py",".hpp",".cpp"))},
        files=sum(r["actual"]for r in results),changed=errors,through=stop)
    dump(path/f"replay-{start:02d}-{stop:02d}.json",meta)
    if errors:raise SystemExit("Discrepancies: "+str(errors))
    print("REPRODUCED",meta["files"],"files",flush=True)
    return meta
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--jobs",type=int,choices=(1,2,3,4),default=2)
    p.add_argument("--start",type=int,default=1)
    p.add_argument("--stop",type=int)
    p.add_argument("--reference",type=Path,help="Use previously recorded file hashes, no result files required")
    a=p.parse_args()
    driver(a.out.resolve(),a.jobs,a.start,a.stop,read(a.reference) if a.reference else None)
