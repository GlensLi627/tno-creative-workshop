"""Inventory PNG headers and hashes without editing source images."""
import csv
import hashlib
from pathlib import Path
import struct
import sys
import zlib


def inspect(path):
    with path.open("rb") as f:
        header = f.read(33)
        if (len(header) != 33 or header[:16] != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"
                or zlib.crc32(header[12:29]) != int.from_bytes(header[29:], "big")):
            raise ValueError(f"PNG header invalid: {path.name}")
        w, h, depth, color, comp, filt, interlace = struct.unpack(">IIBBBBB", header[16:29])
        depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8),
                  4: (8, 16), 6: (8, 16)}
        if (not 0 < w < 2**31 or not 0 < h < 2**31 or depth not in depths.get(color, ())
                or comp or filt or interlace > 1):
            raise ValueError(f"Invalid IHDR fields: {path.name}")
        digest = hashlib.sha256(header)
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
        return w, h, color, color in (4, 6), digest.hexdigest()


def inventory(root, dest):
    root = root.resolve(strict=True)
    if not root.is_dir() or dest.suffix.lower() != ".csv":
        raise ValueError("Expected a directory and a new .csv file")
    rows = []
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() != ".png" or not p.is_file():
            continue
        name = p.relative_to(root).as_posix()
        if not p.resolve().is_relative_to(root) or name.lstrip().startswith(("=", "+", "-", "@")):
            raise ValueError(f"Check path before export: {name!r}")
        rows.append((name, *inspect(p)))
    if not rows:
        raise ValueError("No PNG files")
    with dest.open("x", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(("path", "width", "height", "color_type", "alpha_channel", "sha256"))
        writer.writerows(rows)
    return len(rows)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: art_inventory.py INPUT_DIRECTORY NEW.csv")
    try:
        print("PNG:", inventory(Path(sys.argv[1]), Path(sys.argv[2])))
    except (ValueError, OSError) as error:
        sys.exit(str(error))
