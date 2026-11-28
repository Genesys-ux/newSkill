"""
npc_25d_factory.py — Uniform 2.5D Python Free-Rig NPC Cast (Same Engine as Main Characters!)
Every single NPC across all 5 locations uses BaseCharacter25D (exact same bean-head proportions,
variable-width ink outlines, automatic eye blinks, IK limbs, and walk/idle animations) with
localized clothing, hair, palette variations, and staggered time offsets.
"""

from __future__ import annotations
from typing import Any, Dict

from character_engine_25d import BaseCharacter25D


def _make_npc_config(
    name: str,
    skin: str,
    hair: str,
    back_hair: str,
    outfit: str,
    robe: str,
    inner: str,
    sash: str,
    trim: str,
    limb: str,
    hat: str = "none",
    hat_p: str = "#2A3446",
    hat_a: str = "#F0E4CE",
    cape: str = "none",
    cape_c: str = "#C85A3A",
    belt: str = "buckle",
    head_shape: str = "chubby_oval",
    eyes: str = "honey_oval",
    mouth: str = "smirk",
    blush: bool = False,
    beard: str = "none",
) -> Dict[str, Any]:
    return {
        "name": name,
        "headShape": head_shape,
        "ears": hat != "hood",
        "earPencil": False,
        "skinColor": skin,
        "blushColor": "#DF9A8C",
        "irisColor": "#2C201C",
        "eyes": eyes,
        "eyebrows": "happy",
        "nose": "upturned_tiny",
        "mouth": mouth,
        "beard": beard,
        "faceAccessory": "none",
        "sweatDrop": False,
        "blush": blush,
        "angerVein": False,
        "eyeGazeX": 0.0,
        "eyeGazeY": 0.0,
        "hat": hat,
        "hatPrimary": hat_p,
        "hatAccent": hat_a,
        "hatTilt": 0,
        "hatLiftY": 0,
        "loupeOpen": True,
        "backHair": back_hair,
        "hairColor": hair,
        "outfit": outfit,
        "robeColor": robe,
        "innerColor": inner,
        "sashColor": sash,
        "trimColor": trim,
        "beltStyle": belt,
        "cape": cape,
        "capeColor": cape_c,
        "emblem": "none",
        "pose": "ready",
        "prop": "none",
        "limbColor": limb,
        "groundShadow": True,
        "outlineShadow": 1.30,
        "outlineLit": 0.95,
        "rimIntensity": 0.40,
        "shadowDepth": 1.45,
        "customLayers": [],
    }


# ----------------------------------------------------------------------------
# 1. DIOMEDE (ALASKA) — Inupiat Parka Villagers
# ----------------------------------------------------------------------------

class NPC_Diomede_1(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Inupiat Villager A", "#E8BA94", "#1B171D", "short", "hoodie",
        "#2A507A", "#D4E4F2", "#5A3824", "#EFE4CE", "#3A271E",
        hat="hood", hat_p="#2A507A", hat_a="#EFE4CE", head_shape="wide", blush=True,
    )
    DEFAULT_TIME_OFFSET = 1.17


class NPC_Diomede_2(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Inupiat Villager B", "#E5B48C", "#241D22", "short", "hoodie",
        "#8F3A32", "#F0E2CC", "#3A2B24", "#F2E6D2", "#2D2426",
        hat="hood", hat_p="#8F3A32", hat_a="#F2E6D2", head_shape="round", blush=True,
    )
    DEFAULT_TIME_OFFSET = 2.83


# ----------------------------------------------------------------------------
# 2. COOBER PEDY (AUSTRALIA) — Dugout Cafe Patrons
# ----------------------------------------------------------------------------

class NPC_Coober_1(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Outback Patron A", "#E2AC82", "#5A3B24", "side_part", "plaid_suspenders",
        "#3A6E7A", "#E6D8C0", "#4A2F1C", "#D9A441", "#2B3240",
        hat="cowboy", hat_p="#7A5638", hat_a="#3C281A", head_shape="pear", beard="handlebar",
    )
    DEFAULT_TIME_OFFSET = 0.64


