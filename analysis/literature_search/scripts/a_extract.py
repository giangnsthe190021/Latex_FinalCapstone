"""Search A: full-text stage decisions and extraction table (A_extraction.csv), counts printed."""
import json, re, csv, collections
ta = {r['id']: r for f in ('A_screen_ta_final.json', 'A_screen_ta_ieee.json') for r in json.load(open(f, encoding='utf-8'))['records']}
d = {r['id']: r for r in json.load(open('A_merged.json', encoding='utf-8'))['records']}
fill = json.load(open('A_abstracts_filled.json', encoding='utf-8'))
ab = lambda i: d[i]['abstract'] or fill.get(i, {}).get('abstract', '')
TARGET = ['A007','A010','A017','A019','A033','A038','A058','A075','A081','A099','A111','A114','A122','A123','A127','A128','A153','A158','A164','A175','A192','A268',
          'A367','A382','A423','A612']  # last four: IEEE Xplore records, 2026-12-11
# full-text stage: what happened to each targeted record
FT = {
 'A017': ('read', 'inc', 'Scientific Reports page read in Chrome 2026-12-11'),
 'A114': ('read', 'exc:R3', 'arXiv HTML read: the GAN generates unseen test data; the paper does not say the clients train it'),
 'A153': ('read', 'inc', 'publisher HTML read'),
 'A175': ('read', 'exc:R3', 'MDPI HTML read: Exchange-GAN runs in plaintext on the central server (Sec. 3.2.2, 4.4.3)'),
 'A058': ('read-earlier', 'inc', 'read in full by the team for Chapter 2 (2026-10)'),
 'A099': ('read-earlier', 'inc', 'read in full by the team for Chapter 2 (2026-10)'),
 'A127': ('read-earlier', 'inc', 'read in full by the team for Chapter 2 (2026-10)'),
 'A192': ('read-earlier', 'inc', 'read in full by the team for Chapter 2 (2026-10)'),
 'A158': ('not-reached', 'inc', 'open access (OpenAlex), but ScienceDirect asked for a CAPTCHA twice (2026-12-11); no CAPTCHA solved'),
 'A423': ('read-earlier', 'inc', 'read in full by the team for Chapter 2 (2026-10) as salim2025; found by the IEEE Xplore search, earlier listed under other sources'),
 'A268': ('read', 'exc:R2', 'publisher PDF read (pdftotext): federated learning is named only in the abstract; the methods and experiments describe no clients or aggregation'),
}
for i in ['A007','A010','A019','A033','A038','A075','A081','A111','A122','A123','A128','A164']:
    FT[i] = ('not-reached', 'inc', 'IEEE Xplore, subscription only (OpenAlex: closed); no institutional access in the browser used')
for i in ['A367','A382','A612']:
    FT[i] = ('not-reached', 'inc', 'IEEE Xplore, subscription only (OpenAlex: closed); document pages also failed to load on 2026-12-11')
