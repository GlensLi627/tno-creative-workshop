"""Check transparent PNG masters against PSD layers and export uncompressed DDS."""
import argparse
import json
from pathlib import Path
from PIL import Image
from inspect_psd import inspect


def export(source, output, require_psd=False):
    with Image.open(source) as image:
        if image.format != "PNG" or image.mode != "RGBA":
            raise ValueError("RGBA PNG required")
        alpha = image.getchannel("A")
        if alpha.getextrema()[0] != 0 or alpha.getextrema()[1] <= 128:
            raise ValueError("expected transparent background and visible subject")
        layers = None
        psd = source.with_suffix(".psd")
        if require_psd or psd.exists():
            info = inspect(psd)
            layers = len(info["layers"])
            if (info["width"], info["height"]) != image.size or layers < 2:
                raise ValueError("check PSD canvas or layers")
        box = alpha.point(lambda v: 255 if v >= 30 else 0).getbbox()
        target = output / (source.stem + ".dds")
        with target.open("xb") as stream:
            image.save(stream, format="DDS")
        with Image.open(target) as check:
            if check.size != image.size or check.convert("RGBA").tobytes() != image.tobytes():
                raise ValueError("DDS pixel mismatch")
        return dict(file=target.name, size=image.size, layers=layers, bounds=box,
                    check_edge=0 in box[:2] or box[2] == image.width or box[3] == image.height)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--require-psd", action="store_true")
    args = parser.parse_args()
    files = sorted(p for p in args.source.iterdir() if p.is_file() and p.suffix.lower() == ".png")
    if not files:
        parser.error("No PNGs in source directory")
    args.output.mkdir()
    results = [export(p, args.output, args.require_psd) for p in files]
    with (args.output / "QA.json").open("x", encoding="utf8") as report:
        json.dump(results, report, indent=2)
    print("Verified DDS:", len(results))


if __name__ == "__main__":
    main()
