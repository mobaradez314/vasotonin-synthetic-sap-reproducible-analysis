# VASOTONIN V2 — knowledge-augmented AI and a synthetic clinical trial

> **PARTIALLY_QUALIFIED — synthetic demonstration, not clinical evidence.** Vasotonin is a fictional medicine; the 272-person dataset is entirely generated. No real participants or patient data were used. The numerical findings do **not** establish efficacy, safety, regulatory compliance or fitness for clinical decision-making. The accepted C31 clinical report and scientific results are frozen. This C32 documentation is a **local release candidate** until its proposed commit is approved and published; an older public tag does not contain C31.

## What this demonstrates

Hermes Agent assisted with study analysis, software implementation, execution, verification and report assembly under human direction and repeated external scientific/technical review. The intended primary knowledge resources were two private Obsidian vaults, `hermes-second-brain` and `hermes-wiki`, used together, with targeted external retrieval for documented gaps. **Decision-time evidence does not independently establish which specific vault notes informed particular methodological choices.** The vault contents and the historical agent reasoning process are not publicly replayable. The numerical software and accepted artifacts are a separate reproducibility question; neither a passing verifier nor statistical significance proves scientific validity. See [AI methodology](docs/AI_METHODOLOGY.md) and [knowledge provenance](docs/KNOWLEDGE_PROVENANCE.md).

## Study and frozen inputs

| Feature | Description |
| --- | --- |
| Design | Synthetic, parallel-group, randomised, double-blind, placebo-controlled, 12 weeks; 136 participants per arm, 12 sites |
| Intervention | Fictional Vasotonin 10 mg daily versus matching placebo |
| Visits | Weeks 2, 4, 8 and 12 |
| Population | Adults 18–80 with baseline SBP 140–180 mmHg and DBP ≤110 mmHg in the synthetic protocol |
| Primary estimand | Week-12 treatment difference in change from baseline seated systolic BP, intention-to-treat |
| Other outcomes | Diastolic BP, dual-target BP responder, heart rate; descriptive safety and sensitivity analyses |
| Frozen inputs | [SAP v2.0](inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx) and [synthetic dataset](inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv) |

The accepted primary and DBP estimates use R `mmrm` full Kenward–Roger inference. MAR multiple imputation (100 imputations) is supportive; strict convergence is **NOT_ESTABLISHED**. MNAR delta/J2R sensitivity analyses and conditional Barnard–Rubin pooling are disclosed with their limits. The dual-target responder estimate uses a **post hoc** Firth separation remedy; its underlying fits and SAP confirmatory eligibility are **NOT_ESTABLISHED**. The fixed-sequence hierarchy (SBP → DBP → responder → HR) cannot be said to progress through responder Gate 3 or HR Gate 4. The historical 4,000-analysis simulation assessed an earlier implementation, **HISTORICAL_ONLY**, not full validation of the corrected pipeline. [Full methods and qualifications](reports/VASOTONIN_Clinical_Study_Report.md).

## Preserved principal results

| Endpoint | Estimate | p-value | Scientific interpretation |
| --- | ---: | ---: | --- |
| Primary SBP | −3.389 mmHg | 0.000760 | Confirmatory eligible |
| Secondary DBP | −2.513 mmHg | 0.0000526 | Confirmatory eligible |
| Dual-target responder risk difference | +0.105777 | 0.024602 | Supportive; fit and confirmatory eligibility not established |
| Dual-target responder odds ratio | 2.030156 | 0.027652 | Supportive; conditional pooling arithmetic only |
| Secondary HR | +1.006 bpm | 0.0922 | Descriptive; not statistically significant |

Precision and source identities are governed by the [C31 scientific source manifest](reports/C31_scientific_source_manifest.json), [preserved results](results/) and [accepted report](reports/VASOTONIN_Clinical_Study_Report.md). The older simple-logistic OR 2.088 / p=0.058 refers to a **different historical endpoint** and must not be substituted for the current dual-target result. Overall scientific status is **PARTIALLY_QUALIFIED**; current SAP compliance is **PARTIAL**. [Limitations and disposition](docs/study-limitations.md).

## Reproducibility: four distinct activities

**Publication status:** The accepted C31 baseline is local; check [release notes](RELEASE_NOTES.md) and [public GitHub releases](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases) for an actual approved publication. The proposed `v2.2.0-c31-reproducible-demo` tag does **not** exist yet. Do not check out an older tag and assume it contains the accepted C31 report.

