"""Chinese HOI4 localisation. Read-only checks, optional explicit render. Stdlib only."""
from __future__ import annotations

import argparse
from collections import Counter
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tempfile

if __package__:
    from .sources import ineligible
elif sys.path and Path(sys.path[0]).resolve() == Path(__file__).resolve().parent:
    from sources import ineligible
else:  # importlib file loaders and isolated (-I) interpreters have no sibling module path.
    import importlib.util
    _spec = importlib.util.spec_from_file_location('_tno_sources', Path(__file__).with_name('sources.py'))
    _sources = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_sources)
    ineligible = _sources.ineligible

REF = Path(__file__).resolve().parents[1] / 'references/data'
KEY = re.compile(r'[A-Za-z0-9_.-]+\Z')
HEADER = 'l_simp_chinese:'
SEPARATOR = '-' * 14
ROW = re.compile(r'[ \t]+([A-Za-z0-9_.-]+):[0-9]*[ \t]*(.*)')
CABINET = re.compile(r'§Y([^§\n]+)\n([^§\n]+)\n([^§\n]+)§!\n' + SEPARATOR + r'\n§L([^§]+)§!')
LEGACY = re.compile(r'§Y([^§\n]+)\n([^§\n]+)§!\n' + SEPARATOR + r'\n§L([^§]+)§!')
ICON = re.compile(r'£([A-Za-z0-9_]+)(?:\|\d+)?')
MACRO = re.compile(r'\$[A-Za-z0-9_.:-]+(?:\|[^$\s]+)?\$|\[[?@A-Za-z_][^\[\]\s]*\]')
COLOR = re.compile(r'§([A-Za-z0-9!])')


def issue(items, code, message, key=None, **extra):
    items.append(dict(code=code, message=message, key=key, **extra))


def validate_value(value, key, errors, warnings=None):
    if warnings is None:
        warnings = []
    if not isinstance(value, str):
        issue(errors, 'VALUE_TYPE', '本地化值须为字符串', key)
        return
    if re.search(r'\\n|[\x00-\x09\x0b-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff\ufeff]', value):
        issue(errors, 'NEWLINE', '含字面反斜杠n、非法字符或回车，JSON正文请用真实换行', key)
    stack = []
    for mark in re.finditer('§', value):
        pos = mark.start()
        match = COLOR.match(value, pos)
        if not match:
            issue(errors, 'COLOR_CODE', '非法颜色码', key, offset=pos)
        elif match[1] == '!':
            if stack:
                stack.pop()
            else:
                issue(errors, 'COLOR_ORPHAN', '孤立结束码', key, offset=pos)
        else:
            if stack and stack[-1][0] == match[1]:
                issue(warnings, 'COLOR_REPEAT', '相同颜色重复嵌套，请核对', key, offset=pos)
            stack.append((match[1], pos))
    for color, pos in stack:
        issue(errors, 'COLOR_UNCLOSED', '颜色未闭合', key, offset=pos, token='§' + color)
    if re.search(r'£(?![A-Za-z0-9_])', value):
        issue(warnings, 'ICON_SYNTAX', '核对孤立£、特殊图标或货币符号', key)
    remainder = MACRO.sub('', value)
    if re.search(r'\[(?:\?|[A-Za-z_][\w.]*Get)|\$[A-Za-z_]', remainder):
        issue(warnings, 'MACRO_SYNTAX', '核对变量边界或特殊宏', key)


def filled(obj, fields):
    return isinstance(obj, dict) and all(isinstance(obj.get(k), str) and obj[k].strip() for k in fields)


