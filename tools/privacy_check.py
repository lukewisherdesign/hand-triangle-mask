"""Privacy, leak and safety audit for this repository. Standard library only; run it before every push.

    python tools/privacy_check.py                      files Git would commit now
    python tools/privacy_check.py --all                files + every commit ever + GitHub settings
    python tools/privacy_check.py --zip RELEASE.zip    also everything inside a release zip
    python tools/privacy_check.py --blender BLENDER    also open each .blend and scan its raw bytes

Options can be combined. --history scans every blob and commit reachable from any branch or tag.
--github OWNER/REPO checks the live repository settings (needs the GitHub CLI, signed in).
Exit code 0 = no FAIL findings. WARN findings are shown but do not fail the run.

What it looks for, and the real incidents each rule comes from:
- Secrets: cloud, GitHub, AI, payment and chat tokens, private keys, passwords in URLs or assignments.
  (Leaked AWS and GitHub keys are found by scraping bots within minutes of a push.)
- Personal data: e-mail addresses, phone numbers, home-folder paths that reveal a username, private and
  Tailscale IP addresses, GPS positions, and any word in tools/private_terms.txt (never committed).
- Hidden data in files: PNG text/EXIF/C2PA chunks (Blender writes the .blend path into renders), JPEG
  EXIF/XMP/GPS, ZIP comments, STL headers, .blend absolute paths and auto-run scripts.
- Files that must never be committed: .env, keys and certificates, password stores, databases, logs,
  .blend files, G-code, scans, OS junk such as .DS_Store, Thumbs.db and desktop.ini, editor backups.
- Trojan Source (CVE-2021-42574): bidirectional-override and zero-width characters that make code read
  differently from how it runs.
- Unsafe code in what users run (viewer/*.py, .bat): network access, starting other programs, eval,
  pickle, ctypes, downloading. Any new use fails until reviewed.
- Git metadata: author and committer e-mails that are not GitHub no-reply addresses, local time zones
  (they reveal where you live), secrets or personal data in commit messages.
- History: anything above in ANY commit, because deleting a file does not remove it from Git.
- GitHub settings: public/private, secret scanning, push protection, open secret alerts, private
  vulnerability reporting, protection against force-push and deletion of main, risky workflows
  (pull_request_target, actions not pinned to a full commit), release assets matching their checksum.
"""
import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

SELF = 'tools/privacy_check.py'

