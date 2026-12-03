# Independent public-release review — 3 December 2026

**Scope:** Repository evidence and public-facing claims, assessed separately from the agent's own qualification summary.

**Audited starting commit:** `3dc016056cadc8115a42655c8a8d51b80ae72d71` on `release-prep`. **Verified GitHub Actions run:** [47078748754](https://github.com/mobaradez314/vasotonin-synthetic-sap-reproducible-analysis/actions/runs/47078748754) (success). The run proves the configured computational CI workflow passed on that SHA; it does **not** establish full statistical-method validation or original knowledge-vault attribution.

**Disposition:** `PUBLICATION_BLOCKED_PENDING_OWNER_AND_EVIDENCE_CHECKS`. This independent audit is not a claim of clinical software validation.

## Confirmed strengths

- Frozen SAP, synthetic CSV and generator are tracked with expected SHA256 values and verified by GitHub Actions.
- GitHub Actions successfully executed the configured Python analysis, output checks, independent checks, challenge tests and artifact upload on the stated SHA.
- Methods documentation and other release-preparation files exist.
- The repository openly acknowledges approximate Kenward–Roger, delta-adjusted MNAR and jump-to-reference procedures.

## Remaining publication blockers

1. **Approved infographic absent:** The README initially referenced `assets/project-infographic.png` but the audited commit contains no such file. The approved image must be added before a hero image can be shown.
2. **Default branch and visibility:** `master` is still the default at the older baseline; the repository is private. Owner-approved final integration into a usable public default branch and subsequent visibility change are still required.
3. **Evidence granularity:** `audit/claim_evidence_matrix.csv` reuses multiple claim IDs. Claim IDs should become unique, and claims must be anchored to exact existing paths and actual checks. Some references are prose or script-name claims, not immutable execution receipts.
4. **Release decision provenance:** The second GitHub Actions job reads a committed `audit/final_verification_report.json` and checks its `final_disposition` string; it does not independently recompute scientific qualification from the artifacts produced by the preceding job. Successful CI therefore confirms the configured workflow, not unqualified release-science correctness.
5. **Scientific gaps:** Primary degrees-of-freedom calculations do not establish full Kenward–Roger implementation; MNAR delta adjustment shifts observed values; J2R is a simplified model. These must remain visibly **PARTIAL**, and no unqualified “full SAP scientific correctness” assertion should be released.
6. **Knowledge grounding:** Agent-era retrieval claims lack decision-time source-bound receipts. The authoritative vaults were not empty, but their actual historical contribution is **NOT DEMONSTRATED**. See [Knowledge Provenance](../docs/KNOWLEDGE_PROVENANCE.md).
7. **Historical reports:** Multiple `FINAL` and `QUALIFICATION` documents at the repository root describe different historical commits. They should either be archived with clear historical context or reconciled to a single current report.
8. **Metadata and copyright:** Citation metadata previously included an unverified placeholder ORCID, outdated versions and an inconsistent title. The citation was corrected on the independent-audit branch; rights to all inputs, binary files and embedded graphics must still be approved by the owner.
9. **Git-history privacy check:** A full secret, private-path, licensing and data-leak audit of all public-reachable historical refs has not been independently completed. This must be checked before changing repository visibility.
10. **Current release artifacts:** `audit/release_status.json` and `audit/artifact_manifest.json` currently refer to the earlier CI-passing analysis candidate. They are historical manifests, **not manifests for a future public release**; the release must generate a fresh SHA-bound manifest and release record.

## Priority for the final public release

- Add the approved infographic, with alt text and a stable committed path.
- Complete historical security/licensing review and sanitize exposed personal filesystem paths where appropriate.
- Create one truthful, current evidence index, qualification summary and claim-ID scheme; retain old audit rounds as history, not competing live conclusions.
- Verify documentation, manifest paths and computation commands from a clean checkout pinned to the intended release commit.
- Make the final CI workflow run on the intended default branch and require real evidence checks in the release gate.
- Obtain owner approval for final branch integration, release tag and public visibility; publish a versioned GitHub Release only after those gates pass.

## Interpreting “qualified”

`LOCAL_ONLY_RELEASE_CANDIDATE_QUALIFIED` is an **internal automated workflow label**. The independently supportable public statement is narrower:

> The frozen synthetic analysis ran successfully through the configured GitHub Actions computational-verification workflow. The released experimental methods contain documented inferential and missing-data approximations; decision-time use of the two pre-existing knowledge vaults was not independently demonstrated. No real clinical efficacy, safety or deployment conclusions follow.

This audit preserves the valuable successful computational milestone without overstating the original scientific experiment.
