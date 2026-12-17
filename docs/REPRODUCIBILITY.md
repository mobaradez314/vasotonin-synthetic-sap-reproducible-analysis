# C31 accepted artifacts and C32 public reproducibility assessment

**Frozen baseline:** `2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c` (local). The public default branch currently points to a different historical documentation commit; the proposed `v2.2.0-c31-reproducible-demo` tag does **not** exist. The old public `v2.1.4-embedded-figures` tag points to `03cbe4720eaa5926c40e9745c98415126a126313`, **not** C31. An external clean clone cannot yet check out the C31 commit. After explicit publication approval, verify the new tag's peeled commit and compare with the final approved target. No scientific analyses were rerun in C32.

| Level | What is supportable | Limit |
| --- | --- | --- |
| **A — artifact verification** | Frozen SAP/CSV, accepted C31 Markdown/HTML/DOCX/PDF, result files, 16 source hashes and the actual C31 ZIP can be checked. A clean local detached C31 worktree and isolated Python 3.12 verifier accepted C31 and rejected C30. | Not yet checkable from the current remote HEAD alone; the exact C31 review archive and its external hash-bound receipt must be supplied as approved public assets. Hash identity is not clinical validity. |
| **B — report reproduction** | One Markdown source, 22 reviewed figure files, Pandoc and WeasyPrint allow new format renders without models or imputations. The existing script verifies generated text, structure and sources. | New PDF/DOCX hashes can differ due to metadata/fonts/environment. HTML must be distributed with `figures/`; visual equivalence is distinct from successful rendering. |
| **C — statistical re-execution** | Frozen inputs, code, Python requirements, R `renv.lock`, configuration, saved results and some historical execution records are available. | Full clean-checkout reproduction of accepted C31 full-KR/Firth/MI/simulation results **NOT_ESTABLISHED**. No fitting, MI or simulation was executed in C32. |
| **Agent knowledge process** | The two private vaults are designated combined primary resources and targeted external retrieval was permitted. | Exact note-to-method and per-model-call provenance is incomplete; the original agent reasoning cannot be replayed publicly. See [knowledge provenance](KNOWLEDGE_PROVENANCE.md). |

## A. Verify the accepted artifacts — no scientific computation

From a local clean detached worktree at C31 (`git worktree add --detach /path/to/clean 2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c`) or later at the **approved** public tag:

```bash
sha256sum -c docs/C31_ACCEPTED_ARTIFACTS.sha256
python3.12 -m venv /path/to/external-report-venv
/path/to/external-report-venv/bin/python -m pip install -r docs/report-requirements.txt
/path/to/external-report-venv/bin/python scripts/verify_report_formats.py \
  --archive /path/to/VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.zip \
  --receipt /path/to/c31-check.json
# Require exit 0 and JSON result ACCEPT with no errors.
```

The accepted ZIP SHA256 is `b4974c1b8c652f9f5696be8960dd54d89f01aa6784f105cbcd8bc06fba1dde56`. Its separately delivered `.acceptance.json` receipt binds this final ZIP hash. Against the immutable C30 ZIP the **same verifier** must exit nonzero with `REJECT`, including PDF defects on pages 5, 16 and 26. In a C32 checkout `python scripts/verify_report_formats.py` checks the repository's actual exports and 16 source hashes. The C32 portability correction uses the manifest's relative `archive_path` rather than its non-portable historical private `path`, without weakening any SHA256 comparison. The exact 100-record [synthetic responder evidence](../scientific_evidence/responder_execution_evidence.json) was copied from accepted C31 for this check. It does **not** validate the underlying Firth fits.

The four accepted report hashes are recorded in [the checksum list](C31_ACCEPTED_ARTIFACTS.sha256). The C31 report authority is [reports/VASOTONIN_Clinical_Study_Report.md](../reports/VASOTONIN_Clinical_Study_Report.md), not a prior tag, historical duplicate or stale result summary.

## B. Reproduce the report — no statistical computation

Install [report-only Python pins](report-requirements.txt) in isolated Python 3.12 and Pandoc 3.14 at OS level. Put that environment's `bin/` on `PATH` so the Pandoc `--pdf-engine=weasyprint` step selects its WeasyPrint 62.1. Use a new empty output directory:

```bash
/path/to/external-report-venv/bin/python scripts/reproduce_report.py \
  --output /path/to/empty-report-output
```

The C32 script uses caller `PATH`, copies (does not regenerate) 11 PNG + 11 PDF accepted figures, copies the authoritative Markdown and C31 source manifest, renders HTML/DOCX/PDF and runs the existing four-format content verifier. It refuses to overwrite a nonempty directory. Its `--skip-figures` option still copies reviewed assets for embedding. **Do not invoke the legacy figure generator**; it may reinstate an obsolete responder hierarchy. Keep HTML alongside its relative `figures/` directory; it is not image-embedded single-file HTML. A regenerated report is evaluated for *scientific content and structure*, not exact PDF/DOCX bytes; inspect PDF geometry/visuals separately. C32 clean-checkout execution results and limitations are in the separately delivered review package.

