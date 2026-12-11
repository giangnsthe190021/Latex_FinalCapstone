"""Search B and C: full-text stage, extraction tables (B_extraction.csv, C_fulltext.csv)."""
import json, csv, re, collections
# ---------- B ----------
bm = {r['id']: r for r in json.load(open('B_merged.json', encoding='utf-8'))['records']}
bta = {}
for line in open('B_screen_ta.txt', encoding='utf-8'):
    m = re.match(r'^(B\d{3}) (\S+)\s+(.*)$', line.rstrip('\n'))
    if m: bta[m.group(1)] = (m.group(2), m.group(3))
B = {
 'B001': ('not-read', 'inc', 'closed access (OpenAlex); no abstract', 'MRF over federated marginal join', 'vertical', 'not stated', 'not stated (no abstract)'),
 'B002': ('read', 'inc', 'full text read', 'Markov random field (PrivMRF)', 'vertical, two parties in the main experiments', 'FM sketches with randomised response; DH-based SMC for hash keys', 'NLTCS, Adult, BR2000, Fire'),
 'B003': ('not-read', 'inc', 'closed access (OpenAlex)', 'latent tree model', 'vertical, semi-trusted curator', 'distributed Laplace perturbation', 'not named in the abstract'),
 'B004': ('not-read', 'inc', 'closed access (OpenAlex)', 'low-degree marginals', 'users under local DP', 'local DP', 'Twitter, Adult (abstract)'),
 'B005': ('read', 'inc', 'full text read (arXiv 2603.08832)', '2-way marginals compressed by random projection (PrivSyn paradigm)', 'horizontal', 'distributed perturbation', 'general tabular benchmarks; no network traffic'),
 'B006': ('read-earlier', 'inc', 'read in full by the team for Chapter 2', 'AIM (FLAIM, DistAIM)', 'horizontal', 'rho-zCDP; DistAIM with secure computation', 'tabular benchmarks and the DARPA intrusion benchmark; workload error and NLL only'),
 'B007': ('not-read', 'inc', 'closed access (OpenAlex)', 'Bayesian network learned sequentially (DP-SUBN)', 'multi-party with curator', 'epsilon-DP', 'not named in the abstract'),
 'B008': ('read', 'exc:RB2', 'full text read in Chrome: each party fits a mixture model with DP variational inference (DPVI), not marginals or a graphical model', 'mixture model (DPVI)', 'parties publish synthetic data', 'DP-SGD inside DPVI', 'UK Biobank'),
 'B014': ('read-earlier', 'inc', 'read in full by the team for Chapter 2', 'MWEM+PGM and AIM inside MPC (CaPS)', 'horizontal and vertical', 'secret sharing (DP-in-MPC)', 'general tabular benchmarks'),
 'B019': ('not-read', 'ft', 'closed access (OpenAlex); no abstract', 'Bayesian networks', 'multiple sources', 'unknown', 'government microdata'),
 'B021': ('read', 'exc:RB2', 'the record is a conference abstract and was read whole: the federated configuration it reports is a DP-GAN; no federated graphical model is reported', 'PrivBayes (central) and DP-GAN (federated)', 'eight sites', 'DP', 'cardiology data, MIMIC-IV'),
 'B032': ('not-read', 'ft', 'ACM PDF not opened (ACM DL refuses automated access)', 'randomised response contingency tables', 'user devices, local DP', 'local DP', 'not named in the abstract'),
 'B055': ('read', 'inc', 'full text read (USENIX PDF)', 'distributed AIM with DPF two-way marginals', 'vertical', 'MPC, replicated secret sharing over three servers', 'Adult (39,073 records for synthesis, 9,771 for test)'),
}
rows = []
for i, (stage, final, note, gen, part, prot, data) in B.items():
    r = bm.get(i, {})
    rows.append(dict(id=i, title=r.get('title', 'Distributed Synthesis of Differentially Private Tabular Datasets (Fu, Gu, Shi, Wang; USENIX Security 2026)'), year=r.get('year', 2026), venue=r.get('venue', 'USENIX Security Symposium'), doi=r.get('doi', ''), ta=bta[i][0], fulltext=stage, final=final, note=note, generator=gen, partition=part, protection=prot, datasets=data))
with open('B_extraction.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print('B ta', collections.Counter(v[0] for v in bta.values()))
print('B ft stage', collections.Counter((r['ta'], r['fulltext'], r['final']) for r in rows))
# ---------- C ----------
cm = {r['id']: r for r in json.load(open('C_merged.json', encoding='utf-8'))['records']}
cta = {}
for line in open('C_screen_ta.txt', encoding='utf-8'):
    m = re.match(r'^(C\d{3}) (\S+)\s+(.*)$', line.rstrip('\n'))
    if m: cta[m.group(1)] = (m.group(2), m.group(3))
C = {
 'C014': ('read-earlier', 'inc', 'Zhang et al. 2026, full text read by the team (2026-11)'),
 'C087': ('read-earlier', 'inc', 'Parra and Bayas 2026, full text read by the team (2026-11)'),
 'C022': ('read', 'inc', 'Rudrakar et al. 2025, Sci. Rep. 15:17797: full text and Tables 9 and 11 read at nature.com; four classifiers on the five attacks of Table 9; features, split and averaging not described'),
 'C018': ('read', 'exc:RC2', 'open full text read by script: the dataset appears only in the reference list'),
 'C024': ('read', 'exc:RC2', 'open full text read by script: the dataset only motivates a simulated attack pattern; no experiment on it'),
 'C085': ('read', 'exc:RC2', 'open full text read by script: the dataset is named only in related work and references'),
 'C095': ('read', 'exc:RC2', 'open preprint read by script: the dataset is named only in related work and references'),
 'C016': ('not-read-uses', 'ft', 'Swain et al. 2025: uses the dataset according to the comparison table of Zhang et al. 2026; full text not reachable'),
 'C027': ('not-read-uses', 'ft', 'Saiyed and Al-Anbagi 2023: uses the dataset according to the comparison table of Zhang et al. 2026; full text not reachable'),
 'C034': ('not-read-uses', 'ft', 'Dandapat and Mondal 2026: the publisher abstract names the dataset as a second validation set; behind a paywall'),
 'C111': ('not-read-uses', 'ft', 'Sunitha and Kareemulla 2026, Sci. Rep.: the publisher abstract says it tests a training-free detector on this dataset (normal against four attacks); the page shared early holds the abstract only'),
}
crow = []
for i, (d, rest) in cta.items():
    if d not in ('inc', 'ft'): continue
    stage, final, note = C.get(i, ('not-read', 'ft', 'full text not read: closed access, or the open copy could not be fetched (IEEE pages refuse automated access)'))
    r = cm[i]
    crow.append(dict(id=i, title=r['title'], year=r['year'], venue=r.get('venue', ''), doi=r.get('doi', ''), ta=d, ta_note=rest, fulltext=stage, final=final, note=note))
with open('C_fulltext.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(crow[0].keys())); w.writeheader(); w.writerows(crow)
print('C ta', collections.Counter(v[0] for v in cta.values()))
print('C ft stage', len(crow), collections.Counter((r['fulltext'], r['final']) for r in crow))
