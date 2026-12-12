"""Input hashes for the spacing controls, kept separate from protocol 01."""
from __future__ import annotations
from pathlib import Path
import re
import unicodedata
from corpus import digest

MORE={
    "218":"84ac8411841a4d8f5f4a49b6a2cd1f466917c6a5af72916d5e0b2b1ecb2f659c",
    "45334":"4cdd962f1910a49091b945eff4233798b8c13f74b011cee75a8cccc7467d3612",
    "98":"d54c2b80d40a40b982cd88852c6180bb944d95acdb028af3d0e01a1750681784",
    "17489":"a5de514ba7b9f2e1790e7e259c4e8b7a35ae1d29e4bf9a5f8767039c58b80503",
}


def get_words(folder,n):
    data=(Path(folder)/f"pg{n}.txt").read_bytes()
    if digest(data)!=MORE[n]:
        raise ValueError("Incorrect Gutenberg digest "+n)
    raw=data.decode("utf-8-sig")
    body=re.split(r"^\*\*\* (?:START|END).*?\*\*\*\s*$",raw,flags=re.M)
    if len(body)!=3:
        raise ValueError("Invalid Gutenberg delimiters")
    text="".join(c for c in unicodedata.normalize("NFKD",body[1].lower())
                 if not unicodedata.combining(c))
    return re.findall("[a-z]+",text)


def segments(folder):
    for n in MORE:
        w=get_words(folder,n)
        for start in ((1200,10500) if n=="218" else (22000,60000)):
            v=w[start:start+8800]
            if len(v)!=8800:
                raise ValueError("Too short")
            yield n,start,v
