# Scripts of the literature search

Run from `analysis/literature_search` (the scripts read and write the files of that folder). Python 3, standard library only.
Order as run on 2026-12-10 and 2026-12-11; `protocol.md` logs every change, `flow_counts.md` gives the counts.

| Script | What it does |
|---|---|
| `oa_fetch.py` | fetches every OpenAlex work matching a filter (the strings of A and B, `cites:` for C), saves `*_openalex.json` |
| `arxiv_fetch.py` | arXiv API search (broad query, protocol change 1), saves `*_arxiv_*.json` |
| `merge.py` | merges the sources of one search, removes duplicates by DOI then normalised title, writes `*_merged.json` |
| `fill_abstracts.py`, `fill_abstracts2.py` | look up missing abstracts by DOI (Semantic Scholar, Crossref, Springer pages), write `A_abstracts_filled.json` |
| `cr.py`, `oa.py` | print a Crossref record or an OpenAlex result list (checks of single records) |
| `kwic.py` | prints the abstract sentences that hold the terms of a concept (reading aid for screening) |
| `ieee_ris2json.py` | converts the six IEEE Xplore RIS exports (`ieee_ris/`) into `A_ieee.json` |
| `ieee_merge.py` | adds the IEEE Xplore records to `A_merged.json` without renumbering (new ids A359-A824) |
| `ieee_buckets.py` | sorts the new IEEE records by the criteria their title and abstract can show (protocol change 12) |
| `ieee_screen.py` | title and abstract decisions of the new IEEE records, writes `A_screen_ta_ieee.json` |
| `a_extract.py` | full-text stage and extraction of search A, writes `A_extraction.csv` and prints the counts |
| `bc_extract.py` | the same for searches B and C (`B_extraction.csv`, `C_fulltext.csv`) |
| `c_fulltext.py` | looks for an open HTML full text of the search C records and for the dataset name in it |

`ieee_buckets.py` and `ieee_screen.py` take their input and output paths as arguments, for example
`python -I scripts/ieee_buckets.py A_merged.json ieee_buckets.json` then
`python -I scripts/ieee_screen.py A_merged.json ieee_buckets.json A_screen_ta_ieee.json`.

`ieee_ris/`, `A_ieee.json` and `A_merged.json` hold the IEEE Xplore abstracts. IEEE terms do not allow redistributing
them, so they stay on the team machine and are left out of the repository (`.gitignore` of this folder). The screening
files (`A_screen_ta_final.json`, `A_screen_ta_ieee.json`) and `A_extraction.csv` keep the id, title, DOI and decision of
every record of search A; `a_extract.py`, `ieee_merge.py`, `ieee_buckets.py` and `ieee_screen.py` need `A_merged.json` to run.