def evidence(item, key, body, required, errors, warnings):
    facts, sources, claims = item.get('facts', []), item.get('sources', []), item['draft'].get('claims', [])
    if not all(isinstance(v, list) for v in (facts, sources, claims)):
        issue(errors, 'EVIDENCE_TYPE', 'facts/sources/claims须为数组', key)
        return
    if not facts or not sources or not claims:
        issue(errors if required else warnings, 'EVIDENCE_MISSING', '缺事实、出处或claims，考据未核实', key)
    source_ids, fact_map = set(), {}
    for source in sources:
        if not filled(source, ('id', 'locator', 'excerpt')):
            issue(errors, 'SOURCE_FIELDS', '来源需要非空id/locator/excerpt', key)
            continue
        if ineligible(source):
            issue(errors if required else warnings, 'SOURCE_INELIGIBLE',
                  '来源有未采纳或排除标记，请提供可用原文', key, source_id=source['id'])
        if source['id'] in source_ids:
            issue(errors, 'SOURCE_DUPLICATE', '重复来源id', key)
        source_ids.add(source['id'])
    for fact in facts:
        if not filled(fact, ('id', 'text', 'source_id', 'worldline', 'applicability')):
            issue(errors, 'FACT_FIELDS', '事实缺字段', key)
            continue
        if ineligible(fact):
            issue(errors if required else warnings, 'FACT_INELIGIBLE',
                  '事实有未采纳或排除标记', key, fact_id=fact['id'])
        if fact['id'] in fact_map:
            issue(errors, 'FACT_DUPLICATE', '重复事实id', key)
        fact_map[fact['id']] = fact
        if fact['source_id'] not in source_ids:
            issue(errors, 'SOURCE_UNKNOWN', '事实引用未知来源', key)
        if fact['worldline'] not in ('OTL', 'TNO', 'USER'):
            issue(errors, 'WORLDLINE', 'worldline须为OTL、TNO或用户明确授权的新设USER', key)
        if fact['applicability'] not in ('supported', 'uncertain', 'conflict'):
            issue(errors, 'APPLICABILITY', '事实适用性非法', key)
        elif fact['applicability'] != 'supported':
            issue(warnings, 'FACT_UNRESOLVED', '有未解决的事实适用性问题', key, fact_id=fact['id'])
    for claim in claims:
        if not filled(claim, ['quote']) or claim['quote'] not in body:
            issue(errors, 'CLAIM_QUOTE', '声明片段不在正文或为空', key)
            continue
        visible = COLOR.sub('', ICON.sub('', MACRO.sub('', claim['quote'])))
        if not any(c.isalnum() for c in visible):
            issue(errors if required else warnings, 'CLAIM_QUOTE', '声明片段缺少文字或数字', key)
        ids = claim.get('fact_ids')
        if not isinstance(ids, list) or not ids or any(not isinstance(i, str) or i not in fact_map for i in ids):
            issue(errors, 'CLAIM_FACT', '声明需引用有效fact_ids', key)
        elif required and any(fact_map[i]['applicability'] != 'supported' for i in ids):
            issue(errors, 'FACT_UNRESOLVED', '正文引用未解决的事实', key, quote=claim['quote'])


def rules(name, root=None, report=None):
    path = REF / (name + '.json')
    if root is not None:
        if not str(root).strip():
            raise ValueError('工程根不能为空')
        manifest = json.loads((REF.parent / 'source_manifest.json').read_text(encoding='utf-8-sig'))
        path = Path(root) / manifest['files']['data/' + path.name]['project_path']
    raw = path.read_bytes()
    if report is not None:
        report.setdefault('provenance', []).append(dict(file=str(path), sha256=sha256(raw).hexdigest(),
                                                        source='project' if root is not None else 'bundled'))
    return json.loads(raw.decode('utf-8-sig'))


def signals(rows, person=None):
    result = []
    sentences = [list(re.finditer(r'[^。！？\n]+[。！？]?[\u201d」]?', row['body'])) for row in rows]
    for i, left in enumerate(sentences):
        if not left:
            continue
        previous = {m.group(): m.start() for m in left if len(m.group()) >= 14}
        for j in range(i + 1, len(rows)):
            right = sentences[j]
            if not right:
                continue
            pair = dict(items=[rows[i]['key'], rows[j]['key']], severity='INFO')
            for m in right:
                if m.group() in previous:
                    result.append(dict(code='REPEATED_SENTENCE', quote=m.group(), **pair,
                                       offsets=[previous[m.group()], m.start()]))
            for label, idx in [('OPENING', 0), ('ENDING', -1)]:
                a, b = left[idx].group(), right[idx].group()
                if a != b and min(len(a), len(b)) >= 12 and SequenceMatcher(None, a, b).ratio() >= .78:
                    result.append(dict(code='SIMILAR_' + label, quotes=[a, b], **pair,
                                       offsets=[left[idx].start(), right[idx].start()]))
    for pattern in (person if person is not None else rules('person_writing'))['skeletons']:
        matches = [dict(key=r['key'], quote=m.group(), offset=m.start())
                   for r in rows for m in re.finditer(pattern, r['body'])]
        if len({m['key'] for m in matches}) >= 3:
            result.append(dict(code='REPEATED_SKELETON', severity='INFO', matches=matches))
    return result


