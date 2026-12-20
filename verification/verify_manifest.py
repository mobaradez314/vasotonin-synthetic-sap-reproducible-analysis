"""Read-only SHA256 inventory check. Run with Python 3 from any directory."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / 'release-manifest.json').read_bytes())
rows = manifest['files']
names = {r['path'] for r in rows}
if not names or len(rows) != len(names):
    raise SystemExit('Empty or duplicate inventory')
# Check a clean checkout or extracted source archive, not only listed files.
import os
actual = set()
for base, dirs, files in os.walk(root):
    parent = Path(base)
    if parent == root and '.git' in dirs:
        dirs.remove('.git')
    if any((parent / d).is_symlink() for d in dirs):
        raise SystemExit('Unexpected directory symlink')
    for name in files:
        item = parent / name
        if item.is_symlink():
            raise SystemExit('Unexpected file symlink')
        if item in (root / '.git', root / 'release-manifest.json'):
            continue
        actual.add(item.relative_to(root).as_posix())
if actual != names:
    raise SystemExit('Manifest and checkout file inventories differ')
for row in rows:
    path = root / row['path']
    if not path.resolve().is_relative_to(root) or not path.is_file():
        raise SystemExit('Unsafe manifest path')
    if path.stat().st_size != row['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
        raise SystemExit('Mismatch: ' + row['path'])
print(f'{len(rows)} files match the release manifest. No analyses or renderers were run.')
