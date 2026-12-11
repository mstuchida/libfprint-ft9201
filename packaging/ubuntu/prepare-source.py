#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-2.1-or-later
"""Reconstruct the review source from hash-locked Ubuntu archives and patches."""
import hashlib
import json
import shutil
from pathlib import Path
import subprocess
import sys
import urllib.request

recipe = Path(__file__).resolve().parent
repo = recipe.parent.parent
if len(sys.argv) != 2:
    raise SystemExit('usage: prepare-source.py NEW_WORK_DIRECTORY')
work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True, exist_ok=False)
downloads = work / 'downloads'
downloads.mkdir()
lock = json.loads((recipe / 'sources.lock.json').read_text())
for item in lock['files']:
    dest = downloads / item['name']
    with urllib.request.urlopen(item['url'], timeout=120) as src, dest.open('xb') as dst:
        while block := src.read(1024 * 1024):
            dst.write(block)
    if hashlib.sha256(dest.read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit('checksum mismatch: ' + item['name'])
source = work / 'source'
dsc = next(downloads.glob('*.dsc'))
# Integrity is checked above against all three pinned hashes. Signature trust
# is a separate release gate; --no-check avoids an implicit local keyring.
subprocess.run(['dpkg-source', '--no-check', '-x', str(dsc), str(source)], check=True)
for name in ('focaltech_ft9201.c', 'focaltech_ft9201.h'):
    shutil.copyfile(repo / 'driver' / name, source / 'libfprint/drivers' / name)
for name in (recipe / 'patches/series').read_text().splitlines():
    if not name or name.startswith('#'):
        continue
    patch = recipe / 'patches' / name
    with patch.open('rb') as inp:
        subprocess.run(['patch', '--batch', '--forward', '--fuzz=0', '-p1'],
                       cwd=source, stdin=inp, check=True)
for name in ('focaltech_ft9201.c', 'focaltech_ft9201.h'):
    if (source / 'libfprint/drivers' / name).read_bytes() != (repo / 'driver' / name).read_bytes():
        raise SystemExit('driver mirror mismatch: ' + name)
print(source)
