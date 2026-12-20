# VASOTONIN — reproducibility guide

Use the owner-accepted [Markdown](../reports/report.md), [PDF](../reports/report.pdf), [Word](../reports/report.docx) or [HTML](../reports/report.html) for citation and comparison. These five activities answer different questions. Only B produces reports; only C and D require scientific computation. None of B–E was executed for this documentation integration.

## A. Inspect frozen results and verify artifact identity

From the tree root, check the accepted reports against the independent hashes in [owner acceptance](OWNER_ACCEPTANCE.md):

```sh
sha256sum reports/report.{md,html,docx,pdf} reports/figure_provenance/manifest.json
```

To check every entry of the accepted package using Python 3, without installing report dependencies:

```sh
python3 - <<'PY'
from pathlib import Path
import json, hashlib
root = Path('reports')
expected = json.loads((root/'manifest.json').read_bytes())
assert len(expected) == 35
for name, digest in expected.items():
    if hashlib.sha256((root/name).read_bytes()).hexdigest() != digest:
        raise SystemExit('Hash mismatch: ' + name)
print('35 accepted package entries match')
PY
```

When the publication-wide `release-manifest.json` is present, run `python3 verification/verify_manifest.py` before modifying the checkout. The release inventory covers a different set of files from the manuscript inventory. Neither proves historical model execution.

Compare Tables 7–14 with the corresponding records in [traceability](TRACEABILITY.md). Preserve contrast direction (Vasotonin minus placebo), units, SE, DF and CI; reversing a contrast also reverses and exchanges its interval endpoints. Use the supplied 100 C30 imputation-level records, not a legacy responder result with a similar filename, for a conditional pooling comparison. A nominal p-value in the multiplicity JSON cannot establish confirmatory eligibility. Availability of individual evidence files is determined by the actual release inventory, not by filenames in historical records.

## B. Regenerate a report, without fitting models

The accepted package includes the [actual builder](../reports/build.py), Markdown, figures, layout source, [production notes](../reports/PRODUCTION.md) and [correction ledger](../reports/CORRECTION_LEDGER.md). The builder **overwrites files beside itself**. Never run it inside the accepted `reports/` directory. From the tree root, on a machine with the dependencies in the production notes (including Pandoc 3.1.11.1 and DejaVu Sans):

```sh
work=$(mktemp -d) && cp -R reports "$work/reports" && (cd "$work/reports" && python3 build.py)
```

Inspect the copy for 19 numbered tables (including restored Table 3), 11 figures with their captions, landscape Table 16 and portable resources. Compare against accepted exports, not the C43 intermediate manuscript. The accepted PDF has 44 pages and Table 16 on page 25. The later path sanitisation was a controlled edit, not a fresh build; exact binary reproduction or identical Word pagination across renderers is not established. The production review was not an exhaustive full-resolution page review or exhaustive cross-format scientific text comparison.

## C. Re-execute the clinical statistical analysis

Historical prerequisites: frozen SAP v2.0, generator and input CSV; exact configuration, seeds and cache policy; R `mmrm` 0.3.19 with its TMB toolchain; the matching Python analysis implementation and dependencies. See report §15 and [traceability](TRACEABILITY.md) for source and input identities. First verify that the needed files exist and match; the manuscript alone is not an executable analysis environment. Use independent output locations and compare fresh estimates to identified frozen records. Use R full KR for the reported SBP, DBP and HR MMRMs; do not substitute the historical Python approximation. Ten-iteration MI and post hoc Firth responder results retain the qualifications in the [register](../audit/SAP_DEVIATION_REGISTER.md). No current clean scientific rerun or independently validated Firth fit is claimed.

## D. Repeat the full historical simulation

The R37 campaign comprised 4,000 analyses across 12 scenario/method combinations. The historical guide estimates about 11 hours, six cores and 16 GB RAM, not a performance guarantee. Its configuration and simulation summary identity are recorded in report §15. Use execution-matched generator, seeds, configuration, code and software environment before comparing per-scenario denominators, bias, coverage and rejection. The execution-time simulation source differs from the later source; a complete run log is unavailable. A preserved summary or reconstruction from checkpoints is not a fresh simulation. The historical Python approximate-KR campaign does not validate the R full-KR or Firth methods or isolate pure MNAR effects. This release does not establish an exact simulation replay.

### Locating and using the numerical entry points

For an artifact-only check from the checkout root, run `python3 scripts/verify_frozen_inputs.py` and `python3 verification/verify_manifest.py`. No fit or simulation is needed. The [selected source identities](../scientific_evidence/C31_selected_source_identities.json) identify the preserved full-KR and responder records.

For reviewers who separately choose to compute, work only in a disposable checkout: these programs may overwrite results. `Rscript scripts/r_validation_mmrM.R` targets the primary SBP comparison; it is not a one-command reproduction of the three final full-KR results. `python3 scripts/run_v2_pipeline.py` invokes the historical Python analyses and optional R checks, not the definitive report pipeline. The historical simulation configuration is [Option B](../audit/rounds/R37/simulation_config_option_b.json); the distributed driver accepts `python3 scripts/simulation_validation_full.py --config option_b --full --workers 6 --output PATH_TO_NEW_DIRECTORY`. It is the later driver, not a verified execution-time replica. Do not execute this expensive command for artifact verification. Scientific environment records: [Python requirements](../requirements.txt), [R lock](../renv.lock), [seeds](../config/seeds.yaml). Some historical tools assume private or intermediate files; this release does not establish end-to-end executable equivalence.

## E. Replay the original private knowledge-augmented process

Not independently reproducible from the publication. Two private Obsidian resources, targeted external retrieval, model routing and human-supervised external scientific review informed the workflow. Neither a complete decision-time retrieval trace nor model-call and intervention records are available here. A reviewer can inspect the [methodology](AI_METHODOLOGY.md) and [accepted artifacts](OWNER_ACCEPTANCE.md) without private vault access; that is not a replay of how the original decisions were made.