# PDFs supplied by the team on 2026-12-12 and read in full (protocol change 14); criterion A3 applied as for A114
TEAM = 'PDF supplied by the team (2026-12-12), read in full: '
FT.update({
 'A007': ('read', 'inc', TEAM + 'the abstract says GANs augment local datasets; the method section does not say where the CTGAN is trained'),
 'A010': ('read', 'inc', TEAM + 'each vehicle trains a WGAN-GP and uploads synthetic attack data once'),
 'A038': ('read', 'inc', TEAM + 'decentralised federated distillation; discriminators and classifiers at the clients'),
 'A075': ('read', 'inc', TEAM + 'conditional diffusion model trained by FedAvg'),
 'A111': ('read', 'inc', TEAM + 'each client trains a lightweight GAN locally for minority samples'),
 'A123': ('read', 'inc', TEAM + 'decentralised federated distillation; discriminators and classifiers at the clients'),
 'A128': ('read', 'exc:R3', TEAM + 'the GAN simulates attack vectors for the isolation forest; the paper does not say the clients train it'),
 'A158': ('read', 'exc:R3', TEAM + 'GAN synthesis is a pipeline step before the federated CNN; the paper does not say the clients train the GAN (only the CNN is trained at the K clients)'),
 'A382': ('read', 'inc', TEAM + 'each node trains a WGAN-GP (G and D), parameters averaged by FedAvg'),
})
# manual coding of the privacy fields (from the full text where read, else from the abstract)
MAN = {
 'A007': dict(gen='CTGAN', where='not stated (abstract: local datasets augmented)', role='augmentation', dp='local DP, Laplace mechanism on local model updates, eps 1', dp_where='classifier updates (decision trees, random forest)', crypto='"secure aggregation" only in a figure caption, no scheme described'),
 'A010': dict(gen='WGAN-GP', where='local per vehicle; synthetic attack data uploaded once to the cloud', role='augmentation', dp='Gaussian noise on discriminator gradients, eps 4, delta 1e-5; generator private by post-processing', dp_where='generator (discriminator gradients)', crypto='none'),
 'A017': dict(gen='VAE (encoder)', role='feature encoding shared instead of data', dp='Gaussian noise on encoded features, no budget (Eq. 4)', dp_where='encoded features', crypto='ECHE for V2X messages; blockchain multisignature for integrity; aggregation of plaintext updates', where='hierarchical FL'),
 'A019': dict(gen='CTGAN', where='local per client', dp='DP in the federated IDS; budget not in abstract', dp_where='classifier', crypto='none stated'),
 'A033': dict(dp='DP layer bounding each participant\'s gradient influence; budget not in abstract', crypto='none stated'),
 'A038': dict(gen='EC-GAN (semi-supervised, Wasserstein)', where='decentralised federated distillation: generated data dispatched, feedback from client discriminators, no parameter aggregation', role='augmentation and detection', dp='Gaussian noise on discriminator and classifier gradients with noise levels sigma; no budget value', dp_where='GAN-based classifier in federated distillation', crypto='none'),
 'A058': dict(gen='CGAN', where='federated', dp='local gradient noise, no numeric budget', dp_where='generator', crypto='blockchain (integrity), no confidentiality of updates'),
 'A075': dict(gen='conditional diffusion model', where='federated (FedAvg); global synthetic set made at the parameter server', role='augmentation', dp='Gaussian noise on the exchanged model weights, eps 0.1, 1, 10 and inf, delta 1e-3; overall accuracy and FID reported per eps', dp_where='generator', crypto='none'),
 'A081': dict(gen='diffusion (augmentation)', dp='DP-SGD (eps 3.4, delta 1e-5)', dp_where='federated training (abstract)', crypto='none stated'),
 'A099': dict(gen='CGAN', where='local', dp='DP on local CGAN gradients, no numeric budget', dp_where='generator', crypto='"secure aggregation" named for integrity; no cryptographic protocol (Chapter 2 reading)'),
 'A111': dict(gen='lightweight GAN (minority synthesis)', where='local per client; generator not shared', role='augmentation', dp='adaptive local DP; no budget value', dp_where='detector gradients', crypto='quantised gradients with additive PRG masks on the detector gradients; the server holds the client seeds and rebuilds the summed mask; generator updates are not sent'),
 'A114': dict(gen='LSTM-attention WGAN', role='unseen test data', dp='DP-SGD on the transformer', dp_where='classifier', crypto='none'),
 'A122': dict(gen='VAE with knowledge distillation', dp='formal (eps, delta)-DP claimed; value not in abstract', crypto='none stated'),
 'A123': dict(gen='Transformer EC-GAN', where='decentralised federated distillation, no parameter exchange', role='augmentation and detection', dp='local DP, Gaussian noise on discriminator and classifier gradients, eps 6, delta 1e-5', dp_where='GAN-based classifier', crypto='none'),
 'A127': dict(gen='WGAN-GP cGAN', where='federated (generator updates only)', dp='DP-SGD at eps 1.0', dp_where='downstream classifier', crypto='none (cryptographic protection named as open)'),
 'A128': dict(gen='GAN (attack vectors)', where='not stated', role='augmentation (simulated attacks for the isolation forest)', dp='none', crypto='CKKS and SMPC (additive secret sharing) on the isolation-forest weights; GAN updates not described as shared'),
 'A153': dict(gen='autoencoder with discriminator (not variational)', where='local per gateway, FedAvg', role='anomaly detection', dp='Gaussian noise on updates, eps 1.92, delta 1e-5; sigma and accounting not stated', dp_where='all model updates', crypto='"encrypted model update parameters" without a named scheme'),
 'A158': dict(gen='GAN and VAE (synthesis), GAN (anomaly score)', where='not stated (pipeline step before the federated CNN)', role='augmentation and detection', dp='Gaussian noise on the federated CNN updates, eps 0.5; delta, sigma and accounting not stated', dp_where='classifier', crypto='blockchain (Hyperledger Fabric) logging; no secure aggregation'),
 'A164': dict(gen='VAE (detector)', role='anomaly detection', dp='federated DP; budget not in abstract', dp_where='VAE updates', crypto='none stated'),
 'A175': dict(gen='Exchange-GAN', where='central server', crypto='CKKS-encrypted parameters decrypted at the server before weighting (Eq. 22)', dp='none (Sec. 4.4.3)'),
 'A367': dict(gen='LLM, GAN and diffusion model', role='threat simulation for defence training', dp='DP named for threat-intelligence sharing; budget not in abstract', crypto='none stated'),
 'A382': dict(gen='WGAN-GP', where='local per node (G and D), FedAvg into a global model', role='augmentation (minority malware families)', dp='a "FedGAN + DP" variant is reported; no budget, noise scale or place stated', dp_where='not stated', crypto='additive homomorphic encryption of the local gradient updates of G and D (Algorithm step 5, Eq. 4); no scheme or key holder named'),
 'A423': dict(gen='VAE', where='federated (global VAE aggregation)', role='augmentation', dp='DP, see Chapter 2', dp_where='generator', crypto='none'),
 'A612': dict(gen='WGAN-GP discriminator in a federated ensemble; VAE for navigation integrity', role='detection', dp='none stated', crypto='AEAD encryption of MAVLink messages, post-quantum signatures, blockchain trust; no protection of model updates stated'),
 'A623': dict(gen='GANomaly (GAN-based one-class detector)', where='federated (FedAvg)', role='detection', dp='none stated', crypto='none stated'),
 'A192': dict(gen='improved GAN', where='federated', dp='Gaussian DP noise on uploaded model information', dp_where='generator', crypto='dynamic (t, n)-threshold secret sharing of downlink synthetic data only'),
}
GEN = [('diffusion', r'diffusion'), ('VAE', r'(?-i:VAE)|variational'), ('CTGAN', r'CTGAN'), ('GAN', r'(?-i:GAN)|generative adversarial'), ('LLM', r'language model|LLM'), ('other generative', r'generat')]
def gen_of(t):
    for name, p in GEN:
        if re.search(p, t, re.I): return name
    return 'not stated'