# ---------------------------------------------------------------- rules
SECRETS = {  # audit-ignore (the patterns themselves)
    'AWS access key': r'\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b',  # audit-ignore
    'GitHub token': r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}',  # audit-ignore
    'Google API key': r'\bAIza[0-9A-Za-z_\-]{35}\b',  # audit-ignore
    'Google OAuth secret': r'\bGOCSPX-[A-Za-z0-9_\-]{20,}',  # audit-ignore
    'OpenAI / Anthropic key': r'\bsk-(?:proj-|ant-)?[A-Za-z0-9_\-]{20,}',  # audit-ignore
    'Slack token or webhook': r'\bxox[abprs]-[A-Za-z0-9\-]{10,}|hooks\.slack\.com/services/\S+',  # audit-ignore
    'Discord webhook': r'discord(?:app)?\.com/api/webhooks/\d+/\S+',  # audit-ignore
    'Stripe live key': r'\b(?:sk|rk)_live_[A-Za-z0-9]{16,}',  # audit-ignore
    'Twilio key': r'\bSK[0-9a-f]{32}\b',  # audit-ignore
    'Tailscale auth key': r'\btskey-[A-Za-z0-9\-]{10,}',  # audit-ignore
    'npm token': r'\bnpm_[A-Za-z0-9]{36}\b|_authToken\s*=',  # audit-ignore
    'Private key': r'-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY',  # audit-ignore
    'JSON web token': r'\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}',  # audit-ignore
    'Password in URL': r'[a-z][a-z0-9+.\-]*://[^\s/:@]+:[^\s/@]{3,}@',  # audit-ignore
    'Azure storage key': r'AccountKey=[A-Za-z0-9+/=]{40,}',  # audit-ignore
    'Secret assignment': r'(?i)\b(?:password|passwd|pwd|secret|api[_\-]?key|access[_\-]?token|auth[_\-]?token)\b\s*[:=]\s*["\'][^"\'\s]{8,}["\']',  # audit-ignore
}
PERSONAL = {  # audit-ignore
    'e-mail address': r'[A-Za-z0-9._%+\-]+@(?!users\.noreply\.github\.com\b|anthropic\.com\b|example\.(?:com|org)\b)[A-Za-z0-9.\-]+\.[A-Za-z]{2,}',  # audit-ignore
    'Windows user folder': r'(?i)[a-z]:[\\/]+(?:users|documents and settings)[\\/]+(?!<|you\b|public\b|default\b|name\b|\.\.\.)[^\\/\s"\'<>]+',  # audit-ignore
    'macOS/Linux home folder': r'/(?:Users|home)/(?!<|\.\.\.|you\b|runner\b|user\b|username\b)[A-Za-z0-9._\-]+',  # audit-ignore
    'private IP address': r'\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b',  # audit-ignore
    'Tailscale address or name': r'\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b|\b[a-z0-9\-]+\.ts\.net\b',  # audit-ignore
    'phone number': r'(?<![\d.])(?:\+?1[\s.\-]?)?\(?[2-9]\d{2}\)?[\s.\-]\d{3}[\s.\-]\d{4}(?![\d.])',  # audit-ignore
    'GPS position': r'(?i)\bGPS(?:Latitude|Longitude)\b|\b-?\d{1,2}\.\d{5,},\s*-?\d{1,3}\.\d{5,}\b',  # audit-ignore
    'MAC address': r'\b(?:[0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}\b',  # audit-ignore
}
TROJAN = re.compile('[%s]' % ''.join(chr(a) + '-' + chr(b) for a, b in ((0x202A, 0x202E), (0x2066, 0x2069), (0x200B, 0x200D), (0x2060, 0x2060), (0x180E, 0x180E))))
BOM_MID = chr(0xFEFF)
UNSAFE_USER_CODE = {  # audit-ignore (code that end users run: viewer/*.py and every .bat)
    'network access': r'^\s*(?:import|from)\s+(?:urllib|requests|http|socket|ftplib|smtplib|webbrowser|aiohttp)\b|\b(?:urllib\.request|requests|socket|webbrowser|http\.client)\.\w+\(',  # audit-ignore
    'starts other programs': r'\b(?:subprocess|os\.system|os\.popen|os\.startfile|os\.exec\w*|pty\.spawn)\b',  # audit-ignore
    'runs text as code': r'(?<![\w.])(?:eval|exec)\s*\(|\b__import__\s*\(',  # audit-ignore
    'unsafe deserialising': r'\b(?:pickle|marshal|shelve|dill)\b|yaml\.load\(',  # audit-ignore
    'native code': r'\bctypes\b|\bcffi\b',  # audit-ignore
    'download or encoded command': r'(?i)\b(?:Invoke-WebRequest|Invoke-RestMethod|iwr|irm|curl|wget|bitsadmin|certutil\s+-urlcache|powershell[^\n]*-e(?:nc|ncodedcommand)?\b|mshta|regsvr32|rundll32)\b',  # audit-ignore
}
NEVER_EXT = {'.env', '.pem', '.key', '.p12', '.pfx', '.jks', '.kdbx', '.keychain', '.ovpn', '.sqlite', '.sqlite3',
             '.db', '.log', '.blend', '.blend1', '.gcode', '.bgcode', '.3mf', '.sldprt', '.fbx', '.glb', '.gltf',
             '.obj', '.ply', '.heic', '.mov', '.mp4', '.bak', '.orig', '.swp', '.tmp'}
