# Flow counts of the literature search

Protocol: `protocol.md` (written before screening, changes logged at its end). One reviewer screened and extracted.
Searches run on 2026-12-10 (UTC; 2026-12-11 local time), IEEE Xplore on 2026-12-11; screening and full-text reading
on 2026-12-11.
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
| Full text read (5 on 2026-12-11, 5 by the team in 2026-10) | 10 | |
| Full text not read (15 IEEE, closed access; 1 ScienceDirect, open access behind a CAPTCHA) | 16 | |
| Excluded at full text | 3 | A114 R3, A175 R3, A268 R2 |
| Not sought (no privacy mechanism named in title or abstract) | 136 | |
| **Included (all found by the search; salim2025 is A423, found by IEEE Xplore)** | **100** | |
| of which read in full | 7 | A017, A058, A099, A127, A153, A192, A423 (salim2025) |
| of which full text sought but not read | 15 | coded from the abstract |
| of which coded from the abstract only | 78 | |
| Unresolved (criterion still unclear, full text not sought or read) | 59 | A367 among them: DP named, full text closed |

Coding of the 100 included studies (abstract level unless read in full, `A_extraction.csv`):
DP named 19, with a numeric budget 4 (A081 eps 3.4 from the abstract; A127 eps 1.0 on the downstream classifier;
A153 eps 1.92 on all updates of a detector; A158 eps 0.5 from the abstract, full text not read).
A cryptographic or ledger mechanism named 10; in the 7 read in full, none applies cryptographic secure aggregation to
uplink generator updates (A192 shares only downlink synthetic data; A099 and A058 use the word for integrity or a
ledger; A017 encrypts V2X messages; A153 names encrypted updates without a scheme). A111 (masking secure aggregation
next to GAN minority synthesis), A128 (CKKS and SMPC for isolation-forest updates) and A382 (WGAN-GP at the nodes,
secure aggregation and homomorphic encryption named for model parameters) were not read; A612 names AEAD encryption of
UAV messages, not of model updates. Generators named in the abstracts: GAN family, VAE, diffusion, or not named; none is
a marginal or graphical-model synthesizer.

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
| Full text read (5 on 2026-12-11, 2 by the team in 2026-10) | 7 | |
| Full text not read (closed access, no abstract, or ACM refuses automated access) | 6 | |
| Excluded at full text | 2 | B008 RB2 (mixture model by DP variational inference), B021 RB2 (only a DP-GAN is federated) |
| **Included** | **9** | B001-B007, B014, B055 |
| of which read in full | 5 | B002, B005, B006, B014, B055 |
| Unresolved | 2 | B019, B032 |

Data of the 5 read in full: general tabular benchmarks (Adult, NLTCS, BR2000, Fire, Census, Credit Card Fraud, COMPAS,
Diabetes) and, in FLAIM only, the DARPA intrusion benchmark evaluated by workload error and negative log-likelihood.
None uses IoT or MQTT traffic, and none trains a downstream intrusion classifier. The abstracts of the other four
name Twitter and Adult (B004) or no dataset.

## Search C: works citing the dataset paper (Alatram et al. 2023)

| Stage | Count | File |
|---|---:|---|
| Identified: OpenAlex `cites:W4377024351` | 115 | `C_openalex.json` |
| After removing duplicates | 113 | `C_merged.json` |
| Excluded on title and abstract | 69 | RC1 not a primary detection study 42, RC2 other data named 27 |
| Kept: the abstract names the dataset | 2 | |
| Kept: data not named or no abstract | 42 | |
| Full text sought | 44 | `C_fulltext.csv` |
| Full text read | 7 | |
| Excluded at full text (dataset named only in related work or references) | 4 | C018, C024, C085, C095 |
| **Use the dataset, full text read** | **3** | Zhang 2026, Parra 2026, Rudrakar 2025 |
| Use the dataset, full text not read | 4 | Swain 2025, Saiyed 2023, Dandapat 2026, Sunitha 2026 |
| Unresolved, full text not read | 33 | |

With the dataset paper itself, four studies enter the comparison table of Chapter 4.
The earlier snapshot (2026-11-09) counted 103 citing works; the count of 115 is from 2026-12-10.
