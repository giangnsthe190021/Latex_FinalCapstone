# Flow counts of the literature search

Protocol: `protocol.md` (written before screening, changes logged at its end). One reviewer screened and extracted.
Searches run on 2026-12-10 (UTC; 2026-12-11 local time), IEEE Xplore on 2026-12-11; screening and full-text reading
on 2026-12-11; full texts supplied by the team read on 2026-12-12 (protocol change 14).
Every count below is computed from the files of this folder (`*_merged.json`, `*_screen_ta*`, `*_extraction.csv`,
`C_fulltext.csv`), by the scripts in `scripts/`.

## Search A: federated generative models for intrusion detection (2022-2026)

| Stage | Count | File |
|---|---:|---|
| Identified: OpenAlex (title and abstract) | 361 | `A_openalex.json` |
| Identified: arXiv (150 fetched, concepts applied locally) | 8 | `A_arxiv_FI.json`, `A_arxiv.json` |
| Identified: SpringerLink (title field) | 13 | `A_springer.json` |
| Identified: IEEE Xplore (all metadata, run 2026-12-11 in a browser, RIS export) | 560 | `ieee_ris/*.ris`, `A_ieee.json` |
| Records identified | 942 | |
| After removing duplicates (DOI, then normalised title) | 824 | `A_merged.json` |
| of which found only by IEEE Xplore (A359-A824) | 466 | 94 IEEE records matched earlier records by DOI |
| Records without an abstract in OpenAlex | 60 | 8 abstracts added from Crossref (`A_abstracts_filled.json`) |
| Excluded on title and abstract | 662 | R1 not primary 193, R3 no generator trained by the clients 254, R2 not federated 181, R4 not intrusion detection 28, R5 generator only crafts attacks 6 |
| of which among the 466 IEEE-only records | 443 | R2 177, R3 168, R1 85, R4 13 (`A_screen_ta_ieee.json`; 462 of the 466 lack a concept in title and abstract, protocol change 12) |
| Kept: criteria met on the abstract | 101 | `A_screen_ta_final.json` 85, `A_screen_ta_ieee.json` 16 |
| Kept: a criterion unclear or no abstract (full text needed) | 61 | 54 and 7 |
| Full text sought (DP or cryptographic protection named in title or abstract) | 26 | `A_extraction.csv` |
| Full text read (5 on 2026-12-11, 5 by the team in 2026-10, 9 supplied by the team on 2026-12-12) | 19 | |
| Full text not read (7 IEEE, closed access) | 7 | A019, A033, A081, A122, A164, A367, A612 |
| Excluded at full text | 5 | A114 R3, A175 R3, A268 R2, A128 R3, A158 R3 |
| Not sought (no privacy mechanism named in title or abstract) | 136 | |
| **Included (all found by the search; salim2025 is A423, found by IEEE Xplore)** | **98** | |
| of which read in full | 14 | A007, A010, A017, A038, A058, A075, A099, A111, A123, A127, A153, A192, A382, A423 (salim2025) |
| of which full text sought but not read | 6 | coded from the abstract |
| of which coded from the abstract only | 78 | |
| Unresolved (criterion still unclear, full text not sought or read) | 59 | A367 among them: DP named, full text closed |

Coding of the 98 included studies (full text where read, abstract otherwise, `A_extraction.csv`):
DP named 19, with a numeric budget 7: A007 eps 1 (local DP on the classifier updates), A010 eps 4 (discriminator
gradients), A075 eps 0.1, 1 and 10 (diffusion-model weights; overall accuracy and FID per eps), A081 eps 3.4 (abstract
only), A123 eps 6 (discriminator and classifier gradients), A127 eps 1.0 (downstream classifier), A153 eps 1.92 (all
updates of a detector). A158 (eps 0.5 on the federated CNN) is excluded at full text.
A cryptographic or ledger mechanism named 9. In the 14 read in full, one study applies a cryptographic protocol to
generator updates: A382 (malware images) encrypts the local gradient updates of its WGAN-GP at each node with additive
homomorphic encryption, without naming the scheme or the key holder, and reports a "FedGAN + DP" variant without a
budget. A111 masks the detector gradients only (its GAN stays at each client and is not shared); A007 names secure
aggregation only in a figure caption; A192 shares only downlink synthetic data; A099 and A058 use the word for
integrity or a ledger; A017 encrypts V2X messages; A153 names encrypted updates without a scheme. A612 (not read) names
AEAD encryption of UAV messages, not of model updates. None of the 14 splits DP noise across clients under secure
aggregation. Generators: GAN family, VAE, diffusion, or not named; none is a marginal or graphical-model synthesizer.

