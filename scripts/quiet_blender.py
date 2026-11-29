"""
quiet_blender.py — Run Blender headless with ALL output redirected to a log file,
printing only a compact summary (token-saving wrapper for agent sessions).

Usage (from repo root, system Python):
    python scripts/quiet_blender.py --log build/logs/clip_nara.log -- \
        --python scripts/check_clipping.py -- --scene scene_05_nara --step 2 \
        --label AFTER --out-json build/logs/nara_after.json

Everything after the first `--` is passed to Blender (after `-b --python-exit-code 1`).
Output:
  - exit code + log path
  - on failure: the last Traceback / Error block (max ~25 lines)
  - if `--out-json <path>` is among Blender args and the file exists: a compact
    PASS/FAIL digest of the clipping report (instead of the full JSON)
  - any line starting with "SUMMARY:" or containing "_OK" printed by the script
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

BLENDER_DEFAULT = r"C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"


def _digest_clipping(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as fh:
        rep = json.load(fh)
    out = [f"[{rep.get('label')}] {rep.get('scene')} frames={rep.get('frame_range')} step={rep.get('step')}"]
    fails = 0

    a = rep.get("A_bvh_overlaps", {}) or {}
    out.append(f"A overlaps: {len(a)}")
    for k, v in a.items():
        out.append(f"   FAIL {k}: {v.get('count')}f ({v.get('first')}..{v.get('last')})")
        fails += 1

    for k, v in (rep.get("B_ground_contact", {}) or {}).items():
        st = v.get("status")
        val = v.get("worst_dz_m", v.get("min_draft_m"))
        line = f"B {k}: {st} ({val})"
        if st != "PASS":
            fails += 1
            line = "   FAIL " + line
        out.append(line)

    c = rep.get("C_char_prop_clearance", {}) or {}
    bad_c = {k: v for k, v in c.items() if isinstance(v, dict) and v.get("status") not in (None, "PASS")}
    out.append(f"C clearance issues: {len(bad_c)}")
    fails += len(bad_c)

    d = rep.get("D_camera_near_clip", {}) or {}
    out.append(f"D near-clip intrusions: {d.get('intrusion_count')} (clip_start_ok={d.get('clip_start_ok')})")
    if d.get("intrusion_count"):
        fails += 1

    e = rep.get("E_moving_props", {}) or {}
    for k, v in e.items():
        if k.startswith("_"):
            if isinstance(v, dict):
                lists = {kk: vv for kk, vv in v.items() if isinstance(vv, list) and vv}
                if lists:
                    fails += 1
                    out.append(f"   FAIL E {k}: {lists}")
                else:
                    out.append(f"E {k}: {json.dumps(v, separators=(',', ':'))}")
            else:
                out.append(f"E {k}: {v}")
        else:
            fails += 1
            out.append(f"   FAIL E {k}: {v.get('count')}f ({v.get('first')}..{v.get('last')})")

    out.append(f"RESULT: {'100% PASS' if fails == 0 else f'{fails} FAIL item(s)'}")
    return out


def main() -> int:
    argv = sys.argv[1:]
    if "--" not in argv:
        print(__doc__)
        return 2
    sep = argv.index("--")
    own, bargs = argv[:sep], argv[sep + 1:]
    log = "build/logs/blender_quiet.log"
    blender = os.environ.get("BLENDER_EXE", BLENDER_DEFAULT)
    i = 0
    while i < len(own):
        if own[i] == "--log":
            log = own[i + 1]; i += 2
        elif own[i] == "--blender":
            blender = own[i + 1]; i += 2
        else:
            i += 1
    os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)

    cmd = [blender, "-b", "--python-exit-code", "1", *bargs]
    with open(log, "w", encoding="utf-8", errors="replace") as fh:
        rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT)

    print(f"exit={rc} log={log}")
    with open(log, "r", encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()

    for ln in lines:
        if ln.startswith("SUMMARY:") or "_OK" in ln:
            print(ln[:300])

    if rc != 0:
        start = max((k for k, ln in enumerate(lines) if ln.startswith("Traceback") or ln.startswith("Error")), default=max(0, len(lines) - 25))
        for ln in lines[start:start + 25]:
            print(ln[:300])

    if "--out-json" in bargs:
        jp = bargs[bargs.index("--out-json") + 1]
        if os.path.exists(jp):
            try:
                for ln in _digest_clipping(jp):
                    print(ln)
            except Exception as exc:  # noqa: BLE001
                print(f"(digest failed: {exc}) json={jp}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
