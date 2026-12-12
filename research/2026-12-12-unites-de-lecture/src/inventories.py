"""Supply an exact finite dictionary and the frozen series to independent solvers."""
from __future__ import annotations
from study import HOME,load_rows,read,fingerprint
from grid import SIGNS,LABELS
from lexicons import vocabulary

def series(root=HOME/"resultats"):
    seq=read(root/"23-suites/counts.json")
    wordlist=tuple(seq["old"]+seq["extension"])
    assert len(wordlist)==len(set(wordlist))==45 and wordlist[:16]==LABELS
    positions=load_rows(root/"19-seize-formes/positions.csv")
    count={w:sum(r["units"]==w for r in positions)for w in wordlist}
    spread={w:len({r["sheet"] for r in positions if r["units"]==w})for w in wordlist}
    assert all(count[w]>=5 and spread[w]>=2 for w in wordlist)
    return wordlist,count,spread

def large(root=HOME/"resultats"):
    d,_,_=vocabulary(root)
    pool=set().union(*(v for (method,lg),v in d.items()if lg=="union"))
    row=load_rows(root/"22-flexions/inventory.csv")[-1]
    if (row["language"],row["level"],int(row["forms"]),row["sha256"])!=("union","large",len(pool),fingerprint(sorted(pool))):
        raise ArithmeticError("lexicon changed")
    assert all(w.isascii()and w.isalpha() and w.islower()for w in pool)
    return pool

def export(path,words,queries):
    with open(path,"x",encoding="ascii")as f:
        print(SIGNS,len(queries),*queries,len(words),sep="\n",file=f)
        for s in sorted(words):print(s,file=f)
    return path

def prepare(tmp,root=HOME/"resultats"):
    return export(tmp/"lexicon.txt",large(root),series(root)[0])

if __name__=="__main__":
    import sys,pathlib
    print(prepare(pathlib.Path(sys.argv[1])))