NEVER_NAMES = {'.ds_store', 'thumbs.db', 'desktop.ini', 'id_rsa', 'id_ed25519', 'id_dsa', 'credentials',
               'credentials.json', '.npmrc', '.pypirc', '.netrc', '_netrc', '.git-credentials', 'private_terms.txt',
               'settings.local.json', '.htpasswd'}
ALLOWED_MODELS = {'samples/sample_mask_blank.stl'}
ALLOWED_IN_RELEASE = {'viewer/hand_mask_face_fit.blend'}
TEXT_EXT = {'.md', '.py', '.bat', '.cmd', '.ps1', '.sh', '.txt', '.yml', '.yaml', '.json', '.html', '.htm', '.css',
            '.js', '.ini', '.cfg', '.toml', '.xml', '.svg', '.csv', ''}
PNG_KEEP = {b'IHDR', b'PLTE', b'IDAT', b'IEND', b'tRNS', b'gAMA', b'cHRM', b'sRGB', b'iCCP', b'sBIT', b'pHYs'}
NOREPLY = re.compile(r'(?:^\d+\+[A-Za-z0-9\-]+@users\.noreply\.github\.com$|^noreply@github\.com$|^noreply@anthropic\.com$)')

RULES = [(n, re.compile(p)) for n, p in SECRETS.items()]
BINARY_RULES = [  # audit-ignore
    ('e-mail address', re.compile(rb'[A-Za-z0-9._%+\-]{3,}@[A-Za-z0-9\-]{2,}\.(?:com|net|org|edu|gov|io|co|uk|us|ca|de|me|dev|app|ai)\b')),  # audit-ignore
    ('home folder', re.compile(rb'(?:/home/|/Users/|[A-Za-z]:\\{1,2}[Uu]sers\\{1,2})[A-Za-z0-9._\-]{3,}')),  # audit-ignore
]
PERSONAL_RULES = [(n, re.compile(p)) for n, p in PERSONAL.items()]
UNSAFE_RULES = [(n, re.compile(p)) for n, p in UNSAFE_USER_CODE.items()]


