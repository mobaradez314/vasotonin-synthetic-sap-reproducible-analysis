#!/usr/bin/env python3
"""
Verify frozen inputs checksums.
"""
import hashlib
from pathlib import Path

expected = {
    'inputs/frozen/VASOTONIN_Statistical_Analysis_Plan_v2.docx': 'fcc0fe23b3518b3c5591d0d2d4b50d658f7a95ac04186b335dff9a585fdbf78a',
    'inputs/frozen/VASOTONIN_synthetic_corrected_v2.csv': '82abced9da313661308b71d27e2c9164b06229cec45264fb19678d52beaf50fd',
    'inputs/frozen/VASOTONIN_generate_corrected_v2.py': 'bc409122d2ffc8a5541b4e01313698084211df4246004d419cb96c14fbe85e5c'
}

for path, expected_hash in expected.items():
    actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    assert actual == expected_hash, f'{path}: expected {expected_hash}, got {actual}'
print('All frozen inputs verified')