# Handoff context — 3 December 2026

## User's objective
The user is a final-year IT student at IIIT Allahabad working on a semester 7 research project. They want to restart the SOC project from the beginning, collaboratively finalize its goal, papers, technology stack, high-level and low-level pipelines, then create detailed specifications and ordered implementation steps for Codex. They do not envision deploying, orchestrating and monitoring an enterprise system. They prefer brief, clear responses and want the complete process documented for a final PPT and report.

## Source material
- Srinivas et al., *AI-Augmented SOC: A Survey of LLMs and Agents for Security Automation* (2025), DOI 10.3390/jcp5040095. The original handoff included a local copy at `sources/base.pdf`. [Publisher copy](https://doi.org/10.3390/jcp5040095)
- `sources/A-reference-project-of-the-paper.txt`: user-supplied reference to https://github.com/zhadyz/AI_SOC. It is a candidate implementation to inspect, not an accepted architecture or verified reproduction of the survey. No repository code has been downloaded or reviewed for this handoff.

The survey addresses log summarization, alert triage, threat intelligence, ticket handling, incident response, report generation, asset discovery/management, and vulnerability management (section 3). Its maturity model (section 4, p. 12) spans manual through fully autonomous SOC operations. Sections 5–7 discuss integration, model reliability, hallucinations, privacy, adversarial robustness, human oversight and evaluation limitations. These are starting points, not a demonstrated novel gap for our project.

## Discussion so far
The assistant proposed a locally runnable research prototype and four candidate directions:

| Direction | Preliminary complexity | Preliminary research potential |
|---|---|---|
| Intelligent log analysis and anomaly detection | Low–medium | Medium |
| AI-powered alert triage and investigation | Medium | High |
| Automated incident reconstruction and reporting | Medium–high | High |
| Multi-agent SOC automation | High | High |

The assistant's preliminary preference was alert triage/investigation combined with incident reconstruction, but this is NOT selected. Suggested constraints (not yet accepted): local frontend, public datasets and simulated incidents, API-based LLMs rather than training, modular architecture without unnecessary microservices, and reproducible experiments. The user explicitly wants to avoid assuming prior midterm progress. Do not import earlier choices as requirements.

## Status at handoff
Pre-step 1. No final problem statement, research contribution, papers shortlist, technology stack, data source, architecture or experiment design has been selected. No code is assumed present. This handoff is a consolidated record of the active planning discussion, not a verbatim export of all ChatGPT conversations.

## Next conversation at handoff
Start by exploring practical project directions and what each would actually do. Compare feasibility, available data, evaluation methods and prior work. Work with the user to select one direction rather than unilaterally finalizing it.

## Current status — 4 December 2026

Steps 1–7 are complete. The user chose incident evidence reconstruction with incomplete telemetry on AIT-ADS v1, approved the local prototype and portable CPU fitting, and accepted D015–D019 with the bounded negative-label reserve in D020. M1 verified the snapshot. M2 and M4 delivered the first real-case baseline in the CLI and browser. M3 verified all fit floors after the approved reserve and recorded the same-reviewer timing deviation in D022. M5 verified the nested selection and numeric imports for eight outer folds. M6 verified and reproduced the four-run browser and CLI comparison using the imported grouped scorer. M7 froze 448 prediction cells before opening the held-out references and reproduced the documented assessment byte-for-byte. M7 completed the output review with an immediate Codex repeat under D024. The output assessment reproduced byte-for-byte. M8 reproduced the full evaluation in a fresh locked environment and published report-ready tables and figures. [Roadmap](ROADMAP.md) · [PRD](PRD.md) · [HLD](HLD.md) · [LLD](LLD.md) · [Evaluation](EVALUATION.md) · [Plan](IMPLEMENTATION.md)