class Audit:
    def __init__(self, root, terms):
        self.root, self.terms, self.items = root, terms, []

    def add(self, level, where, what):
        self.items.append((level, where, what))

    # -- content
    def text(self, where, path, text):
        own = path == SELF
        for no, line in enumerate(text.splitlines(), 1):
            if own and 'audit-ignore' in line:
                continue
            here = '%s:%d' % (where, no)
            for name, rx in RULES:
                for m in rx.finditer(line):
                    self.add('FAIL', here, 'secret (%s): %s' % (name, redact(m.group(0))))
            for name, rx in PERSONAL_RULES:
                for m in rx.finditer(line):
                    self.add('FAIL', here, '%s: %s' % (name, m.group(0)[:60]))
            low = line.lower()
            for term in self.terms:
                if term in low:
                    self.add('FAIL', here, 'private word "%s"' % term)
            if TROJAN.search(line) or (BOM_MID in line and not (no == 1 and line.startswith(BOM_MID))):
                self.add('FAIL', here, 'hidden bidirectional or zero-width character (Trojan Source)')
            if (path.startswith('viewer/') and path.endswith('.py')) or path.lower().endswith(('.bat', '.cmd', '.ps1')):
                for name, rx in UNSAFE_RULES:
                    if rx.search(line):
                        self.add('FAIL', here, 'code users run: %s: %s' % (name, line.strip()[:80]))
            if path.lower().endswith(('.bat', '.cmd')) and re.search(r'[^\x00-\x7f]', line):
                self.add('WARN', here, 'non-ASCII character in a batch file')

    def binary(self, where, path, data):
        ext = PurePosixPath(path).suffix.lower()
        if ext == '.png':
            extra = png_extra_chunks(data)
            if extra:
                self.add('FAIL', where, 'hidden image data: ' + ', '.join(sorted(extra)))
        elif ext in ('.jpg', '.jpeg', '.tif', '.tiff', '.webp', '.heic'):
            if b'Exif' in data[:131072] or b'http://ns.adobe.com/xap' in data or b'c2pa' in data or b'GPS' in data[:131072]:
                self.add('FAIL', where, 'hidden image data (EXIF / XMP / GPS / C2PA)')
        elif ext == '.gif' and b'\x21\xfe' in data:
            self.add('FAIL', where, 'GIF comment block')
        elif ext == '.stl' and not data[:5].lower().startswith(b'solid'):
            header = data[:80].split(b'\0')[0].decode('latin-1', 'replace')
            self.text(where + ' (STL header)', path + '#header', header)
        elif ext == '.zip':
            self.zip(where, data)
        elif ext == '.pdf' and re.search(rb'/(Author|Creator|Producer)\s*\(', data):
            self.add('WARN', where, 'PDF has author/creator metadata')
        # any binary: look for embedded personal strings
        # compressed bytes are random, so only flag shapes that are very unlikely by chance
        for name, rx in BINARY_RULES:
            for m in rx.finditer(data):
                self.add('FAIL', where, 'inside binary: %s: %s' % (name, m.group(0).decode('latin-1')[:60]))
        for term in self.terms:
            if len(term) >= 5 and term.encode() in data.lower():
                self.add('FAIL', where, 'inside binary: private word "%s"' % term)

    def file(self, where, path, data, release=False):
        name = PurePosixPath(path).name.lower()
        ext = PurePosixPath(path).suffix.lower()
        allowed = path in ALLOWED_MODELS or (release and path in ALLOWED_IN_RELEASE)
        if (name in NEVER_NAMES or name.startswith('.env') or ext in NEVER_EXT or (ext == '.stl' and path not in ALLOWED_MODELS)
                or '/print_export/' in '/' + path or '/.git/' in '/' + path or '__pycache__' in path) and not allowed:
            self.add('FAIL', where, 'file that must never be published')
        if len(data) > 25 * 1024 * 1024 and not allowed:
            self.add('FAIL', where, 'larger than 25 MB')
        if ext in TEXT_EXT or name in ('license', 'readme', '.gitignore', '.gitattributes'):
            self.text(where, path, data.decode('utf-8', 'replace'))
        else:
            self.binary(where, path, data)

    def zip(self, where, data):
        try:
            z = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            self.add('WARN', where, 'not a readable zip')
            return
        if z.comment:
            self.add('WARN', where, 'zip comment: %r' % z.comment[:60])
        for info in z.infolist():
            if info.is_dir():
                continue
            inner = info.filename
            if inner.startswith('/') or '..' in PurePosixPath(inner).parts:
                self.add('FAIL', where, 'unsafe path in zip (Zip Slip): ' + inner)
            rel = inner.split('/', 1)[1] if '/' in inner else inner
            self.file('%s!%s' % (where, inner), rel, z.read(info), release=True)


def redact(s):
    return s[:6] + '...' + ('(%d chars)' % len(s))


def png_extra_chunks(data):
    pos, extra = 8, set()
    while pos + 8 <= len(data):
        n = int.from_bytes(data[pos:pos + 4], 'big')
        kind = data[pos + 4:pos + 8]
        if kind not in PNG_KEEP:
            extra.add(kind.decode('latin-1'))
        pos += 12 + n
    return extra


def git(root, *args, binary=False):
    out = subprocess.run(['git', '-C', str(root)] + list(args), capture_output=True, check=True)
    return out.stdout if binary else out.stdout.decode('utf-8', 'replace')


def is_git(root):
    try:
        git(root, 'rev-parse', '--git-dir')
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


