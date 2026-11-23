# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.0.x   | ✓ |

## Reporting a Vulnerability

This is a synthetic clinical trial analysis repository for educational and methodological demonstration purposes. It does not handle real participant data, credentials, or sensitive information.

If you discover a security issue in the analysis code (e.g., code injection, path traversal), please report it by opening a GitHub issue with the "security" label.

## Data Privacy

- **No real participant data** - All data is synthetic (software-generated)
- **No credentials or secrets** - Repository contains no API keys, passwords, or tokens
- **No PHI/PII** - All participant identifiers are synthetic (VST-0001 to VST-0272)
- **No protected health information** - All clinical values are simulated

## Frozen Inputs Integrity

All frozen inputs are verified by SHA256 checksums recorded in `inputs/manifest.json`:

| File | SHA256 |
|------|--------|
| VASOTONIN_Statistical_Analysis_Plan_v2.docx | fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a |
| VASOTONIN_synthetic_corrected_v2.csv | 82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd |
| VASOTONIN_generate_corrected_v2.py | bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c |

Any modification to frozen inputs will be detected by checksum verification.

## Dependencies

All Python dependencies are standard scientific libraries available from PyPI:
- numpy >= 1.26
- scipy >= 1.13
- pandas >= 2.2
- statsmodels >= 0.15

No private or unpublished packages are used.