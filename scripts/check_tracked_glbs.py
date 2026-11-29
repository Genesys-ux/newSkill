"""
check_tracked_glbs.py — Verify every asset key referenced in a scene file maps to a GLB
that is TRACKED in Git (untracked GLBs break GitHub Actions with FileNotFoundError).

Usage:  python scripts/check_tracked_glbs.py blender_project/scene_05_nara.py
Prints only missing keys + a one-line result. Exit 1 if any are missing.
"""
import json
import re
import subprocess
import sys


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    tracked = set(subprocess.check_output(["git", "ls-files", "assets/"]).decode("utf-8").splitlines())
    by_key = json.load(open("assets/catalog.json", encoding="utf-8")).get("by_key", {})
    rc = 0
    for scene_path in sys.argv[1:]:
        src = open(scene_path, encoding="utf-8").read()
        keys = sorted({k for k in re.findall(r"[\"']([a-z0-9_]+)[\"']", src) if k in by_key})
        missing = []
        for k in keys:
            rel = (by_key[k].get("rel_path") or by_key[k].get("path", "")).replace("\\", "/")
            full = rel if rel.startswith("assets/") else "assets/" + rel
            if full not in tracked:
                missing.append(f"{k} -> {full}")
        for m in missing:
            print("  UNTRACKED:", m)
        print(f"{scene_path}: {len(keys)} keys, {len(missing)} untracked -> {'OK' if not missing else 'FAIL'}")
        rc |= 1 if missing else 0
    return rc


if __name__ == "__main__":
    sys.exit(main())
