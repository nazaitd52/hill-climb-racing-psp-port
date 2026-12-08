#!/usr/bin/env python3
"""Extract sprite frames from a Hill Climb Racing XAPK.

Usage: python3 tools/extract_hcr_atlases.py game.xapk --out extracted_hcr
Requires Pillow. The XAPK is read-only; outputs are written to --out.
"""
from __future__ import annotations

import argparse
import io
import json
import plistlib
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image


def rect(value):
    """Read Cocos2d plist rectangles as strings or origin/size dictionaries."""
    if isinstance(value, dict):
        origin = value.get("origin", {})
        size = value.get("size", {})
        return (int(round(float(origin.get("x", 0)))),
                int(round(float(origin.get("y", 0)))),
                int(round(float(size.get("width", 0)))),
                int(round(float(size.get("height", 0)))))
    nums = [int(round(float(x))) for x in
            re.findall(r"-?\d+(?:\.\d+)?", str(value))]
    if len(nums) != 4:
        raise ValueError(f"Unrecognized frame rectangle: {value!r}")
    return tuple(nums)


def size_pair(value):
    """Read Cocos2d sizes such as {width,height} or {{w,h}}."""
    if isinstance(value, dict):
        return (int(round(float(value.get("width", 0)))),
                int(round(float(value.get("height", 0)))))
    nums = [int(round(float(x))) for x in
            re.findall(r"-?\d+(?:\.\d+)?", str(value))]
    if len(nums) != 2:
        raise ValueError(f"Unrecognized size: {value!r}")
    return tuple(nums)


def point_pair(value):
    """Read Cocos2d points such as {x,y} or {x,y} encoded as a string."""
    if isinstance(value, dict):
        return (int(round(float(value.get("x", 0)))),
                int(round(float(value.get("y", 0)))))
    nums = [int(round(float(x))) for x in
            re.findall(r"-?\d+(?:\.\d+)?", str(value))]
    if len(nums) != 2:
        raise ValueError(f"Unrecognized point: {value!r}")
    return tuple(nums)


def plist_bool(value):
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes")
    return bool(value)


def find_apk(zf):
    names = [n for n in zf.namelist() if n.lower().endswith(".apk")]
    if not names:
        raise RuntimeError("No APK found inside the XAPK")
    return next((n for n in names if "base" in Path(n).name.lower()
                 or Path(n).name.lower().endswith("-1028.apk")), names[0])


def frame_rect(info):
    value = info.get("frame", info.get("textureRect"))
    if value is None:
        raise ValueError("frame/textureRect field is missing")
    return rect(value)


def restore_trimmed_canvas(sprite, info):
    """Restore transparent padding using spriteSourceSize/sourceSize metadata."""
    source_size = info.get("sourceSize")
    sprite_source = info.get("spriteSourceSize")
    if source_size is None or sprite_source is None:
        return sprite
    full_w, full_h = size_pair(source_size)
    x, y, crop_w, crop_h = rect(sprite_source)
    if full_w <= 0 or full_h <= 0:
        return sprite
    if x < 0 or y < 0 or x + sprite.width > full_w or y + sprite.height > full_h:
        raise ValueError("trimmed sprite placement is outside sourceSize")
    canvas = Image.new("RGBA", (full_w, full_h), (0, 0, 0, 0))
    canvas.alpha_composite(sprite, (x, y))
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xapk", type=Path)
    parser.add_argument("--out", type=Path, default=Path("extracted_hcr"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    written = 0
    skipped = 0
    manifest = []
    with zipfile.ZipFile(args.xapk) as xapk:
        apk_name = find_apk(xapk)
        apk_bytes = xapk.read(apk_name)
    with zipfile.ZipFile(io.BytesIO(apk_bytes)) as apk:
        names = set(apk.namelist())
        plists = sorted(n for n in names
                        if n.startswith("assets/atlas/") and n.endswith(".plist"))
        for plist_name in plists:
            stem = Path(plist_name).stem
            image_name = next((n for n in (
                f"assets/atlas/{stem}.png",
                f"assets/atlas/{stem}.jpg",
                f"assets/atlas/{stem}.jpeg") if n in names), None)
            if not image_name:
                print(f"SKIP {stem}: atlas image not found", file=sys.stderr)
                skipped += 1
                continue
            try:
                data = plistlib.loads(apk.read(plist_name))
                frames = data.get("frames", data)
                atlas = Image.open(io.BytesIO(apk.read(image_name))).convert("RGBA")
            except Exception as exc:
                print(f"SKIP {stem}: {exc}", file=sys.stderr)
                skipped += 1
                continue

            for frame_name, info in frames.items():
                if not isinstance(info, dict):
                    continue
                try:
                    x, y, w, h = frame_rect(info)
                    if w <= 0 or h <= 0 or x < 0 or y < 0 or x+w > atlas.width or y+h > atlas.height:
                        raise ValueError("frame rectangle is outside atlas bounds")
                    sprite = atlas.crop((x, y, x+w, y+h))
                    rotated = plist_bool(info.get("rotated", info.get("textureRotated", False)))
                    if rotated:
                        sprite = sprite.rotate(90, expand=True)
                    packed_size = list(sprite.size)
                    sprite = restore_trimmed_canvas(sprite, info)
                    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", frame_name)
                    output_name = f"{stem}__{safe_name}.png"
                    sprite.save(args.out / output_name)
                    manifest.append({
                        "name": frame_name,
                        "atlas": stem,
                        "file": output_name,
                        "atlas_rect": [x, y, w, h],
                        "packed_size": packed_size,
                        "output_size": list(sprite.size),
                        "rotated": rotated,
                        "sprite_source_size": info.get("spriteSourceSize"),
                        "source_size": info.get("sourceSize"),
                        "offset": info.get("offset"),
                        "anchor": info.get("anchorPoint"),
                    })
                    written += 1
                except Exception as exc:
                    print(f"SKIP {stem}/{frame_name}: {exc}", file=sys.stderr)
                    skipped += 1

    (args.out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Extracted {written} sprite frames from {len(plists)} atlas maps "
          f"into {args.out}; skipped {skipped}.")
    print(f"Frame metadata: {args.out / 'manifest.json'}")


if __name__ == "__main__":
    main()