class NPC_Coober_2(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Outback Patron B", "#F0C4A0", "#8A4F2B", "side_part", "safari_explorer",
        "#B05238", "#F4E8D4", "#3E2E26", "#E8C068", "#353B48",
        hat="none", cape="scarf", cape_c="#D49A42", head_shape="chubby_oval", eyes="happy",
    )
    DEFAULT_TIME_OFFSET = 4.29


# ----------------------------------------------------------------------------
# 3. THIMPHU (BHUTAN) — Traditional Gho & Kira Locals
# ----------------------------------------------------------------------------

class NPC_Bhutan_Gho1(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Bhutanese Gho Man", "#EAB992", "#1B171E", "short", "hanbok_kimono",
        "#8F2B28", "#F7F2E8", "#E8B43C", "#F0C44C", "#24222A",
        belt="buckle", head_shape="tall", eyes="happy",
    )
    DEFAULT_TIME_OFFSET = 1.91


class NPC_Bhutan_Kira1(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Bhutanese Kira Woman", "#F0C29E", "#1A161D", "side_part", "hanbok_kimono",
        "#2A6E8C", "#D94436", "#F2C64C", "#E8B43C", "#243044",
        belt="bow", head_shape="round", blush=True, eyes="happy",
    )
    DEFAULT_TIME_OFFSET = 3.47


class NPC_Bhutan_Gho2(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Bhutanese Gho Elder", "#E6B48C", "#423D44", "short", "hanbok_kimono",
        "#386A4E", "#F5EEE2", "#D9A032", "#E8C058", "#262830",
        belt="buckle", head_shape="wide",
    )
    DEFAULT_TIME_OFFSET = 5.12


# ----------------------------------------------------------------------------
# 4. GIETHOORN (NETHERLANDS) — Canal Villagers & Bridge Walker
# ----------------------------------------------------------------------------

class NPC_Dutch_1(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Dutch Bridge Walker", "#FBE4D2", "#C98A42", "side_part", "safari_explorer",
        "#2E6A8E", "#F4ECE0", "#382E28", "#E8BA42", "#283448",
        cape="scarf", cape_c="#E6A832", head_shape="tall", eyes="happy",
    )
    DEFAULT_TIME_OFFSET = 2.05


class NPC_Dutch_2(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Dutch Gardener", "#F8DDD0", "#6B4228", "short", "plaid_suspenders",
        "#C85236", "#F4EBD8", "#2F4E3C", "#E8C670", "#2A3954",
        hat="none", head_shape="round", blush=True, eyes="happy",
    )
    DEFAULT_TIME_OFFSET = 4.71


# ----------------------------------------------------------------------------
# 5. NARA (JAPAN) — Autumn Park Visitors
# ----------------------------------------------------------------------------

class NPC_Nara_1(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Nara Visitor A", "#F6DEC8", "#1E1922", "side_part", "safari_explorer",
        "#C85242", "#F7EFE4", "#322A34", "#F2C45A", "#2B3242",
        cape="scarf", cape_c="#F2E2C6", head_shape="round", blush=True, eyes="happy",
    )
    DEFAULT_TIME_OFFSET = 0.92


class NPC_Nara_2(BaseCharacter25D):
    DEFAULT_CONFIG = _make_npc_config(
        "Nara Visitor B", "#F2D4BA", "#2A2226", "short", "hoodie",
        "#3A6C8E", "#EFE8DC", "#3A3236", "#E8B84A", "#2C303C",
        cape="backpack", cape_c="#6E4A32", head_shape="chubby_oval",
    )
    DEFAULT_TIME_OFFSET = 3.88


NPC_CLASSES = {
    "NPC_Diomede_1": NPC_Diomede_1,
    "NPC_Diomede_2": NPC_Diomede_2,
    "NPC_Coober_1": NPC_Coober_1,
    "NPC_Coober_2": NPC_Coober_2,
    "NPC_Bhutan_Gho1": NPC_Bhutan_Gho1,
    "NPC_Bhutan_Kira1": NPC_Bhutan_Kira1,
    "NPC_Bhutan_Gho2": NPC_Bhutan_Gho2,
    "NPC_Dutch_1": NPC_Dutch_1,
    "NPC_Dutch_2": NPC_Dutch_2,
    "NPC_Nara_1": NPC_Nara_1,
    "NPC_Nara_2": NPC_Nara_2,
}
