"""Read-only writing desk. No generation, HTTP or implicit project imports."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

REF = Path(__file__).resolve().parents[1] / "references"
MANIFEST = json.loads((REF / "source_manifest.json").read_text(encoding="utf-8-sig"))
DEFAULT = {
    "event_desc": "scene", "law_desc": "overview", "news_desc": "news",
    "char_bio": "person", "cabinet_desc": "person", "focus_desc": "program",
    "decision_desc": "program", "idea_desc": "doctrine", "party_desc": "doctrine",
    "ideology_desc": "doctrine", "propaganda_desc": "public", "announcement": "release",
}
GENRE = {"law_desc":"law", "event_desc":"event", "event_option":"event",
         "event_option_desc":"event", "focus_desc":"focus", "decision_desc":"focus",
         "idea_desc":"focus", "party_desc":"ideology", "ideology_desc":"ideology",
         "announcement":"release"}
EDIT = {"voice.md", "genres.md", "people.md", "workflow.md", "review.md",
        "evidence.md", "examples.md", "localisation.md",
        "data/review_contract.json", "continuity.md", "dramaturgy.md"}


def digest(x):
    if not isinstance(x, bytes):
        x = json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    return hashlib.sha256(x).hexdigest()


def load(relative, root=None):
    record = MANIFEST['files'].get(relative)
    if not record and (relative not in EDIT or root):
        raise ValueError("未知参考资料: " + relative)
    path = Path(root) / record["project_path"] if root else REF / relative
    if not path.is_file():
        raise ValueError("缺少所选资料，未混用其他快照: " + str(path))
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    return (json.loads(text) if path.suffix == ".json" else text), {
        "file": str(path), "sha256": digest(raw),
        "source": "project" if root else ("bundled" if record else "skill")}


def diff(root):
    def info(path):
        if not path.is_file():
            return {"missing": True}
        b = path.read_bytes()
        try:
            b.decode("utf-8-sig")
            enc = "UTF-8 BOM" if b.startswith(b'\xef\xbb\xbf') else "UTF-8"
        except UnicodeError:
            enc = "unknown"
        return dict(sha256=digest(b), encoding=enc, crlf=b.count(b"\r\n"),
                    lf=b.count(b"\n")-b.count(b"\r\n"))
    records = []
    for name, rec in MANIFEST["files"].items():
        local = info(REF / name)
        src = info(Path(root)/rec["project_path"]) if root else None
        equal = None if src is None else bool(src.get('sha256') and src['sha256']==local.get('sha256'))
        intact = local.get("sha256") == rec["sha256"]
        if not intact:
            status = "bundle_changed"
        elif src is None:
            status = "bundle_only"
        elif src.get("missing"):
            status = "project_missing"
        elif equal:
            status = "equal"
        elif src["sha256"] == rec.get("source_snapshot_sha256"):
            status = "editorial_revision"
        else:
            status = "drift"
        records.append(dict(file=name,local=local,project=src,expected=rec["sha256"],
                            revision=rec.get("local_revision"),match=equal,intact=intact,status=status))
    return dict(records=records,source="project" if root else "bundle",
                local_only={p:info(REF/p) for p in sorted(EDIT)},
                scope="字节比较，不证明共同内容正确或新旧先后")


def section(text, name):
    parts = {}
    for chunk in text.replace("\r\n","\n").split("\n## ")[1:]:
        key, _, body = chunk.partition("\n")
        if key.strip() in parts:
            raise ValueError("重复小节: "+key)
        parts[key.strip()] = body.strip()
    if not parts.get(name):
        raise ValueError("未知或空的小节/视角，可选: "+", ".join(parts))
    return parts[name]


def execute(a):
    cmd = a.command
    if a.kb_root is not None and not a.kb_root.strip():
        raise ValueError("工程根不能为空")
    if a.kb_root and not Path(a.kb_root).is_dir():
        raise ValueError("工程目录不存在")
    if cmd == "diff":
        return diff(a.kb_root)
    if cmd == "provenance":
        return dict(MANIFEST,scope="bundle_manifest_only",compare="diff")
    provenance = []
    cache = {}
    def read(name):
        if name not in cache:
            data, src = load(name, None if name in EDIT else a.kb_root)
            cache[name] = data
            provenance.append(src)
        return cache[name]
    if cmd in ("catalog","spec","voice","brief"):
        kind = getattr(a,"doc_type",None)
        types = {} if kind=="announcement" and cmd in ("brief","voice") else read("data/type_specs.json")["types"]
        if cmd=="catalog":
            result = [dict(type=k,label=v["label"]) for k,v in types.items()]
        elif kind not in types and not (kind=="announcement" and cmd in ("brief","voice")):
            raise ValueError("未知文体，先查询 catalog")
        elif cmd=="spec":
            # Compatibility: do not expose imported instructions as effective writing rules.
            spec = dict(types[kind])
            if a.kb_root:
                spec["voice"] = "工程语气字段仅作档案，生效视角见 brief"
                for field in ("notes","template"):
                    spec.pop(field,None)
            result = dict(doc_type=kind,spec=spec,audit_rule=read("data/type_specs.json")["audit_rules"].get(kind),
                          note="历史接口的字段及统计参考。正文请用 brief，明确任务优先。")
        else:
            default = DEFAULT.get(kind,"brief")
            mode = default if a.mode is None else a.mode
            result = dict(doc_type=kind, mode=mode, policy=section(read("voice.md"),mode))
            if cmd=="brief":
                if kind in types:
                    spec = types[kind]
                    result["suggestions"] = {k:spec.get(k) for k in ("executable","paragraphs")}
                    result["api_fields_only"] = spec["output_schema"]["required"]
                if kind in GENRE:
                    result["craft"] = section(read("genres.md"),GENRE[kind])
                if kind in ("char_bio","cabinet_desc"):
                    result["person"] = {key:section(read("people.md"),key) for key in ("identity","life","relationships","continuity")}
                    if kind=="cabinet_desc":
                        result["epithet_warn_max"]=read("data/person_writing.json")["epithet_warn_max"]
                if a.batch:
                    result["ensemble"] = section(read("genres.md"),"batch")
                result["priority"] = "任务指定范围与固定内容优先。字段仅供接口。篇幅、段数为可覆盖建议。"
    elif cmd=="person":
        data=read("data/person_writing.json")
        result={k:data[k] for k in ("version","epithet_warn_max","generation","reviewers","signals","skeletons")}
    else:
        raise ValueError("未知命令")
    return dict(data=result,provenance=provenance,selection_fingerprint=digest(result),
                snapshot_fingerprint=digest([digest(Path(__file__).read_bytes()),provenance,result]))


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kb-root",help="显式指定工程资料，编辑规程来自 Skill")
    sub=p.add_subparsers(dest="command",required=True)
    for name in ("diff","catalog","person","provenance"):
        sub.add_parser(name)
    for name in ("spec","voice","brief"):
        q=sub.add_parser(name)
        q.add_argument("doc_type")
        if name in ("voice","brief"):
            q.add_argument("--mode")
        if name=="brief":
            q.add_argument("--batch",action="store_true")
    return p


def main(argv=None):
    try:
        result=execute(parser().parse_args(argv))
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as exc:
        print(json.dumps({"status":"error","message":str(exc)},ensure_ascii=False))
        return 1


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