1. **Review the completed study:** Read the [clinical report (Markdown)](reports/VASOTONIN_Clinical_Study_Report.md), [PDF](reports/VASOTONIN_Clinical_Study_Report.pdf), [figures](reports/figures/), [limitations](docs/study-limitations.md) and [audit history](audit/SAP_DEVIATION_REGISTER.md). The audit register is a historical C31-hash-bound source; its older conclusions are superseded by the C31 report and current limitations document.
2. **Verify accepted artifacts (no models):** Check [C31 checksums](docs/C31_ACCEPTED_ARTIFACTS.sha256) with `sha256sum -c docs/C31_ACCEPTED_ARTIFACTS.sha256`. For the accepted review archive, run `python scripts/verify_report_formats.py --archive /path/to/VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.zip --receipt /path/to/new-receipt.json` after installing `python-docx` and `PyMuPDF`. The archive contains a historical C30 negative control and its own sources; the current public repository alone does not include every historical execution record. Inspect the separately supplied archive-bound receipt as well.
3. **Reproduce report formats (no models):** Install [report-only dependencies](docs/report-requirements.txt) plus Pandoc 3.14 and WeasyPrint 62.1; use a fresh output directory with `python scripts/reproduce_report.py --output /path/to/new-output`. This copies reviewed figures, does not rerun science, and executes the existing content verifier. Regenerated DOCX/PDF **need not have byte-identical hashes** because rendering metadata and environment can vary; compare content and structure separately. See [detailed guide](docs/REPRODUCIBILITY.md).
4. **Re-execute statistical analysis (computationally expensive; NOT performed in C32):** Read the [scientific reproduction guide](docs/REPRODUCIBILITY.md), [Python requirements](requirements.txt), [R lockfile](renv.lock), [configuration](config/) and [known limitations](docs/study-limitations.md) **before** launching any analysis. Several historical workflows fit models, impute or simulate; the 4,000-analysis simulation took approximately 11 hours with six workers in historical records. Do not assume a single `run_all.py` command reproduces the final C31 full-KR and post hoc responder results. Private vaults are not inputs to the numerical scripts, but historical caches/execution provenance constrain exact replication.

## Navigation

| Resource | Role |
| --- | --- |
| [Frozen SAP](inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx), [dataset](inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv), [generator](inputs/frozen/VASOTONIN_generate_corrected_v2.py) | Immutable synthetic inputs |
| [Report MD](reports/VASOTONIN_Clinical_Study_Report.md), [HTML](reports/VASOTONIN_Clinical_Study_Report.html), [DOCX](reports/VASOTONIN_Clinical_Study_Report.docx), [PDF](reports/VASOTONIN_Clinical_Study_Report.pdf) | Accepted C31 report formats |
| [Figures](reports/figures/) | Accepted presentation assets |
| [C31 manifest](reports/C31_scientific_source_manifest.json), [results](results/) | Provenance and existing numerical artifacts |
| [Artifact verifier](scripts/verify_report_formats.py), [reproduction guide](docs/REPRODUCIBILITY.md) | Verification and reproduction |
| [Scientific limitations](docs/study-limitations.md), [historical SAP register](audit/SAP_DEVIATION_REGISTER.md) | Current disposition and immutable historical record |
| [AI methodology](docs/AI_METHODOLOGY.md), [knowledge provenance](docs/KNOWLEDGE_PROVENANCE.md) | Human/agent/external review boundaries |
| [Release notes](RELEASE_NOTES.md), [changelog](CHANGELOG.md), [citation](CITATION.cff), [licence](LICENSE) | Publication metadata |

The [C31 review archive](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/releases) is an **accepted local review artifact, not yet a published GitHub release asset**. Its scientific-source manifest contains a historical machine-specific path; the archive's internal relative path identifies the actual included synthetic evidence. A future release must be approved separately.

## Licence and disclaimer

The repository carries an [MIT licence](LICENSE); third-party dependencies retain their own terms. Publication of any additional external material remains subject to the [licensing and privacy review](docs/study-limitations.md#publication-and-reproducibility-boundaries). Citation metadata: [CITATION.cff](CITATION.cff). This is an AI-assisted synthetic methodological demonstration, **not** a real clinical trial or a validated medicinal product. Independent human and external LLM review detected material defects after earlier agent PASS statements; the accepted C31 archive-level negative control is a technical integrity test, not a scientific or regulatory endorsement.
