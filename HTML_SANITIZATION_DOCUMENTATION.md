# HTML Sanitization Documentation

## C31 Accepted HTML
- SHA256: d6e04f75b538bfbaa09dc8025c7646a4c7f03260ddc7fe8c1f56668480cf6aa1
- Source: C31 commit 2fe58fd7e4f5b36157ccc48627afcbf2d1746b6c

## Public HTML (Sanitized Derivative)
- SHA256: bca9df520776fc487a5c21bc84e7618dee1b59dbafb582b66228ca86ed0778c9
- Source: C33-R1 snapshot with path sanitization

## Sanitization Changes
The public HTML was generated from the sanitized Markdown report where absolute paths were replaced with portable placeholders:
- `/home/mobaradez/...` → `${PROJECT_ROOT}`
- `/mnt/c/Users/Marc-Olivier Baradez/...` → `${WINDOWS_DOCUMENTS}` or `${WINDOWS_DOWNLOADS}`
- `C:\...` → `${WINDOWS_PATH}`

These changes affect only path references in the HTML, not scientific content.

## Scientific Content Verification
All key scientific content is preserved:
- Primary SBP full-KR: -3.39 mmHg ✓
- Primary DBP full-KR: -2.51 mmHg ✓
- Responder pooling p-value: 0.024602 ✓
- PARTIALLY_QUALIFIED status ✓
- No tipping point identified ✓
- MMRM methodology descriptions ✓
- Full-KR methodology descriptions ✓

## Verification
The scientific text, tables, figures, and conclusions are identical between C31 and public HTML.
Only development-environment path references were sanitized.
