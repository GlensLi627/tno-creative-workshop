"""Project confirmed facts onto explicit story paths. No guessing or persistence."""
import argparse
import json
import sys
from pathlib import Path
from context import digest


def names(value, what, empty=False):
    if not isinstance(value,list) or (not value and not empty):
        raise ValueError(what+" 应为数组")
    if not all(isinstance(n,str) and n.strip() and n==n.strip() for n in value):
        raise ValueError(what+" 含无效名称")
    if len(set(value))!=len(value):
        raise ValueError(what+" 含重复名称")
    return value


def project(data, audience="public", paths=None, at=None):
    """Each path lists events in order, each event retires and/or reveals fact IDs."""
    if not isinstance(data,dict) or set(data)-{"paths","events","facts"}:
        raise ValueError("根字段仅 paths / events / facts")
    facts,events,routes=(data[k] for k in ("facts","events","paths"))
    for d in (facts,events,routes):
        if not isinstance(d,dict):
            raise ValueError("facts/events/paths 须为对象")
        names(list(d),"索引")
    selected=names(list(routes) if paths is None else paths,"paths")
    if not set(selected)<=routes.keys():
        raise ValueError("未知路径")
    viewers={"public"}
    for fid,f in facts.items():
        if not isinstance(f,dict) or set(f)-{"text","source","audience","status","slot","speaker"}:
            raise ValueError("事实字段有误 "+fid)
        if f["status"] not in ("confirmed","attributed","draft","hypothesis","withheld"):
            raise ValueError("事实状态有误 "+fid)
        if not all(isinstance(f[k],str) and f[k].strip() for k in ["text","source"]):
            raise ValueError("事实需要文本与出处 "+fid)
        if f["status"]=="attributed":
            names([f.get("speaker")],"转述人 speaker")
        viewers.update(names(f["audience"],"audience"))
        if "slot" in f:
            names([f["slot"]],"slot")
    if audience not in viewers:
        raise ValueError("没有声明该读者")
    for ev,delta in events.items():
        if not isinstance(delta,dict) or set(delta)-{"add","retire"}:
            raise ValueError("事件字段有误 "+ev)
        add,drop=[set(names(delta.get(k,[]),k,True)) for k in ("add","retire")]
        if add & drop or (add|drop)-facts.keys():
            raise ValueError("事件含冲突或未知事实 "+ev)
    sets=[]
    for name in selected:
        seq=names(routes[name],"事件序列")
        if not set(seq)<=events.keys() or (at is not None and at not in seq):
            raise ValueError("路径含未定义事件或未经过指定截点 "+name)
        state=set()
        for ev in seq:
            delta=events[ev]
            state.difference_update(delta.get("retire",[]))
            state.update(delta.get("add",[]))
            known=[facts[k]["slot"] for k in state if "slot" in facts[k] and facts[k]["status"]=="confirmed"]
            if len(set(known))!=len(known):
                raise ValueError("同一事实位置同时有效，请核实撤销顺序 "+name+"/"+ev)
            if ev==at:
                break
        sets.append(state)
    shared=set.intersection(*sets)
    def available(k):
        f=facts[k]
        return k in shared and f["status"] in ("confirmed","attributed") and (
            audience in f["audience"] or "public" in f["audience"])
    visible={k:{field:f[field] for field in ("text","status","speaker") if field in f}
             for k,f in facts.items() if available(k)}
    return {"status":"ready" if visible else "no_common_facts","visible":visible,
            "selection_fingerprint":digest(visible),"snapshot_fingerprint":digest([data,selected,at,audience])}


def strict(pairs):
    row={}
    for k,v in pairs:
        if k in row:
            raise ValueError("重复 JSON 键 "+k)
        row[k]=v
    return row


def read(path):
    def reject(v):
        raise ValueError("非法数值 "+v)
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),object_pairs_hook=strict,parse_constant=reject)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    p.add_argument("--audience",default="public")
    p.add_argument("--path",action="append")
    p.add_argument("--at")
    args=p.parse_args()
    try:
        output=project(read(args.file),args.audience,args.path,args.at)
    except (ValueError,TypeError,KeyError,OSError) as exc:
        print(json.dumps({"status":"error","message":str(exc)},ensure_ascii=False))
        return 1
    print(json.dumps(output,ensure_ascii=False,indent=2))
    return 0


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
