"""Fetch every arXiv record matching a query (export API, Atom), title and abstract kept.

usage: python arxiv_fetch.py "<search_query>" <out.json>
"""
import json, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

q, out = sys.argv[1], sys.argv[2]
NS = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/", "x": "http://arxiv.org/schemas/atom"}
records, start, total = [], 0, None
while True:
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"search_query": q, "start": start, "max_results": 200})
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lit-search-script"}), timeout=90) as r:
                root = ET.fromstring(r.read())
            break
        except Exception as e:
            err = e
            time.sleep(5 * (k + 1))
    else:
        raise err
    total = int(root.find("o:totalResults", NS).text)
    entries = root.findall("a:entry", NS)
    for e in entries:
        doi = e.find("x:doi", NS)
        records.append({
            "arxiv": e.find("a:id", NS).text.strip(), "doi": (doi.text.strip().lower() if doi is not None else ""),
            "title": " ".join(e.find("a:title", NS).text.split()), "year": int(e.find("a:published", NS).text[:4]),
            "venue": "arXiv", "abstract": " ".join(e.find("a:summary", NS).text.split()),
            "authors": [a.find("a:name", NS).text for a in e.findall("a:author", NS)][:6],
        })
    start += len(entries)
    if not entries or start >= total:
        break
    time.sleep(3)
json.dump({"source": "arXiv", "query": q, "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "count": total, "records": records}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(out, "count", total, "fetched", len(records))
