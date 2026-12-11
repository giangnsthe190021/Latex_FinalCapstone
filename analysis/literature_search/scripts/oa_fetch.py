"""Fetch every OpenAlex work matching a filter, with the abstract rebuilt from the inverted index.

usage: python oa_fetch.py "<filter>" <out.json>
Writes {"source", "filter", "run_at", "count", "records": [...]} (UTF-8).
"""
import json, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

flt, out = sys.argv[1], sys.argv[2]
SEL = "id,doi,title,publication_year,type,primary_location,abstract_inverted_index,authorships,language"


def get(url):
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lit-search-script"}), timeout=90) as r:
                return json.load(r)
        except Exception as e:  # rate limits: back off and retry
            err = e
            time.sleep(3 * (k + 1))
    raise err


def abstract(inv):
    if not inv:
        return ""
    pos = {}
    for word, idx in inv.items():
        for i in idx:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


records, page, count = [], 1, None
while True:
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"filter": flt, "per-page": 200, "page": page, "select": SEL})
    d = get(url)
    count = d["meta"]["count"]
    for w in d["results"]:
        src = (w.get("primary_location") or {}).get("source") or {}
        records.append({
            "openalex": w["id"], "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower(),
            "title": w.get("title") or "", "year": w.get("publication_year"), "type": w.get("type"),
            "venue": src.get("display_name") or "", "publisher": src.get("host_organization_name") or "",
            "authors": [a["author"]["display_name"] for a in (w.get("authorships") or [])][:6],
            "language": w.get("language"), "abstract": abstract(w.get("abstract_inverted_index")),
        })
    if len(d["results"]) < 200 or page * 200 >= count:
        break
    page += 1
    time.sleep(1)
json.dump({"source": "OpenAlex", "filter": flt, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "count": count, "records": records}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(out, "count", count, "fetched", len(records), "no abstract", sum(1 for r in records if not r["abstract"]))
