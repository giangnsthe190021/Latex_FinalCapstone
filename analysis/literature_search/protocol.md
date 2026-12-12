# Literature search protocol

Written 2026-12-11, before any record was screened. Changes after this point are logged at the end with their date
and reason. The records, the screening decisions and the extraction tables sit next to this file.

## Purpose

The thesis states three things about prior work that depend on a search:

1. Chapter 2, Section 2.1.3: which federated generative intrusion detection studies exist and what privacy protection they
   apply (differential privacy with a formal budget, cryptographic secure aggregation of the client updates) and what they
   measure on minority classes.
2. Chapter 2, Section 2.1.3: which studies extend marginal-based differentially private synthesis to federated or
   distributed data, and on what data they were evaluated.
3. Chapter 4, Section 4.4: which published studies train or test a detector on the DoS/DDoS-MQTT-IoT dataset.

Each statement gets its own search (A, B, C). The original searches of 2026-10-13 (A, B) and 2026-11-09 (C) kept no
search strings or counts, so they are replaced by the searches below.

## Search A: federated generative intrusion detection

- **Sources:** OpenAlex (multi-publisher index, title and abstract), IEEE Xplore (all metadata: title, abstract, index
  terms; export run by a team member because the site refuses automated access), SpringerLink (title field; the site has
  no abstract field), arXiv (title and abstract, API).
- **Years:** 2022 to 2026 (publication year). **Language:** English.
- **Concepts, all required:**
  - F: `federated`
  - I: `"intrusion detection"`
  - G: `GAN OR GANs OR "generative adversarial" OR VAE OR "variational autoencoder" OR "variational auto-encoder" OR
    diffusion OR "generative model" OR "generative AI" OR synthetic OR augmentation`
- **Inclusion (all must hold):**
  - A1 Primary empirical study: proposes or evaluates a method with experiments. Surveys, reviews, position papers and
    theses are excluded.
  - A2 Federated learning over two or more clients whose updates are aggregated.
  - A3 A generative model (GAN, VAE, diffusion model, normalising flow, language model used as a generator, or any model
    that outputs synthetic samples) is trained by the clients, either federated or locally.
  - A4 The model or its samples serve network or host intrusion or attack detection.
- **Exclusion:** the generative model only crafts attacks against the detector (poisoning, evasion); a plain
  (non-variational) autoencoder used only as a detector or feature extractor; generation that is not done by the clients.
- **Extraction:** year, venue, generative model, where it is trained (federated / local only), role (augmentation /
  detection / other), differential privacy (none / noise without a stated budget / formal budget with its value) and where
  it is applied (generator / classifier), protection of the uplink generator updates (none / secure aggregation /
  homomorphic encryption / secure multi-party computation / secret sharing / other), minority-class measure (per class /
  macro / none), datasets, MQTT data used, full text read or abstract only.

## Search B: federated or distributed marginal-based synthesis

- **Sources:** OpenAlex (title and abstract), arXiv (title and abstract, API), ACM Digital Library (if reachable).
- **Years:** 2019 to 2026. **Language:** English.
- **Concepts, all required:**
  - P: `"differential privacy" OR "differentially private"`
  - S: `"synthetic data" OR "data synthesis" OR "synthetic tabular" OR "data release" OR "synthetic dataset"`
  - D: `federated OR distributed OR "multi-party" OR multiparty OR "vertically partitioned" OR "horizontally partitioned"`
  - M: `marginal OR marginals OR "graphical model" OR PrivBayes OR "Private-PGM" OR MST OR AIM OR PrivSyn OR
    "Bayesian network"`
- **Inclusion:** B1 primary study; B2 differentially private synthetic data built from marginals, low-order statistics or
  a probabilistic graphical model; B3 the data are held by two or more parties (horizontal or vertical partition) and are
  not pooled in the clear; B4 an evaluation is reported.
- **Extraction:** method, partition, protection (local DP / distributed DP / secure multi-party computation / secure
  aggregation), datasets, network or intrusion data used, downstream classification and minority classes reported.

## Search C: studies on the DoS/DDoS-MQTT-IoT dataset (forward citations)

- **Sources:** works citing Alatram et al. 2023 (doi:10.1016/j.comnet.2023.109809) in OpenAlex and in Semantic Scholar,
  merged by DOI and title.
- **Inclusion for the comparison table:** C1 the study trains or tests a detector on this dataset; C2 its full text
  could be read at the source (task, input and split must come from the paper itself).
- **Extraction:** task, input, split, reported result, as in `configs/published_results.yaml` of PP-FedData.

## Procedure common to all searches

1. Run each source, save the raw records with the date of the run.
2. Merge the sources and remove duplicates by DOI, then by normalised title.
3. Screen titles and abstracts against the inclusion criteria; record one decision and one reason per record.
   A record without an abstract goes to full-text screening.
4. Screen full texts of the records kept; a record whose full text cannot be reached is counted as such and decided on its
   abstract only if the abstract settles every criterion.
5. Extract the fields above from every included study.
6. Report the count at every stage (identified per source, after deduplication, excluded at title and abstract with
   reasons, full texts sought, not reached, excluded with reasons, included).

