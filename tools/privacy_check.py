"""Checks the files about to be committed for personal data before they leave your computer.

Usage (from the repository folder):  python tools/privacy_check.py [folder]

It looks for:
- e-mail addresses, Windows and macOS user folders, private IP addresses
- words listed in tools/private_terms.txt (one per line; that file is never committed)
- hidden text inside PNG and JPEG images (Blender writes the .blend path into every render)
- files that must never be committed: .blend files, G-code, print exports, face scans
- files over 25 MB
Exit code 0 means nothing was found.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
SKIP_DIRS = {'.git', '__pycache__'}
TEXT_EXT = {'.md', '.py', '.bat', '.cmd', '.txt', '.yml', '.yaml', '.json', '.html', '.css', '.js', '.ini', '.cfg',
            '.toml', '.gitignore', '.gitattributes', ''}
NEVER = {'.blend', '.blend1', '.gcode', '.bgcode', '.3mf', '.sldprt', '.fbx', '.glb', '.gltf', '.obj', '.ply'}
ALLOWED_MODELS = {'samples/sample_mask_blank.stl'}
PATTERNS = {
    'e-mail address': re.compile(r'[A-Za-z0-9._%+-]+@(?!users\.noreply\.github\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}'),
    'Windows user folder': re.compile(r'[A-Za-z]:[\\/]+Users[\\/]+(?!<|\.\.\.|you|YOU|Name)[^\\/\s]+', re.I),
    'macOS/Linux home folder': re.compile(r'/(?:Users|home)/(?!<|you\b)[A-Za-z0-9._-]+'),
    'private IP address': re.compile(r'\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b'),
    'Tailscale address': re.compile(r'\.ts\.net\b|\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b'),
}
PNG_KEEP = {b'IHDR', b'PLTE', b'IDAT', b'IEND', b'tRNS', b'gAMA', b'cHRM', b'sRGB', b'iCCP', b'sBIT', b'pHYs'}

terms_file = ROOT / 'tools' / 'private_terms.txt'
TERMS = []
if terms_file.exists():
    TERMS = [w.strip().lower() for w in terms_file.read_text(encoding='utf-8').splitlines()
             if w.strip() and not w.startswith('#')]


def files():
    try:   # in a Git checkout, check what Git would commit (tracked + new, not ignored)
        out = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-co', '--exclude-standard'],
                             capture_output=True, text=True, check=True).stdout
        names = [n for n in out.splitlines() if n]
        if names:
            return [ROOT / n for n in names]
    except (OSError, subprocess.CalledProcessError):
        pass
    return [p for p in ROOT.rglob('*') if p.is_file() and not (SKIP_DIRS & set(p.relative_to(ROOT).parts))
            and p != terms_file]


def png_extra_chunks(data):
    pos, extra = 8, set()
    while pos + 8 <= len(data):
        n = int.from_bytes(data[pos:pos + 4], 'big')
        kind = data[pos + 4:pos + 8]
        if kind not in PNG_KEEP:
            extra.add(kind.decode('latin-1'))
        pos += 12 + n
    return extra


findings = []
checked = 0
for path in files():
    rel = path.relative_to(ROOT).as_posix()
    if rel == 'tools/private_terms.txt':
        findings.append((rel, 'the private words list must never be committed'))
        continue
    checked += 1
    ext = path.suffix.lower()
    if ext in NEVER or (ext == '.stl' and rel not in ALLOWED_MODELS) or 'print_export/' in rel:
        findings.append((rel, 'file type that must not be committed'))
    if path.stat().st_size > 25 * 1024 * 1024:
        findings.append((rel, 'larger than 25 MB'))
    data = path.read_bytes()
    if ext == '.png':
        extra = png_extra_chunks(data)
        if extra:
            findings.append((rel, 'hidden image data: ' + ', '.join(sorted(extra))))
        continue
    if ext in ('.jpg', '.jpeg'):
        if b'Exif' in data[:65536] or b'http://ns.adobe.com/xap' in data or b'c2pa' in data:
            findings.append((rel, 'hidden image data (EXIF/XMP/C2PA)'))
        continue
    if ext not in TEXT_EXT and path.name not in ('LICENSE',):
        continue
    text = data.decode('utf-8', errors='replace')
    if rel == 'tools/privacy_check.py':   # this file holds the patterns themselves
        continue
    for line_no, line in enumerate(text.splitlines(), 1):
        for label, pattern in PATTERNS.items():
            for m in pattern.finditer(line):
                findings.append((rel + ':%d' % line_no, '%s: %s' % (label, m.group(0))))
        low = line.lower()
        for term in TERMS:
            if term in low:
                findings.append((rel + ':%d' % line_no, 'private word "%s": %s' % (term, line.strip()[:100])))

print('checked %d files, %d private words loaded' % (checked, len(TERMS)))
for where, what in findings:
    print('  %-50s %s' % (where, what))
print('NOTHING FOUND' if not findings else '%d FINDINGS' % len(findings))
sys.exit(1 if findings else 0)
