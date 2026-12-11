"""Second pass for missing abstracts: Springer landing pages (dc.description meta), then Semantic Scholar one DOI at a time.
usage: python fill_abstracts2.py <merged.json> <filled.json>   (adds to filled.json)"""
import json, sys, time, re, html, urllib.request
src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding='utf-8'))
try: have = json.load(open(out, encoding='utf-8'))
except FileNotFoundError: have = {}
def fetch(url, js=False):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (literature screening script)'})
    with urllib.request.urlopen(req, timeout=60) as f:
        b = f.read().decode('utf-8', 'replace')
    return json.loads(b) if js else b
for r in d['records']:
    if r['abstract'] or r['id'] in have or not r.get('doi'): continue
    doi = r['doi'].replace('https://doi.org/', '')
    a, s = '', ''
    if doi.startswith('10.1007/'):
        try:
            page = fetch('https://link.springer.com/' + ('chapter/' if '978-' in doi else 'article/') + doi)
            m = re.search(r'<meta name="dc.description" content="([^"]+)"', page) or re.search(r'<meta name="description" content="([^"]+)"', page)
            if m: a, s = html.unescape(m.group(1)).strip(), 'SpringerLink page'
        except Exception as e: print('springer', r['id'], e, file=sys.stderr)
        time.sleep(2)
    if not a:
        for k in range(4):
            try:
                j = fetch('https://api.semanticscholar.org/graph/v1/paper/DOI:' + doi + '?fields=abstract', js=True)
                a, s = (j.get('abstract') or ''), 'Semantic Scholar'; break
            except Exception as e:
                if '404' in str(e): break
                time.sleep(20 * (k + 1))
        time.sleep(4)
    if a and len(a) > 150:
        have[r['id']] = {'abstract': a, 'source': s}
        json.dump(have, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(r['id'], s if a else 'none', len(a), flush=True)
print('total filled', len(have))
