"""离线回归，所有成品和索引留在临时目录。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import shutil

ROOT = Path(__file__).resolve().parents[1]
YML = ROOT / "examples/mod/localisation/simp_chinese/demo_l_simp_chinese.yml"

def run(script, *args, fail=False):
    p = subprocess.run([sys.executable, "-B", f"scripts/{script}.py", *args],
                       cwd=ROOT, capture_output=True, encoding="utf8")
    if p.returncode and not fail:
        raise RuntimeError(p.stdout + p.stderr)
    return json.loads(p.stdout)

def check():
    if not __debug__:
        raise RuntimeError("请勿使用 -O 或 -OO")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        def save(filename, data):
            f = folder / filename
            f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
            return f
        # 练习材料不能进入正常取材范围。仅在隔离测试里模拟模组根目录。
        assert not run("sources", "--mod", "examples/mod", "--key", "demo.1.d",fail=True)["hits"]
        loc = folder / "localisation/simp_chinese"
        loc.mkdir(parents=True)
        shutil.copyfile(YML, loc / "rail_l_simp_chinese.yml")
        hits = run("sources", "--mod", folder, "--key", "demo.1.d")
        assert len(hits["hits"]) == 1, hits
        print("OK 1  取材与练习目录隔离")
        for kind,mode in [("event_desc","scene"),("law_desc","statute"),("law_desc","overview")]:
            assert run("context","brief",kind,"--mode",mode)["data"]["mode"]==mode
        print("OK 2  事件、法条和制度概述")
        assert set(run("continuity","examples/paths.json")["visible"])=={"order"}
        assert set(run("continuity","examples/paths.json","--path","甲")["visible"])=={"order","rail"}
        assert set(run("continuity","examples/paths.json","--path","乙")["visible"])=={"order","grain"}
        print("OK 3  共用正文与两条分支")
        snap = save("snapshot.json",run("edition","prepare","examples/request.json"))
        result = run("edition","check",snap,"examples/draft.json")
        assert result["status"]=="needs_review" and not result["d0"]["demo.1.d"]["errors"]
        assert run("edition","handoff",snap,"examples/draft.json","r2","demo.1.d")["role"]=="r2"
        print("OK 4  冻结委托、交稿与独立审读交接")
        altered = save("changed.json",{"demo.1.d":{"value":"调车单丢了。"}})
        bad = run("edition","check",snap,altered,fail=True)
        assert bad["d0"]["demo.1.d"]["errors"],bad
        print("OK 5  拦截锁定开头被改写的稿件")
        assert not run("localisation","check","--file",YML)["errors"]
        other=folder/"short.yml"
        other.write_text('l_simp_chinese:\n demo.1.d:0 "调车单送到了。"\n',encoding="utf-8-sig")
        assert run("localisation","check","--file",other,"--against",YML,"--scope","exact",fail=True)["errors"]
        print("OK 6  本地化格式与漏键检测")

if __name__=="__main__":
    check()