def paragraphs_ok(body):
    return SEPARATOR not in body and all(p.strip() and '\n' not in p for p in body.split('\n\n'))


def cabinet_row(item, required, report, spec, person):
    errors, warnings = report['errors'], report['warnings']
    if not isinstance(item, dict):
        issue(errors, 'CABINET_TYPE', '内阁条目须为对象')
        return
    key, entry, draft = item.get('key'), item.get('entry'), item.get('draft')
    if not isinstance(key, str) or not KEY.fullmatch(key):
        issue(errors, 'KEY', '非法本地化键')
        return
    if not isinstance(entry, dict) or not isinstance(draft, dict):
        issue(errors, 'CABINET_FIELDS', '需要entry和draft对象', key)
        return
    if entry.get('key', key) != key:
        issue(errors, 'FIXED_KEY', '固定键与导出键不符', key)
    if set(draft) - {'epithet', 'body', 'claims'}:
        issue(errors, 'DRAFT_FIELDS', 'draft只接受epithet、body和claims，固定信息留在entry', key)
    fixed = [entry.get(k) for k in ('name', 'position', 'ideology')]
    epithet, body = draft.get('epithet'), draft.get('body')
    if any(not isinstance(v, str) or not v.strip() or re.search(r'[\x00-\x1f§"\\\x7f-\x9f\u2028\u2029\ud800-\udfff\ufeff]', v)
           for v in fixed + [epithet]):
        issue(errors, 'FIXED_FIELDS', '固定信息和称号须为非空单行，不含格式控制字符', key)
        return
    if not isinstance(body, str) or not body.strip() or '§' in body:
        issue(errors, 'BODY', '正文须为非空字符串，不自行添加颜色码或头部', key)
        return
    if not paragraphs_ok(body):
        issue(errors, 'BODY_STRUCTURE', '正文只用真实空行分段，勿重复头部或分隔线', key)
        return
    if 'epithet' in entry and epithet != entry['epithet']:
        issue(errors, 'EPITHET_CHANGED', '明确保留的称号被改变', key)
    if 'epithet' not in entry and len(epithet) > person['epithet_warn_max']:
        issue(warnings, 'EPITHET_LENGTH', '称号超过建议长度', key)
    paras = len(body.split('\n\n'))
    for field, count, code in [('executable', len(body), 'BODY_LENGTH'), ('paragraphs', paras, 'PARAGRAPHS')]:
        low, high = spec[field]
        if not low <= count <= high:
            issue(warnings, code, '超出项目建议区间，用户要求优先', key, actual=count, range=[low, high])
    if required:
        report['evidence_scope']['checked_keys'].append(key)
    evidence(item, key, body, required, errors, warnings)
    report['stats'].append(dict(key=key, body_chars=len(body), paragraphs=paras))
    value = f"§Y{epithet}\n{entry['position']}\n{entry['ideology']}§!\n{SEPARATOR}\n§L{body}§!"
    return dict(key=key, value=value)


