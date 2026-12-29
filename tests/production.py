"""Offline integration tests. No project files or Photoshop needed."""
from pathlib import Path
import subprocess
import sys
import json
import hashlib
import tempfile
import re
from PIL import Image

root = Path(__file__).resolve().parents[1]
scripts = root / "scripts/art"
assets = root / "art/materials"


def run(*args, fail=False):
    p = subprocess.run(args, capture_output=True)
    if (p.returncode == 0) == fail:
        raise RuntimeError((args, p.stderr))
    return p.stdout


def check():
    if not __debug__:
        raise RuntimeError("Run without -O")
    manifest = (assets / "SHA256SUMS").read_text().splitlines()
    assert len(manifest) == 20
    for line in manifest:
        digest, name = line.split("  ")
        path = assets / name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        if path.suffix in (".png", ".jpg"):
            with Image.open(path) as im:
                im.load()
                assert not {"exif", "xmp", "photoshop", "comment"}.intersection(im.info)
        else:
            for ref in re.findall(r'[\w-]+\.jpg', path.read_text()):
                assert (assets / ref).is_file()
    print("OK materials and hashes")
    run("node", root / "tests/fringe.cjs")
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        source = d / "mark.png"
        run("node", "-e", """const fs=require('fs'),dir=process.argv[1]
function expand(f){return fs.readFileSync(dir+'/'+f,'utf8').replace(/^#target.*$/gm,'')
.replace(/^#include "([^"]+)"/gm,(_,name)=>expand(name))}
new Function(expand('demo.jsx'))""", scripts)
        print("OK JSX syntax after includes (no Photoshop runtime)")
        image = Image.new("RGBA", (24, 16))
        image.paste((150, 120, 10, 255), (1, 1, 12, 15))
        image.paste((45, 70, 138, 255), (12, 1, 23, 15))
        image.save(source)
        py = [sys.executable, "-B"]
        run(*py, scripts / "pixel_check.py", source, "--source", source, "--size", "24", "16")
        run(*py, scripts / "pixel_check.py", source, "--size", "22", "16", fail=True)
        out = d / "proofs"
        out.mkdir()
        for shape in "9", "26", "39":
            for side in "left", "right":
                dest = out / (shape + side + ".png")
                cmd = ["node", scripts / "project.cjs", source, dest, shape, side]
                run(*cmd)
                run(*cmd, fail=True)
                with Image.open(dest) as proof:
                    assert proof.size == (144, 96) and proof.getbbox()
        print("OK binary palette, six drapes and overwrite refusal")
        run("node", scripts / "fringe.cjs", source, source, d / "scan")
        assert not (d / "scan/result.png").exists()
        assert json.loads((d / "scan/report.json").read_text())["corrected"] == []
        run(*py, scripts / "export.py", out, d / "dds")
        assert len(json.loads((d / "dds/QA.json").read_text())) == 6
        run(*py, scripts / "export.py", out, d / "missing", "--require-psd", fail=True)
        print("OK edge masks, read-only review, DDS round trip, absent PSD")


if __name__ == "__main__":
    check()
