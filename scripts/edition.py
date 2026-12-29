"""Optional offline editorial hand-off. Standard library, JSON in/stdout, no model."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import sys

import context
from context import digest
from continuity import read, project
import localisation as loc
from sources import ineligible


def runtime():
    return digest([digest(Path(path).read_bytes()) for path in (__file__,loc.__file__,sys.modules["sources"].__file__)])

GROUP = "@group"
ROLES = ("r1","r2","r3","r4")
GROUP_ROLES = ("r2","r3")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(s):
    return isinstance(s,str) and bool(s.strip())


def sources_for(task):
    """Only human-selected, scoped records. No conversion from search hits."""
    sources = task.get("sources",[])
    facts = task.get("facts",[])
    if not isinstance(sources,list) or not isinstance(facts,list):
        raise ValueError("sources/facts 应为数组")
    ids=set()
    gaps=[]
    for s in sources:
        if not loc.filled(s,["id","locator","excerpt"]) or s.get("id") in ids:
            gaps.append("来源需有唯一 id、位置及摘录")
            continue
        ids.add(s["id"])
        if s.get("approved") is not True or ineligible(s):
            gaps.append("未获准采用的来源 "+s["id"])
    known=set()
    for f in facts:
        if not loc.filled(f,["id","source_id","worldline","text"]) or f.get("id") in known:
            gaps.append("事实缺少字段或标识重复")
            continue
        known.add(f["id"])
        if (f["source_id"] not in ids or f["worldline"] not in ("OTL","TNO","USER")
                or f.get("applicability")!="supported" or ineligible(f)):
            gaps.append("核实出处、世界线与适用性 "+f["id"])
    if task["basis"]=="sourced" and not known:
        gaps.append("缺少适用事实")
    return gaps


def prepare(request, kb_root=None):
    """One item per independently replaceable text. Fixed data stays upstream."""
    require(isinstance(request,dict) and set(request)=={"brief","items"} and text(request["brief"]),
            "需要 brief 和 items")
    require(isinstance(request["items"],list) and request["items"],"没有条目")
    jobs={}
    seen={}
    review=context.load("review.md")[0]
    contract=context.load("data/review_contract.json")[0]
    stamp=runtime()
    for item in deepcopy(request["items"]):
        require(loc.filled(item,["key","type","basis","goal"]),"条目缺 key/type/basis/goal")
        require(not set(item)-set("key type basis goal mode scope entry sources facts original lock continuity".split()),"未知条目字段")
        key=item["key"]
        require(loc.KEY.fullmatch(key) and key not in jobs,"非法或重复键 "+key)
        require(item["basis"] in ("sourced","fiction","design","edit"),"未知创作权限")
        if "original" in item or item["basis"]=="edit":
            require(text(item.get("original")),"编辑需要原稿")
        lock=item.get("lock",{})
        require(isinstance(lock,dict) and not set(lock)-{"prefix","suffix","exact","contains"},"未知锁定项")
        for field,s in lock.items():
            require(text(s) and ("original" not in item or matches(item["original"],field,s)),key+" 锁定区与原文不符")
        args=(["--kb-root",str(kb_root)] if kb_root is not None else [])+["brief",item["type"]]
        for k in ("mode",):
            if k in item:
                require(text(item[k]) and not item[k].startswith("-"),"无效参数 "+k)
                args+=["--"+k.replace("_","-"),item[k]]
        if len(request["items"])>1:
            args.append("--batch")
        rules=context.execute(context.parser().parse_args(args))
        for src in rules["provenance"]:
            require(seen.setdefault(src["file"],src["sha256"])==src["sha256"],"准备过程中规则已变化，请重试")
        gaps=sources_for(item)
        # Only expose the visible intersection. Never send the hidden graph to the writer.
        if "continuity" in item:
            spec=item.pop("continuity")
            require(isinstance(spec,dict) and not set(spec)-{"data","audience","paths","at"},
                    "continuity 仅接受 data、audience、paths、at")
            projected=project(**spec)
            item["continuity"]=projected
            if not projected["visible"]:
                gaps.append("没有适用于当前读者的共同信息，请核对路径或分稿")
        if item["type"] in ("cabinet_desc","char_bio"):
            if item["basis"]!="sourced":
                gaps.append("传记需要标明适用事实，授权原创人物用 USER")
            if not text(item.get("scope")):
                gaps.append("补充版本、路线和任职阶段 scope")
        if item["type"]=="cabinet_desc":
            entry=item.get("entry")
            if (not loc.filled(entry,["name","position","ideology"]) or entry.get("key",key)!=key
                    or any(not text(v) or any(c in v for c in ('§','\n','\r','"','\\')) for k,v in entry.items()
                           if k in ("name","position","ideology","epithet"))):
                gaps.append("核对姓名、职务、意识形态与键名")
        elif "entry" in item:
            raise ValueError("entry 仅适用于内阁")
        if gaps:
            jobs[key]={"status":"needs_evidence","gaps":gaps,"generation":None}
        else:
            packet=dict(brief=request["brief"],task=item,rules=rules,contract=contract,checker=stamp,
                        review_policy={r:context.section(review,r) for r in ROLES})
            jobs[key]=dict(status="ready",generation=packet,snapshot_fingerprint=digest(packet))
    return dict(manifest=digest(list(jobs.items())),items=jobs,status="ready" if all(j["generation"] for j in jobs.values()) else "needs_evidence")


def matches(value,field,s):
    if field=="exact":
        return value==s
    if field=="prefix":
        return value.startswith(s)
    if field=="suffix":
        return value.endswith(s)
    return s in value


def claims_check(item,body,claims):
    if item["basis"]!="sourced" and not claims:
        return []
    errors=[]
    notes=[]
    loc.evidence(dict(item,draft={"claims":claims}),item["key"],body,True,errors,notes)
    return errors


def inspect(job,key,draft):
    packet=job["generation"]
    item=packet["task"]
    require(job["status"]=="ready" and job["snapshot_fingerprint"]==digest(packet)
            and packet["checker"]==runtime() and item["key"]==key and not sources_for(item),"失配或过期的委托 "+key)
    require(isinstance(draft,dict),"稿件须为对象")
    cabinet=item["type"]=="cabinet_desc"
    if cabinet:
        body=draft.get("body")
        data={"cabinet":[dict(item,draft=draft)]}
    else:
        require(not set(draft)-{"value","claims"},"正文只接受 value、claims")
        body=draft.get("value")
        data={"entries":[dict(key=key,value=body)]}
    require(text(body),key+" 正文为空")
    if item["type"]=="announcement":
        errors=[]
        yml=None
    else:
        yml,report=loc.render(data,require_evidence=cabinet,frozen=packet["rules"]["data"])
        errors=report["errors"]
    if not cabinet:
        errors.extend(claims_check(item,body,draft.get("claims",[])))
    for field,s in item.get("lock",{}).items():
        if not matches(body,field,s):
            errors.append(dict(code="LOCK",key=key,field=field))
    if "original" in item and item["type"]!="announcement":
        if item["original"][len(item["original"].rstrip(" ")):] != body[len(body.rstrip(" ")):]:
            errors.append(dict(code="TRAILING_SPACE",key=key))
        for pat in (loc.MACRO,loc.ICON):
            if Counter(m.group() for m in pat.finditer(item["original"]))!=Counter(m.group() for m in pat.finditer(body)):
                errors.append(dict(code="PLACEHOLDER",key=key))
    if yml:
        errors.extend(loc.check_bytes(yml.encode("utf-8-sig"),cabinet_keys=[key] if cabinet else [])["errors"])
    return dict(sample_id=key,snapshot_fingerprint=job["snapshot_fingerprint"],
                draft_fingerprint=digest([draft,yml]),body=body,errors=errors,rendered=yml)


def check(snapshot,drafts):
    jobs=snapshot["items"]
    require(snapshot["manifest"]==digest(list(jobs.items())),"交接后清单或内容发生变化")
    require(isinstance(drafts,dict) and jobs and set(drafts)==set(jobs),"稿件与委托键集合不一致")
    rows={}
    for key,job in jobs.items():
        if not job.get("generation"):
            rows[key]=dict(errors=[dict(code="GAP",key=key,detail=job.get("gaps"))])
        else:
            rows[key]=inspect(job,key,drafts[key])
    if len(rows)>1 and all("body" in r for r in rows.values()):
        rows[GROUP]=dict(sample_id=GROUP,errors=[],body={k:r["body"] for k,r in rows.items()},
                         snapshot_fingerprint=digest([(k,r["snapshot_fingerprint"]) for k,r in rows.items()]),
                         draft_fingerprint=digest([(k,r["draft_fingerprint"]) for k,r in rows.items()]))
    return rows


def handoff(snapshot,drafts,role,target):
    rows=check(snapshot,drafts)
    group=target==GROUP
    require(role in (GROUP_ROLES if group else ROLES),"角色与范围不符")
    require(target in rows and not rows[target]["errors"],"条目缺失或未过 D0")
    keys=list(snapshot["items"]) if group else [target]
    if group:
        require(not any(r["errors"] for r in rows.values()),"先处理单篇错误")
    bundle={}
    for k in keys:
        packet=deepcopy(snapshot["items"][k]["generation"])
        policy=packet.pop("review_policy")[role]
        packet["candidate"]=drafts[k]
        packet["rendered"]=rows[k]["rendered"]
        bundle[k]=packet
    return dict(role=role,policy=policy,work=bundle,d0=rows[target],
                dimensions=packet["contract"]["role_dims"][role])


def assess(row,receipt,dims,dimensions):
    allowed={"role","sample_id","snapshot_fingerprint","draft_fingerprint","verdict","scores","reviewer_notes","evidence","revision_instructions"}
    require(set(receipt)==allowed,"回执字段不全或含契约外字段")
    for field in ("sample_id","snapshot_fingerprint","draft_fingerprint"):
        require(receipt.get(field)==row[field],"审查对象失配 "+field)
    require(receipt.get("verdict")=="pass","缺有效通过裁决")
    require(isinstance(receipt.get("evidence"),list) and isinstance(receipt.get("revision_instructions"),list),
            "缺证据或返修字段")
    require(not receipt["revision_instructions"],"尚有待办")
    require(text(receipt.get("reviewer_notes")),"缺审查依据")
    scores=receipt.get("scores")
    require(isinstance(scores,dict) and set(dims)<=scores.keys(),"缺主责分")
    require(set(scores)<=dimensions.keys(),"未知维度")
    for d,v in scores.items():
        if d not in dims and v is None:
            continue
        require(type(v) in (int,float) and 0<=v<=5 and math.isfinite(v),"非法分数 "+d)
    for e in receipt["evidence"]:
        fields={"severity","issue","quote"}
        if row["sample_id"]==GROUP:
            fields.add("item_ids")
        require(isinstance(e,dict) and set(e)==fields,"证据字段不符")
        require(loc.filled(e,["quote","severity","issue"]) and e["severity"]=="minor","阻断、重大或无效意见")
        if row["sample_id"]==GROUP:
            refs=e.get("item_ids")
            require(isinstance(refs,list) and refs and all(k in row["body"] for k in refs)
                    and len(set(refs))==len(refs) and all(e["quote"] in row["body"][k] for k in refs),"组引文失配")
        else:
            require(e["quote"] in row["body"],"单篇引文失配")
    return {d:scores[d] for d in dims}


def adjudicate(snapshot,drafts,reviews):
    """Recompute D0. No external 'passed' flag can skip it. Receipts are not signatures."""
    rows=check(snapshot,drafts)
    available=[j["generation"]["contract"] for j in snapshot["items"].values() if j["generation"]]
    if not available:
        return dict(status="needs_evidence",problems=rows)
    spec=available[0]
    require(all(x==spec for x in available),"批次混用裁决口径")
    limit=spec["pass_thresholds"]
    require(isinstance(reviews,list),"回执应为数组")
    votes={}
    for r in reviews:
        require(loc.filled(r,["sample_id","role"]),"缺角色或样本")
        k,role=r["sample_id"],r["role"]
        require(k in rows and role in (GROUP_ROLES if k==GROUP else ROLES) and (k,role) not in votes,
                "多余、重复或错配回执")
        votes[k,role]=r
    problems={}
    for k,row in rows.items():
        errors=[]
        if row["errors"]:
            problems[k]=row["errors"]
            continue
        scores={}
        for role in GROUP_ROLES if k==GROUP else ROLES:
            if (k,role) not in votes:
                errors.append(role+" missing")
                continue
            try:
                scores.update(assess(row,votes[k,role],spec["role_dims"][role],spec["weights"]))
            except ValueError as exc:
                errors.append(role+" "+str(exc))
        if not errors:
            weights=spec["weights"]
            weighted=sum(weights[d]*v for d,v in scores.items())/sum(weights[d] for d in scores)
            if (min(scores.values())<limit["min_dimension"] or (k!=GROUP and weighted+1e-12<limit["min_weighted"])
                    or any(scores[d]<limit["min_"+d] for d in ("setting","format") if d in scores)):
                errors.append("未达相应主责维度或加权门槛")
        if errors:
            problems[k]=errors
    return dict(status="needs_review" if problems else "receipts_consistent",problems=problems,
                independence_verified=False,semantic_verified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    q=sub.add_parser("prepare")
    q.add_argument("request")
    q.add_argument("--kb-root")
    for cmd in ("check","handoff","adjudicate"):
        q=sub.add_parser(cmd)
        q.add_argument("snapshot")
        q.add_argument("drafts")
        if cmd=="handoff":
            q.add_argument("role",choices=ROLES)
            q.add_argument("target")
        if cmd=="adjudicate":
            q.add_argument("reviews")
    a=p.parse_args()
    try:
        if a.cmd=="prepare":
            out=prepare(read(a.request),a.kb_root)
        else:
            s,d=read(a.snapshot),read(a.drafts)
            if a.cmd=="check":
                rows=check(s,d)
                out=dict(d0=rows,status="blocked" if any(r["errors"] for r in rows.values()) else "needs_review")
            elif a.cmd=="handoff":
                out=handoff(s,d,a.role,a.target)
            else:
                out=adjudicate(s,d,read(a.reviews))
        print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
        return int(out.get("status")=="blocked")
    except (KeyError,ValueError,TypeError,AttributeError,OSError) as exc:
        print(json.dumps(dict(status="invalid",message=str(exc)),ensure_ascii=False))
        return 1


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
