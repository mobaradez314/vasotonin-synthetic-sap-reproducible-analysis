# Publication path sanitisation — correction ledger

Date: 2026-12-20  
Status: CANDIDATE FOR OWNER APPROVAL. No public release.  
Approved parent archive SHA256: `b2e5d934891560ee3b6c6178720baf07dbb49e034ecedad32304668fd08668ba` (15,590,670 bytes; 35 regular members; CRC and both manifests verified).

## Authorised changes

Exactly two path substitutions in section 15.5, Recovery Instructions (canonical lines 878 and 884; layout lines 880 and 886). The private absolute directory prefix was replaced; its original value is intentionally not reproduced in this publication package. The backup filename, commands, quotation marks and expected SHA256 values remain unchanged.

New commands (the directory is a placeholder for the actual local backup location):

```bash
sha256sum "/path/to/your/local/backup/parent/directory/Vasotonin scientific backups/vasotonin_R37_R38_backup_20261210.tar.gz"
tar -xzf "/path/to/your/local/backup/parent/directory/Vasotonin scientific backups/vasotonin_R37_R38_backup_20261210.tar.gz"
```

The replacement prefix has the same length as the original (73 characters). Retaining the generic backup folder name and using a portable placeholder preserves line wrapping without including personal filesystem details. A shorter placeholder was rejected during local testing because it changed DOCX pagination; that trial is not included.

## Implementation and verification

- Markdown (canonical and layout) and HTML: exact two byte-string replacements, inverse comparison to the source confirms all other bytes unchanged.
- DOCX: exact two text replacements in word/document.xml; every other decompressed ZIP member byte-identical, XML parses successfully, CRC passes, all 11 embedded PNG hashes match the approved figures. All section, table, caption, style and image markup untouched.
- PDF: controlled replacement of the two existing text drawing operators in page 40's content stream, using the original font's ToUnicode mapping, preserving coordinates, font, color, line wrapping and all other page drawing operators. Full non-incremental save (no previous revision appended). PDF serializer re-expresses some object dictionaries and cross-reference structures; no alteration to decoded image streams or unaffected page content streams. All 44 page dimensions, extracted text (after exact substitution) and image references verified. Raster comparison at 1.5x: 43 pages pixel-identical; differences on page 40 limited to the path text. Affected page visually inspected; both commands legible and no new overlaps or clipping.
- DOCX rendered with the same LibreOfficeDev 26.8.0.0.alpha0 installation before and after: 47 pages each, 46 pixel-identical at 1.5x, differences only on page 42 in the two path lines. Layout and text after whitespace normalization and path substitution match across the entire rendered document. Affected page visually inspected. The original review recorded 44 DOCX pages in its earlier rendering environment; the different local renderer produced 47 even before the edit. No claim of exact Microsoft Word pagination or reproduction of the prior renderer is made.
- HTML structural verification: parsed recovery code block contains both exact replacement paths and all 11 embedded PNGs hash-match the approved assets. Browser rendering not performed because a working local Chromium executable was unavailable. All HTML bytes outside the path replacements are identical.
- All 22 standalone assets byte-identical; original nested figure manifest (25 entries) verified and unchanged. All 30 original members other than the five edited reports/sources are preserved except the updated outer manifest.
- Full archive member inventory and SHA256 manifest regenerated, now binding the nested figure manifest as well. No embedded old manuscript or backup command retained in the package.
- Bounded privacy scan: original path and common owner-specific path patterns checked against raw member bytes, expanded DOCX parts, extracted PDF text, metadata, PDF objects and decoded non-image streams including exact original encoded PDF path text, PNG metadata and embedded HTML image metadata. No remaining known owner-specific filesystem path detected. This is not an exhaustive general secrets audit, OCR scan of unchanged figures, or Git history audit.

## Changed file hashes

| Member | Approved SHA256 | Sanitised SHA256 |
|---|---|---|
| report.md | `aec92395ea02f6d136d09e2308d0164aafa1fa220fa5c82c4e8b7f2400644b90` | `836752948bcbf80b697c9446fe47ed498a684a1d7e847a07de190a6b9ff8414e` |
| layout.md | `461954caf5ec2761bd8c22445e8b08ce5a4d61347ac8aedc7b2a0b97bb14129c` | `8f4af619bccc537e150d6748d3df677b4efaddfa318ac6b82cdc97ce1ce394bb` |
| report.pdf | `877ab52599bd99bf424f912543216910356d94b132d63717355740a7a53b8613` | `197906d73fe35c1032707fad8bdd3c54ae476a90b4792880ab046bff0db6a35a` |
| report.docx | `e46e65d529e684855528cc7e10441d0cddf6d85ada9eb62d162fc88e08407591` | `3f5ca707ddd43100f74998fdd8c8c605edaa0851617a49f3c8d5138d01cd2a36` |
| report.html | `47488735ef0324eaf1342eafdcc23242284b007b3ae7be685bd0fba0dbf2ee9e` | `0eb635b09eadee5812d500012098a8a4722ab1738d67635c43051452c81caa04` |

## Preserved scientific qualification

- SCIENTIFIC_QUALIFICATION = PARTIALLY_QUALIFIED
- SAP_COMPLIANCE = PARTIAL
- RESPONDER_CONFIRMATORY_ELIGIBILITY = NOT_ESTABLISHED
- HR_INTERPRETATION = DESCRIPTIVE_ONLY

No scientific analysis, regeneration of figures, changes to statistical methods, changes to scientific content, GitHub writes or release operations were undertaken. Existing production implementation, production instructions, and historical review status retained byte-for-byte; the latter describes the earlier review state, not this candidate's owner acceptance. Owner approval of this sanitised archive remains required.
