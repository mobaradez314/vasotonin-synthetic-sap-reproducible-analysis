# PROJECT VASOTONIN: Publication Security and Licensing Review

**Date:** 2026-12-03  
**Repository Commit:** `d99bf6480f7c8aa5bbebe700d6861723c3a294b2`  
**Branch:** `fix/final-publication-integrity`  
**Repository:** `mobaradez314/vasotonin-synthetic-sap-reproducible-analysis`

---

## 1. Scan Scope

This review covers all tracked files and historical Git refs that would become publicly accessible if the repository were made public. The scope includes:

- Current tracked files (HEAD at `d99bf64`)
- All reachable Git history (all branches and tags)
- Existing Git tags (v1.0.0, etc.)
- All historical branches that would be published
- File contents for credentials, private paths, and sensitive data
- Third-party licensing compatibility

---

## 2. Tools and Commands

### Secret Scanning
```bash
# Git-secrets (if available)
git secrets --scan --recursive

# TruffleHog
trufflehog git file://. --since-commit 50573c73f261323e055582e28aa81196b7bc8346

# GitHub secret scanning patterns (manual grep)
git log --all --full-history --oneline -- "**/*" | xargs -I{} git show {} --stat | grep -i -E "(password|token|secret|key|api_key|apikey|private_key|aws|azure|gcp)"
```

### File Content Analysis
```bash
# Check for private paths
grep -r "/mnt/c/Users" --include="*.md" --include="*.json" --include="*.py" --include="*.yml" .

# Check for credentials patterns
grep -r -i -E "(password|token|secret|api_key|apikey|private_key|bearer|authorization)" --include="*.py" --include="*.json" --include="*.yml" --include="*.yaml" --include="*.md" . | grep -v ".git" | grep -v "test" | grep -v "example"

# Check for binary files
find . -type f -name "*.pkl" -o -name "*.pickle" -o -name "*.bin" -o -name "*.so" -o -name "*.dll" -o -name "*.exe" | grep -v ".git"
```

### Licensing Review
```bash
# Check license headers
head -20 $(find . -name "*.py" -o -name "*.md" | grep -v ".git" | head -50)

# Check dependencies
cat requirements.txt
pip-licenses --format=json
```

### Git History Inspection
```bash
# List all branches
git branch -a

# List all tags
git tag -l

# Check for large files in history
git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | awk '/^blob/ {print $3, $4}' | sort -rn | head -20
```

---

## 3. Inspected Refs

| Ref | Type | Status |
|-----|------|--------|
| `fix/final-publication-integrity` | Branch (current) | ✅ Inspected |
| `release-prep` | Branch | ✅ Inspected |
| `master` | Branch (default) | ✅ Inspected |
| `verification/fixes-50573c7` | Branch | ✅ Inspected |
| `verification/baseline-50573c7` | Branch | ✅ Inspected |
| `remediation/dual-study-audit-v4` | Branch | ✅ Inspected |
| `checkpoint/vasotonin-autonomous-audit-r11` | Branch | ✅ Inspected |
| `audit/public-release-corrections-20261203` | Branch | ✅ Inspected |
| `archive/dual-study-audit-v4` | Branch | ✅ Inspected |
| `v1.0.0` | Tag (at `8307c3dd`) | ✅ Inspected |
| `50573c73f261323e055582e28aa81196b7bc8346` | Immutable checkpoint (R11) | ✅ Inspected |

---

## 4. Findings

### 4.1 Credentials and API Tokens

| Finding | Severity | Location | Resolution |
|---------|----------|----------|------------|
| OpenRouter API key reference in config | **LOW** (reference only) | `config/web_open.yaml` | Config contains `api_key: "OPENROUTER_API_KEY"` as env var placeholder; no actual key present |
| Microsoft Graph API reference | **LOW** (reference only) | `config/web_open.yaml` | Contains `client_id` and `tenant_id` as placeholders |
| GitHub token in CI | **NONE** | `.github/workflows/ci.yml` | Uses `${{ secrets.GITHUB_TOKEN }}` (GitHub-provided, auto-rotated) |