def render(data, require_evidence=False, *, kb_root=None, frozen=None):
    if not isinstance(data, dict):
        raise ValueError('输入须为对象')
    entries, cabinet = data.get('entries', []), data.get('cabinet', [])
    if not isinstance(entries, list) or not isinstance(cabinet, list):
        raise ValueError('entries/cabinet须为数组')
    rows, bodies, errors, warnings = [], [], [], []
    report = dict(scope='format_and_reference_existence_only', errors=errors, warnings=warnings,
                  stats=[], semantic_verified=False, formal_review_pass=False)
    if require_evidence:
        report['evidence_scope'] = dict(mode='strict_cabinet_links_only', checked_keys=[], unchecked_keys=[])
    for item in entries:
        if not isinstance(item, dict):
            issue(errors, 'ENTRY_TYPE', '条目须为对象')
            continue
        rows.append(dict(key=item.get('key'), value=item.get('value'), line=item.get('line')))
    if require_evidence and not cabinet:
        issue(errors, 'EVIDENCE_SCOPE', '证据模式需要明确的cabinet条目')
    if cabinet:
        if frozen is not None:
            if kb_root is not None:
                raise ValueError('不可混用冻结规则与当前工程')
            spec = frozen['suggestions']
            person = dict(epithet_warn_max=frozen['epithet_warn_max'], skeletons=[])
        else:
            spec = rules('type_specs', kb_root, report)['types']['cabinet_desc']
            person = rules('person_writing', kb_root, report)
        for item in cabinet:
            row = cabinet_row(item, require_evidence, report, spec, person)
            if row:
                rows.append(row)
                bodies.append(dict(key=row['key'], body=item['draft']['body']))
    if require_evidence:
        coverage = report['evidence_scope']
        coverage['unchecked_keys'] = [row.get('key') for row in entries if isinstance(row, dict)]
        checked = set(coverage['checked_keys'])
        coverage['unchecked_keys'].extend(item.get('key') for item in cabinet if isinstance(item, dict)
                                          and isinstance(item.get('key'), str) and item['key'] not in checked)
        if entries:
            issue(warnings, 'EVIDENCE_SCOPE', '通用entries仅检查格式，未检查证据。详见evidence_scope')
    if not rows:
        issue(errors, 'EMPTY', '没有可导出的条目')
    seen = set()
    for row in rows:
        key = row['key']
        if not isinstance(key, str) or not KEY.fullmatch(key):
            issue(errors, 'KEY', '非法本地化键')
            continue
        start, warn_start = len(errors), len(warnings)
        if key in seen:
            issue(errors, 'DUPLICATE_KEY', '重复键', key)
        seen.add(key)
        validate_value(row['value'], key, errors, warnings)
        if row.get('line'):
            for msg in errors[start:] + warnings[warn_start:]:
                msg['line'] = row['line']
    report.update(signals=signals(bodies, person) if bodies else [], keys=len(rows))
    if errors:
        return None, report
    text = HEADER + '\n' + ''.join(' ' + r['key'] + ': ' + json.dumps(r['value'], ensure_ascii=False) + '\n' for r in rows)
    return text, report


def read_rows(raw):
    entries, errors = [], []
    if not raw.startswith(b'\xef\xbb\xbf'):
        issue(errors, 'BOM', '缺少UTF-8 BOM')
    try:
        lines = raw.decode('utf-8-sig').replace('\r\n', '\n').split('\n')
    except UnicodeDecodeError:
        issue(errors, 'ENCODING', '无效UTF-8')
        return entries, errors
    header_seen = False
    decoder = json.JSONDecoder()
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if not header_seen:
            header_seen = True
            if line.partition('#')[0].strip() == HEADER:
                continue
            issue(errors, 'LANGUAGE', '语言头须为' + HEADER, line=n)
        match = ROW.fullmatch(line)
        if not match or not match[2].startswith('"'):
            prefix = re.match(r'[ \t]*([A-Za-z0-9_.-]+)[ \t]*:', line)
            issue(errors, 'UNSUPPORTED_SYNTAX', '超出双引号子集，请核对原文',
                  prefix[1] if prefix else None, line=n)
            continue
        try:
            value, end = decoder.raw_decode(match[2])
            tail = match[2][end:].lstrip()
            if tail and not tail.startswith('#'):
                raise ValueError('多余文本')
        except ValueError:
            issue(errors, 'QUOTING', '双引号字符串或尾注格式异常', match[1], line=n)
            continue
        entries.append(dict(key=match[1], value=value, line=n))
    if not header_seen:
        issue(errors, 'LANGUAGE', '缺少语言头')
    return entries, errors


