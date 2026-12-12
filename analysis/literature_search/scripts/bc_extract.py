"""Search B and C: full-text stage, extraction tables (B_extraction.csv, C_fulltext.csv)."""
import json, csv, re, collections
# ---------- B ----------
bm = {r['id']: r for r in json.load(open('B_merged.json', encoding='utf-8'))['records']}
bta = {}
for line in open('B_screen_ta.txt', encoding='utf-8'):
    m = re.match(r'^(B\d{3}) (\S+)\s+(.*)$', line.rstrip('\n'))
    if m: bta[m.group(1)] = (m.group(2), m.group(3))
TEAM = 'PDF supplied by the team (2026-12-12), read in full'  # protocol change 14
B = {
 'B001': ('not-read', 'inc', 'closed access (OpenAlex); no abstract', 'MRF over federated marginal join', 'vertical', 'not stated', 'not stated (no abstract)'),
 'B002': ('read', 'inc', 'full text read', 'Markov random field (PrivMRF)', 'vertical, two parties in the main experiments', 'FM sketches with randomised response; DH-based SMC for hash keys', 'NLTCS, Adult, BR2000, Fire'),
 'B003': ('read', 'inc', TEAM + ": the authors' preprint of the TDSC paper (same authors and title)", 'latent tree model (DPLT)', 'vertical, semi-trusted curator', 'secret-shared marginals; Laplace noise generated jointly under the Paillier cryptosystem', 'Adult, Big5'),
 'B004': ('not-read', 'inc', 'closed access (OpenAlex)', 'low-degree marginals', 'users under local DP', 'local DP', 'Twitter, Adult (abstract)'),
 'B005': ('read', 'inc', 'full text read (arXiv 2603.08832)', '2-way marginals compressed by random projection (PrivSyn paradigm)', 'horizontal', 'distributed perturbation', 'general tabular benchmarks; no network traffic'),
 'B006': ('read-earlier', 'inc', 'read in full by the team for Chapter 2', 'AIM (FLAIM, DistAIM)', 'horizontal', 'rho-zCDP; DistAIM with secure computation', 'tabular benchmarks and the DARPA intrusion benchmark; workload error and NLL only'),
 'B007': ('not-read', 'inc', 'closed access (OpenAlex); the PDF supplied by the team on 2026-12-12 is another paper with the same title (IJPREMS 2025, doi 10.58257/IJPREMS42857), not this TKDE paper','Bayesian network learned sequentially (DP-SUBN)', 'multi-party with curator', 'epsilon-DP', 'not named in the abstract'),
 'B008': ('read', 'exc:RB2', 'full text read in Chrome: each party fits a mixture model with DP variational inference (DPVI), not marginals or a graphical model', 'mixture model (DPVI)', 'parties publish synthetic data', 'DP-SGD inside DPVI', 'UK Biobank'),
 'B014': ('read-earlier', 'inc', 'read in full by the team for Chapter 2', 'MWEM+PGM and AIM inside MPC (CaPS)', 'horizontal and vertical', 'secret sharing (DP-in-MPC)', 'general tabular benchmarks'),
 'B019': ('read', 'inc', TEAM, 'Bayesian network (GovSynBayes)', 'vertical: government departments hold attributes; a trusted server runs federated queries', 'counts by private set intersection over hashed identifiers; exponential mechanism for the network and Laplace noise on the marginals at the server', 'Adult, FIES, NLTCS, BR2000'),
 'B021': ('read', 'exc:RB2', 'the record is a conference abstract and was read whole: the federated configuration it reports is a DP-GAN; no federated graphical model is reported', 'PrivBayes (central) and DP-GAN (federated)', 'eight sites', 'DP', 'cardiology data, MIMIC-IV'),
 'B032': ('read', 'exc:RB2', TEAM + ': k-way contingency tables collected by randomised response and used for independence tests; no synthetic records are generated, although the paper calls the tables a case of synthetic data generation', 'randomised response contingency tables', 'user devices, local DP', 'local DP', 'Survey, Alarm, Child'),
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
 # PDFs supplied by the team on 2026-12-12, read in full (protocol change 14)
 'C013': ('read', 'inc', TEAM + ': KouhiRonaghi and Lashkari 2026, J. Supercomput. 82:334: flows of this dataset and of MQTTset combined and downsampled, stratified 80/20, TabNet on 10 classes; results not split by source dataset'),
 'C016': ('read', 'inc', TEAM + ': Swain et al. 2025, Comput. Secur. 157:104526: MQTT message sequences from deep packet inspection, profile from 200,000 normal flows'),
 'C027': ('read', 'inc', TEAM + ': Saiyed and Al-Anbagi 2023, Internet of Things 24:100976: threshold system; TCP SYN flood of this dataset in Table 11'),
 'C034': ('read', 'inc', TEAM + ': Dandapat and Mondal 2026, Evol. Intell. 19:138: 3,112,389 records, stratified random 80/20'),
 'C036': ('read', 'inc', TEAM + ': Nguyen et al. 2024, IEEE IoT J.: trained on CICDDoS2019 and tested on this dataset; no score for this dataset reported'),
 'C038': ('read', 'inc', TEAM + ': Puccetti and Ceccarelli 2026, Empir. Softw. Eng. 31:23: semi-synthetic sequences built from the captures; normal traffic of two different days for training and test'),
 'C066': ('read', 'inc', TEAM + ': Rudrakar, Rughani and Sadineni 2024 (ICCCNT): Table III gives the same scores as Rudrakar et al. 2025 (C022)'),
 'C068': ('read', 'inc', TEAM + ': Otor et al. 2024, IJCA 186(12): Snort rules written from the normal and SYN flood captures and run on the same captures'),
 'C074': ('read', 'inc', TEAM + ': Otor et al. 2023, IJATCSE 12(6): Invalid Subscription flooding subset, 75/25 split'),
 'C094': ('read', 'inc', TEAM + ': Chaudhary et al. 2026, IEEE Access 14 (dataset called DDMI): 20,000 packets per category, 5,000 per class held out for test, LLM-made fake-normal camouflage'),
 'C111': ('read', 'inc', TEAM + ': Sunitha and Shaik 2026, Sci. Rep.: training-free detector; benign traffic split into reference, calibration and evaluation subsets'),
 'C007': ('read', 'exc:RC2', TEAM + ': the dataset is named only in related work and the related-work table'),
 'C010': ('read', 'exc:RC2', TEAM + ': the dataset paper is cited for MQTTset, another dataset; no experiment on this dataset'),
 'C017': ('read', 'exc:RC2', TEAM + ': the dataset is described only in related work'),
 'C019': ('read', 'exc:RC2', TEAM + ': the dataset paper is only in the reference list and a related-work table'),
 'C020': ('read', 'exc:RC2', TEAM + ': the dataset is discussed only as related work and in a comparison table'),
 'C025': ('read', 'exc:RC2', TEAM + ': the dataset paper is cited for DDoS attacks in the description of another dataset (healthcare traffic from IoT-Flock)'),
 'C047': ('read', 'exc:RC2', TEAM + ': the dataset paper is only in the reference list'),
 'C054': ('read', 'exc:RC2', TEAM + ': the dataset paper is cited for a Kaggle MQTT dataset with other classes (78,995 normal and 1,898 malicious records; DoS, MITM, intrusion)'),
 'C058': ('read', 'exc:RC2', TEAM + ': the dataset paper is cited for the use of MQTT in industrial IoT, in the introduction'),
 'C061': ('read', 'exc:RC2', TEAM + ': the dataset paper is cited for MQTT-IoT-IDS2020, another dataset'),
 'C082': ('read', 'exc:RC2', TEAM + ': the dataset paper is cited in the introduction on DoS attacks against MQTT'),
 'C084': ('read', 'exc:RC2', TEAM + ': the dataset is named only in related work'),
 'C097': ('read', 'exc:RC2', TEAM + ': the dataset paper is only in the reference list; experiments on MQTTset, MQTT-IoT-IDS2020 and MQTTEEB-D'),
 'C112': ('read', 'exc:RC2', TEAM + ': the dataset appears only in a table comparing datasets'),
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
