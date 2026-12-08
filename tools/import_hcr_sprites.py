#!/usr/bin/env python3
"""Import selected, user-supplied HCR atlas frames into the PSP asset tree.

The mapping file explicitly connects a source frame name to a destination
asset filename. This avoids guessing which frame is a chassis, wheel, driver,
or UI element. No original game assets are bundled by this repository.

Mapping format:
{
  "vehicle-main.png": "vehicles-0__automobile-main.png",
  "coin-icon.png": "coins__coins-gold-5.png"
}

Run after extract_hcr_atlases.py:
  python3 tools/import_hcr_sprites.py extracted_hcr mapping.json --assets source/assets
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path, help="directory created by atlas extractor")
    parser.add_argument("mapping", type=Path, help="JSON: destination asset -> extracted frame filename")
    parser.add_argument("--assets", type=Path, default=Path("assets"),
                        help="game assets directory (default: ./assets)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    manifest_path = args.frames / "manifest.json"
    if not manifest_path.is_file():
        parser.error(f"missing {manifest_path}; run extract_hcr_atlases.py first")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    available = {entry["file"]: entry for entry in manifest if entry.get("file")}
    mapping = json.loads(args.mapping.read_text(encoding="utf-8"))
    if not isinstance(mapping, dict) or not mapping:
        parser.error("mapping must be a non-empty JSON object")

    copied = 0
    failed = []
    for destination, source in mapping.items():
        src = args.frames / source
        if source not in available or not src.is_file():
            failed.append(f"{destination}: source frame not found: {source}")
            continue
        dst = args.assets / destination
        print(f"{'[DRY RUN] ' if args.dry_run else ''}{src} -> {dst}")
        if not args.dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        copied += 1

    print(f"Mapped {copied} of {len(mapping)} requested assets.")
    if failed:
        print("\n".join(failed), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
