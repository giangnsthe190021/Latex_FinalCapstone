"""Query OpenAlex (title+abstract search) and print the top works by relevance."""
import json, sys, urllib.parse, urllib.request
q, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 15
flt = sys.argv[3] if len(sys.argv) > 3 else ""
url = "https://api.openalex.org/works?" + urllib.parse.urlencode({"search": q, "per-page": n, "select": "doi,title,publication_year,cited_by_count,type,primary_location", **({"filter": flt} if flt else {})})
with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lit-search-script"}), timeout=60) as r:
    d = json.load(r)
print(f"# {q!r} filter={flt!r}: {d['meta']['count']} hits")
for w in d["results"]:
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
    print(f"{w['publication_year']} | cit {w['cited_by_count']:>5} | {w['title'][:110]} | {src} | {w['doi']}")
