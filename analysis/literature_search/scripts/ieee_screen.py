"""Title and abstract decisions for the IEEE Xplore records of search A that were new after deduplication (A359-A824).

Records whose title and abstract cannot show a criterion get the automatic code of their bucket (ieee_buckets.py);
every other record was read and decided by hand below. Writes A_screen_ta_ieee.json and prints counts and the records
that name DP or a cryptographic mechanism (same rule as the 22 records of the first screening).
usage: python -I ieee_screen.py <A_merged.json> <ieee_buckets.json> <out.json>
"""
import json, re, sys, collections

m = {r['id']: r for r in json.load(open(sys.argv[1], encoding='utf-8'))['records']}
bk = json.load(open(sys.argv[2], encoding='utf-8'))
AUTO = {
    'R1-auto': ('exc:R1', 'index pages of a book, no abstract'),
    'R2-auto': ('exc:R2', 'title and abstract name no federated learning (matched on index terms)'),
    'R3-auto': ('exc:R3', 'title and abstract name no generative model, synthesis or augmentation (matched on index terms)'),
    'R4-auto': ('exc:R4', 'title and abstract name no intrusion or attack detection (matched on index terms)'),
}
R1_REVIEW = 'survey, review, overview, roadmap or book'
MAN = {
    # looked like reviews (manual-R1): reviews unless listed here with another code
    'A365': ('exc:R3', 'taxonomy-aware federated IDS, no generative model'),
    'A457': ('exc:R2', 'deep learning methods for IoT intrusion detection, no federated learning'),
    'A462': ('exc:R2', 'deep learning threat detection, no federated learning'),
    'A464': ('exc:R1', 'overview of federated learning'),
    'A523': ('exc:R3', 'security engineering framework, no generative model'),
    'A534': ('exc:R3', 'concept paper on human-machine federated learning, no generative model'),
    'A731': ('exc:R2', 'review plus a zero-day detector, no federated learning'),
    'A744': ('exc:R2', 'deep learning anomaly detection in SDN-IoT, no federated learning'),
    'A759': ('exc:R2', 'trust management with machine learning, no federated learning'),
    'A774': ('exc:R3', 'machine learning for traffic anomaly detection, no generative model'),
    'A809': ('exc:R2', 'secure chat applications, no federated learning'),
    'A813': ('exc:R3', 'false data injection detection, no generative model'),
    # manual-R2
    'A568': ('exc:R3', 'collaborative feature-selection learning, no generative model'),
    'A692': ('exc:R3', 'communications, control and learning for platoons, no generative model'),
    # manual-R3 kept or unclear
    'A522': ('inc', 'temporal convolutional generative network in decentralized federated learning for IIoT cyberattack detection'),
    'A546': ('ft', 'federated semi-supervised generative network for minority power-data samples: whether the anomalies are attacks is not stated'),
    'A589': ('ft', 'federated training of a generator of APT traces argued as an approach: experiments not stated'),
    'A623': ('inc', 'federated GANomaly (GAN-based one-class detector) for IoT DDoS detection'),
    # manual-R4
    'A367': ('ft', 'generative threat simulation for defence training with federated learning and DP named: whether clients train the generator is not stated'),
    'A374': ('inc', 'federated WGAN-GP anomaly detection in industrial control systems (SWaT, HAI, BATADAL, KDD99)'),
    'A377': ('inc', 'GAN-based polymorphic malware traffic detection over federated edges (IoT-23)'),
    'A382': ('inc', 'federated WGAN-GP: nodes train generator and discriminator to balance malware classes; secure aggregation and homomorphic encryption named'),
    'A397': ('inc', 'federated VAE across five clients for APT detection (DAPT2020)'),
    'A400': ('inc', 'vertical federated learning with GANs against class imbalance for IoT attack detection'),
    'A404': ('exc:R1', 'magazine analysis of collaborative generative AI architectures'),
    'A410': ('inc', 'federated conditional VAEs generate threat-specific data at each silo (InSDN)'),
    'A423': ('inc', 'deep federated learning with local VAEs for threat detection in satellite communications'),
    'A429': ('inc', 'GAN and federated learning for anomaly detection of medical IoT cyber threats'),
    'A430': ('exc:R3', 'embedded AI threat detection, no generative model'),
    'A460': ('exc:R3', 'ADASYN oversampling, no generative model'),
    'A474': ('inc', 'federated learning with LSTM-VAE and GAN anomaly detectors (SWaT, WADI)'),
    'A482': ('inc', 'federated hybrid framework with a VAE for traffic representations'),
    'A504': ('exc:R3', 'SMOTE'),
    'A518': ('inc', 'local diffusion-based generative module in each edge device, federated aggregation, rare cyber attack detection'),
    'A520': ('exc:R3', 'federated clustering, synthetic toy data only'),
    'A521': ('inc', 'federated anomaly traffic detection with a causal VAE (NSL-KDD, UNSW-NB15)'),
    'A528': ('exc:R3', 'federated isolation forest; GAN and VAE only as baselines'),
    'A584': ('ft', 'state of the art plus a federated GAN defence framework: experiments not stated'),
    'A590': ('exc:R3', 'synthetic attack dataset as input, no generative model'),
    'A597': ('exc:R3', 'generative AI named for explanations, no generator of samples'),
    'A616': ('ft', 'federated learning and GANs in a blockchain CTI platform: role and place of the GAN not stated'),
    'A622': ('exc:R3', 'synthetic datasets as input, no generative model'),
    'A648': ('exc:R3', 'contrastive feature augmentation, no generative model'),
    'A662': ('ft', 'DA-MMGAN synthetic anomaly generation inside a federated framework: whether clients train it is not stated'),
    'A664': ('exc:R3', 'synthetic multi-SOC environments, no generative model'),
    'A772': ('exc:R3', 'synthetic data as input, no generative model'),
    'A784': ('exc:R3', 'synthetic smart-home data as input, no generative model'),
    # manual-all
    'A391': ('exc:R1', 'retraction notice'),
    'A500': ('inc', 'WGAN-GP data balancing in a federated IoMT IDS'),
    'A610': ('ft', 'clients regenerate class-balancing synthetic samples each round: generator not named'),
    'A778': ('exc:R1', 'survey of adversarial threats'),
    # manual-noabs
    'A807': ('exc:R1', 'book record, no abstract'),
    'A824': ('exc:R1', 'special issue editorial'),
    # automatic codes corrected after reading
    'A508': ('exc:R3', 'LLM used for reasoning, not as a generator of samples'),
    'A612': ('inc', 'federated ensemble with a WGAN-GP discriminator and a VAE for UAV attack detection'),
    'A618': ('exc:R3', 'spoofed samples made by controlled perturbation, no trained generative model'),
    'A643': ('exc:R4', 'distributed generative model for IoT data, no intrusion or attack detection'),
    'A775': ('exc:R1', 'blueprint with planned experiments, no results'),
}
REVIEW_NOT_R1 = {k for k in MAN if bk.get(k) == 'manual-R1'}
MAN3 = {  # manual-R3 records excluded R3 with a short reason
    'smote': ['A364', 'A378', 'A379', 'A433', 'A468', 'A569'],
    'plain autoencoder as detector': ['A387', 'A401', 'A412', 'A414', 'A445', 'A455', 'A458', 'A580', 'A617', 'A676', 'A735'],
}
out, cnt = [], collections.Counter()
for i, b in bk.items():
    if i in MAN:
        dec, why = MAN[i]
    elif b in AUTO:
        dec, why = AUTO[b]
    elif b == 'manual-R1':
        dec, why = 'exc:R1', R1_REVIEW
    elif b == 'manual-R3':
        hit = [k for k, v in MAN3.items() if i in v]
        dec, why = 'exc:R3', hit[0] if hit else 'no generative model trained by the clients (read)'
    else:
        raise SystemExit(f'undecided {i} {b}')
    r = m[i]
    out.append({'id': i, 'decision': dec, 'reason': why, 'bucket': b, 'title': r['title'], 'year': r['year'],
                'venue': r['venue'], 'doi': r['doi'], 'type': r['type'], 'sources': r['sources']})
    cnt[dec] += 1
json.dump({'stage': 'title and abstract, IEEE Xplore records new after deduplication', 'date': '2026-12-11',
           'records': out}, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(sorted(cnt.items()), len(out))
P = re.compile(r'differential(ly)? priva|homomorphic|secure aggregation|multi-?party|secret shar|\bencrypt', re.I)
print('kept and naming DP or crypto:', [(r['id'], r['decision']) for r in out if r['decision'] in ('inc', 'ft')
                                         and P.search(m[r['id']]['title'] + ' ' + m[r['id']]['abstract'])])
