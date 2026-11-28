"""
render_sprites_helper.py — External system-Python sprite batch renderer (uses resvg_py + Pillow).
Supports ALL 6 hero characters AND all uniform 2.5D Python NPC classes from npc_25d_factory.py!
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR_DIR = os.path.join(ROOT, "characters")
if CHAR_DIR not in sys.path:
    sys.path.insert(0, CHAR_DIR)

from raka_character import RakaCharacter
from nuka_character import NukaCharacter
from jack_character import JackCharacter
from tashi_character import TashiCharacter
from anouk_character import AnoukCharacter
from haruka_character import HarukaCharacter
from npc_25d_factory import NPC_CLASSES

CHAR_CLASSES = {
    "RakaCharacter": RakaCharacter,
    "NukaCharacter": NukaCharacter,
    "JackCharacter": JackCharacter,
    "TashiCharacter": TashiCharacter,
    "AnoukCharacter": AnoukCharacter,
    "HarukaCharacter": HarukaCharacter,
    **NPC_CLASSES,
}


def main():
    job_path = sys.argv[1]
    with open(job_path, "r", encoding="utf-8") as fh:
        job = json.load(fh)

    cls = CHAR_CLASSES[job["class_name"]]
    out_dir = job["out_dir"]
    os.makedirs(out_dir, exist_ok=True)
    char = cls(scale=float(job.get("scale", 2.0)), fps=int(job.get("fps", 30)))
    items = job["items"]
    workers = int(job.get("workers", 4))

    def _do_one(it):
        out_png = os.path.join(out_dir, f"frame_{it['frame']:04d}.png")
        kwargs = dict(it["kwargs"])
        char.save_frame(out_png, **kwargs)

    if workers > 1 and len(items) > 2:
        with ThreadPoolExecutor(max_workers=min(workers, len(items))) as pool:
            list(pool.map(_do_one, items))
    else:
        for it in items:
            _do_one(it)


if __name__ == "__main__":
    main()