# ---------------------------------------------------------------- checks
def check_worktree(a):
    root = a.root
    if is_git(root):
        names = [n for n in git(root, 'ls-files', '-co', '--exclude-standard').splitlines() if n]
        tracked_terms = git(root, 'ls-files', 'tools/private_terms.txt').strip()
        if tracked_terms:
            a.add('FAIL', 'tools/private_terms.txt', 'the private words list is tracked by Git')
        ignored = subprocess.run(['git', '-C', str(root), 'check-ignore', 'tools/private_terms.txt', 'x.blend'],
                                 capture_output=True, text=True).stdout.split()
        if 'tools/private_terms.txt' not in ignored or 'x.blend' not in ignored:
            a.add('FAIL', '.gitignore', 'must ignore tools/private_terms.txt and *.blend')
    else:
        names = [p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()
                 and '.git' not in p.relative_to(root).parts and p.name != 'private_terms.txt']
    for n in names:
        p = root / n
        if p.is_file():
            a.file(n, n, p.read_bytes())
    return len(names)


def check_history(a):
    root = a.root
    objs = git(root, 'rev-list', '--all', '--objects').splitlines()
    seen = {}
    for line in objs:
        sha, _, path = line.partition(' ')
        if path and sha not in seen:
            seen[sha] = path
    blobs = 0
    for sha, path in seen.items():
        if git(root, 'cat-file', '-t', sha).strip() != 'blob':
            continue
        blobs += 1
        a.file('history %s:%s' % (sha[:7], path), path, git(root, 'cat-file', 'blob', sha, binary=True))
    log = git(root, 'log', '--all', '--format=%H%x1f%an%x1f%ae%x1f%cn%x1f%ce%x1f%ad%x1f%cd%x1f%B%x1e', '--date=raw')
    commits = 0
    for rec in filter(str.strip, log.split('\x1e')):
        h, an, ae, cn, ce, ad, cd, body = rec.strip('\n').split('\x1f', 7)
        commits += 1
        where = 'commit %s' % h[:7]
        for who, mail in (('author', ae), ('committer', ce)):
            if not NOREPLY.match(mail):
                a.add('FAIL', where, '%s e-mail is not a GitHub no-reply address: %s' % (who, mail))
        for kind, stamp in (('author', ad), ('committer', cd)):
            tz = stamp.split()[-1]
            if tz not in ('+0000', '-0000'):
                a.add('WARN', where, '%s time zone %s shows your region (use UTC)' % (kind, tz))
        for t in re.findall(r'(?im)^co-authored-by:.*<([^>]+)>', body):
            if not NOREPLY.match(t):
                a.add('FAIL', where, 'co-author e-mail is not a no-reply address: %s' % t)
        a.text(where + ' message', 'commit-message', body)
    for tag in git(root, 'tag', '-l').split():
        msg = git(root, 'tag', '-l', '--format=%(contents)%(taggeremail)', tag)
        a.text('tag ' + tag, 'tag', msg)
    return blobs, commits


BLEND_HELPER = r'''
import bpy, json, sys
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.save_as_mainfile(filepath=out, copy=True, compress=False)
info = {'texts': [[t.name, bool(t.use_module), t.filepath] for t in bpy.data.texts],
        'libraries': [l.filepath for l in bpy.data.libraries],
        'images': [[i.name, i.filepath] for i in bpy.data.images if i.filepath],
        'drivers': [[o.name, d.data_path, d.driver.expression, bool(d.driver.is_simple_expression)]
                    for idb in list(bpy.data.objects) + list(bpy.data.meshes) + list(bpy.data.node_groups)
                    + list(bpy.data.materials) + list(bpy.data.shape_keys)
                    for o in [idb] if getattr(o, 'animation_data', None)
                    for d in o.animation_data.drivers if d.driver.type == 'SCRIPTED']}
open(out + '.json', 'w').write(json.dumps(info))
'''


