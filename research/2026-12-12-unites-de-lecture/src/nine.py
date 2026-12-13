"""Independent nine-word proof. No search-length cap, empty signs forbidden."""
from __future__ import annotations

ANCHOR="qokCedy"
SEQUENCE=("qokCedy","Cedy","dCedy","qokCdy","qokedy","qokey","kCedy","okCey","Ceky")

def solutions(lex):
    # The full spelling in lex is q o k C e d y, with C the bar.
    for s in lex:
        n=len(s)
        for c in range(3,n-3):
            tail=s[c:]
            if tail not in lex:continue                  # C e d y
            for d in range(c+2,n-1):
                for y in range(d+1,n):
                    if s[d:y]+tail not in lex:continue   # d C e d y
                    for e in range(c+1,d):
                        if (s[:e]+s[d:] not in lex or     # q o k C d y
                            s[:c]+s[e:] not in lex or     # q o k e d y
                            s[:c]+s[e:d]+s[y:]not in lex):continue
                        for k in range(2,c):
                            if s[k:]not in lex:continue  # k C e d y
                            if s[c:d]+s[k:c]+s[y:]not in lex:continue # C e k y
                            for o in range(1,k):
                                if s[o:d]+s[y:] in lex: # o k C e y
                                    yield s[:o],s[o:k],s[k:c],s[c:e],s[e:d],s[d:y],s[y:]

def prove(lex):
    out=[]
    for sense in (0,1):
        words={w[::-1]for w in lex} if sense else lex
        keys=sorted(solutions(words))
        for vals in keys:
            assert len(vals)==7 and all(vals)
            table=dict(zip(ANCHOR,vals,strict=True))
            assert all("".join(table[z]for z in w)in words for w in SEQUENCE)
        out.append(dict(reverse=sense,n=len(keys),first=".".join(keys[0])if keys else ""))
    return out
