# Source register

S1. Srinivas, S.; Kirk, B.; Zendejas, J.; Espino, M.; Boskovich, M.; Bari, A.; Dajani, K.; Alzahrani, N. (2025). *AI-Augmented SOC: A Survey of LLMs and Agents for Security Automation*. Journal of Cybersecurity and Privacy, 5, 95. Published 5 November 2025. CC BY 4.0 per paper. The supplied copy at `base.pdf` is local. [Publisher copy and DOI](https://doi.org/10.3390/jcp5040095)

S2. https://github.com/zhadyz/AI_SOC — user-supplied reference project, recorded in `A-reference-project-of-the-paper.txt`. Contents, license, relationship to S1, and suitability not yet verified. Inspect before relying on it.

## Step 1 sources

Accessed 2026-12-03. S1 was consulted via the publisher text for §§2, 3.1–3.2, 4 and 7. See `docs/RESEARCH.md` and `docs/LITERATURE_REVIEW.md` for methods, findings, limitations and project relevance. S3–S24 are remote references.

| ID | Source | Sections or material consulted |
|---|---|---|
| S3 | Kent (2015), *Comprehensive, Multi-Source Cyber-Security Events*, LANL. [Dataset](https://csr.lanl.gov/data/cyber1/) | File descriptions, access, citation and license |
| S4 | Landauer, Skopik & Wurzenberger (2024), *Introducing a New Alert Data Set for Multi-Step Attack Analysis*, CSET. [DOI](https://doi.org/10.1145/3675741.3675748) | §§3.3–3.4, 4–6 and Table 1 |
| S5 | Landauer, Skopik & Wurzenberger (2023), *AIT Alert Data Set*, version 1. [Zenodo release](https://zenodo.org/records/8263181) | Description, files and rights |
| S6 | Rieger, Shah, Alam & Hossain (2026), *Possibilities and limitations of using large language models (LLMs) for alert classification and prioritisation in security operations centers (SOCs)*. [DOI](https://doi.org/10.1016/j.eswa.2026.133194) | Publisher abstract and institutional publication record |
| S7 | Rieger (2025), *LLM-SOC-Alert-Triage*. [Author artifact](https://github.com/c0deing/llm-soc-alert-triage) | README methodology, dataset, results and license |
| S8 | Wei et al. (2025), *CORTEX: Collaborative LLM Agents for High-Stakes Alert Triage*. [arXiv preprint](https://arxiv.org/abs/2510.00311) | Abstract and introduction |
| S9 | van Ede et al. (2022), *DEEPCASE: Semi-Supervised Contextual Analysis of Security Events*. [DOI](https://doi.org/10.1109/SP46214.2022.9833671) | §§I, III–IV and [author artifact](https://github.com/Thijsvanede/DeepCASE) |
| S10 | Khanna et al. (2026), *Cybersecurity Detection Classification with Reasoning-enabled Language Models*. [arXiv v1](https://arxiv.org/abs/2607.28460v1) | Abstract, Methods and Experiments |
| S11 | Şahin & Mert (2026), *Dual-Threshold Conformal Deferral for Trustworthy Security Alert Triage*. [DOI](https://doi.org/10.3390/electronics15184084) | Abstract, §§3–5 and Data Availability Statement |
| S12 | Geifman & El-Yaniv (2017), *Selective Classification for Deep Neural Networks*. [NeurIPS proceedings](https://papers.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) | Abstract and §§1–2 |
| S13 | Landauer, Skopik & Wurzenberger, *AIT Alert Data Set* author artifact. [GitHub](https://github.com/ait-aecid/alert-data-set) | Analysis schema, published CSV archive listing and repository license |
| S14 | Alsaheel et al. (2021), *ATLAS: A Sequence-based Learning Approach for Attack Investigation*. [USENIX](https://www.usenix.org/conference/usenixsecurity21/presentation/alsaheel) | Abstract, sequence extraction, and [author artifact](https://github.com/purseclab/ATLAS) layout and license |
| S15 | Nadeem et al. (2022), *Alert-Driven Attack Graph Generation Using S-PDFA*. [DOI](https://doi.org/10.1109/TDSC.2021.3117348) | Abstract and evaluation ground-truth limitations |
| S16 | Mouwen, Verwer & Nadeem (2022), *Robust Attack Graph Generation*. [arXiv](https://arxiv.org/abs/2206.07776) | Abstract and §§5.2–5.4 |
| S17 | Landauer et al. (2026), *CAM-LDS: cyber attack manifestations for automatic interpretation of system logs and security alerts*. [DOI](https://doi.org/10.1007/s10207-026-01318-x) | Abstract, §5.2.2 and Data Availability |
| S18 | Landauer et al. (2026), *Cyber Attack Manifestations – Log Data Set (CAM-LDS)*, v2. [Zenodo release](https://zenodo.org/records/18861762) | Description, version and rights |
| S19 | Ning et al. (2004), *Building Attack Scenarios through Integration of Complementary Alert Correlation Methods*. [NDSS paper](https://www.ndss-symposium.org/wp-content/uploads/2017/09/Building-Attack-Scenarios-through-Integration-of-Complementary-Alert-Correlation-Method-Peng-Ning.pdf) | §§3–4, Figs. 7–10 and controlled alert-type omission |
| S20 | Ding et al. (2023), *AIRTAG: Towards Automated Attack Investigation by Unsupervised Learning with Log Texts*. [USENIX paper](https://www.usenix.org/system/files/usenixsecurity23-ding-hailun-airtag.pdf) | §§2, 3.1–3.4, Table 1, Figs. 2 and 9; [author artifact](https://github.com/dhl123/Airtag-2023) |
| S21 | Karner et al. (2026), *AlertBERT: A noise-robust alert grouping framework for simultaneous cyber attacks*. [arXiv v1](https://arxiv.org/html/2602.06534v1) | §§3–5, Tables 3–6; [author artifact](https://github.com/ait-aecid/AlertBERT), split definitions, training loader and grouping evaluation |
| S22 | Chen et al. (2026), *MotifTrace: multi-stage attack investigation via automated stage discovery and path reconstruction on provenance graphs*. [DOI](https://doi.org/10.1186/s42400-026-00651-x) | Evaluation, Fig. 8, Tables 4–8 and Data Availability |
| S23 | Li et al. (2026), *SherAgent: Scaling Attack Investigation in the Wild via LLM-Empowered Iterative Query-Filter Backtracking*. [arXiv v1](https://arxiv.org/html/2607.09176v1) | §§2.3, 3–4, Figs. 7 and 12, Tables 3–4 |
| S24 | Huang et al. (2026), *LODESTONE: Linking System Events to Threat Intelligence for Evidence-Grounded Cyber Attack Investigation*. [arXiv v1](https://arxiv.org/html/2611.29932v1) | §§III, IV-A–C, Fig. 4 and Tables V–VIII |

On 2026-12-03 the S5 raw/phase and S13 normalized archives were downloaded and audited. The S14 `M1.zip` archive was spot-checked. [Archive URLs, hashes and reproducible counts](../experiments/2026-12-03-dataset-feasibility/README.md)

The Step 2 review rechecked S4, S14, S15 and S16 against their full papers. It verified the SAGE repository's MIT listing and the LearnAut proceedings entry for SAAT. [Literature comparison and artifact limits](../docs/LITERATURE_REVIEW.md)

Add new sources with stable IDs, bibliographic metadata, access dates, relevant sections, and local paths where permitted. Do not confuse publication claims with our experimental results.

## Step 4 technical references

Official capability and license documentation consulted 2026-12-03 for the proposed architecture. Version pins and application performance remain to be verified later. [HLD](../docs/HLD.md)

| ID | Source | Evidence used |
|---|---|---|
| T01 | Pallets, Flask documentation. [Templating](https://flask.palletsprojects.com/en/stable/templating/) · [License](https://flask.palletsprojects.com/en/stable/license/) | Jinja integration, HTML autoescaping and BSD-3-Clause terms |
| T02 | Python Software Foundation, Python 3.12 documentation, and the SQLite project. [SQLite URIs in Python](https://docs.python.org/3.12/library/sqlite3.html#how-to-work-with-sqlite-uris) · [Query planner](https://www.sqlite.org/queryplanner.html) · [Copyright](https://www.sqlite.org/copyright.html) | Read-only connections, multi-column indexing, and SQLite public-domain status |
| T03 | scikit-learn developers. [LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) · [Model persistence](https://scikit-learn.org/stable/model_persistence.html) · [Repository license](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING) | Regularized model support, security considerations on persisted models, and BSD-3-Clause terms |
| T04 | Streamlit. [Using forms](https://docs.streamlit.io/develop/concepts/architecture/forms) | Grouping interactions into explicit submissions within the rerun model |
| T05 | FastAPI documentation. [Features](https://fastapi.tiangolo.com/features/) | OpenAPI support for an independent API client |
| T06 | DuckDB documentation. [Querying Parquet files](https://duckdb.org/docs/current/guides/file_formats/query_parquet) | Filter and projection pushdown for a file-oriented analytics alternative |
| T07 | Google Colab. [Colab FAQ](https://research.google.com/colaboratory/faq.html) | Standard runtimes, virtual machine lifetimes and variable resource limits |
| T08 | Google Cloud Compute Engine. [Machine families resource and comparison guide](https://docs.cloud.google.com/compute/docs/machine-resource) | Configurable CPU VM families as a possible hosted fitting environment |

## Step 6 evaluation methods

Accessed 2026-12-03. See [research notes](../docs/RESEARCH.md#step-6--evaluation-design-evidence-2026-12-03) for methods, outcomes, limitations and interpretation. S4, S5, S13, S16, S19 and S21 were revisited. No source code, external benchmark data or paper figures are reused.

| ID | Primary source | Material consulted |
|---|---|---|
| S25 | Buckley & Voorhees (July 2004), *Retrieval evaluation with incomplete information*, SIGIR, 25–32. [DOI](https://doi.org/10.1145/1008992.1009000) · [NIST paper copy](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=150469) | §§2–5, Table 1 and Figs. 2–3 on judgement sampling and incomplete references |
| S26 | Cawley & Talbot (July 2010), *On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation*, JMLR, 11(70), 2079–2107. [Paper](https://www.jmlr.org/papers/v11/cawley10a.html) | §§4–6 and Table 8 on selection bias and nested assessment |
| S27 | Järvelin & Kekäläinen (October 2002), *Cumulated gain-based evaluation of IR techniques*, TOIS, 20(4), 422–446. [DOI](https://doi.org/10.1145/582415.582418) · [Paper copy](https://faculty.cc.gatech.edu/~zha/CS8803WST/dcg.pdf) | §§2.2–2.3 and 3.1–3.2 with Fig. 2 on ranking discount and the ideal reference |
| T09 | scikit-learn developers, [StandardScaler documentation](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html) | Weighted fitted statistics and constant-feature scale convention. Exact dependency versions will be pinned during implementation planning. |

## Step 7 implementation planning

Accessed 2026-12-04. The audit rechecked S4 §§3.1 and 3.4 and S13 export timestamp and event-matching logic. The new [preflight record](../experiments/2026-12-04-implementation-preflight/README.md) records local archive observations. Neither upstream code nor dataset payloads were copied into the project plan.

| ID | Primary source | Material consulted |
|---|---|---|
| T10 | Astral, [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/) | Lock validation and reproducible environment flows |
| T11 | Pallets, [Flask 3.1.3](https://pypi.org/project/Flask/3.1.3/) · [Flask templating](https://flask.palletsprojects.com/en/stable/templating/) | Python requirements, BSD-3-Clause terms and Jinja integration |
| T12 | scikit-learn developers, [1.8.0 release files](https://pypi.org/project/scikit-learn/1.8.0/#files) · [1.8 estimator API](https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.LogisticRegression.html) | BSD-3-Clause release, CPython 3.12 macOS ARM64 and Linux x86-64 wheels, L2 configuration and compatible solver |
| T13 | pytest, [pytest 9.0.2](https://pypi.org/project/pytest/9.0.2/) · Hatch, [Hatchling 1.29.0](https://pypi.org/project/hatchling/1.29.0/) | Python requirements and editable project/test packaging sources |
| T14 | Matplotlib development team, [Matplotlib 3.10.8](https://pypi.org/project/matplotlib/3.10.8/) | CPython 3.12 release wheels on both intended architectures |

## Step 8 M0 verification

Accessed 2026-12-04. T15. Astral, [uv 0.13.12](https://pypi.org/project/uv/0.13.12/), released 1 December 2026 under MIT or Apache-2.0. Consulted the PyPI release files and license, [project platform configuration](https://docs.astral.sh/uv/concepts/projects/config/#limited-resolution-environments) and [sync reference](https://docs.astral.sh/uv/reference/cli/#uv-sync), including native trust options. Used the SHA-256-verified uv wheel in local scratch space. [M0 verification](../experiments/2026-12-04-m0-environment-contracts/README.md)
