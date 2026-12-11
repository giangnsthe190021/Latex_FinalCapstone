"""Print each record with the sentences of its abstract that hold a term of the given concept (reading aid for screening).

usage: python kwic.py <merged.json> <start> <end> <regex>
"""
import json, re, sys

d = json.load(open(sys.argv[1], encoding="utf-8"))
a, b = int(sys.argv[2]), int(sys.argv[3])
G = re.compile(sys.argv[4], re.I)
for r in d["records"][a:b]:
    ab = r.get("abstract") or ""
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", ab) if G.search(s)]
    hit = " || ".join(s[:260] for s in sents[:3])
    flag = "" if ab else " [NO ABSTRACT]"
    print(f"{r['id']}|{r.get('type')}|{r.get('year')}|{(r.get('title') or '')[:140]}{flag}\n   >> {hit if hit else '(no concept term in abstract)'}")
