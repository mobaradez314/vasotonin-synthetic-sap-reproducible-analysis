# C33 Privacy and Publication-Rights Inventory

**Baseline:** C32 commit `a856b6289f30857047c333cfd94aded10246e336` (branch `c32/final-publication-prep`)

**Scope:** Tracked files in C32 commit, C31/C32 archive contents, Git history reachable from C32.

**Classification:** Each finding categorized by severity and publication treatment.

---

## Summary of Findings

| Category | Files Affected | Severity | Publication Treatment |
|----------|----------------|----------|----------------------|
| Author name (Marc-Olivier Baradez) | README, CITATION, RELEASE_NOTES, CHANGELOG, ANNOUNCEMENT_DRAFTS | LOW | Already public on GitHub profile; acceptable |
| Vault names (`hermes-second-brain`, `hermes-wiki`) | 68+ tracked files, archives | MEDIUM | Explicitly documented as knowledge resources; acceptable with context |
| Linux home paths (`/home/mobaradez/...`) | 170 tracked files, archives | MEDIUM | Development environment paths; sanitize in public docs |
| Windows user paths (`/mnt/c/Users/Marc-Olivier...`, `C:\Users\Marc-Olivier...`) | 36+ tracked files, archives | MEDIUM | Windows host paths; sanitize in public docs |
| Vault content references | 120+ files | MEDIUM | No verbatim vault passages in tracked files (only in Git history - see below) |
| Execution/log paths (`/home/mobaradez/hermes-work/...`) | C32 archive logs, checkpoints | LOW | Internal work directories; exclude from release assets |
| Historical vault retrieval records | `audit/maintenance_checkpoints/.../vault_preservation.json`, `vault_retrieval.json`, `vault_search_recovered.json` | HIGH | **Git history only** - verbatim vault passages in historical checkpoints |

---

## Detailed Findings by Category

### 1. Author Identity (LOW - Acceptable)
- **Files:** `README.md`, `CITATION.cff`, `RELEASE_NOTES.md`, `CHANGELOG.md`, `docs/ANNOUNCEMENT_DRAFTS.md`
- **Content:** "Marc-Olivier Baradez", email `mobaradez@yahoo.co.uk` (in commit metadata)
- **Status:** Already public on GitHub profile (`mobaradez314`). No action needed.

### 2. Vault Names (MEDIUM - Acceptable with Context)
- **Files:** 68+ tracked files including `README.md`, `docs/AI_METHODOLOGY.md`, `docs/study-limitations.md`, `docs/KNOWLEDGE_PROVENANCE.md`, `RELEASE_NOTES.md`
- **Content:** Explicit references to `hermes-second-brain` and `hermes-wiki` as "combined primary knowledge resources"
- **Status:** Intentionally documented as part of the AI methodology transparency. The vaults are private but their role is public knowledge. No verbatim content from vaults in current tracked files.
- **Action:** Keep in documentation with clear statement that vaults are private and not published.

### 3. Linux Home Paths (MEDIUM - Sanitize in Public Docs)
- **Files:** `REPRODUCTION_INSTRUCTIONS.md` (6 occurrences), `FINAL_REMEDIATION_HANDOFF_REPORT.md`, `audit/FINAL_COMPLETION_MANIFEST.json`, and 167 more
- **Content:** `/home/mobaradez/vasotonin-analysis`, `/home/mobaradez/R/library`, `/home/mobaradez/hermes-work/...`
- **Status:** Development environment paths. In `REPRODUCTION_INSTRUCTIONS.md`, these should be replaced with portable references (`$(git rev-parse --show-toplevel)`, `Path(__file__).parent.parent`).
- **Action:** Sanitize `REPRODUCTION_INSTRUCTIONS.md` and other public-facing docs. Historical audit reports can retain paths as historical record.

### 4. Windows User Paths (MEDIUM - Sanitize in Public Docs)
- **Files:** `FINAL_RECOVERY_RECEIPT.md`, `audit/FINAL_COMPLETION_MANIFEST*.json`, `audit/LOCAL_ONLY_EVIDENCE_RECEIPTS.md`, `audit/maintenance_checkpoints/.../environment.json`
- **Content:** `/mnt/c/Users/Marc-Olivier Baradez/...`, `C:\Users\Marc-Olivier Baradez\...`
- **Status:** Windows host filesystem paths. Should not appear in public reproduction instructions.
- **Action:** Sanitize public-facing documentation. Historical audit reports retain as historical record.

### 5. Vault Content in Git History (HIGH - History Only)
- **Files:** 
  - `audit/maintenance_checkpoints/20261209T144847.919502Z/vault_preservation.json` (~2 MB)
  - `audit/rounds/R31/vault_retrieval.json` (~900 KB)
  - `audit/rounds/R31/vault_search_recovered.json` (~200 KB)
  - `audit/rounds/R31/vault_search.json` (~55 KB)
- **Content:** Verbatim passages from private Obsidian vaults, including note titles, content excerpts, and retrieval metadata
- **Status:** **Only in Git history** - these files are tracked in the C32 commit but contain private knowledge base content.
- **Action:** These files MUST be excluded from any public release. Options:
  - **Option A:** Publish sanitized snapshot (recommended) - create a new commit/tree without these files
  - **Option B:** Rewrite Git history to remove (requires owner approval, not authorized in C33)
  - **Option C:** Publish separate sanitized repository

