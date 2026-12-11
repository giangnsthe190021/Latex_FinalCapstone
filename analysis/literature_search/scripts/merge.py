"""Merge source files of one search, remove duplicates by DOI then by normalised title, write the screening list.

usage: python merge.py <out_prefix> <source.json> [<source.json> ...]
Writes <out_prefix>_merged.json (records with an id S###, the sources that found them) and prints counts.
"""
import json, re, sys

out, files = sys.argv[1], sys.argv[2:]
norm = lambda t: re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()
merged, by_doi, by_title, per_source = [], {}, {}, {}
for f in files:
    d = json.load(open(f, encoding="utf-8"))
    src = d["source"]
    recs = d["records"]
    per_source[src] = per_source.get(src, 0) + len(recs)
    for r in recs:
        doi = (r.get("doi") or "").lower()
        t = norm(r.get("title"))
        hit = by_doi.get(doi) if doi else None
        if hit is None and t:
            hit = by_title.get(t)
        if hit is not None:
            if src not in hit["sources"]:
                hit["sources"].append(src)
            if not hit.get("abstract") and r.get("abstract"):
                hit["abstract"] = r["abstract"]
            if not hit.get("doi") and doi:
                hit["doi"] = doi
                by_doi[doi] = hit
            continue
        rec = {"title": r.get("title"), "year": r.get("year"), "venue": r.get("venue"), "doi": doi,
               "type": r.get("type"), "abstract": r.get("abstract") or "", "sources": [src]}
        merged.append(rec)
        if doi:
            by_doi[doi] = rec
        if t:
            by_title[t] = rec
for i, r in enumerate(merged, 1):
    r["id"] = f"{out.split('/')[-1]}{i:03d}"
json.dump({"per_source": per_source, "after_dedup": len(merged), "records": merged},
          open(out + "_merged.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("per source", per_source, "total", sum(per_source.values()), "after dedup", len(merged),
      "no abstract", sum(1 for r in merged if not r["abstract"]))
