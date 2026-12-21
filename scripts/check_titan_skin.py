#!/usr/bin/env python3
"""Static contract checks for the MediaPortal Titan skin.

Checks:
- all XML files parse
- <import> and <include> targets exist
- literal texture/mask references exist under Media/ (case-insensitive)
- referenced fonts are defined in fonts.xml
- duplicate top-level window IDs are limited to the documented variants

Exit code 0 on success, 1 on errors.
"""
from __future__ import annotations

import os
import re
import sys
import xml.etree.ElementTree as ET

DEFAULT_SKIN = "mediaportal/MediaPortal.Base/skin/Titan"
ALLOWED_DUPLICATE_WINDOW_IDS = {"35", "510", "3005"}
TEXTURE_TAGS = {
    "texture", "textureFocus", "textureNoFocus", "textureCheckmark",
    "textureCheckmarkNoFocus",
}
FONT_TAGS = {"font", "font2", "labelFont", "fontFocus"}


def resolve_existing(base_dirs: list[str], name: str, index: set[str]) -> bool:
    rel = os.path.normpath(name.replace("\\", "/")).lower()
    if rel.startswith("../") or rel.startswith("/"):
        return False
    return os.path.basename(rel) in index if len(base_dirs) == 0 else (
        os.path.exists(os.path.join(base_dirs[0], rel))
        or rel in index
    )


def main() -> int:
    skin = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SKIN
    errors: list[str] = []
    warnings: list[str] = []

    if not os.path.isdir(skin):
        print(f"skin directory not found: {skin}")
        return 1

    media_dir = os.path.join(skin, "Media")
    media_index: set[str] = set()
    media_rel_index: set[str] = set()
    for root, _, files in os.walk(media_dir):
        for f in files:
            media_index.add(f.lower())
            media_rel_index.add(
                os.path.relpath(os.path.join(root, f), media_dir).replace("\\", "/").lower()
            )

    fonts: set[str] = set()
    fonts_path = os.path.join(skin, "fonts.xml")
    if not os.path.exists(fonts_path):
        errors.append("fonts.xml missing")
    else:
        root = ET.parse(fonts_path).getroot()
        for f in root.findall("font"):
            n = (f.findtext("name") or "").strip()
            if n:
                fonts.add(n.lower())

    xml_files: list[str] = []
    for root, _, files in os.walk(skin):
        for f in files:
            if f.lower().endswith(".xml"):
                xml_files.append(os.path.join(root, f))

    window_ids: dict[str, list[str]] = {}
    for path in sorted(xml_files):
        rel = os.path.relpath(path, skin).replace("\\", "/")
        try:
            root = ET.parse(path).getroot()
        except Exception as exc:  # noqa: BLE001
            errors.append(f"XML parse error: {rel}: {exc}")
            continue

        if os.path.dirname(rel) == "" and root.tag.lower() == "window":
            wid = (root.findtext("id") or "").strip()
            if wid:
                window_ids.setdefault(wid, []).append(rel)

        for elem in root.iter():
            tag = elem.tag.split("}")[-1]
            text = (elem.text or "").strip()
            if tag == "import" or tag == "include":
                name = text.replace("\\", "/")
                if not name:
                    continue
                candidates = [
                    os.path.join(os.path.dirname(path), name),
                    os.path.join(skin, name),
                ]
                if not any(os.path.exists(c) for c in candidates):
                    errors.append(f"missing {tag}: {name} (in {rel})")
            elif tag in TEXTURE_TAGS:
                val = text.replace("\\", "/")
                if not val or val == "-" or any(ch in val for ch in "#$%{}") or val.startswith(("http:", "https:")):
                    continue
                check_name = val.lower()
                if check_name not in media_rel_index and os.path.basename(check_name) not in media_index:
                    errors.append(f"missing texture: {val} (in {rel})")
            elif tag in FONT_TAGS:
                val = text.strip()
                if not val or val == "-" or "#" in val:
                    continue
                if val.lower() not in fonts:
                    errors.append(f"undefined font: {val} (in {rel})")
            if elem.attrib.get("mask"):
                val = (elem.attrib.get("mask") or "").strip()
                if val and val != "-":
                    check_name = val.replace("\\", "/").lower()
                    if check_name not in media_rel_index and os.path.basename(check_name) not in media_index:
                        errors.append(f"missing mask texture: {val} (in {rel})")

    for wid, files in sorted(window_ids.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 0):
        if len(files) > 1:
            msg = f"duplicate window id {wid}: {', '.join(files)}"
            if wid in ALLOWED_DUPLICATE_WINDOW_IDS:
                warnings.append(msg)
            else:
                errors.append(msg)

    print(f"skin: {skin}")
    print(f"xml files: {len(xml_files)}; fonts: {len(fonts)}; media files: {len(media_index)}")
    print(f"allowed duplicate window ids: {len(ALLOWED_DUPLICATE_WINDOW_IDS)}")
    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    print(f"result: {'FAIL' if errors else 'PASS'} ({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