rows = []
for i, r in ta.items():
    if r['decision'] not in ('inc', 'ft'): continue
    a = ab(i); t = r['title'] + ' ' + a
    stage, final, note = FT.get(i, ('not-sought', r['decision'], 'decided on the abstract' if r['decision'] == 'inc' else 'unresolved: criteria not settled by the abstract or no abstract'))
    if stage == 'not-reached': final = r['decision']
    m = MAN.get(i, {})
    row = dict(id=i, title=r['title'], year=r['year'], venue=r['venue'], doi=r['doi'], ta=r['decision'], fulltext=stage, final=final, note=note,
               generator=m.get('gen', gen_of(t) if a else 'not stated (no abstract)'),
               where_trained=m.get('where', 'local' if re.search(r'\blocal(ly)?\b[^.]{0,60}(GAN|generat|VAE)|(GAN|generat|VAE)[^.]{0,60}\blocal', t, re.I) else ('federated' if re.search(r'federated (GAN|generative|conditional GAN|VAE)|FedGAN|collaboratively train[^.]{0,40}(GAN|generat)', t, re.I) else 'not stated')),
               role=m.get('role', 'augmentation' if re.search(r'augment|synthes|oversampl|minority|imbalanc', t, re.I) else ('detection' if re.search(r'anomal|reconstruct', t, re.I) else 'not stated')),
               dp=m.get('dp', 'mentioned' if re.search(r'differential(ly)? priva', t, re.I) else 'none stated'),
               dp_where=m.get('dp_where', ''),
               uplink_crypto=m.get('crypto', 'mentioned: ' + ', '.join(sorted(set(x.lower() for x in re.findall(r'homomorphic|secure aggregation|multi-party|secret shar\w*|masking|encrypt\w*', t, re.I)))) if re.search(r'homomorphic|secure aggregation|multi-party|secret shar|masking|encrypt', t, re.I) else 'none stated'),
               minority=('mentioned' if re.search(r'minority|rare|per-class|macro|imbalanc|scarc', t, re.I) else 'none stated'),
               mqtt=('yes' if re.search(r'MQTT', t) else 'none stated'),
               basis={'read': 'full text', 'read-earlier': 'full text (team, 2026-10)'}.get(stage, 'abstract' if a else 'title only'))
    rows.append(row)
# salim2025, listed under other sources before the IEEE Xplore search, is record A423 (found by that search)
with open('A_extraction.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
inc = [r for r in rows if r['final'] == 'inc']
print('to full-text stage', len(rows), collections.Counter(r['fulltext'] for r in rows))
print('ta of rows', collections.Counter(r['ta'] for r in rows), 'ieee-only rows', sum(1 for r in rows if int(r['id'][1:]) > 358))
print('final', collections.Counter(r['final'] for r in rows))
print('included', len(inc))
print('generator', collections.Counter(r['generator'] for r in inc))
print('dp', collections.Counter('none' if r['dp'].startswith('none') else ('numeric' if re.search(r'eps|epsilon', r['dp'], re.I) and re.search(r'\d', r['dp']) else 'without value') for r in inc))
print('dp numeric', [(r['id'], r['dp'], r['dp_where']) for r in inc if re.search(r'eps|epsilon', r['dp'], re.I) and re.search(r'\d', r['dp'])])
print('dp on generator', [r['id'] for r in inc if 'generator' in r['dp_where'] or 'VAE updates' in r['dp_where'] or 'GAN-based' in r['dp_where']])
print('crypto', [(r['id'], r['uplink_crypto'][:70]) for r in inc if not r['uplink_crypto'].startswith('none')])
print('mqtt', [(r['id'], r['title'][:60]) for r in inc if r['mqtt'] == 'yes'])
print('minority mentioned', sum(r['minority'] == 'mentioned' for r in inc))
print('years', collections.Counter(r['year'] for r in inc))
print('target', collections.Counter((r['ta'], r['fulltext'], r['final']) for r in rows if r['id'] in TARGET))
