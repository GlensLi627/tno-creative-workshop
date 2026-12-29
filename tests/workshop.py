"""Offline checks for workshop examples and the PNG inventory."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
from tempfile import TemporaryDirectory
import zlib

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts"))
from art_inventory import inventory


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    for folder in ("planning", "art", "writing"):
        assert (root / folder / "README.md").is_file()
    for folder in (root, *(root / p for p in ("planning", "art", "writing", "references"))):
        for md in folder.glob("*.md"):
            for ref in re.findall(r"\]\(([^)]+)\)", md.read_text(encoding="utf8")):
                if "://" not in ref:
                    target = (md.parent / ref.split("#")[0]).resolve()
                    assert target.is_relative_to(root) and target.exists(), (md, ref)
    print("OK 1  sections and local links")
    paths = json.loads((root / "examples/paths.json").read_text(encoding="utf8"))
    spec = (root / "planning/station.md").read_text(encoding="utf8")
    yml = (root / "examples/mod/localisation/simp_chinese/demo_l_simp_chinese.yml").read_text(encoding="utf-8-sig")
    for branch, key, action in (("甲", "demo.1.a", "抢修"), ("乙", "demo.1.b", "运粮")):
        assert paths["paths"][branch] == ["收到", action]
        assert branch + " · " + key in spec and key + ":" in yml
    print("OK 2  station branch IDs")
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        p = d / "test.PNG"
        out = d / "out.csv"
        data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(5))) + chunk(b"IEND", b""))
        p.write_bytes(data)
        assert inventory(d, out) == 1
        with out.open(encoding="utf-8-sig", newline="") as f:
            assert list(csv.reader(f))[1] == ["test.PNG", "1", "1", "6", "True", sha256(data).hexdigest()]
        print("OK 3  PNG dimensions, alpha declaration and digest")
        try:
            inventory(d, out)
        except FileExistsError:
            pass
        else:
            raise AssertionError("overwrote inventory")
        p.write_bytes(data[:20])
        try:
            inventory(d, d / "bad.csv")
        except ValueError:
            assert not (d / "bad.csv").exists()
        else:
            raise AssertionError("accepted truncated header")
        print("OK 4  reject overwrite and broken header")


if __name__ == "__main__":
    check()
