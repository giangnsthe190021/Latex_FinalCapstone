"""Print the Crossref record (authors, title, venue, volume, issue, pages, year) of each DOI."""
import json, sys, urllib.request
for doi in sys.argv[1:]:
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.crossref.org/works/" + doi, headers={"User-Agent": "lit-search-script"}), timeout=60) as r:
            m = json.load(r)["message"]
        au = "; ".join(f"{a.get('given','')} {a.get('family','')}".strip() for a in m.get("author", []))
        yr = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
        print(f"{doi}\n  {au}\n  {m['title'][0]}\n  {m.get('container-title',[''])[0]} | vol {m.get('volume')} | no {m.get('issue')} | pp {m.get('page')} | art {m.get('article-number')} | {yr}\n")
    except Exception as e:
        print(doi, "ERROR", e, "\n")
