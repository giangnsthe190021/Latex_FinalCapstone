"""Add the IEEE Xplore records of search A to A_merged.json without renumbering the existing ids.

Duplicates are removed by DOI, then by normalised title (as in merge.py) unless both records carry different DOIs. A matched record gets "IEEE Xplore" in its
sources and, when it had no abstract, the IEEE abstract (abstract_source "IEEE Xplore"). New records get ids after the
last existing one.
usage: python -I ieee_merge.py <A_merged.json> <A_ieee.json>
"""
import json, re, sys

mf, inf = sys.argv[1], sys.argv[2]
m = json.load(open(mf, encoding='utf-8'))
ie = json.load(open(inf, encoding='utf-8'))
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', (t or '').lower()).strip()
by_doi, by_title = {}, {}
for r in m['records']:
    if r.get('doi'):
        by_doi[r['doi'].lower()] = r
    by_title.setdefault(norm(r['title']), r)
last = max(int(r['id'][1:]) for r in m['records'])
stat = {'matched_doi': 0, 'matched_title': 0, 'dup_within_ieee': 0, 'new': 0, 'abstract_added': []}
new_ids = set()
for r in ie['records']:
    doi, t = r['doi'], norm(r['title'])
    hit, how = (by_doi.get(doi), 'doi') if doi and doi in by_doi else (by_title.get(t), 'title')
    if how == 'title' and hit is not None and doi and hit.get('doi') and hit['doi'] != doi:
        hit = None  # same title, different DOI: different works (e.g. the index pages of two books)
    if hit is not None:
        if hit['id'] in new_ids:
            stat['dup_within_ieee'] += 1
            continue
        stat['matched_' + how] += 1
        if 'IEEE Xplore' not in hit['sources']:
            hit['sources'].append('IEEE Xplore')
        if not hit.get('abstract') and r['abstract']:
            hit['abstract'] = r['abstract']
            hit['abstract_source'] = 'IEEE Xplore'
            stat['abstract_added'].append(hit['id'])
        if not hit.get('doi') and doi:
            hit['doi'] = doi
            by_doi[doi] = hit
        continue
    last += 1
    rec = {'title': r['title'], 'year': r['year'], 'venue': r['venue'], 'doi': doi, 'type': r['type'],
           'abstract': r['abstract'], 'sources': ['IEEE Xplore'], 'id': f'A{last:03d}'}
    m['records'].append(rec)
    new_ids.add(rec['id'])
    stat['new'] += 1
    if doi:
        by_doi[doi] = rec
    by_title.setdefault(t, rec)
m['per_source']['IEEE Xplore'] = len(ie['records'])
m['after_dedup'] = len(m['records'])
m['ieee_added'] = {'date': '2026-12-11', 'first_new_id': f'A{last - stat["new"] + 1:03d}', 'last_new_id': f'A{last:03d}',
                   'matched_existing': stat['matched_doi'] + stat['matched_title'],
                   'duplicates_within_ieee': stat['dup_within_ieee'], 'new': stat['new'],
                   'abstracts_added_to_existing': stat['abstract_added']}
json.dump(m, open(mf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(m['ieee_added']), m['per_source'], 'after dedup', m['after_dedup'],
      'identified', sum(m['per_source'].values()))
