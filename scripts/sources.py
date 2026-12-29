"""Read-only TNO source concordance. All hits are untrusted candidates."""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote


# Chinese HOI4 localisation syntax, not general YAML.
LOC = re.compile(r'^\s*([^#\s:"]+)\s*:\s*\d*\s*"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
KEY = re.compile(r'[^\s"#:$]+')
EXCLUDED = re.compile(
    r'(?<![a-z0-9])(?:outputs?|generated|demos?|samples?|examples?|drafts?\d*|'
    r'rejected|discarded|backups?|bak|fixtures?|withdrawn|revoked|retracted|'
    r'unknown|unverified|unconfirmed|unapproved|unreviewed|unaccepted|pending|'
    r'proposed|synthetic|hypothes[ie]s|hypothetical|speculative|inference|placeholder|'
    r'not[ _-]+(?:approved|adopted|accepted|verified|confirmed|reviewed))(?![a-z0-9])|'
    r'已废弃|备份|弃稿|废稿|撤回|撤销|撤稿|撤下|作废|否决|驳回|拒稿|未采纳|不采纳|'
    r'待核|待审|待确认|待采纳|未核|未审|未确认|未通过|未批准|未知|未验证|'
    r'示例|范例|样例|样稿|草稿|初稿|试稿|演示|假设|推演|推论|推测|'
    r'生成稿|生成区|生成内容|自动生成|模型生成|人工合成|本次原创|占位稿', re.I)
META_FIELDS = set(
    'status state origin source sources source_type source_status source_path '
    'path file filename locator url uri location reported_origin kind type provenance '
    'meta metadata tags flags trust review_status approval approval_status adoption '
    'adoption_status acceptance_status verification_status applicability review '
    'approved accepted confirmed verified adopted reviewed is_approved is_verified '
    '状态 来源 路径 采纳状态 审核状态 是否采纳 已批准 已采纳 已核实'.split())
FALSE_MARKS = {'0', 'false', 'no', 'off', '否', '未', '假'}
EXCLUDED_LABELS = FALSE_MARKS | {'存疑','冲突','不可信','有争议','保留待核','conflict','uncertain','denied','withheld','disputed','untrusted','unsupported','生成', '假说', '不适用', '合成', '审核中', '待定', '未定', '未采用'}
NEGATIVE_FLAGS = set(
    'is_withdrawn is_revoked is_retracted denied generated synthetic withdrawn revoked retracted draft pending unverified '
    'unapproved unknown is_generated is_draft is_example example sample discarded '
    'rejected hypothetical 已撤回 已撤销 生成稿 草稿 未采纳 假设 示例 待审'.split())
MAX_BYTES = 512 * 1024 * 1024
MAX_LINE = 2 * 1024 * 1024


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _tokens(key):
    """Direct uses plus the event/focus ID convention; never infer execution."""
    ids = [key]
    event = re.fullmatch(r'(.+\.\d+)\.[a-z](?:\d+)?', key)
    if event:
        ids.append(event[1])
    elif key.endswith('_desc') and len(key) > 5:
        ids.append(key[:-5])
    return re.compile(r'(?<![\w.-])(' + '|'.join(map(re.escape, ids)) + r')(?![\w.-])')


def _excluded(path):
    # Check directory components, not URL host names (e.g. example.org).
    marker = unicodedata.normalize('NFKC', unquote(str(path)))
    marker = re.sub(r'^https?://[^/]+', '', marker, flags=re.I)
    return bool(EXCLUDED.search(marker) or re.search(r'(?:^|[/\\])generation(?:$|[/\\])', marker, re.I))


def _files(root, report):
    for area, suffix in [('localisation', '.yml'), ('events', '.txt'), ('common', '.txt')]:
        base = root / area
        if not base.is_dir() or base.resolve() != base:
            continue
        for name, dirs, files in os.walk(base, onerror=report):
            here = Path(name)
            dirs[:] = sorted(d for d in dirs if not _excluded(d) and not d.startswith('.')
                             and (here / d).resolve() == here / d)
            for filename in sorted(files):
                if not filename.lower().endswith(suffix) or _excluded(filename):
                    continue
                file = here / filename
                if file.resolve() == file and file.is_file():
                    yield file


def ineligible(record) -> bool:
    """Veto explicit exclusions. False means candidate only, never approval.

    Do not interpret the prose, including quotes, as provenance metadata.
    """
    if isinstance(record, (list, tuple, set)):
        return any(ineligible(item) for item in record)
    if not isinstance(record, dict):
        value = str(record).strip().casefold()
        return value in EXCLUDED_LABELS or _excluded(value)
    for name, value in record.items():
        field = re.sub(r'[\s-]+', '_', str(name).strip().casefold())
        if field in NEGATIVE_FLAGS:
            if value is not None and str(value).strip().casefold() not in FALSE_MARKS | {''}:
                return True
        elif field in META_FIELDS and ineligible(value):
            return True
    return False


def search(*, key=None, term=None, mods=(), kb_root=None, limit=8, width=260):
    """Match a literal term or a case-sensitive key. Fingerprint selected raw rows."""
    if (key is None) == (term is None):
        raise ValueError('Specify exactly one of key / term')
    query = key if key is not None else term
    if not isinstance(query, str) or not query.strip() or len(query) > 256 or (key and not KEY.fullmatch(key)):
        raise ValueError('Expected a nonempty key or term of at most 256 characters')
    if not 1 <= limit <= 50 or not 40 <= width <= 2000:
        raise ValueError('limit 1..50, width 40..2000')
    if isinstance(mods, (str, Path)):
        mods = (mods,)
    paths = [('mod', Path(p).resolve()) for p in mods]
    if kb_root is not None:
        paths.append(('kb', Path(kb_root).resolve() / 'corpus' / 'loc_entries.jsonl'))
    if not paths:
        raise ValueError('Specify an explicit mod or kb_root')
    tokens = _tokens(key) if key else None
    buckets = defaultdict(list)
    definitions = defaultdict(dict)
    issues = []
    counts = dict(files=0, hits=0, excluded_rows=0, issues=0)
    consumed = 0

    def report(reason):
        counts['issues'] += 1
        if len(issues) < 10:
            issues.append(str(reason)[:400])

    def add(kind, path, number, name, text, line, **metadata):
        is_script = kind == 'mod_script'
        if key and not is_script and key != name:
            return
        if term and term not in name and term not in text:
            return
        counts['hits'] += 1
        locator = f'{path}:{number}'
        if key and not is_script:
            # Compare complete values, not snippets, even past the display limit.
            value = text.replace(r'\n', '\n')
            definitions[name].setdefault(_sha(value), locator)
        bucket = buckets[2 if is_script else int(kind == 'kb_snapshot')]
        if len(bucket) >= limit:
            return
        at = max(0, text.find(term or name))
        start = min(max(0, at - width // 4), max(0, len(text) - width))
        bucket.append(dict(kind=kind, locator=locator, key=name[:256], line_sha256=_sha(line),
                           excerpt=text[start:start+width], start=start,
                           truncated=len(text) > width, **metadata))

    def parse_mod(path, raw, n):
        line = raw.decode('utf-8-sig').rstrip('\r\n')
        if path.suffix.lower() == '.yml':
            match = LOC.match(line)
            if match:
                add('mod_localisation', path, n, *match.groups(), line)
            elif key and line.lstrip().startswith(key + ':'):
                report(f'{path}:{n} malformed localisation')
            return
        content = line.partition('#')[0].strip()
        if not content:
            return
        searchable = re.sub(r'\blog\s*=\s*"(?:\\.|[^"\\])*"', '', content)
        match = tokens.search(searchable) if tokens else None
        if term and term not in searchable:
            return
        if tokens and not match:
            return
        add('mod_script', path, n, match[0] if match else '', content, line,
            match_type=('related_id' if key and match[0] != key else 'literal'))

    needle = query.encode('utf-8')

    def parse_kb(path, raw, n):
        # This corpus stores literal UTF-8; include records with Unicode escapes too.
        if needle not in raw and b'\\u' not in raw and not escape_possible:
            return
        line = raw.decode('utf-8-sig').rstrip('\r\n')
        rec = json.loads(line)
        if not isinstance(rec, dict):
            raise ValueError('invalid record')
        if ineligible(rec):
            counts['excluded_rows'] += 1
            return
        name, value = rec.get('key'), rec.get('raw', rec.get('text'))
        if not isinstance(name, str) or not isinstance(value, str):
            raise ValueError('missing key or text')
        name.encode('utf-8')
        value.encode('utf-8')
        origin = f"{rec.get('file') or '?'}:{rec.get('line') or '?'}"
        origin.encode('utf-8')
        add('kb_snapshot', path, n, name, value, line, reported_origin=origin[:300])

    def scan(path, kind):
        nonlocal consumed
        size = path.stat().st_size
        if consumed + size > MAX_BYTES:
            report(f'Byte budget reached; skipped {path}')
            return
        consumed += size
        with path.open('rb') as stream:
            if path.suffix.lower() == '.yml':
                header = stream.read(4096).decode('utf-8-sig', errors='replace')
                if not re.search(r'^\s*l_simp_chinese\s*:', header, re.M):
                    if 'simp_chinese' in str(path):
                        report(f'Missing l_simp_chinese header: {path}')
                    return
                stream.seek(0)
            parse = parse_kb if kind == 'kb' else parse_mod
            n = 0
            while raw := stream.readline(MAX_LINE+1):
                n += 1
                if len(raw) > MAX_LINE:
                    report(f'{path}:{n} oversized row; file not scanned further')
                    break
                try:
                    parse(path, raw, n)
                except (ValueError, RecursionError) as exc:
                    report(f'{path}:{n} {exc}')
            if n:
                counts['files'] += 1

    escape_possible = any(c in query for c in '\r\n\t"\\/')
    for kind, root in dict.fromkeys(paths):
        before = counts['files']
        if _excluded(root):
            report(f'Skipped non-source root {root}')
            continue
        try:
            files = _files(root, report) if kind == 'mod' else (root,)
            for path in files:
                try:
                    if path.resolve() != path or not path.is_file():
                        report(f'Unavailable source {path}')
                        continue
                    scan(path, kind)
                except OSError as exc:
                    report(exc)
        except (OSError, RuntimeError) as exc:
            report(exc)
        if counts['files'] == before:
            report(f'No usable files in {root}')

    hits = [item for i in sorted(buckets) for item in buckets[i]][:limit]
    conflicts = [{'key': name, 'variants': len(values), 'locators': list(values.values())[:8]}
                 for name, values in definitions.items() if len(values) > 1]
    status = ('unavailable' if not counts['files'] else 'partial' if issues
              else 'ready' if hits else 'no_hits')
    result = dict(status=status, key=key, term=term, hits=hits, conflicts=conflicts,
                  issues=issues, counts=counts, truncated=counts['hits'] > len(hits),
                  trust='unverified_candidates_only', conflict_scope='exact_key_only')
    result['selection_fingerprint'] = _sha(json.dumps([result, definitions], sort_keys=True, ensure_ascii=False))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mod', action='append', dest='mods', default=[], help='Explicit mod root (repeatable)')
    parser.add_argument('--kb-root')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--key')
    mode.add_argument('--term')
    parser.add_argument('--limit', type=int, default=8)
    parser.add_argument('--width', type=int, default=260)
    try:
        result = search(**vars(parser.parse_args(argv)))
    except (OSError, ValueError, RuntimeError) as exc:
        result = dict(status='error', error=str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result['status'] == 'error')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='backslashreplace')
    raise SystemExit(main())