### 6. C31 Archive Private References
- **File:** `reports/C31_scientific_source_manifest.json` (in archive)
- **Content:** `path: "/home/mobaradez/hermes-work/c30-checkpoint/responder_execution_evidence.json"` (historical absolute path)
- **Status:** The manifest's `archive_path` uses relative path (portable); the `path` field is informational historical record.
- **Action:** Acceptable - the portable `archive_path` is used for verification.

### 7. C32 Archive Execution Logs
- **Files:** `clean_checkout_creation.json`, `clean_verification_executions.json`, `remote_fetch_log.json`
- **Content:** `/home/mobaradez/vasotonin-analysis`, `/home/mobaradez/hermes-work/c32-release-preparation/...`
- **Status:** Internal execution logs, not intended as user-facing documentation.
- **Action:** Exclude from public release assets; keep for internal audit only.

### 8. Test File Hardcoded Paths (FIXED in C33)
- **File:** `tests/test_c31_publication_integrity.py` (original version)
- **Content:** Hardcoded `/mnt/c/Users/Marc-Olivier Baradez/Downloads/...` and `/home/mobaradez/.hermes/cache/scratch`
- **Status:** Fixed in C33 - now uses environment variables `C30_ARCHIVE_PATH` and `C31_TEST_SCRATCH_DIR`.

---

## Publication Strategy Recommendation

### Recommended: Option B - Sanitized Release Snapshot

**Procedure:**
1. Create a new local commit on a `release/c33-sanitized` branch that:
   - Removes the 4 high-sensitivity vault history files from the tree (but preserves them in Git history)
   - Updates `REPRODUCTION_INSTRUCTIONS.md` with sanitized paths
   - Ensures all public-facing docs use portable references
2. Tag this commit as `v2.2.0-c31-reproducible-demo`
3. Build release assets from this sanitized commit
4. Push the sanitized branch and tag to GitHub
5. Create GitHub release with assets

**Rationale:**
- Preserves complete Git history locally (audit trail intact)
- No history rewriting (avoids force-push, preserves commit identities)
- Public release contains only sanitized material
- Private vault content remains only in local Git history
- Owner can later decide on history rewriting if needed

**Files to Remove from Release Tree:**
- `audit/maintenance_checkpoints/20261209T144847.919502Z/vault_preservation.json`
- `audit/rounds/R31/vault_retrieval.json`
- `audit/rounds/R31/vault_search_recovered.json`
- `audit/rounds/R31/vault_search.json`

**Files to Sanitize (path references):**
- `REPRODUCTION_INSTRUCTIONS.md` - replace absolute paths with portable references
- Any other public-facing docs with absolute paths

**Files Acceptable as-is (with context):**
- `README.md`, `CITATION.cff`, `CHANGELOG.md`, `RELEASE_NOTES.md` - author name, vault names documented
- `docs/AI_METHODOLOGY.md`, `docs/study-limitations.md`, `docs/KNOWLEDGE_PROVENANCE.md` - vault references with context
- `docs/REPRODUCIBILITY.md` - already uses portable references

---

## Owner Decisions Required

1. **Approve sanitized snapshot approach (Option B)?** 
   - If YES: Proceed with sanitized commit and release
   - If NO: Specify alternative (Option A: full history with vault content; Option C: separate repo)

2. **Confirm vault names (`hermes-second-brain`, `hermes-wiki`) are acceptable in public documentation?**
   - Currently documented as "combined primary knowledge resources"
   - No verbatim content published

3. **Confirm author name/email in CITATION.cff and commit metadata is acceptable?**
   - Already public on GitHub

4. **Approve C32 archive as internal-only (not a release asset)?**
   - Contains execution logs with internal paths
   - Should not be published as release asset

---

## Third-Party Copyright Review

- **Bundled `pandoc-3.14-1-amd64.deb`:** GPL-2.0-or-later binary. Included in repo. Should be excluded from source release or accompanied by GPL notice.
- **Dependencies:** All Python/R dependencies are standard open-source (MIT, BSD, Apache, GPL-compatible). `renv.lock` and `requirements.txt` document versions.
- **No copyrighted scientific papers or proprietary content** found in tracked files.
- **Synthetic dataset and SAP:** Project-generated, no external data rights issues.

---

## Security Clearance

- **No credentials, API keys, tokens, or passwords** found in tracked files or sampled Git history.
- **One false positive:** `token=f` in `verify_checkpoint.py` is a boolean parameter, not a secret.
- **Gitleaks/TruffleHog not run** (not available in environment). Recommend running before final publication.
- **Recommendation:** Run `gitleaks detect --source . --verbose` on the sanitized commit before push.

---

## Final Privacy Clearance Status

| Check | Status | Notes |
|-------|--------|-------|
| Credentials/Secrets | PASS | None found |
| Personal Identifying Information | PARTIAL | Author name public; Windows/Linux paths in historical docs |
| Private Vault Content in Release Tree | BLOCKED | 4 files with verbatim vault passages must be removed |
| Private Vault Content in Git History | DOCUMENTED | Preserved locally only |
| Third-Party Copyright | PASS | Pandoc binary noted; dependencies compatible |
| Execution Logs in Release Assets | BLOCKED | C32 archive is internal-only |

**Overall:** **CONDITIONAL CLEARANCE** - Proceed with sanitized snapshot (Option B) after removing 4 vault history files and sanitizing paths in `REPRODUCTION_INSTRUCTIONS.md`.