## C. Scientific numerical execution — NOT RUN in C32

| Component | Implementation / reference | Reproducibility boundary |
| --- | --- | --- |
| Primary Python MMRM | [src/mmrm/primary.py](../src/mmrm/primary.py), [frozen inputs](../inputs/frozen/), [Python pins](../requirements.txt) | Runs fits and writes ignored `results/local_only/`; its historical approximate inference is not the accepted R full-KR output. Never use its p-value as the C31 source. |
| R full-KR SBP, DBP, HR | [scripts/r_validation_mmrM.R](../scripts/r_validation_mmrM.R), [renv.lock](../renv.lock), [preserved R output](../results/local_only/) | Requires R `mmrm`, `emmeans`, `dplyr`, `tidyr`, `readr`, `jsonlite`, TMB/C++ dependencies and correct contrast/version provenance; R script fits models. R `mice` is not locked in `renv.lock`. |
| MAR MI/MNAR | [src/missingness/mi_mnar_v2.py](../src/missingness/mi_mnar_v2.py), [cache code](../src/cache/mice_cache.py), [saved MAR MI](../results/mar_mi_analysis.json), [saved MNAR](../results/mnar_sensitivity.json) | Default `cache_mode='auto'` can create new imputations on a miss; historical `~/.hermes/cache/mice` is private/untracked. Verify-only still requires a compatible cache. Original 10-iteration responder imputation and later 20-iteration sensitivity diagnostics are distinct; strict convergence NOT_ESTABLISHED. |
| Dual-target responder | [src/secondary/endpoints_v2.py](../src/secondary/endpoints_v2.py), [Firth source](../src/missingness/firth_logistic.py), [accepted 100 records](../scientific_evidence/responder_execution_evidence.json) | Barnard–Rubin arithmetic verified **conditional on supplied records**; post hoc Firth fit qualification and SAP confirmatory eligibility NOT_ESTABLISHED. Historical simple-logistic JSON refers to another endpoint. |
| Historical simulation | [scripts/simulation_validation_full.py](../scripts/simulation_validation_full.py), [R37 config](../audit/rounds/R37/simulation_config_option_b.json), [saved summary](../results/simulation_full_R37_optB/simulation_summary.json) | 4,000 prior analysis executions (~11 hours on six workers), `HISTORICAL_ONLY` for corrected pipeline. Execution-time source was subsequently modified; do not claim fresh reproduction. |
| Integrated driver | [scripts/run_v2_pipeline.py](../scripts/run_v2_pipeline.py), [config](../config/) | Runs fitting, MI and optional R work; consumes generated ignored files. **Not a one-command reproduction of accepted C31**. |

The Python `requirements.txt` pins a core scientific stack but does not supply all report dependencies; the R lockfile does not fully capture the historical environment. Outputs may depend on BLAS/compiler/platform and cache identity. Result JSON existence alone does not prove an analysis independently reproducible. Any future full execution requires user approval, qualified environments and isolated outputs. No LOCAL_ONLY versus WEB_OPEN comparison is claimed.

## Public disclosure gates

- The accepted C31 branch is local-only and diverges from the published default branch. Remote reconciliation, approval and target-bound CI are outstanding.
- Current Git-tracked history contains private-vault excerpts/inventories and machine-specific paths. Owner review of publication rights and historical disclosure is required; C32 does **not** rewrite Git history or disclose vault excerpts in a release bundle.
- The accepted C31 source manifest itself contains one historical absolute path. Its `archive_path` points to the exact included synthetic record; disclosure of the manifest's old path still needs owner review.
- Existing CI contained figure-regeneration steps and a manual full-simulation route. Those historical runs do not validate this C32 candidate or authorise new science.

## D. Frozen PDF fallback — approved publication limitation

The accepted frozen C31 PDF clinical study report (`reports/VASOTONIN_Clinical_Study_Report.pdf`, SHA256 `0e45f26cd5963ae097bddb87df5f64ab6e801d1ca9176dd9c109c73bff45bdeb`) is the authoritative public PDF artifact. It passes artifact verification against the C31 manifest.

Report-only PDF generation is operational in the tested Python 3.12 environment (WeasyPrint 62.1, pydyf 0.10.0, Pandoc 3.14). The regenerated PDF renders successfully but contains known text-overflow artifacts on pages 38 and 42 that affect visual geometry equivalence with the accepted frozen PDF. These overflow artifacts were present in the accepted C31 PDF and are not regressions.

**Approved fallback:** The accepted frozen PDF is distributed and cryptographically verified as the authoritative clinical study report. Report-only PDF generation works, but the regenerated PDF has not passed complete visual geometry equivalence checks. The accepted frozen PDF therefore remains the authoritative publication artifact. This limitation is explicitly documented and approved for publication.

[Current limitations](study-limitations.md) · [AI methodology](AI_METHODOLOGY.md) · [C31 report](../reports/VASOTONIN_Clinical_Study_Report.md).