def registered(paths):
    # Selected .gfx files may be just the local submod, not the complete dependency tree.
    names = set()
    for path in paths:
        source = Path(path).read_text(encoding='utf-8-sig')
        source = re.sub(r'#[^\n]*', '', source)
        for m in re.finditer(r'(?i)\bname\s*=\s*"?([A-Za-z0-9_]+)', source):
            names.add(m[1])
    return names


def compare(current, baseline, cabinets, report, exact, keep_epithet):
    old = {}
    for row in baseline:
        key = row['key']
        if not exact and key not in current:
            continue
        if key in old:
            issue(report['errors'], 'BASE_DUPLICATE', '原文有多个同名键，无法确定对照项', key, source_line=row['line'])
        old[key] = row
    if exact:
        for key in sorted(old.keys() - current.keys()):
            issue(report['errors'], 'MISSING_KEY', '缺少原有键', key, source_line=old[key]['line'])
    for key, row in current.items():
        if key not in old:
            issue(report['errors'], 'UNKNOWN_KEY', '对照文件没有此键', key, line=row['line'])
            continue
        before, after = old[key]['value'], row['value']
        location = dict(line=row['line'], source_line=old[key]['line'])
        for pattern, code in [(MACRO, 'MACRO_CHANGED'), (ICON, 'ICON_CHANGED')]:
            a, b = (Counter(m.group() for m in pattern.finditer(v)) for v in (before, after))
            if a != b:
                issue(report['errors'], code, '受保护的标记或数量有变动', key,
                      removed=dict(a-b), added=dict(b-a), **location)
        if before[len(before.rstrip(' ')):] != after[len(after.rstrip(' ')):]:
            issue(report['errors'], 'TRAILING_SPACE', '行末空格有变化，核对签名等图标', key, **location)
        if COLOR.findall(before) != COLOR.findall(after):
            issue(report['warnings'], 'COLOR_CHANGED', '着色序列已变更，核对是否符合要求', key, **location)
        if key not in cabinets:
            continue
        old_head, new_head = CABINET.fullmatch(before), CABINET.fullmatch(after)
        legacy = LEGACY.fullmatch(before)
        if not old_head and not legacy:
            issue(report['errors'], 'BASE_HEADER', '原内阁头部无法识别，请人工核对', key, **location)
        elif new_head:
            fields = old_head.groups()[1:3] if old_head else legacy.groups()[:2]
            if fields != new_head.groups()[1:3]:
                issue(report['errors'], 'FIXED_FIELDS', '职务或意识形态改变', key, **location)
            if keep_epithet and old_head and old_head[1] != new_head[1]:
                issue(report['errors'], 'EPITHET_CHANGED', '原有称号改变', key, **location)


def check_bytes(raw, *, against=None, scope='subset', gfx=(), cabinet_keys=(), keep_epithet=False, strict_gfx=False):
    if scope not in {'subset', 'exact'} or (not against and (scope == 'exact' or keep_epithet)):
        raise ValueError('对照参数需要指定原文，scope 为 subset 或 exact')
    if keep_epithet and not cabinet_keys:
        raise ValueError('保留称号比对需要指定内阁键')
    if strict_gfx and not gfx:
        raise ValueError('严格图标检查需要指定.gfx文件')
    rows, problems = read_rows(raw)
    _, report = render({'entries': rows})
    errors = report['errors']
    errors[:0] = problems
    current = {r['key']: r for r in rows}
    cabinets = set(cabinet_keys)
    report.update(cabinet_keys=sorted(cabinets), comparison=scope if against else None,
                  icon_registry='strict' if strict_gfx else 'partial' if gfx else 'unchecked')
    for key in sorted(cabinets):
        if key not in current:
            issue(errors, 'MISSING_CABINET', '找不到指定内阁键', key)
            continue
        row = current[key]
        match = CABINET.fullmatch(row['value'])
        if not match or not all(t.strip() for t in match.groups()) or not paragraphs_ok(match[4]):
            issue(errors, 'CABINET_FORMAT', '核对三行黄字、14个短横线、灰字正文及段落', key, line=row['line'])
    if against:
        baseline, source_errors = read_rows(Path(against).read_bytes())
        for err in source_errors:
            unrelated = (scope == 'subset' and err['code'] in {'QUOTING', 'UNSUPPORTED_SYNTAX'}
                         and err.get('key') and err['key'] not in current)
            issue(report['warnings'] if unrelated else errors, 'BASE_' + err['code'],
                  '原文此处无法可靠读取，' + err['message'], err.get('key'),
                  source_line=err.get('line'))
        compare(current, baseline, cabinets, report, scope == 'exact', keep_epithet)
    if gfx:
        names = registered(gfx)
        for row in rows:
            for icon in ICON.finditer(row['value']):
                if icon[1] not in names:
                    issue(errors if strict_gfx else report['warnings'], 'ICON_UNKNOWN',
                          '指定注册表中未命中，需核对本体与依赖', row['key'],
                          token=icon.group(), offset=icon.start(), line=row['line'])
    return report


