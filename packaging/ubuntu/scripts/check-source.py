#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-2.1-or-later
"""Check the exact source selection for this fork's SEKC Ubuntu recipe."""
from pathlib import Path
import hashlib
import re

recipe = Path(__file__).resolve().parent.parent
repo = recipe.parent.parent
manifest = recipe / 'SHA256SUMS'
expected = {}
for line in manifest.read_text().splitlines():
    digest, name = line.split('  ', 1)
    expected[name] = digest
selected = {'README.md', '.gitignore', 'driver/focaltech_ft9201.c',
            'driver/focaltech_ft9201.h', 'docs/SEKC_SFSD_01.md'}
selected.update(str(p.relative_to(repo)) for p in recipe.rglob('*')
                if p.is_file() and p != manifest and p.name != '.DS_Store')
if selected != set(expected):
    raise SystemExit('Source manifest selection differs from the recipe files.')
private_path = re.compile(rb'/(home|Users)/[A-Za-z0-9_.-]+/')
token = re.compile(rb'\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16})\b')
for name, digest in expected.items():
    path = repo / name
    if path.is_symlink():
        raise SystemExit('Symlink in selected source: ' + name)
    data = path.read_bytes()
    data.decode('utf-8')
    if b'\x00' in data or private_path.search(data) or token.search(data):
        raise SystemExit('Binary or private-data pattern in: ' + name)
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit('SHA-256 mismatch: ' + name)
print(f'PASS: {len(expected)} selected text source files match the manifest.')
print('This does not certify authentication security or upstream Git history.')
