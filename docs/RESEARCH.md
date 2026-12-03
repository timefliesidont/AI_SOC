# Research notes

## Step 1 feasibility scan — 2026-12-03

These notes cover selected sections and release documentation for candidate directions. Source findings below are external evidence. The project implications are preliminary interpretations.

### S1 — Base survey

Srinivas, S., Kirk, B., Zendejas, J., Espino, M., Boskovich, M., Bari, A., Dajani, K., & Alzahrani, N. (5 November 2025). *AI-Augmented SOC: A Survey of LLMs and Agents for Security Automation*. Journal of Cybersecurity and Privacy, 5(4), 95. DOI 10.3390/jcp5040095. The handoff included a local copy at `sources/base.pdf`. CC BY 4.0. [Publisher text](https://www.mdpi.com/2624-800X/5/4/95)

- **Source.** Sections 2, 3.1–3.2, 4 and 7 describe a PRISMA-style review of 105 papers, a taxonomy spanning eight SOC functions, and five levels of SOC autonomy. Level 1 describes analyst-controlled decision support. The survey synthesized existing evaluations and created no new dataset. Section 7 notes inconsistent datasets, labels and metrics, and limited transfer from simulated settings to operational SOCs.
- **Project implication.** Use the taxonomy to distinguish raw event analysis from triage of existing alerts and the autonomy model to situate a proposed analyst-assistance study. Performance figures from the survey need primary-source verification before comparison.

### S3 — Raw authentication telemetry

Kent, A. D. (2015). *Comprehensive, Multi-Source Cyber-Security Events* [Data set]. Los Alamos National Laboratory. DOI: 10.17021/1179829. [LANL release, file descriptions, access and license](https://csr.lanl.gov/data/cyber1/)

- **Source.** The data card documents 58 days of de-identified events and a separate list of known compromise events drawn from authentication telemetry. The authentication archive is listed at 7.2 GB compressed. The release requests an email and use description and states a waiver of copyright and related rights. This is a data release with no baseline result reported on the card.
- **Project implication.** Candidate for event ranking. Known compromise events provide a positive reference for an authentication study, with incomplete information about negatives. Access and manageable subsets would need checking.

### S4–S5 — Published alerts and incident phase labels

Landauer, M., Skopik, F., & Wurzenberger, M. (13 August 2024). *Introducing a New Alert Data Set for Multi-Step Attack Analysis*. Proceedings of CSET 2024, pp. 41–53. DOI: 10.1145/3675741.3675748. [Proceedings paper](https://doi.org/10.1145/3675741.3675748), [author-hosted full text](https://www.skopik.at/ait/2024_cset.pdf)

Landauer, M., Skopik, F., & Wurzenberger, M. (18 August 2023). *AIT Alert Data Set* (Version 1) [Data set]. Zenodo. DOI: 10.5281/zenodo.8263181. CC BY 4.0. [Dataset release, Files and Rights](https://zenodo.org/records/8263181)

- **Source.** Paper §§3.3–3.4 apply three detectors to eight testbed scenarios from AIT-LDSv2 and describe time-based and event-matched labels. The dataset record lists JSON alerts and a CSV of phase start and end times. Paper §§4–6 and Table 1 report average alert volume reductions of 97.73% for SAGE and 98.93% for aggregation after prefiltering. These measure volume reduction in that setup. Event matching inherits incomplete coverage from the log labels, and alerts unrelated to a phase can occur within its time window.
- **Project implication.** The release is a candidate for incident timelines and a possible source of related evidence for triage. Confirm which event associations are distributed or derivable and whether a defensible set of alert-level positives and negatives can be verified. Scope generalization to testbed scenarios if this corpus is selected.

### S6–S7 — Prior LLM triage comparison

Rieger, M., Shah, A., Alam, A., & Hossain, M. J. (online 15 June 2026). *Possibilities and limitations of using large language models (LLMs) for alert classification and prioritisation in security operations centers (SOCs)*. Expert Systems with Applications, 331(C), 133194. DOI: 10.1016/j.eswa.2026.133194. [Publisher abstract](https://www.sciencedirect.com/science/article/pii/S0957417426021032), [institutional citation and rights](https://eprints.ncl.ac.uk/313125)

Rieger, M. (2025, as cited in the README). *LLM-SOC-Alert-Triage* [Research artifact]. GitHub. Repository license: MIT. [Author artifact](https://github.com/c0deing/llm-soc-alert-triage)

- **Source.** The publisher abstract and artifact README (Overview, Methodology, Dataset and Results) describe eight LLMs classifying 178 manually labeled simulated alerts and assigning four priority levels. The artifact lists 104 true and 74 false positives. Its best-recall binary result, 96.15% for Olmo 3, also had a 90.54% false-positive rate. Five alerts were labeled Critical. The publisher full text did not open in this scan. The institutional record lists the paper under CC BY-NC-ND 4.0 and says data are available on request. The separate MIT-licensed artifact lists raw and preprocessed alert files.
- **Project implication.** The small corpus is a candidate for evaluating binary triage. Verify coverage of independent supporting telemetry, correspondence to the published data, and terms for any reused records. Repeating LLM classification or prioritization alone is already represented in this prior work.

### S8 — Prior multi-agent triage

Wei, B., Tay, Y. S., Liu, H., Pan, J., Luo, K., Zhu, Z., & Jordan, C. (30 September 2025, v1). *CORTEX: Collaborative LLM Agents for High-Stakes Alert Triage*. arXiv preprint 2510.00311. [Preprint](https://arxiv.org/abs/2510.00311)

- **Source.** The abstract and §1 describe specialized roles for behavior analysis, evidence collection and synthesis. The authors report production investigation traces across more than ten scenarios and improvements in false positives and investigation quality over single-agent comparisons. Detailed evaluation and artifact availability or reuse rights are unverified in this scan.
- **Project implication.** The paper is a prior-work anchor for comparing one investigator against several. The availability of a reusable corpus with comparable process-level labels is an open feasibility question.

**Deferred checks.** The user-supplied reference implementation (S2) remains uninspected. The scan used publication text, source documentation and artifact metadata. Dataset rows, split feasibility and experimental behavior remain unverified.

## Step 1 follow-up — Training and academic scope — 2026-12-03

### S9 — Learned contextual triage

van Ede, T., Aghakhani, H., Spahn, N., Bortolameotti, R., Cova, M., Continella, A., van Steen, M., Peter, A., Kruegel, C., & Vigna, G. (27 July 2022). *DEEPCASE: Semi-Supervised Contextual Analysis of Security Events*. IEEE Symposium on Security and Privacy, pp. 522–539. DOI: 10.1109/SP46214.2022.9833671. [Proceedings text](https://sites.cs.ucsb.edu/~vigna/publications/2022_SP_DeepCASE.pdf), [author artifact and data access](https://github.com/Thijsvanede/DeepCASE)

- **Source.** Sections I, III and IV describe learning representations of events and their preceding context, grouping similar sequences and obtaining analyst judgments on groups. The paper reports an estimated workload reduction of 90.53% in its five-month enterprise dataset of events from 20 organizations. It also uses a synthetic evaluation. The artifact lists an MIT license for its repository and says the Lastline data are unavailable under an NDA.
- **Project implication.** Learning from pre-alert context is established prior work. The proposed alert-only versus context comparison with a small supervised model is an empirical study of that signal on a verified corpus. The reported workload number depends on the paper's workload proxy and data.

### S10 — Fine-tuned language models for alert classification

Khanna, A., Nandan, M., Popa, C. V., Pujol-Roig, J., Bolocan, D., Vasilie, L., Apostu, A., Helwig, C., Gaman, M., Brautbar, M., Raff, E., Midler, C., & Krasser, S. (30 July 2026). *Cybersecurity Detection Classification with Reasoning-enabled Language Models* (v1). arXiv preprint 2607.28460. [Preprint](https://arxiv.org/abs/2607.28460v1)

- **Source.** The abstract, Methods and Experiments describe optimization, self-training and reinforcement learning for a reasoning model, plus a separately trained correctness calibrator. The evaluation uses human-labeled Windows endpoint detections collected across consecutive weeks at one SOC. The authors report 82.6% test accuracy and, at their selected high-precision operating points, gains of 43.0 and 18.3 percentage points in benign and malicious recall versus a direct-label classifier. They report training and inference on 32 B200 GPUs. Data and model artifact access or reuse rights remain unverified.
- **Project implication.** Targeted LLM training is a valid research path with a substantial data and compute example in the literature. A local supervised classifier with a frozen LLM is a different experiment. The preprint's scale and operating points do not establish requirements or expected results for this project.

### S11 — Deferral in SOC triage

Şahin, F., & Mert, N. S. (9 September 2026). *Dual-Threshold Conformal Deferral for Trustworthy Security Alert Triage*. Electronics, 15(18), 4084. DOI: 10.3390/electronics15184084. CC BY 4.0 for the article. [Publisher text](https://www.mdpi.com/2079-9292/15/18/4084)

- **Source.** The abstract and §§3–5 describe two calibrated thresholds with a deferral region, evaluated using a simulated investigation agent and classifiers trained on CIC-IDS2017 and tested under shift on CSE-CIC-IDS2018. The paper also uses UNSW-NB15 in its simulated-agent evaluation. The pooled evaluation across ten policies reports 73.7% automated decisions at the stated 1% target per class. The authors restrict this estimate to that mixture. They report sharply higher deferral under dataset shift after recalibration, and open-weight LLM substitutes for analysts failed their specified criterion.
- **Project implication.** A deferred decision and confidence threshold are existing ideas. Any project comparison should account for the analyst work deferred cases represent and avoid transferring the paper's guarantees to differently sampled data. The underlying corpora are cited in the data availability statement, and their reuse conditions would need separate review if considered.

### S12 — Risk and coverage under abstention

Geifman, Y., & El-Yaniv, R. (2017). *Selective Classification for Deep Neural Networks*. Advances in Neural Information Processing Systems 30. [Proceedings paper](https://papers.neurips.cc/paper/2017/file/4a8423d5e91fda00bb7e46540e2b0cf1-Paper.pdf)

- **Source.** Sections 1–2 and the abstract define risk among classified cases and coverage across all cases. The method learns a rejection rule for an existing network and is evaluated on CIFAR-10, CIFAR-100 and ImageNet. At one ImageNet operating point the authors report nearly 60% coverage while bounding top-5 error at 2% with 99.9% confidence under their setup. No software or data reuse was assessed.
- **Project implication.** If deferral is tested, report both error and the fraction receiving a model decision, alongside missed attack alerts and review work. The cited experiment concerns image classification and does not establish SOC performance.

## Step 1 follow-up — Alternatives to alert triage — 2026-12-03

### S13 — AIT-ADS author CSV artifact

Landauer, M., Skopik, F., & Wurzenberger, M. (associated paper published 2024). *AIT Alert Data Set: Scripts to generate and analyze the AIT alert data set* [Research artifact]. GitHub, `ait-aecid/alert-data-set`. [README, Analysis and repository license](https://github.com/ait-aecid/alert-data-set), [CSV archive listing](https://github.com/ait-aecid/alert-data-set/tree/main/alerts_csv)

- **Source.** The README Analysis section shows a CSV schema with time, detector name, entity fields and distinct `time_label` and `event_label` fields. The repository lists an `alerts_csv.zip` artifact and a GPL-3.0 repository license. This artifact documents produced records and analysis output. The paper in S4 reports evaluation results, and the separately published Zenodo data in S5 carries CC BY 4.0.
- **Project implication.** The released CSV is a practical feasibility lead. Reconcile its event labels with the upstream selective matching process described in S4 and verify coverage of distinct episodes and background distractors. An unassigned event label is insufficient evidence of a negative. Archive contents and the reuse terms applying to each artifact remain to be checked before use.

### S14 — Anchor-based incident reconstruction

Alsaheel, A., Nan, Y., Ma, S., Yu, L., Walkup, G., Celik, Z. B., Zhang, X., & Xu, D. (August 2021). *ATLAS: A Sequence-based Learning Approach for Attack Investigation*. 30th USENIX Security Symposium, pp. 3005–3022. [USENIX paper](https://www.usenix.org/conference/usenixsecurity21/presentation/alsaheel), [author artifact](https://github.com/purseclab/ATLAS)

- **Source.** The abstract and the paper's sequence extraction discussion describe starting from a suspicious event, generating candidate sequences from an audit-log provenance graph, learning to select related nodes, and combining selected nodes into an incident account. The paper reports 91.06% mean precision, 97.29% recall and 93.76% F1 on ten emulated cases. The method uses known attack entities to build reference sequences. The author repository lists raw and preprocessed audit records and an Apache-2.0 repository license.
- **Project implication.** This establishes prior work and provides a separate benchmark lead for anchor-based selection. The study metrics use its own labels and environment. Verify labels, test-case independence and any log-specific terms before reuse. Audit-log cases cannot be assumed to support the multi-detector dropout experiment.

### S15–S16 — Prior sequence modeling and missing-event evaluation

Nadeem, A., Verwer, S. E., Moskal, S., & Yang, S. J. (March–April 2022 issue). *Alert-Driven Attack Graph Generation Using S-PDFA*. IEEE Transactions on Dependable and Secure Computing, 19(2), 731–746. DOI: 10.1109/TDSC.2021.3117348. [Institutional publication record](https://research.tudelft.nl/en/publications/alert-driven-attack-graph-generation-using-s-pdfa/), [paper](https://pure.tudelft.nl/ws/portalfiles/portal/126188858/Alert_Driven_Attack_Graph_Generation_Using_S_PDFA.pdf)

Mouwen, D., Verwer, S., & Nadeem, A. (15 June 2022). *Robust Attack Graph Generation*. LearnAut workshop paper, arXiv:2206.07776. [Preprint](https://arxiv.org/abs/2206.07776)

- **Sources.** The SAGE abstract and evaluation describe fitting a probabilistic automaton to time-ordered alerts and extracting graphs by victim and objective. The authors report reducing more than 330,000 alerts from three competition datasets to 93 graphs. The evaluation notes limited independent progression ground truth. Mouwen et al. §§5.2–5.4 align perturbed intrusion-alert sequences to learned automata and report a 49% smaller learned model and stronger fit to training sequences. Their verification cases include selected sequence edits. Claims apply to their datasets and metrics. No code or data were reused, and the reuse terms of associated artifacts remain unverified.
- **Project implication.** Both learned graph generation and missing-event stress tests have precedent. The proposed test asks how simulated loss of one detector changes recovery of independently labeled evidence for a particular held-out incident, which requires usable references and enough independent cases.

### S17–S18 — Technique attribution dataset and benchmark

Landauer, M., Hotwagner, W., Boenke, T., Skopik, F., & Wurzenberger, M. (26 August 2026). *CAM-LDS: cyber attack manifestations for automatic interpretation of system logs and security alerts*. International Journal of Information Security, 25, article 148. DOI: 10.1007/s10207-026-01318-x. CC BY 4.0. [Publisher text](https://link.springer.com/article/10.1007/s10207-026-01318-x)

Landauer, M., Hotwagner, W., Boenke, T., Skopik, F., & Wurzenberger, M. (4 March 2026). *Cyber Attack Manifestations – Log Data Set (CAM-LDS)* (v2) [Data set]. Zenodo. DOI: 10.5281/zenodo.18861762. CC BY 4.0. [Versioned release](https://zenodo.org/records/18861762)

- **Source.** The abstract, §5.2.2 and dataset release describe simulated Linux cases spanning seven scenarios, 81 ATT&CK techniques and 18 host or network data sources. The LLM study uses temporally selected log excerpts for 198 known steps. Its best model had a correct technique at rank one for 41.8% of cases and in its top ten for 67.2%. The sample construction provides known-step context and temporal association, with limited evidence for the background noise or label coverage of real SOC queues.
- **Project implication.** Technique attribution provides more direct reference labels for a narrower prediction task. Ranking techniques within already bounded cases is distinct from evaluating incident membership. A learned classifier would still require a split that supports the intended task, including scrutiny of rare and unseen techniques.

## Step 1 data audit — Option C — 2026-12-03

**Source clarification.** S4 §3.1 describes eight scenarios running variants of two recurring cases, including the main multi-step sequence. S4 §3.4 describes matching AMiner and Wazuh to labeled underlying log entries and matching Suricata through network-flow evidence. It warns that coverage inherits limits of the upstream labels. S13 documents separate `time_label` and `event_label` fields. The author CSV construction uses the Wazuh agent or AMiner identifier for the reported IP. [CSET paper](https://doi.org/10.1145/3675741.3675748) · [Author export implementation](https://github.com/ait-aecid/alert-data-set/blob/main/analyze.py)

**Observed in this audit.** The full CSV and raw JSON archives cover 2,655,821 alert rows from three detectors across eight scenarios. All three checked row-order fields matched between archives across all scenarios. Every main sequence contains in-window event-labeled records from at least two detectors. Of 63 main phase windows, 49 had in-window event-labeled rows and 35 had such rows from at least two detectors. One signature contributed 86.4% of all event-labeled rows. There were 19,543 in-window alert rows without an event label and 72,212 event-labeled rows marked outside all time windows. The latter reflects disagreement between the two label mechanisms and is not a measured error rate. The audit record contains counting rules, hashes, commands and raw aggregate output. [Reproducible audit](../experiments/2026-12-03-dataset-feasibility/README.md)

**Interpretation.** AIT-ADS allows paired archive-level source-removal studies with incident grouping by scenario. The eight scenarios are variants of a common sequence. The audit verifies archive-level coverage and evidence pointers, leaving reference completeness, attribution to individual incidents, and defensible same-window negatives open. The inspected ATLAS M1 archive contains prepared audit logs and malicious-label files, supporting a different evidence-recovery task if needed.

## Step 2 — Focused literature review, 2026-12-03

The [literature review](LITERATURE_REVIEW.md) contains the comparison matrix, ten paper-level summaries, source citations and artifact checks, reported numeric outcomes, research positioning, proposed evaluation, limitations and figures. It expands S4–S5 and S13–S16 with S19–S24. The source audit and author-reported outcomes remain separate.

- **Verified prior work.** ATLAS and other approaches use a supplied investigative clue. SAGE learns and summarizes alert sequences. AlertBERT tests learned grouping on augmented AIT-ADS. Ning et al. intentionally remove a selected alert type, and SAAT verifies recovery of edited automaton traces. SherAgent examines naturally incomplete enterprise evidence. MotifTrace and LODESTONE already report ranked inspection and evidence visibility or coverage. [Comparison and individual sources](LITERATURE_REVIEW.md#comparison-matrix)
- **Interpretation.** The reviewed evaluations do not directly answer the accepted fixed-budget AIT-ADS question with a paired full-detector mask and a fixed scenario reference. Alert deletion, investigation ranking and observability have precedent, and the measured prior-work rates cannot be treated as an equal-task baseline. [Research gap](LITERATURE_REVIEW.md#research-gap-and-contribution)
- **Accepted contribution framing.** Use the same anchor, archival review window and budget for each method and source condition. Separate how much known evidence is still visible from how much the method identifies. Make the reference and experimental conditions auditable. The user approved this empirical positioning and bounded manual distractor review. Performance and adjudication protocol remain open. [Proposed methodology](LITERATURE_REVIEW.md#proposed-methodology-within-the-accepted-scope) · [D011](DECISIONS.md#d011--research-positioning-and-evidence-labeling--accepted-2026-12-03)

## Step 4 — Technical evidence informing the architecture, 2026-12-03

- **Official documentation.** Flask integrates Jinja rendering and explains HTML autoescaping. Streamlit forms can submit a group of inputs together to control reruns. FastAPI supports OpenAPI and schema documentation. SQLite's planner describes how matching multi-column indexes support lookup and ordering, and Python's SQLite module supplies a read-only URI example. DuckDB documents projection and filter pushdown with Parquet. scikit-learn documents regularized logistic regression and warns that loading pickle-based artifacts can execute code. [Technical reference register](../sources/README.md#step-4-technical-references)
- **Project interpretation.** A local browser adapter and offline runner can share one replay engine. An indexed read-only snapshot fits the bounded evidence and provenance lookups. Offline fitting with a small, explicitly serialized scorer is a candidate for traceable comparisons. These are design judgments based on documented capabilities and the dataset audit. Import footprint, latency and ranking performance remain unmeasured. [Architecture alternatives and boundaries](HLD.md) · [D013](DECISIONS.md#d013--local-application-and-core-stack--accepted-2026-12-03)

- **Cloud training feasibility.** Google documents standard Colab runtimes, variable quotas and finite runtime lifetimes, and separate configurable CPU VM families. The local host reports an M1 Air with 8 GB memory. The accepted portability design uses an outer-training-fold feature bundle as the CPU trainer input and numeric scorer artifacts for local inference. Fit time, feature generation memory and suitable CPU/RAM resources remain to be measured. [Colab FAQ](https://research.google.com/colaboratory/faq.html) · [Compute Engine machine families](https://docs.cloud.google.com/compute/docs/machine-resource) · [Portable fit design](HLD.md#portable-offline-training)

## Step 6 — Evaluation design evidence, 2026-12-03

- **S4–S5, S13 revisited.** Landauer, Skopik, and Wurzenberger's CSET paper (§§3.2–3.4, Fig. 2 and Appendix B), Zenodo v1 and the author export logic (`get_ts_label`, event-matching branches and write loops) document separate time and event labels, partial underlying source coverage, time-delayed alerts, detector dependencies and repeated alerts. The export can reduce multiple source labels to one priority token. AIT evaluates its own alert aggregation using temporal proximity and similarity. The Step 6 inference is to use a conservative crosswalk and group same-second repeats for the primary budget, with individual rows as sensitivity. The study checks availability of archived detector output, with possible dependent alerts remaining. Release terms and the author artifact's separate license listing are in the audit. [CSET paper](https://doi.org/10.1145/3675741.3675748) · [Release](https://zenodo.org/records/8263181) · [Export logic](https://github.com/ait-aecid/alert-data-set/blob/main/analyze.py) · [Audit](../experiments/2026-12-03-dataset-feasibility/README.md)
- **S16, S19 and S21 revisited.** Mouwen et al. (2022, §§5.1–5.4 and Table 3) report trace recovery after controlled symbol changes on CPTC-2018. Ning et al. (2004, §4 and Figs. 7–10) remove a selected alert type in DARPA evaluation traces. Karner et al. (2026, §4.1 and Table 2) partition AIT by scenario, discuss the shared attack template and use a 4/2/2 split on their benchmark. These motivate source-specific masks, grouped splits and temporal controls. Their metrics and outcome rates do not measure our budgeted evidence recovery. Full citations, methods and caveats are in the earlier review. [Literature matrix](LITERATURE_REVIEW.md#comparison-matrix)
- **Step 6 observation.** The normalized export and phase CSV matched their pinned digests. A read-only strict-label proxy selected both timing strata across all eight scenarios, with 103–4,722 reference groups per potential case and 4–6 distinct phase names. Seven early anchors used Suricata and all later anchors used AMiner under the proxy rule. The proxy excluded the anchor group and used the proposed window. Raw source identity, mixed groups, negative yield and scorer outcomes remain unverified. [Method and per-case observations](../experiments/2026-12-03-dataset-feasibility/README.md#step-6-normalized-case-feasibility)

### S25 — Incomplete relevance judgments

Buckley, C., & Voorhees, E. M. (July 2004). *Retrieval evaluation with incomplete information*. Proceedings of SIGIR 2004, 25–32. DOI 10.1145/1008992.1009000. §§2–5, Table 1 and Figs. 2–3. [Proceedings PDF hosted by NIST](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=150469)

**Source.** The authors reduce pooled judgment sets in TREC-8, TREC-10 and TREC-12 to study ranking stability. Their preference measure considers judged relevant and nonrelevant documents and preserves relative system order better in several incomplete-judgment settings than conventional measures. They discuss effectiveness metric instability for very small relevant sets and dependence on pool composition. **Application.** Separate AIT unknowns and verified unrelated evidence, and publish documented recovery and precision bounds. The proposed output pool serves a bounded audit and its coverage and selection bias are reported. The paper's bpref result does not validate using bpref on our archive. Cite the source and reuse no text, code or TREC data.

### S26 — Nested model selection

Cawley, G. C., & Talbot, N. L. C. (July 2010). *On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation*. Journal of Machine Learning Research, 11(70), 2079–2107. §§4–6 and Table 8. [JMLR paper](https://www.jmlr.org/papers/v11/cawley10a.html)

**Source.** The authors show variance-induced overfitting in model selection and compare internal and external cross-validation selection using experiments with kernel methods and 13 benchmark data sets. Table 8 reports an optimistically biased external selection estimate where selection sees the entire design set. The experiment is on benchmark classifier datasets and does not address correlated SOC scenarios specifically. **Application.** Treat training plus hyperparameter selection as the evaluated procedure, and restrict selection to the corresponding outer development groups. Keep descriptive reporting for the eight related scenarios. Reuse the general method with citation and no author code or data.

### S27 — Discounted ranking gain

Järvelin, K., & Kekäläinen, J. (October 2002). *Cumulated gain-based evaluation of IR techniques*. ACM Transactions on Information Systems, 20(4), 422–446. DOI 10.1145/582415.582418. §§2.2–2.3, 3.1–3.2 and Fig. 2. [Journal record](https://doi.org/10.1145/582415.582418) · [Paper copy](https://faculty.cc.gatech.edu/~zha/CS8803WST/dcg.pdf)

**Source.** The authors discount gains for lower ranks, compare actual gains to ideal rankings and illustrate the measures using a 20-query TREC-7 sample with four-level judgments. The method gives more credit to highly ranked relevant documents. Its illustrative experiments rely on pooled topical judgements for text retrieval. **Application.** Use binary documented gains with a specified rank-plus-one discount, normalized to the visible documented ideal in the current condition. This is an adaptation to incomplete AIT labels with budgeted review, reported alongside the fixed-reference metric. No upstream code, figures or corpus data are reused.

## Step 7 — Raw-anchor and label-availability preflight, 2026-12-04

**Source cross-check.** S4 §§3.1 and 3.4 describe the main scenario and the distinct DNS incident, and the source-dependent event matching. S13's `analyze.py` reads Suricata's nested event time and the final AMiner detection timestamp for the export. Its harrison DNS branch matches a raw query name to source event labels for the separate incident. This supports checking raw timestamps and treating only corroborated other-incident records as evidence of case-specific unrelatedness. It gives no blanket negative label to routine-looking signatures. [AIT-ADS paper](https://doi.org/10.1145/3675741.3675748) · [Author export logic](https://github.com/ait-aecid/alert-data-set/blob/main/analyze.py)

**Observed.** All three input digests matched. All 16 candidate anchors matched the expected raw detector, reporting address, timestamp and description, with the expected source evidence field available. All 306,635 Suricata records had parseable endpoint pairs. The base distractor sample supplied 24 distinct evidence-backed candidate groups by the conservative screen. Excluding any two scenarios yielded a minimum of 10. With the exploratory reserve the minimum rose to 58 groups. These are feasibility counts. The pre-fit review layer is still to be adjudicated and frozen. [Reproduction and per-scenario counts](../experiments/2026-12-04-implementation-preflight/README.md)

**Interpretation and approved implication.** Candidate provenance supports the two-anchor design, with mostly Suricata early clues and AMiner later clues. The strong overlap with recurring update records is a limitation on the reserve, and the class floor must still pass on formally verified labels. The approved reserve supplements the bounded training review. Clock and record checks do not independently relabel all available evidence. [D020](DECISIONS.md#d020--bounded-pre-fit-negative-reserve--accepted-2026-12-04)

**Dependency evidence.** Official releases for Flask, scikit-learn, pytest, Matplotlib, and Hatchling show Python 3.12-compatible requirements or published wheels on the relevant target platforms. The locked-version estimator documentation defines the intended L2 `lbfgs` entry point. Astral documents locked sync behavior. This checks the feasibility of the proposed dependency pins. The complete cross-platform lock and smoke imports remain implementation tasks. [Step 7 technical sources](../sources/README.md#step-7-implementation-planning)

## Step 8 M0 — Lock and wheel verification, 2026-12-04

**Technical source.** Astral, *uv* 0.13.12, published 1 December 2026. PyPI Files and License, and Astral's *Configuring projects* and *Commands* sections on platform markers, `uv sync` and system certificates. The release supplies wheel tags and hashes under MIT or Apache-2.0. The docs describe platform-specific installation flags and selecting the native certificate store. [Release](https://pypi.org/project/uv/0.13.12/) · [Project configuration](https://docs.astral.sh/uv/concepts/projects/config/#limited-resolution-environments) · [Sync reference](https://docs.astral.sh/uv/reference/cli/#uv-sync)

**Observed application and limitation.** M0 verified the uv wheel hash and used locked native installs and imports on macOS. A second sync targeted manylinux 2.28 x86-64 with builds disabled. Cross-installation tests wheel availability, and native Linux execution and numeric parity require their own runs. These are engineering checks with no dataset scoring. [M0 evidence](../experiments/2026-12-04-m0-environment-contracts/README.md)

## Step 8 M1 — Author export cross-check, 2026-12-04

**Technical source.** The AIT author export script (S13, `analyze.py`, Wazuh and AMiner loops) writes the Wazuh/Suricata block before AMiner within a scenario. It writes integer event seconds and selects Wazuh time using several source-dependent branches. Suricata carries a nested timestamp and AMiner supplies the last detection timestamp. The raw release is S5 and the normalized author artifact is S13. [Author export logic](https://github.com/ait-aecid/alert-data-set/blob/main/analyze.py#L1300-L1553) · [Source terms](../experiments/2026-12-03-dataset-feasibility/README.md#inputs-and-reproduction)

**Project application.** M1 joins physical rows with checks on description, reporting IP, detector and counts, and checks raw timestamp agreement for Suricata and AMiner. The Wazuh result retains the export's integer second and raw bytes for later inspection. The work checks source correspondence and introduces no reuse of author code or redistribution of alert records. [M1 runbook](../experiments/2026-12-04-m1-ait-snapshot/README.md)

## Step 8 M3 — Initial adjudication source cross-check, 2026-12-04

**Source evidence.** Landauer, Skopik, and Wurzenberger, *Introducing a New Alert Data Set for Multi-Step Attack Analysis*, CSET 2024, §§3.3–3.4. The paper describes the simulated background, including ClamAV update activity, and the separate DNS transfer incident. It also describes matching source log and flow events to alerts and the resulting dependence on upstream label coverage. [Author PDF](https://www.skopik.at/ait/2024_cset.pdf) · [DOI](https://doi.org/10.1145/3675741.3675748)

**Project application and limits.** The initial review checked specific update messages and separately attributed DNS records against their archived context. Exact timestamp, endpoint and signature agreement supported attribution for corresponding records emitted by different detectors. Routine-looking signatures and missing publisher labels alone were insufficient. This was a first pass by an AI reviewer. The blinded repeat is pending. [M3 audit record](../experiments/2026-12-04-m3-pre-fit/README.md#initial-review-and-verification)
