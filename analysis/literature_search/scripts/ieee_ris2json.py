"""Convert the IEEE Xplore RIS exports of search A into A_ieee.json (same record shape as the other sources).

usage: python -I ieee_ris2json.py <ris_dir> <out.json>
"""
import json, os, re, sys

ris_dir, out = sys.argv[1], sys.argv[2]
TYPES = {'CONF': 'proceedings-article', 'JOUR': 'article', 'BOOK': 'book', 'CHAP': 'book-chapter', 'MGZN': 'magazine',
         'STAND': 'standard'}
records, per_file = [], {}
for fn in sorted(os.listdir(ris_dir)):
    if not fn.endswith('.ris'):
        continue
    txt = open(os.path.join(ris_dir, fn), encoding='utf-8-sig').read().replace('\r\n', '\n')
    n = 0
    for block in re.split(r'\n\s*ER  -[^\n]*', txt):
        f = {}
        for line in block.split('\n'):
            m = re.match(r'^([A-Z][A-Z0-9])  - ?(.*)$', line.strip('﻿'))
            if m:
                f.setdefault(m.group(1), []).append(m.group(2).strip())
        if 'TI' not in f:
            continue
        n += 1
        g = lambda k: (f.get(k) or [''])[0]
        records.append({
            'title': g('TI'), 'year': int(g('PY')) if g('PY').isdigit() else None,
            'venue': g('T2') or g('JO'), 'doi': g('DO').lower(), 'type': TYPES.get(g('TY'), g('TY').lower()),
            'abstract': g('AB'), 'authors': f.get('AU', []), 'keywords': f.get('KW', []), 'file': fn,
        })
    per_file[fn] = n
meta = {
    'source': 'IEEE Xplore',
    'run': '2026-12-11 (local time), Chrome, IEEE Xplore search results, Export > Citations > RIS, citation and abstract, '
           '100 records per page, six pages',
    'query': '("All Metadata":federated) AND ("All Metadata":"intrusion detection") AND ("All Metadata":GAN OR '
             '"All Metadata":GANs OR "All Metadata":"generative adversarial" OR "All Metadata":VAE OR '
             '"All Metadata":"variational autoencoder" OR "All Metadata":"variational auto-encoder" OR '
             '"All Metadata":diffusion OR "All Metadata":"generative model" OR "All Metadata":"generative AI" OR '
             '"All Metadata":synthetic OR "All Metadata":augmentation)',
    'filters': 'Year 2022-2026',
    'results_shown_by_site': 560,
    'content_types_shown_by_site': {'Conferences': 421, 'Journals': 106, 'Books': 13, 'Magazines': 12,
                                    'Early Access Articles': 7, 'Standards': 1},
    'per_file': per_file,
    'records': records,
}
json.dump(meta, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('records', len(records), per_file, 'unique doi', len({r['doi'] for r in records if r['doi']}),
      'no abstract', sum(1 for r in records if not r['abstract']),
      'years', {y: sum(r['year'] == y for r in records) for y in sorted({r['year'] for r in records}, key=str)})