def check_blend(a, where, data, blender):
    tmp = Path(tempfile.mkdtemp(prefix='audit_blend_'))
    try:
        src, raw, helper = tmp / 'in.blend', tmp / 'raw.blend', tmp / 'helper.py'
        src.write_bytes(data)
        helper.write_text(BLEND_HELPER)
        subprocess.run([blender, '-b', '--factory-startup', str(src), '--python-exit-code', '1', '--python',
                        str(helper), '--', str(raw)], capture_output=True, check=True, timeout=900)
        info = json.loads((tmp / 'raw.blend.json').read_text())
        for name, module, fp in info['texts']:
            if module:
                a.add('WARN', where, 'text block "%s" is set to run automatically when the file opens '
                                     '(only if the user allows auto-run scripts)' % name)
            if fp:
                a.add('FAIL', where, 'text block "%s" remembers a file path: %s' % (name, fp))
        for lib in info['libraries']:
            a.add('FAIL', where, 'links another .blend file: %s' % lib)
        for name, fp in info['images']:
            a.add('WARN', where, 'image "%s" points at %s' % (name, fp))
        # Blender evaluates "simple expressions" (arithmetic on variables) without Python; anything else
        # runs as Python, which is how booby-trapped .blend files attack when auto-run is switched on
        simple = [d for d in info['drivers'] if d[3]]
        for name, path, expr, _ in (d for d in info['drivers'] if not d[3]):
            a.add('FAIL', where, 'driver on %s.%s runs Python: %s' % (name, path, expr[:80]))
        if simple:
            a.add('INFO', where, '%d drivers, all simple arithmetic (evaluated without Python)' % len(simple))
        a.binary(where + ' (uncompressed)', 'x.blend', raw.read_bytes())
        return True
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        a.add('WARN', where, 'could not open the .blend in Blender: %s' % exc)
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_zip(a, zpath, blender):
    data = Path(zpath).read_bytes()
    a.zip(Path(zpath).name, data)
    if blender:
        z = zipfile.ZipFile(io.BytesIO(data))
        for info in z.infolist():
            if info.filename.endswith('.blend'):
                check_blend(a, '%s!%s' % (Path(zpath).name, info.filename), z.read(info), blender)
    return hashlib.sha256(data).hexdigest()


def gh(path):
    out = subprocess.run(['gh', 'api', path], capture_output=True, text=True)
    if out.returncode != 0:
        return None, (out.stderr or out.stdout).strip().splitlines()[0] if (out.stderr or out.stdout) else 'error'
    return json.loads(out.stdout or 'null'), None