## Search B: DP marginal synthesis on distributed data (2019-2026)

| Stage | Count | File |
|---|---:|---|
| Identified: OpenAlex (title and abstract) | 54 | `B_openalex.json` |
| Identified: arXiv (731 fetched, concepts applied locally) | 8 | `B_arxiv_PS.json`, `B_arxiv.json` |
| Records identified | 62 | |
| After removing duplicates | 54 | `B_merged.json` |
| Added from other sources (B055, found through software record B013) | 1 | |
| Screened | 55 | `B_screen_ta.txt` |
| Excluded on title and abstract | 41 | RB1 not primary 22, RB2 not marginal or graphical-model synthesis 11, RB3 not distributed 8 |
| Same study as another record | 1 | B054 = B008 |
| Kept: criteria met on the abstract | 9 | |
| Kept: a criterion unclear | 4 | |
| Full text sought | 13 | `B_extraction.csv` |
| Full text read (5 on 2026-12-11, 2 by the team in 2026-10, 3 supplied by the team on 2026-12-12) | 10 | |
| Full text not read (closed access; the file supplied for B007 was another paper) | 3 | B001, B004, B007 |
| Excluded at full text | 3 | B008 RB2 (mixture model by DP variational inference), B021 RB2 (only a DP-GAN is federated), B032 RB2 (contingency tables by randomised response, no synthetic records) |
| **Included** | **10** | B001-B007, B014, B019, B055 |
| of which read in full | 7 | B002, B003, B005, B006, B014, B019, B055 |
| Unresolved | 0 | |

Data of the 7 read in full: general tabular benchmarks (Adult, NLTCS, BR2000, Fire, Census, Credit Card Fraud, COMPAS,
Diabetes, Big5, FIES) and, in FLAIM only, the DARPA intrusion benchmark evaluated by workload error and negative
log-likelihood. None uses IoT or MQTT traffic, and none trains a downstream intrusion classifier. The abstracts of the
other three name Twitter and Adult (B004) or no dataset.

## Search C: works citing the dataset paper (Alatram et al. 2023)

| Stage | Count | File |
|---|---:|---|
| Identified: OpenAlex `cites:W4377024351` | 115 | `C_openalex.json` |
| After removing duplicates | 113 | `C_merged.json` |
| Excluded on title and abstract | 69 | RC1 not a primary detection study 42, RC2 other data named 27 |
| Kept: the abstract names the dataset | 2 | |
| Kept: data not named or no abstract | 42 | |
| Full text sought | 44 | `C_fulltext.csv` |
| Full text read (5 on 2026-12-11, 2 by the team in 2026-11, 25 supplied by the team on 2026-12-12) | 32 | |
| Excluded at full text (dataset named only in related work, a table or references, or the dataset paper cited for another dataset) | 18 | C007, C010, C017, C018, C019, C020, C024, C025, C047, C054, C058, C061, C082, C084, C085, C095, C097, C112 |
| **Use the dataset, full text read** | **14** | C013, C014, C016, C022, C027, C034, C036, C038, C066, C068, C074, C087, C094, C111 |
| Use the dataset, full text not read | 0 | |
| Unresolved, full text not read | 12 | |

With the dataset paper itself, 15 studies meet both conditions. C066 and C022 (same authors) report the same scores,
so they share one row of the comparison table of Chapter 4, which has 14 rows of published work. C036 reports no score
for this dataset.
The earlier snapshot (2026-11-09) counted 103 citing works; the count of 115 is from 2026-12-10.