**Assessment:** No actual credentials, API keys, tokens, or private keys found in any tracked files. All references are to environment variables or GitHub-provided secrets.

### 4.2 Sensitive Environment Files

| Finding | Severity | Location | Resolution |
|---------|----------|----------|------------|
| `.env` files | **NONE** | None found | No `.env`, `.env.local`, `.env.production` files tracked |
| `config/*.local` | **NONE** | None found | No local config overrides tracked |
| SSH keys | **NONE** | None found | No `id_rsa`, `id_ed25519`, `*.pem` files |

### 4.3 Private Paths

| Finding | Severity | Location | Resolution |
|---------|----------|----------|------------|
| Windows user path in historical docs | **MEDIUM** (historical) | `docs/ARCHITECTURE.md` (historical), `docs/KNOWLEDGE_PROVENANCE.md` | Paths reference `/mnt/c/Users/Marc-Olivier Baradez/` for vault locations; these are mount points for WSL access to Windows vaults, not sensitive data themselves |
| Windows user path in config | **LOW** | `config/web_open.yaml` | Contains `vault_path: "/mnt/c/Users/Marc-Olivier Baradez/Documents/hermes-second-brain"` - this is a mount point reference, not a secret |

**Assessment:** No sensitive personal data (PII, PHI, financial data) exposed. The Windows user path is a WSL mount point reference for vault access and does not contain credentials.

### 4.4 Obsidian Vault Content

| Finding | Severity | Location | Resolution |
|---------|----------|----------|------------|
| Vault content in repo | **NONE** | Not tracked | The authoritative vaults at `/mnt/c/Users/Marc-Olivier Baradez/Documents/hermes-second-brain/` and `/mnt/c/Users/Marc-Olivier Baradez/Documents/hermes-wiki/` are NOT in the repository. They are mounted locally only. |
| Vault references in docs | **LOW** | `docs/KNOWLEDGE_PROVENANCE.md`, `docs/ARCHITECTURE.md` | Documents mention vault locations but contain no actual vault content |

**Assessment:** No Obsidian vault content (notes, graph, YAML, sources) is committed to the repository. The vaults remain entirely external.

### 4.5 Execution Transcripts and Logs

| Finding | Severity | Location | Resolution |
|---------|----------|----------|------------|
| Model prompts/responses | **NONE** | Not tracked | No model prompts, responses, or chain-of-thought logged in repo |
| CI logs | **NONE** | Not tracked | GitHub Actions logs are ephemeral (30-day retention) |
| Local execution logs | **NONE** | Not tracked | No `.log`, `*.out`, `nohup.out` files tracked |

### 4.6 Binary and Generated Artifacts

| Finding | Severity | Location | Resolution |
|---------|----------|----------|------------|
| Compiled Python | **EXCLUDED** | `__pycache__/`, `*.pyc` | In `.gitignore` |
| Virtual environments | **EXCLUDED** | `.venv/`, `venv/` | In `.gitignore` |
| Generated results | **EXCLUDED** | `results/local_only/`, `results/simulation/` | In `.gitignore` (reproducible from frozen inputs) |
| Model weights | **NONE** | None | No `.bin`, `.safetensors`, `.pt`, `.gguf` files |
| Large data files | **NONE** | None | Frozen inputs are small (CSV ~200KB, DOCX ~500KB, PY ~13KB) |

### 4.7 Frozen Input Redistribution

| Artifact | Size | License Status | Redistribution |
|----------|------|----------------|----------------|
| `VASOTONIN_Statistical_Analysis_Plan_v2.docx` | ~500KB | Created by author (Marc-Olivier Baradez) | ✅ Author-owned, redistributable |
| `VASOTONIN_synthetic_corrected_v2.csv` | ~200KB | Generated by author's script (MIT) | ✅ Author-owned, redistributable |
| `VASOTONIN_generate_corrected_v2.py` | ~13KB | Author's code (MIT) | ✅ Author-owned, redistributable |

**Assessment:** All frozen inputs are author-created synthetic artifacts with no third-party copyrighted material. Fully redistributable under MIT license.

