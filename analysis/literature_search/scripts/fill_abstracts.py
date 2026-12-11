"""Look up missing abstracts by DOI: Semantic Scholar batch API, then Crossref. Writes <in>_abs.json (id -> abstract, source)."""
import json, sys, time, re, urllib.request, urllib.parse, html
src = sys.argv[1]; out = sys.argv[2]
d = json.load(open(src, encoding='utf-8'))
miss = [r for r in d['records'] if not r['abstract'] and r.get('doi')]
res = {}
def get(url, data=None, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={'User-Agent': 'litsearch-script', 'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=60) as f:
                return json.loads(f.read().decode('utf-8'))
        except Exception as e:
            print('retry', k, url[:80], e, file=sys.stderr); time.sleep(5 * (k + 1))
    return None
ids = ['DOI:' + r['doi'].replace('https://doi.org/', '') for r in miss]
for i in range(0, len(ids), 100):
    j = get('https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,abstract,tldr', json.dumps({'ids': ids[i:i+100]}).encode())
    if j:
        for r, p in zip(miss[i:i+100], j):
            if p and p.get('abstract'):
                res[r['id']] = {'abstract': p['abstract'], 'source': 'Semantic Scholar'}
    time.sleep(3)
for r in miss:
    if r['id'] in res: continue
    doi = r['doi'].replace('https://doi.org/', '')
    j = get('https://api.crossref.org/works/' + urllib.parse.quote(doi))
    a = (j or {}).get('message', {}).get('abstract')
    if a:
        a = html.unescape(re.sub(r'<[^>]+>', ' ', a)); a = re.sub(r'\s+', ' ', a).strip()
        res[r['id']] = {'abstract': a, 'source': 'Crossref'}
    time.sleep(1)
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('missing', len(miss), 'found', len(res))
