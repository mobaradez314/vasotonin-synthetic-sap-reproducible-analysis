# C33 Remote GitHub Reconciliation Plan

**Current Remote State (verified read-only):**
- Repository: `https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis`
- Default branch: `science/v2-sap-conformant-mi` (HEAD: `884c7146fb1249ea46a4d819eacebbb2d343a80a`)
- C31 commit (`2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c`): **NOT on remote**
- C32 commit (`a856b6289f30857047c333cfd94aded10246e336`): **NOT on remote**
- Latest public release: `v2.1.4-embedded-figures` (tag `03cbe4720eaa5926c40e9745c98415126a126313`)
- Existing releases: 6 (v1.0.0 through v2.1.4-embedded-figures)

**Divergence Analysis:**
```
C31 (2fe58fd) ── C32 (a856b62)  ← Local only (c32/final-publication-prep branch)
    │
    └── fa1253c (C30) ── 03cbe47 (v2.1.4) ── 884c714 (remote HEAD)
          │
          └── Remote science/v2-sap-conformant-mi has diverged with documentation-only changes
```

The remote `science/v2-sap-conformant-mi` branch has advanced with documentation/metadata commits (`[skip ci]`) that are not ancestors of C31/C32.

---

## Reconciliation Strategy

### Option 1: Fast-Forward Merge (Not Possible)
C31/C32 are not ancestors of remote HEAD. A simple push would be rejected (non-fast-forward).

### Option 2: Force Push (NOT AUTHORIZED)
Would overwrite remote history and lose the remote's documentation commits. Not permitted without explicit approval.

### Option 3: Merge Commit (RECOMMENDED)
Create a merge commit that combines:
- Local C32 changes (C31 scientific baseline + C32 documentation)
- Remote HEAD documentation changes

Then push the merge commit to update the default branch.

### Option 4: Separate Release Branch (ALTERNATIVE)
Push C32 as a new branch `release/c33-sanitized`, create tag from there, publish release without touching default branch.

**RECOMMENDED: Option 4** - Safest approach:
- Does not modify default branch
- Preserves remote documentation commits
- Release tag points to exact sanitized commit
- Default branch can be updated later via PR if desired

---

## Proposed Publication Procedure (Post-Approval)

### Prerequisites
- Owner approval for publication
- Sanitized commit created (see Phase E)
- All verification evidence bound to sanitized commit
- Privacy inventory reviewed and accepted

### Step-by-Step Commands

