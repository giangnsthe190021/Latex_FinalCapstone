"""Sort the new IEEE records of search A (ids after A358) by which inclusion criteria the title and abstract can show.

usage: python -I ieee_buckets.py <A_merged.json> <out.json>
Prints counts and writes, per record, the first criterion the title and abstract cannot meet (or 'manual').
"""
import json, re, sys, collections

m = json.load(open(sys.argv[1], encoding='utf-8'))
new = [r for r in m['records'] if int(r['id'][1:]) > 358]
NOTPRIM = re.compile(r'\b(survey|review|overview|tutorial|state of the art|state-of-the-art|roadmap|perspective|'
                     r'position paper|vision paper|taxonomy|book|chapter|handbook|encyclopedia)\b|^index$|^front matter|'
                     r'^table of contents|^about the|^preface|^foreword|^standard', re.I)
FED = re.compile(r'federat', re.I)
FEDSYN = re.compile(r'collaborativ\w* (learning|training|model)|distributed (learning|training|machine learning|deep learning)|'
                    r'decentrali[sz]ed (learning|training)|split learning|swarm learning|gossip learning', re.I)
# GAN and VAE are matched case-sensitively inside longer names (WGAN-GP, CTGAN, FedGAN, CVAE, LSTM-VAE)
GEN = re.compile(r'(?-i:GANs?\b|VAEs?\b)|generative adversarial|variational auto[- ]?encoder|diffusion|generative model|'
                 r'generative AI|synthetic|augment', re.I)
GENSYN = re.compile(r'generat\w*|oversampl\w*|SMOTE|ADASYN|\bLLMs?\b|language model|normali[sz]ing flow|auto[- ]?encoder|'
                    r'\bGPT\b|transformer|(?-i:GAN|VAE)', re.I)
IDS = re.compile(r'intrusion detect', re.I)
IDSYN = re.compile(r'intrusion|attack detect|anomal\w* detect|threat detect|\bIDS\b|\bNIDS\b|malware|DDoS|\bDoS\b|botnet|'
                   r'cyber.?attack|cyber.?threat|network attack|detect\w* (of )?(network )?attacks|misbehavio', re.I)
out, cnt = {}, collections.Counter()
for r in new:
    t = r['title'] + ' ' + (r['abstract'] or '')
    tt = r['title']
    if not r['abstract']:
        b = 'R1-auto' if NOTPRIM.search(tt) else 'manual-noabs'
    elif NOTPRIM.search(tt) or re.search(r'\b(this|the present|our) (survey|review|chapter|book)\b|systematic(ally)? review|'
                                         r'we (survey|review)\b|comprehensive (survey|review)|literature review', t, re.I):
        b = 'manual-R1'  # looks like a review: confirm by reading
    elif not FED.search(t):
        b = 'manual-R2' if FEDSYN.search(t) else 'R2-auto'
    elif not GEN.search(t):
        b = 'manual-R3' if GENSYN.search(t) else 'R3-auto'
    elif not IDS.search(t):
        b = 'manual-R4' if IDSYN.search(t) else 'R4-auto'
    else:
        b = 'manual-all'
    out[r['id']] = b
    cnt[b] += 1
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), indent=0)
print(sorted(cnt.items()), sum(cnt.values()))
