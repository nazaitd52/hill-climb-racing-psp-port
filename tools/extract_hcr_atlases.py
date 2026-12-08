#!/usr/bin/env python3
"""Extract sprite frames from a Hill Climb Racing XAPK without modifying the game APK.

Usage:
  python3 tools/extract_hcr_atlases.py game.xapk --out extracted_hcr
Requires Pillow (pip install pillow). Original game files remain in the supplied XAPK;
only extracted frame PNGs are written to the output directory.
"""
from __future__ import annotations

import argparse
import io
import plistlib
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image


def rect(value):
    if isinstance(value, dict):
        origin = value.get("origin", {})
        size = value.get("size", {})
        return (int(origin.get("x", 0)), int(origin.get("y", 0)),
                int(size.get("width", 0)), int(size.get("height", 0)))
    nums = [int(float(x)) for x in re.findall(r"-?\d+(?:\.\d+)?", str(value))]
    if len(nums) != 4:
        raise ValueError(f"Unrecognized frame rectangle: {value!r}")
    return tuple(nums)


def find_apk(zf):
    names = [n for n in zf.namelist() if n.lower().endswith(".apk")]
    if not names:
        raise RuntimeError("No APK found inside the XAPK")
    # Prefer the base APK, which contains the atlas assets.
    return next((n for n in names if "base" in Path(n).name.lower()
                 or Path(n).name.lower().endswith("-1028.apk")), names[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xapk", type=Path)
    parser.add_argument("--out", type=Path, default=Path("extracted_hcr"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    written = 0
    with zipfile.ZipFile(args.xapk) as xapk:
        apk_name = find_apk(xapk)
        apk_bytes = xapk.read(apk_name)
    with zipfile.ZipFile(io.BytesIO(apk_bytes)) as apk:
        plists = [n for n in apk.namelist()
                  if n.startswith("assets/atlas/") and n.endswith(".plist")]
        for plist_name in sorted(plists):
            stem = Path(plist_name).stem
            image_name = next((n for n in apk.namelist()
                               if n in (f"assets/atlas/{stem}.png",
                                        f"assets/atlas/{stem}.jpg",
                                        f"assets/atlas/{stem}.jpeg")), None)
            if not image_name:
                print(f"SKIP {stem}: atlas image not found", file=sys.stderr)
                continue
            try:
                data = plistlib.loads(apk.read(plist_name))
                frames = data.get("frames", data)
                atlas = Image.open(io.BytesIO(apk.read(image_name))).convert("RGBA")
            except Exception as exc:
                print(f"SKIP {stem}: {exc}", file=sys.stderr)
                continue
            for frame_name, info in frames.items():
                if not isinstance(info, dict) or "frame" not in info:
                    continue
                try:
                    x, y, w, h = rect(info["frame"])
                    if w <= 0 or h <= 0 or x < 0 or y < 0 or x+w > atlas.width or y+h > atlas.height:
                        raise ValueError("frame rectangle is outside atlas bounds")
                    sprite = atlas.crop((x, y, x+w, y+h))
                    if info.get("rotated", False):
                        sprite = sprite.rotate(90, expand=True)
                    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", frame_name)
                    sprite.save(args.out / f"{stem}__{safe_name}.png")
                    written += 1
                except Exception as exc:
                    print(f"SKIP {stem}/{frame_name}: {exc}", file=sys.stderr)
    print(f"Extracted {written} sprite frames from {len(plists)} atlas maps into {args.out}")


if __name__ == "__main__":
    main()