def check_file(path, **kwargs):
    return check_bytes(Path(path).read_bytes(), **kwargs)


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError('重复JSON字段 ' + key)
        data[key] = value
    return data


def publish(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        name.write_bytes(raw)
        if name.read_bytes() != raw:
            raise OSError('写出内容与内存结果不符')
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    render_cli = sub.add_parser('render')
    render_cli.add_argument('--in', dest='input', required=True)
    destination = render_cli.add_mutually_exclusive_group(required=True)
    destination.add_argument('--out')
    destination.add_argument('--dry-run', action='store_true')
    render_cli.add_argument('--require-evidence', action='store_true')
    render_cli.add_argument('--kb-root')
    check_cli = sub.add_parser('check')
    check_cli.add_argument('--file', required=True)
    for cmd in (render_cli, check_cli):
        cmd.add_argument('--against')
        cmd.add_argument('--scope', choices=['subset', 'exact'], default='subset')
        cmd.add_argument('--gfx', action='append', default=[])
        cmd.add_argument('--strict-gfx', action='store_true')
        cmd.add_argument('--cabinet-key', dest='cabinet_keys', action='append', default=[])
        cmd.add_argument('--keep-epithet', action='store_true')
    args = p.parse_args(argv)
    options = {k: vars(args)[k] for k in ('against', 'scope', 'gfx', 'strict_gfx', 'cabinet_keys', 'keep_epithet')}
    try:
        if args.command == 'check':
            report = check_file(args.file, **options)
        else:
            target = Path(args.out) if args.out else None
            if target and not target.name.endswith('_l_simp_chinese.yml'):
                raise ValueError('输出名须以_l_simp_chinese.yml结尾')
            if target and any(target.resolve() == Path(src).resolve() for src in [args.input, args.against, *args.gfx] if src):
                raise ValueError('交付路径不能与输入或原文相同')
            data = json.loads(Path(args.input).read_text(encoding='utf-8-sig'), object_pairs_hook=unique_object)
            text, report = render(data, args.require_evidence, kb_root=args.kb_root)
            if args.require_evidence:
                for key in sorted(set(args.cabinet_keys) - set(report['evidence_scope']['checked_keys'])):
                    issue(report['errors'], 'EVIDENCE_SCOPE', '指定内阁键缺结构化证据检查', key)
                    text = None
            if text is not None:
                raw = text.encode('utf-8-sig')
                options['cabinet_keys'].extend(r['key'] for r in data.get('cabinet', []))
                verified = check_bytes(raw, **options)
                for field in ('errors', 'comparison', 'cabinet_keys', 'icon_registry'):
                    report[field] = verified[field]
                report['warnings'].extend(w for w in verified['warnings']
                                          if w['code'] in ('COLOR_CHANGED', 'ICON_UNKNOWN') or w['code'].startswith('BASE_'))
                if not report['errors']:
                    if target:
                        publish(target, raw)
                        report['output'] = str(target)
                    else:
                        report['preview'] = text
    except (OSError, ValueError, TypeError, KeyError) as exc:
        report = dict(errors=[dict(code='INPUT', message=str(exc))], semantic_verified=False)
    print(json.dumps(report, ensure_ascii=False, indent=2).encode('utf-8','backslashreplace').decode())
    return 1 if report['errors'] else 0


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