```bash
# 1. Create sanitized release branch from C32 (with vault history files removed)
git checkout a856b6289f30857047c333cfd94aded10246e336
git checkout -b release/c33-sanitized

# 2. Remove high-sensitivity vault history files from release tree
git rm --cached \
  audit/maintenance_checkpoints/20261209T144847.919502Z/vault_preservation.json \
  audit/rounds/R31/vault_retrieval.json \
  audit/rounds/R31/vault_search_recovered.json \
  audit/rounds/R31/vault_search.json

# 3. Sanitize REPRODUCTION_INSTRUCTIONS.md paths (replace absolute with portable)
# (Edit file, then commit)
git add REPRODUCTION_INSTRUCTIONS.md
git commit -m "C33: Sanitize release tree - remove vault history, sanitize paths"

# 4. Verify sanitized commit
SANITIZED_COMMIT=$(git rev-parse HEAD)
echo "Sanitized commit: $SANITIZED_COMMIT"

# 5. Run full verification on sanitized commit
git worktree add --detach /tmp/c33-verify $SANITIZED_COMMIT
cd /tmp/c33-verify
# ... run verification suite ...

# 6. Create annotated release tag
git tag -a v2.2.0-c31-reproducible-demo -m "VASOTONIN V2 C31 Accepted Clinical Report with C32/C33 Release Preparation

Scientific baseline: C31 commit 2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c
Release preparation: C32 commit a856b6289f30857047c333cfd94aded10246e336
Sanitized release: $SANITIZED_COMMIT

Scientific qualification: PARTIALLY_QUALIFIED
Responder confirmatory eligibility: NOT_ESTABLISHED
No new scientific computation.

See RELEASE_NOTES.md and CHANGELOG.md for details."

# 7. Push sanitized branch and tag (requires approval)
git push origin release/c33-sanitized
git push origin v2.2.0-c31-reproducible-demo

# 8. Create GitHub release with assets
gh release create v2.2.0-c31-reproducible-demo \
  --title "VASOTONIN V2 — C31 Accepted Clinical Report (v2.2.0-c31-reproducible-demo)" \
  --notes-file RELEASE_NOTES.md \
  VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.zip \
  VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.acceptance.json \
  reports/VASOTONIN_Clinical_Study_Report.md \
  reports/VASOTONIN_Clinical_Study_Report.html \
  reports/VASOTONIN_Clinical_Study_Report.docx \
  reports/VASOTONIN_Clinical_Study_Report.pdf \
  reports/figures/fig*.{png,pdf} \
  inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx \
  inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv \
  inputs/frozen/VASOTONIN_generate_corrected_v2.py \
  results/*.json \
  docs/*.md \
  scripts/*.py \
  tests/*.py \
  CITATION.cff \
  CHANGELOG.md \
  LICENSE

# 9. Verify release
gh release view v2.2.0-c31-reproducible-demo
# Download and verify asset hashes

# 10. (Optional) Update default branch via PR
# gh pr create --base science/v2-sap-conformant-mi --head release/c33-sanitized --title "Merge C33 release into default branch"
```

---

## Asset Inventory for Release

| Asset | Source | Notes |
|-------|--------|-------|
| `VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.zip` | C31 accepted archive | 59 entries, SHA256: `b4974c1b8c652f9f5696be8960dd54d89f01aa6784f105cbcd8bc06fba1dde56` |
| `VASOTONIN_V2_C31_CLINICAL_REPORT_REVIEW.acceptance.json` | C31 archive receipt | Hash-bound to above |
| `VASOTONIN_Clinical_Study_Report.{md,html,docx,pdf}` | C31 accepted exports | 4 formats, hashes verified |
| `reports/figures/fig01-11.{png,pdf}` | C31 reviewed figures | 22 files |
| `inputs/frozen/*.{docx,csv,py}` | Frozen inputs | SAP, dataset, generator |
| `results/*.json` | Preserved results | 16+ result files |
| `docs/*.md` | C31+C32+C33 documentation | Sanitized |
| `scripts/*.py` | Verification/reproduction | Portable |
| `tests/*.py` | Regression tests | Portable (env vars) |
| `CITATION.cff`, `CHANGELOG.md`, `LICENSE` | Metadata | Updated |

---

## Post-Publication Verification

1. **Clone verification:** Fresh clone → checkout tag → verify commit identity
2. **Asset verification:** Download all assets → verify SHA256 matches release manifest
3. **Report verification:** Run `scripts/verify_report_formats.py` on downloaded assets
4. **Reproduction test:** Run `scripts/reproduce_report.py` in clean environment
5. **Regression tests:** Run portable test suite with `C30_ARCHIVE_PATH` set

---

## Rollback Procedure

If issues discovered post-publication:
1. **Do not delete tag** (GitHub tags are immutable by policy)
2. Create follow-up release `v2.2.1-c31-reproducible-demo` with corrections
3. Document issue in CHANGELOG and release notes
4. If critical: Mark release as "Pre-release" on GitHub

---

## Owner Approval Checklist

- [ ] Sanitized commit reviewed and approved
- [ ] Privacy inventory reviewed (vault history files removed)
- [ ] Release assets verified
- [ ] C31 scientific baseline confirmed preserved
- [ ] Scientific qualification statements accurate
- [ ] Author name and vault references acceptable
- [ ] Release version `v2.2.0-c31-reproducible-demo` approved
- [ ] Push and publish authorized