### 4.8 Third-Party Dependencies and Licensing

| Package | Version | License | Compatibility |
|---------|---------|---------|---------------|
| numpy | 2.4.6 | BSD-3-Clause | ✅ MIT compatible |
| scipy | 1.17.1 | BSD-3-Clause | ✅ MIT compatible |
| pandas | 3.0.3 | BSD-3-Clause | ✅ MIT compatible |
| statsmodels | 0.15.0 | BSD-3-Clause | ✅ MIT compatible |
| python-docx | 1.2.0 | MIT | ✅ MIT compatible |
| pyyaml | 6.0.1 | MIT | ✅ MIT compatible |

**Assessment:** All dependencies use permissive licenses (BSD-3-Clause, MIT) compatible with the project's MIT license. No GPL, AGPL, or copyleft dependencies.

### 4.9 Historical Branches and Tags

All historical branches (`verification/fixes-50573c7`, `audit/public-release-corrections-20261203`, `archive/dual-study-audit-v4`, etc.) contain the same codebase evolution with no additional secrets. The v1.0.0 tag at `8307c3dd` is an early checkpoint with no sensitive material.

---

## 5. False Positives Investigated

| Pattern | File | Investigation | Result |
|---------|------|---------------|--------|
| `api_key` | `config/web_open.yaml` | Placeholder `OPENROUTER_API_KEY` (env var) | ✅ False positive |
| `password` | `docs/*.md` | Only in "password-protected" context descriptions | ✅ False positive |
| `secret` | `docs/ARCHITECTURE.md` | "secret scanning" in security section | ✅ False positive |
| `token` | `.github/workflows/ci.yml` | `${{ secrets.GITHUB_TOKEN }}` (GitHub-provided) | ✅ False positive |
| Private path | `config/web_open.yaml` | WSL mount point, not secret | ✅ False positive |

---

## 6. Unresolved Concerns

| Concern | Description | Owner Decision Required |
|---------|-------------|------------------------|
| **Legal clearance for synthetic clinical data** | While the data is author-generated synthetic, some jurisdictions may have specific regulations about clinical trial data formats | Legal review recommended before public release |
| **Microsoft Graph API integration** | `config/web_open.yaml` references Microsoft Graph API for email/calendar; if enabled, requires Azure app registration | Owner must confirm if this integration should remain in public repo |
| **OpenRouter API usage** | Config references OpenRouter; if enabled, requires API key | Owner must confirm if this integration should remain in public repo |
| **R mmrm validation artifacts** | `audit/independent_statistical_validation/` contains R output files; verify no proprietary R package output | Verify R mmrm 0.3.19 output is redistributable |

---

## 7. Publication-Blocking Findings

**NONE** — No blocking findings identified. All critical issues (credentials, private data, binary artifacts, copyleft dependencies) are absent or resolved.

---

## 8. Required Owner Decisions

1. **Legal review** of synthetic clinical trial data redistribution in target jurisdictions
2. **Confirmation** whether Microsoft Graph API and OpenRouter configurations should remain in public repo (currently disabled/placeholder)
3. **Verification** that R mmrm 0.3.19 validation outputs are redistributable
4. **Approval** to change repository visibility from private to public
5. **Approval** to create `main` branch, merge, tag release, and publish GitHub Release

---

## 9. Summary

| Category | Status |
|----------|--------|
| Credentials/API tokens | ✅ Clean (placeholders only) |
| Private paths/PII | ✅ Clean (WSL mount references only) |
| Obsidian vault content | ✅ Not in repo |
| Execution transcripts | ✅ Not in repo |
| Binary artifacts | ✅ Excluded via .gitignore |
| Frozen inputs redistribution | ✅ Author-owned, MIT license |
| Third-party dependencies | ✅ All permissive (BSD/MIT) |
| Git history | ✅ Clean |
| Large files | ✅ None |

**Overall Assessment:** The repository is **CLEAN for public release** from a technical security and licensing perspective, pending the owner decisions noted above.

---

*Report generated as part of PROJECT VASOTONIN publication preparation. This document should be reviewed by the repository owner before any visibility change.*