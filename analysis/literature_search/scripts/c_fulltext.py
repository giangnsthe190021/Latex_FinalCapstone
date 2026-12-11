"""For search C records sent to full text: find an open HTML full text through OpenAlex and look for the dataset in it.
Only HTML pages are read (no PDF). Prints one line per record: id, where read, verdict, context."""
import json, re, sys, time, html, urllib.request, urllib.parse
recs = {r['id']: r for r in json.load(open(sys.argv[1], encoding='utf-8'))['records']}
ft = [l.split()[0] for l in open(sys.argv[2], encoding='utf-8') if l[:1] == 'C' and l.split()[1] == 'ft']
out = {}
def get(url, js=False):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (literature screening script)', 'Accept': 'text/html,application/json'})
    with urllib.request.urlopen(req, timeout=60) as f:
        ct = f.headers.get('Content-Type', ''); b = f.read()
    if js: return json.loads(b)
    return ct, b.decode('utf-8', 'replace')
PAT = re.compile(r'DoS/DDoS[- ]MQTT[- ]IoT|DDoS[- ]MQTT[- ]IoT|Alatram|MQTT-IoT dataset|comnet\.2023\.109809', re.I)
for i in ft:
    r = recs[i]; doi = r.get('doi')
    res = {'id': i, 'doi': doi, 'title': r['title'], 'read': None, 'hits': []}
    if doi:
        try:
            w = get('https://api.openalex.org/works/doi:' + doi + '?select=open_access,locations', js=True)
            urls = []
            for loc in w.get('locations') or []:
                if loc.get('is_oa') and loc.get('landing_page_url'): urls.append(loc['landing_page_url'])
            if (w.get('open_access') or {}).get('oa_url'): urls.append(w['open_access']['oa_url'])
            res['oa'] = (w.get('open_access') or {}).get('oa_status')
            for u in dict.fromkeys(urls):
                if u.lower().endswith('.pdf'): continue
                try:
                    ct, page = get(u)
                except Exception as e:
                    res.setdefault('errors', []).append(f'{u}: {e}'); continue
                if 'html' not in ct: continue
                text = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', page, flags=re.S)
                text = html.unescape(re.sub(r'<[^>]+>', ' ', text)); text = re.sub(r'\s+', ' ', text)
                words = len(text.split())
                res['read'] = f'{u} ({words} words)'
                for m in PAT.finditer(text):
                    res['hits'].append(text[max(0, m.start() - 220): m.end() + 220])
                if words > 3000: break
        except Exception as e:
            res['error'] = str(e)
    out[i] = res
    print(i, res.get('oa'), '|', res['read'], '| hits', len(res['hits']), flush=True)
    time.sleep(2)
json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
