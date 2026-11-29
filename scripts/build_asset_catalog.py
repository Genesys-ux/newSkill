"""
build_asset_catalog.py — Scan all .glb/.gltf assets in assets/, extract glTF 2.0
metadata (meshes, materials, rigs, animations, triangles, bounds), estimate realistic
`default_height_m`, assign `location_tags`, and generate assets/catalog.json.
"""

from __future__ import annotations

import json
import re
import struct
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
OUT_PATH = ASSETS_DIR / "catalog.json"

VARIANT_SUFFIX_RE = re.compile(r"^(.*?)-([A-Za-z0-9]{8,12})$")

# Real-world calibrated default heights (meters, matched to 1.74m human characters)
HEIGHT_RULES: list[tuple[str, float]] = [
    ("big building", 10.5),
    ("brown building", 8.6),
    ("building red corner", 8.4),
    ("building green", 8.2),
    ("building red", 8.0),
    ("pizza corner", 7.6),
    ("greenhouse", 3.4),
    ("pine", 6.8),
    ("twisted tree", 5.8),
    ("dead tree", 3.8),
    ("tree", 6.2),
    ("bus stop", 2.8),
    ("bus stop sign", 2.4),
    ("traffic light", 3.8),
    ("stop sign", 2.3),
    ("billboard", 3.4),
    ("bus", 3.1),
    ("van", 2.05),
    ("pickup truck", 1.85),
    ("suv", 1.78),
    ("police car", 1.55),
    ("sports car", 1.38),
    ("car", 1.55),
    ("motorcycle", 1.15),
    ("bicycle", 1.05),
    ("mailbox", 1.38),
    ("bench", 0.88),
    ("dumpster", 1.35),
    ("atm", 2.15),
    ("power box", 1.25),
    ("fire hydrant", 0.82),
    ("trash can", 0.92),
    ("trah bag", 0.58),
    ("cone", 0.72),
    ("box", 0.72),
    ("fence", 1.15),
    ("flower pot", 0.68),
    ("planter", 0.85),
    ("rock band poster", 1.15),
    ("washing line", 2.1),
    ("air conditioner", 0.65),
    ("fire exit", 2.3),
    ("roof exit", 2.2),
    ("manhole cover", 0.05),
    ("floor hole", 0.12),
    ("road bits", 0.12),
    ("debris papers", 0.06),
    ("yellow post-it", 0.18),
    ("stag", 1.55),
    ("deer", 1.35),
    ("horse", 1.75),
    ("bull", 1.62),
    ("cow", 1.55),
    ("alpaca", 1.48),
    ("donkey", 1.38),
    ("wolf", 0.85),
    ("husky", 0.72),
    ("fox", 0.56),
    ("shiba inu", 0.54),
    ("adventurer", 1.75),
    ("animated woman", 1.68),
    ("man", 1.76),
    ("bush with flowers", 0.92),
    ("bush", 0.95),
    ("plant big", 0.88),
    ("plant", 0.58),
    ("fern", 0.52),
    ("tall grass", 0.68),
    ("grass wispy", 0.34),
    ("grass", 0.24),
    ("clover", 0.14),
    ("flower group", 0.42),
    ("flower single", 0.32),
    ("flower petal", 0.04),
    ("mushroom", 0.24),
    ("rock medium", 1.15),
    ("rock path", 0.12),
    ("pebble", 0.14),
]

# Location suitability tags per asset base keyword
LOCATION_RULES: list[tuple[str, list[str]]] = [
    ("deer", ["nara"]),
    ("stag", ["nara"]),
    ("shiba inu", ["nara"]),
    ("fox", ["nara", "diomede"]),
    ("husky", ["diomede"]),
    ("wolf", ["diomede"]),
    ("pine", ["thimphu", "nara", "diomede"]),
    ("twisted tree", ["giethoorn", "nara"]),
    ("dead tree", ["coober_pedy"]),
    ("tree", ["nara", "giethoorn", "thimphu"]),
    ("bush with flowers", ["giethoorn", "nara"]),
    ("bush", ["giethoorn", "nara", "thimphu"]),
    ("flower group", ["giethoorn", "nara", "thimphu"]),
    ("flower single", ["giethoorn", "nara"]),
    ("flower petal", ["nara", "giethoorn"]),
    ("flower pot", ["thimphu", "giethoorn", "nara"]),
    ("planter", ["thimphu", "giethoorn"]),
    ("fern", ["nara", "giethoorn"]),
    ("tall grass", ["giethoorn", "nara", "coober_pedy"]),
    ("grass", ["giethoorn", "nara", "thimphu"]),
    ("clover", ["giethoorn", "nara"]),
    ("plant", ["giethoorn", "nara", "coober_pedy"]),
    ("mushroom", ["nara", "giethoorn"]),
    ("rock medium", ["diomede", "coober_pedy", "nara"]),
    ("rock path", ["nara", "giethoorn"]),
    ("pebble", ["diomede", "coober_pedy", "thimphu", "giethoorn", "nara"]),
    ("traffic light", ["thimphu"]),
    ("stop sign", ["thimphu", "coober_pedy"]),
    ("bus stop", ["thimphu"]),
    ("car", ["thimphu"]),
    ("suv", ["thimphu"]),
    ("pickup truck", ["thimphu", "coober_pedy"]),
    ("van", ["thimphu"]),
    ("bus", ["thimphu"]),
    ("motorcycle", ["thimphu"]),
    ("police car", ["thimphu"]),
    ("sports car", ["thimphu"]),
    ("building", ["thimphu"]),
    ("pizza corner", ["thimphu"]),
    ("greenhouse", ["giethoorn"]),
    ("mailbox", ["giethoorn"]),
    ("bicycle", ["giethoorn", "nara"]),
    ("bench", ["nara", "giethoorn", "thimphu"]),
    ("fence", ["giethoorn", "diomede", "coober_pedy"]),
    ("box", ["diomede", "coober_pedy", "giethoorn"]),
    ("power box", ["diomede", "coober_pedy", "thimphu"]),
    ("cone", ["diomede", "coober_pedy", "thimphu"]),
    ("billboard", ["coober_pedy", "thimphu"]),
    ("rock band poster", ["coober_pedy"]),
    ("dumpster", ["coober_pedy", "thimphu"]),
    ("trash can", ["thimphu", "nara"]),
    ("fire hydrant", ["thimphu"]),
    ("manhole cover", ["thimphu"]),
    ("floor hole", ["coober_pedy"]),
]