One reviewer (the agent working with the team) screened and extracted; the team checks the included lists. This is a
limitation and is stated in the thesis.

## Changes after the start

Logged in the order they were made. Counts are in `flow_counts.md`.

1. arXiv (A and B): the API parser mis-groups long OR lists, so a broad query was fetched (A: `all:federated AND
   all:"intrusion detection"`, 150 records; B: `(abs:"differential privacy" OR abs:"differentially private") AND
   abs:synthetic`, 731 records) and the remaining concepts and years were applied to title and abstract locally.
2. Title and abstract screening (A, B, C): a record whose abstract leaves a criterion unclear is coded `ft` and goes to
   the full-text stage, like a record without an abstract.
3. Records without an abstract whose title alone shows a review, a dataset record or another field were excluded at the
   title stage (A and C), a deviation from step 3 of the common procedure.
4. SpringerLink offers no abstract field in its advanced search: the strings of A were applied to the title field only.
5. IEEE Xplore: on 2026-12-10 it refused scripted access (HTTP 420) and its search page returned an error in the
   browser, so at first only the IEEE records indexed by OpenAlex were screened. On 2026-12-11 the search ran in the
   team's Chrome browser, driven by the reviewer with the team's permission: all metadata, years 2022-2026, 560 results,
   exported as RIS with abstracts in six files of at most 100 records (`ieee_ris/`, converted to `A_ieee.json`). The
   records were added to `A_merged.json` without renumbering: 94 matched existing records by DOI, 466 are new
   (A359-A824). Two IEEE book index pages share a title but not a DOI and were kept apart. No full text could be read on
   IEEE Xplore: the browser has no subscription access, and OpenAlex lists all 15 IEEE papers sought as closed.
6. ACM Digital Library was not searched for B (automated access refused); ACM records come from OpenAlex.
7. Semantic Scholar was not used for C (constant HTTP 429): C uses OpenAlex only.
8. Other sources: salim2025 (A), cited by the earlier review and missed by OpenAlex, arXiv and SpringerLink because it
   says "threat detection"; IEEE Xplore found it on 2026-12-11 (record A423), so it is now counted as found by the
   search and A has no record from other sources. B055 (Fu et al., USENIX Security 2026), found through its software
   record B013.
9. Two-tier extraction: in A, full texts were sought only for the 26 kept records (22 before IEEE Xplore, 4 among its
   new records) that name DP or a cryptographic mechanism in the title or abstract, because only these bear on the
   privacy claims; the other kept records are coded
   from the abstract, and those coded `ft` stay unresolved. In B and C all kept records were sought.
10. A full text behind a CAPTCHA, a login page or a closed access is counted as not read; no CAPTCHA was solved.
11. Full texts read earlier by the team (yao2024, he2023, jiao2025, hamouda2024, salim2025, maddock2024, pentyala2024,
    zhang2026, parra2026) were not re-read; their extraction comes from that reading.
12. Title and abstract screening of the 466 new IEEE Xplore records (2026-12-11, `A_screen_ta_ieee.json`): IEEE Xplore
    also searches its index terms, so 462 of them lack one of the concepts F, I or G in title and abstract. Keyword rules
    sorted them (field `bucket`): the 180 records with no abstract, a review-like title or abstract, all three concepts,
    or a near term (collaborative or distributed learning; generate, autoencoder, SMOTE, LLM, transformer, GAN or VAE
    inside a name; intrusion, attack, anomaly or threat detection, malware, DoS) were read; the other 286 got the code of
    the first criterion that their title and abstract do not show (R2 no federated learning, R3 no generative model,
    R4 no intrusion or attack detection, R1 book index pages without abstract). Five rule codes were changed after the
    titles and abstracts were checked (A508, A612, A618, A643, A775). A retraction notice (A391) is excluded with R1.
13. A158 is open access (OpenAlex: gold), but ScienceDirect showed a CAPTCHA again on 2026-12-11; it was not solved and
    the full text stays not read. The scripts that produced the merged list, the screening codes and the extraction
    table are in `scripts/`.
14. Full texts supplied by the team (2026-12-12): the team obtained 38 PDFs of records whose full text had not been
    read (folder outside this repository, not committed) and they were read in full with pdftotext. A: A007, A010,
    A038, A075, A111, A123, A128, A158 and A382; A128 and A158 are excluded with R3 at full text, because neither paper
    says that the clients train the generator (the same reading as A114). B: B003 (the authors' preprint of the TDSC
    paper, same authors and title), B019 and B032; B032 is excluded with RB2 (it releases contingency tables by
    randomised response for independence tests and generates no synthetic records). The file supplied for B007 is
    another paper with the same title (IJPREMS 2025, doi 10.58257/IJPREMS42857), so B007 stays not read. C: 25 records;
    11 use the dataset, 14 name it only in related work, a table or the reference list, or cite the dataset paper for
    another dataset (C010 for MQTTset, C054 for a Kaggle MQTT dataset, C061 for MQTT-IoT-IDS2020); these are excluded
    with RC2. C066 reports the same scores as C022 (same three authors).