def check_github(a, repo, zip_sha=None):
    w = 'github ' + repo
    r, err = gh('repos/' + repo)
    if err:
        a.add('WARN', w, 'cannot read repository: ' + err)
        return
    sa = r.get('security_and_analysis') or {}
    for key, label in (('secret_scanning', 'secret scanning'), ('secret_scanning_push_protection', 'push protection')):
        if (sa.get(key) or {}).get('status') != 'enabled' and r.get('visibility') == 'public':
            a.add('FAIL', w, label + ' is off')
    alerts, err = gh('repos/%s/secret-scanning/alerts?state=open' % repo)
    if alerts:
        a.add('FAIL', w, '%d open secret-scanning alerts' % len(alerts))
    pvr, err = gh('repos/%s/private-vulnerability-reporting' % repo)
    if pvr is not None and not pvr.get('enabled'):
        a.add('WARN', w, 'private vulnerability reporting is off, but SECURITY.md tells people to use it')
    branch = r.get('default_branch', 'main')
    rules, _ = gh('repos/%s/rules/branches/%s' % (repo, branch))
    kinds = {x.get('type') for x in (rules or [])}
    prot, _ = gh('repos/%s/branches/%s/protection' % (repo, branch))
    no_force = 'non_fast_forward' in kinds or (prot and not (prot.get('allow_force_pushes') or {}).get('enabled'))
    no_delete = 'deletion' in kinds or (prot and not (prot.get('allow_deletions') or {}).get('enabled'))
    if not no_force or not no_delete:
        a.add('WARN', w, '%s can be force-pushed or deleted (history could be rewritten by a stolen token)' % branch)
    wf, _ = gh('repos/%s/contents/.github/workflows' % repo)
    for f in wf or []:
        body, _ = gh('repos/%s/contents/%s' % (repo, f['path']))
        import base64
        text = base64.b64decode(body['content']).decode('utf-8', 'replace') if body else ''
        if 'pull_request_target' in text:
            a.add('FAIL', w, '%s uses pull_request_target (lets pull requests from forks run with secrets)' % f['path'])
        for use in re.findall(r'uses:\s*([^\s#]+)', text):
            if not use.startswith('./') and not re.search(r'@[0-9a-f]{40}$', use):
                a.add('WARN', w, '%s: action not pinned to a full commit: %s' % (f['path'], use))
    perms, _ = gh('repos/%s/actions/permissions/workflow' % repo)
    if perms and perms.get('default_workflow_permissions') != 'read':
        a.add('WARN', w, 'workflow token can write by default')
    keys, _ = gh('repos/%s/keys' % repo)
    hooks, _ = gh('repos/%s/hooks' % repo)
    if keys:
        a.add('WARN', w, '%d deploy keys' % len(keys))
    if hooks:
        a.add('WARN', w, '%d webhooks' % len(hooks))
    if r.get('forks_count'):
        a.add('INFO', w, '%d forks keep their own copy of the history' % r['forks_count'])
    rel, _ = gh('repos/%s/releases' % repo)
    for release in rel or []:
        for asset in release.get('assets', []):
            digest = (asset.get('digest') or '').replace('sha256:', '')
            if zip_sha and asset['name'].endswith('.zip') and digest and digest == zip_sha:
                a.add('INFO', w, 'release asset %s matches the zip that was scanned' % asset['name'])
            elif zip_sha and asset['name'].endswith('.zip'):
                a.add('WARN', w, 'release asset %s was not the zip scanned here' % asset['name'])
    me, _ = gh('user')
    if me and me.get('email'):
        a.add('WARN', w, 'your GitHub profile shows a public e-mail: %s' % me['email'])


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('folder', nargs='?', default='.')
    ap.add_argument('--history', action='store_true')
    ap.add_argument('--zip', action='append', default=[])
    ap.add_argument('--blender')
    ap.add_argument('--github')
    ap.add_argument('--all', action='store_true', help='--history plus --github for origin')
    args = ap.parse_args()
    root = Path(args.folder).resolve()
    terms_file = root / 'tools' / 'private_terms.txt'
    terms = [w.strip().lower() for w in terms_file.read_text(encoding='utf-8-sig').splitlines()
             if w.strip() and not w.lstrip().startswith('#')] if terms_file.exists() else []
    a = Audit(root, terms)
    report = ['%d private words loaded' % len(terms)]
    report.append('%d files Git would commit' % check_worktree(a))
    if (args.history or args.all) and is_git(root):
        blobs, commits = check_history(a)
        report.append('%d blobs in %d commits of history' % (blobs, commits))
    zip_sha = None
    for z in args.zip:
        zip_sha = check_zip(a, z, args.blender)
        report.append('release zip %s%s' % (Path(z).name, ' (model opened in Blender)' if args.blender else ''))
    repo = args.github
    if args.all and not repo and is_git(root):
        url = git(root, 'remote', 'get-url', 'origin').strip()
        m = re.search(r'github\.com[:/]([^/]+/[^/.]+)', url)
        repo = m.group(1) if m else None
    if repo:
        check_github(a, repo, zip_sha)
        report.append('GitHub settings of ' + repo)
    print('Checked: ' + '; '.join(report))
    order = {'FAIL': 0, 'WARN': 1, 'INFO': 2}
    seen = set()
    for level, where, what in sorted(a.items, key=lambda x: (order[x[0]], x[1])):
        key = (level, re.sub(r'^history \w+:', 'history:', where), what)
        if key in seen:
            continue
        seen.add(key)
        print('  %-4s %-58s %s' % (level, where[:58], what))
    fails = sum(1 for x in a.items if x[0] == 'FAIL')
    warns = sum(1 for x in a.items if x[0] == 'WARN')
    print('NOTHING FOUND' if not a.items else '%d FAIL, %d WARN' % (fails, warns))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