def estimate_default_height_m(base_name: str, bounds_m: dict | None) -> float:
    low = base_name.lower()
    for kw, h in HEIGHT_RULES:
        if kw in low:
            return h
    if bounds_m and bounds_m.get("y", 0) > 0.05:
        return round(min(12.0, max(0.15, float(bounds_m["y"]))), 2)
    return 1.2


def infer_location_tags(base_name: str, category: str) -> list[str]:
    low = base_name.lower()
    for kw, locs in LOCATION_RULES:
        if kw in low:
            return list(locs)
    if "forest" in category.lower():
        return ["nara", "giethoorn", "thimphu"]
    if "city" in category.lower():
        return ["thimphu"]
    return ["nara"]


def parse_glb_metadata(file_path: Path) -> dict | None:
    ext = file_path.suffix.lower()
    if ext == ".gltf":
        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
        except Exception as exc:
            return {"parse_error": str(exc)}
    elif ext == ".glb":
        try:
            with file_path.open("rb") as fh:
                header = fh.read(12)
                if len(header) < 12:
                    return {"parse_error": "Truncated GLB header"}
                magic, _version, _length = struct.unpack("<4sII", header)
                if magic != b"glTF":
                    return {"parse_error": f"Invalid magic {magic!r}"}
                chunk_hdr = fh.read(8)
                if len(chunk_hdr) < 8:
                    return {"parse_error": "Missing JSON chunk header"}
                chunk_len, chunk_type = struct.unpack("<II", chunk_hdr)
                if chunk_type != 0x4E4F534A:
                    return {"parse_error": f"Unexpected first chunk type {chunk_type:#x}"}
                data = json.loads(fh.read(chunk_len).decode("utf-8"))
        except Exception as exc:
            return {"parse_error": str(exc)}
    else:
        return None

    meshes = data.get("meshes", [])
    materials = data.get("materials", [])
    nodes = data.get("nodes", [])
    skins = data.get("skins", [])
    animations = data.get("animations", [])
    accessors = data.get("accessors", [])

    tri_count = 0
    min_v = [float("inf"), float("inf"), float("inf")]
    max_v = [float("-inf"), float("-inf"), float("-inf")]

    for mesh in meshes:
        for prim in mesh.get("primitives", []):
            mode = prim.get("mode", 4)
            idx_acc = prim.get("indices")
            pos_acc = prim.get("attributes", {}).get("POSITION")
            if idx_acc is not None and 0 <= idx_acc < len(accessors):
                cnt = accessors[idx_acc].get("count", 0)
                tri_count += (cnt // 3) if mode == 4 else (max(0, cnt - 2) if mode in (5, 6) else 0)
            elif pos_acc is not None and 0 <= pos_acc < len(accessors):
                cnt = accessors[pos_acc].get("count", 0)
                tri_count += (cnt // 3) if mode == 4 else 0

            if pos_acc is not None and 0 <= pos_acc < len(accessors):
                acc = accessors[pos_acc]
                amin, amax = acc.get("min"), acc.get("max")
                if amin and amax and len(amin) == 3 and len(amax) == 3:
                    for i in range(3):
                        min_v[i] = min(min_v[i], float(amin[i]))
                        max_v[i] = max(max_v[i], float(amax[i]))

    bounds_m = None
    if min_v[0] != float("inf"):
        bounds_m = {
            "x": round(max_v[0] - min_v[0], 4),
            "y": round(max_v[1] - min_v[1], 4),
            "z": round(max_v[2] - min_v[2], 4),
        }

    return {
        "gltf_version": data.get("asset", {}).get("version", "2.0"),
        "meshes": len(meshes),
        "materials": len(materials),
        "material_names": [m.get("name") or f"Material_{i}" for i, m in enumerate(materials)],
        "nodes": len(nodes),
        "has_rig": len(skins) > 0,
        "animation_count": len(animations),
        "animations": [a.get("name") or f"Anim_{i}" for i, a in enumerate(animations)],
        "triangle_count": int(tri_count),
        "bounds_local_m": bounds_m,
    }


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "asset"


def build_catalog() -> dict:
    if not ASSETS_DIR.exists():
        raise FileNotFoundError(f"Assets directory not found: {ASSETS_DIR}")

    assets = []
    by_key: dict[str, dict] = {}
    by_category: dict[str, list[str]] = defaultdict(list)
    by_location: dict[str, list[str]] = defaultdict(list)
    variants_grouped: dict[str, list[str]] = defaultdict(list)
    used_keys: set[str] = set()

    all_files = sorted(
        p for p in ASSETS_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in (".glb", ".gltf")
    )

    total_bytes = 0
    rigged_count = 0
    animated_count = 0

    for fp in all_files:
        rel_from_assets = fp.relative_to(ASSETS_DIR)
        category = rel_from_assets.parts[0] if len(rel_from_assets.parts) > 1 else "Uncategorized"
        rel_posix = fp.relative_to(ROOT).as_posix()
        stem = fp.stem
        ext = fp.suffix.lower()
        size_bytes = fp.stat().st_size
        total_bytes += size_bytes

        m = VARIANT_SUFFIX_RE.match(stem)
        if m:
            base_name = m.group(1).strip()
            variant_id = m.group(2)
        else:
            base_name = stem.strip()
            variant_id = "default"

        # Clean short human-readable key (e.g. "pine", "pine_2", "deer", "car", "car_2", "mailbox")
        base_slug = slugify(base_name)
        key = base_slug
        v_num = 2
        while key in used_keys:
            key = f"{base_slug}_{v_num}"
            v_num += 1
        used_keys.add(key)

        gltf_meta = parse_glb_metadata(fp)
        if gltf_meta:
            if gltf_meta.get("has_rig"):
                rigged_count += 1
            if gltf_meta.get("animation_count", 0) > 0:
                animated_count += 1

        default_h = estimate_default_height_m(base_name, gltf_meta.get("bounds_local_m") if gltf_meta else None)
        loc_tags = infer_location_tags(base_name, category)

        tag_tokens = set(re.findall(r"[a-z0-9]+", f"{category} {base_name}".lower()))
        tag_tokens.update(loc_tags)
        if gltf_meta:
            if gltf_meta.get("has_rig"):
                tag_tokens.add("rigged")
            if gltf_meta.get("animation_count", 0) > 0:
                tag_tokens.add("animated")

        entry = {
            "key": key,
            "base_name": base_name,
            "variant_id": variant_id,
            "category": category,
            "path": rel_posix,
            "filename": fp.name,
            "extension": ext,
            "default_height_m": default_h,
            "location_tags": loc_tags,
            "size_bytes": size_bytes,
            "size_kb": round(size_bytes / 1024.0, 2),
            "tags": sorted(tag_tokens),
            "gltf": gltf_meta,
        }

        assets.append(entry)
        by_key[key] = {
            "path": rel_posix,
            "category": category,
            "default_height_m": default_h,
            "location_tags": loc_tags,
            "has_rig": bool(gltf_meta and gltf_meta.get("has_rig")),
            "animations": gltf_meta.get("animations", []) if gltf_meta else [],
        }
        by_category[category].append(key)
        for lt in loc_tags:
            by_location[lt].append(key)
        variants_grouped[base_slug].append(key)

    catalog = {
        "schema_version": "2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "assets_root": "assets",
        "summary": {
            "total_assets": len(assets),
            "total_size_mb": round(total_bytes / (1024.0 * 1024.0), 2),
            "rigged_assets": rigged_count,
            "animated_assets": animated_count,
            "categories": {cat: len(keys) for cat, keys in sorted(by_category.items())},
            "unique_base_models": len(variants_grouped),
        },
        "by_key": by_key,
        "by_category": dict(sorted(by_category.items())),
        "by_location": dict(sorted(by_location.items())),
        "variants_grouped": dict(sorted(variants_grouped.items())),
        "assets": assets,
    }

    OUT_PATH.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    return catalog


if __name__ == "__main__":
    cat = build_catalog()
    s = cat["summary"]
    print(f"Updated {OUT_PATH}: {s['total_assets']} assets ({s['unique_base_models']} base models, {s['total_size_mb']} MB)")
    for loc, keys in cat["by_location"].items():
        print(f"  [{loc}]: {len(keys)} assets")
