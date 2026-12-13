#!/usr/bin/env python3
"""
build_prompt.py — MotorBoy Generator V.3 ULTRA prompt builder.

MENUS LIVE HERE (single source of truth — SKILL.md points at --list).
The identity lock and negative prompt are frozen (V.3: ห้ามแก้).

Usage:
  build_prompt.py --list                          # show all menus + defaults
  build_prompt.py --list-defaults                 # show master defaults only
  build_prompt.py --order "ชุดไทยโบราณ ท่างัดยาง ถือเหล็กงัดยาง ฉากอู่ซ่อม"
  build_prompt.py --master 2                      # Master 2 fills spec defaults
  build_prompt.py ... [--checklist] [--prompt-only] [--out FILE] [--force] [--json]

Slot anchors in --order: ชุด… = OUTFIT, ท่า… = POSE, ถือ…/พร็อพ… = PROP,
ฉาก… = SCENE, master…/มาสเตอร์… = MASTER. Unprefixed words are matched
against menus only for categories still missing.

Exit codes: 0 = prompt built · 2 = unknown menu / missing slot / ambiguous
(never guess — the menus are printed) · 1 = I/O error.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

TOOL = "build_prompt.py"
VERSION = "3.1.0"
SCHEMA = "motorboy-ecu/prompt-builder/1"

# ---------------------------------------------------------------------------
# FROZEN blocks (V.3 ULTRA — do not edit without a version bump)
# ---------------------------------------------------------------------------
IDENTITY_BLOCK = """\
Use the exact same character, locked identity, do not change his face.
Thai male mascot MotorBoy, age 35-40, short spiky black hair, faded sides, \
neatly trimmed short beard and mustache, medium tan skin, confident slight smile, \
thick eyebrows, sharp eyes.
Signature item: Black watch on left wrist - MUST appear in every outfit.
Brand DNA: Black-Red-White color only. Must have "M MotorBoy" or "RCMB MotorBoy" \
logo at least 1 place.
Photorealistic AI mascot, sharp focus, 8k, ultra detailed."""

NEGATIVE_PROMPT = (
    "different face, changed face, no beard, clean shaven, long hair, smiling wide, "
    "different logo, wrong text, misspelled text, cartoon, anime, blurry, "
    "deformed hands, extra fingers, wrong colors"
)

CHECKLIST = [
    "หน้าเหมือน Master ไหม?",
    "หนวดเครายังอยู่ไหม?",
    "นาฬิกาดำข้อมือซ้ายอยู่ไหม?",
    "โลโก้ MotorBoy มีอย่างน้อย 1 จุดไหม?",
    "สีหลุดไปสีอื่นไหม? (ต้องดำ-แดง-ขาวเท่านั้น)",
    "มือเพี้ยน / นิ้วเกินไหม?",
    "ตัวหนังสือสะกดถูกไหม? (RCMB / MotorBoy / ECU REMAP)",
]

POSTER_TEXT = (
    "RCMB AI MASCOT + MotorBoy ECU REMAP + Read/Clear DTC, Remap/Tune ECU, "
    "Sensor Setup, Performance + Ride Better Live Smarter"
)

MASTER2_REQUIREMENTS = (
    'include neon sign "RCMB AI MASCOT", neon sign "MotorBoy ECU REMAP", '
    "purple-blue motorcycle in the background, black-red RCMB MotorBoy zip jacket "
    'with "RCMB MotorBoy" logo on left chest and gear-wrench emblem on right arm, '
    'holding a tablet displaying "MotorBoy ECU REMAP", thumbs-up pose'
)

# ---------------------------------------------------------------------------
# MENUS (authoritative)
# item = (number, thai_label, english_rendering, segment_keywords, bare_keywords)
# segment_keywords match text after a ชุด/ท่า/ถือ/ฉาก anchor;
# bare_keywords match only still-unprefixed words (avoids cross-category spills).
# ---------------------------------------------------------------------------
OUTFITS = [
    (1, "Racing Team — ชุดหลักพื้นขาว",
     "black-red MotorBoy Racing Team mechanic shirt and shorts",
     ["racing team", "เรซซิ่งทีม"], ["racing team"]),
    (2, "RCMB Jacket — ชุดแจ็คเก็ตโปสเตอร์ (Master 2)",
     "black-red RCMB MotorBoy zip jacket, RCMB MotorBoy logo on left chest, "
     "gear-wrench emblem on right arm",
     ["rcmb", "แจ็คเก็ต"], ["rcmb jacket", "แจ็คเก็ต"]),
    (3, "ช่างซ่อม — ชุดช่างดำ",
     "black mechanic workwear, repair-shop uniform",
     ["ช่างซ่อม", "ช่าง"], ["ช่างซ่อม"]),
    (4, "ทางการ — โปโลดำออกงาน",
     "black polo shirt, tidy formal look",
     ["ทางการ", "โปโล"], ["โปโล", "ทางการ"]),
    (5, "ชุดแข่ง — เรซซิ่งสูทเต็มตัว",
     "full black-red one-piece racing suit",
     ["ชุดแข่ง", "เรซซิ่งสูท", "racing suit"], ["เรซซิ่งสูท", "racing suit"]),
    (6, "ชุดไทยทำงาน — เสื้อไทยดำ-แดง",
     "Thai-style black work shirt with red trim",
     ["ชุดไทยทำงาน", "ไทยทำงาน"], ["ชุดไทยทำงาน"]),
    (7, "ชุดไทยโบราณ — เสื้อไทยดำลายทอง + โจงกระเบน + สไบแดง",
     "Thai traditional outfit: black shirt with gold pattern, chong kraben, red sabai",
     ["ไทยโบราณ", "ลายทอง"], ["ชุดไทยโบราณ", "ไทยโบราณ"]),
    (8, "ชุด Kimono — กิโมโนดำลายคลื่นแดง-ขาว + โอบิแดง",
     "black kimono with red-white wave pattern and red obi belt",
     ["kimono", "กิโมโน"], ["kimono", "กิโมโน"]),
]

POSES = [
    (1, "กอดอก", "arms crossed",
     ["กอดอก"], ["กอดอก"]),
    (2, "ชูนิ้วโป้ง", "thumbs-up",
     ["ชูนิ้ว", "โป้ง"], ["ชูนิ้ว"]),
    (3, "นั่งยองงัดยาง", "squatting low, prying a tire off the rim with a tire iron",
     ["งัดยาง", "นั่งยอง"], ["นั่งยอง"]),
    (4, "นั่งคร่อมรถ", "sitting astride a motorcycle",
     ["คร่อม"], ["คร่อมรถ"]),
    (5, "ยืนชี้รถ", "standing and pointing at the motorcycle",
     ["ชี้รถ"], ["ชี้รถ"]),
    (6, "ถือแท็บเล็ตจูนรถ", "holding a tablet and tuning the ECU",
     ["แท็บเล็ต", "จูน"], ["จูนรถ"]),
]

PROPS = [
    (1, "เหล็กงัดยาง", "tire iron / tire lever",
     ["เหล็กงัดยาง"], ["เหล็กงัดยาง"]),
    (2, "แท็บเล็ต ECU REMAP", 'tablet displaying "MotorBoy ECU REMAP"',
     ["แท็บเล็ต"], ["แท็บเล็ต"]),
    (3, "ประแจ", "wrench",
     ["ประแจ"], ["ประแจ"]),
    (4, "หมวกกันน็อค", "helmet",
     ["หมวกกันน็อค", "หมวก"], ["หมวกกันน็อค"]),
    (5, "ยางรถ", "tire",
     ["ยางรถ"], ["ยางรถ"]),
]

SCENES = [
    (1, "อู่ซ่อม MotorBoy Racing Team",
     "MotorBoy Racing Team repair garage with red tool cabinets and hanging tools",
     ["อู่ซ่อม", "racing team"], ["อู่ซ่อม"]),
    (2, "พื้นขาวสตูดิโอ",
     "plain white studio background",
     ["พื้นขาว", "สตูดิโอ", "studio"], ["พื้นขาว"]),
    (3, "หน้าร้านกลางคืน",
     "storefront at night with neon lights",
     ["หน้าร้าน", "กลางคืน"], ["หน้าร้าน"]),
    (4, "โปสเตอร์ ECU",
     "ECU remap poster backdrop with neon signage",
     ["โปสเตอร์"], ["โปสเตอร์"]),
]

MASTERS = {
    "1": {
        "label": "ตัวพื้นขาว (เปลี่ยนชุด/เปลี่ยนฉากอิสระ)",
        "defaults": {},  # Master 1 requires explicit slots — no guessing
    },
    "2": {
        "label": "ตัว RCMB Poster (ทำโปสเตอร์ขายงาน)",
        "defaults": {"outfit": 2, "pose": 2, "prop": 2, "scene": 4, "text": "poster"},
    },
}

ANCHORS = {
    "outfit": ("ชุด",),
    "pose": ("ท่า",),
    "prop": ("ถือ", "พร็อพ"),
    "scene": ("ฉาก",),
    "master": ("master", "มาสเตอร์"),
}


def _find_item(menu, seg_text: str, use_bare: bool) -> list:
    """Return menu items matching seg_text (list may be empty/ambiguous)."""
    text = seg_text.lower().strip()
    hits = []
    for item in menu:
        kws = item[4] if use_bare else item[3]
        if any(kw.lower() in text for kw in kws):
            hits.append(item)
    return hits


def parse_order(order: str, problems: list[str]) -> dict:
    """Slot-anchored parsing of a short Thai order. Never guesses."""
    slots: dict[str, object] = {}
    tokens = order.split()
    claimed = [False] * len(tokens)
    cat_of = {"outfit": OUTFITS, "pose": POSES, "prop": PROPS, "scene": SCENES}

    def next_anchor(i: int) -> bool:
        t = tokens[i].lower()
        return any(t.startswith(p) for prefs in ANCHORS.values() for p in prefs)

    for i, tok in enumerate(tokens):
        if claimed[i]:
            continue
        low = tok.lower()
        cat = None
        for c, prefs in ANCHORS.items():
            if any(low.startswith(p) for p in prefs):
                cat = c
                break
        if cat is None:
            continue
        # segment = this token (+ following tokens) until the next anchor
        seg_parts = [tok]
        claimed[i] = True
        j = i + 1
        while j < len(tokens) and not claimed[j] and not next_anchor(j):
            seg_parts.append(tokens[j])
            claimed[j] = True
            j += 1
        seg_text = " ".join(seg_parts)
        if cat == "master":
            digit = "".join(ch for ch in seg_text if ch.isdigit())
            if digit in MASTERS:
                slots["master"] = digit
            else:
                problems.append(f"master ไม่รู้จัก: {seg_text!r} (มีแค่ 1 กับ 2)")
            continue
        menu = cat_of[cat]
        if cat in slots:
            problems.append(f"{cat} ระบุซ้ำในคำสั่งเดียว ({seg_text!r}) — เลือกอันเดียว")
            continue
        hits = _find_item(menu, seg_text, use_bare=False)
        if len(hits) == 1:
            slots[cat] = hits[0][0]
        elif len(hits) > 1:
            problems.append(
                f"{cat} กำกวมใน {seg_text!r}: " + ", ".join(h[1] for h in hits)
            )
        else:
            problems.append(f"{cat} ไม่รู้จัก: {seg_text!r} — ดูเมนูด้วย --list")

    # Bare pass: fill still-missing categories from unclaimed words only.
    free_text = " ".join(t for i, t in enumerate(tokens) if not claimed[i])
    if free_text:
        for cat, menu in cat_of.items():
            if cat in slots:
                continue
            hits = _find_item(menu, free_text, use_bare=True)
            if len(hits) == 1:
                slots[cat] = hits[0][0]
            elif len(hits) > 1:
                problems.append(
                    f"{cat} กำกวมจากคำอิสระ: " + ", ".join(h[1] for h in hits)
                )
    return slots


def resolve(master: str, slots: dict, problems: list[str]) -> dict:
    """Fill Master-2 spec defaults, then require every slot."""
    if "master" in slots:
        master = slots["master"]
    for key, val in MASTERS[master]["defaults"].items():
        slots.setdefault(key, val)
    slots["master"] = master
    slots.setdefault("text", "poster" if master == "2" else "none")

    required = ("outfit", "pose", "prop", "scene")
    missing = [k for k in required if k not in slots]
    if missing:
        problems.append(
            "ช่องหาย (ไม่เดา — ระบุให้ครบ): " + ", ".join(missing)
            + " | ตัวอย่างสั้น: --order \"ชุดไทยโบราณ ท่างัดยาง ถือเหล็กงัดยาง ฉากอู่ซ่อม\""
        )
    return slots


def render(slots: dict) -> dict:
    def pick(menu, n):
        return next(m for m in menu if m[0] == n)

    outfit = pick(OUTFITS, slots["outfit"])
    pose = pick(POSES, slots["pose"])
    prop = pick(PROPS, slots["prop"])
    scene = pick(SCENES, slots["scene"])
    text = slots["text"]
    if text == "poster":
        text_value = POSTER_TEXT
    elif text == "none":
        text_value = "none"
    else:
        text_value = text  # custom literal, user-authored

    lines = [
        IDENTITY_BLOCK,
        f"MASTER: {slots['master']} — {MASTERS[slots['master']]['label']}",
        f"OUTFIT: {outfit[0]} — {outfit[1]} | {outfit[2]}",
        f"POSE: {pose[0]} — {pose[1]} | {pose[2]}",
        f"PROP: {prop[0]} — {prop[1]} | {prop[2]}",
        f"BACKGROUND: {scene[0]} — {scene[1]} | {scene[2]}",
        f"TEXT OVERLAY: {text_value}",
    ]
    if slots["master"] == "2":
        lines.append(f"SCENE REQUIREMENTS (Master 2): {MASTER2_REQUIREMENTS}")
    return {
        "schema": SCHEMA,
        "tool": TOOL,
        "tool_version": VERSION,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "slots": {k: (v if not isinstance(v, int) or k in ("outfit", "pose", "prop", "scene") else v)
                  for k, v in slots.items()},
        "prompt": "\n".join(lines),
        "negative_prompt": NEGATIVE_PROMPT,
        "checklist": CHECKLIST,
    }


def print_menus() -> None:
    print(f"{TOOL} v{VERSION} — เมนู V.3 ULTRA (authoritative)")
    for title, menu in (("OUTFIT (8)", OUTFITS), ("POSE (6)", POSES),
                        ("PROP (5)", PROPS), ("SCENE (4)", SCENES)):
        print(f"\n{title}:")
        for n, th, en, _, _ in menu:
            print(f"  {n}. {th}")
    print("\nMASTER:")
    for k, v in MASTERS.items():
        print(f"  {k}. {v['label']}")
    print("\nTEXT: none (default) | poster (preset RCMB) | <custom literal>")
    print("\nตัวอย่าง: --order \"ชุดไทยโบราณ ท่างัดยาง ถือเหล็กงัดยาง ฉากอู่ซ่อม\"")


def print_defaults() -> None:
    print(f"{TOOL} v{VERSION} — master defaults")
    for k, v in MASTERS.items():
        if v["defaults"]:
            print(f"Master {k}: " + ", ".join(f"{a}={b}" for a, b in v["defaults"].items()))
        else:
            print(f"Master {k}: (ไม่มีค่าเริ่มต้น — ต้องระบุครบทุกช่อง)")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="MotorBoy Generator V.3 ULTRA prompt builder")
    p.add_argument("--list", action="store_true", help="show all menus")
    p.add_argument("--list-defaults", action="store_true", help="show master defaults")
    p.add_argument("--order", default=None, help="short Thai order to translate")
    p.add_argument("--master", choices=("1", "2"), default=None)
    p.add_argument("--outfit", type=int, default=None)
    p.add_argument("--pose", type=int, default=None)
    p.add_argument("--prop", type=int, default=None)
    p.add_argument("--scene", type=int, default=None)
    p.add_argument("--text", default=None, help="none | poster | custom literal")
    p.add_argument("--checklist", action="store_true", help="append the7-point checklist")
    p.add_argument("--prompt-only", action="store_true",
                   help="single block for the image API (prompt + negative)")
    p.add_argument("--out", type=Path, default=None, help="write result to this NEW file")
    p.add_argument("--force", action="store_true", help="allow overwriting an existing --out file")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    args = p.parse_args(argv)

    if args.list:
        print_menus()
        return 0
    if args.list_defaults:
        print_defaults()
        return 0
    if args.order is None and args.master is None and args.outfit is None:
        p.print_help()
        print("\n menus: --list")
        return 2

    problems: list[str] = []
    slots: dict = {}
    if args.order:
        slots.update(parse_order(args.order, problems))
    # Explicit flags override order-derived slots (and are validated).
    for cat, val, menu in (("master", args.master, None),
                           ("outfit", args.outfit, OUTFITS),
                           ("pose", args.pose, POSES),
                           ("prop", args.prop, PROPS),
                           ("scene", args.scene, SCENES)):
        if val is None:
            continue
        if menu is not None:
            if not any(m[0] == val for m in menu):
                problems.append(f"{cat} #{val} ไม่มีในเมนู (ดู --list)")
            else:
                slots[cat] = val
        else:
            slots["master"] = val
    if args.text is not None:
        slots["text"] = args.text

    if problems:
        print(f"REFUSED ({len(problems)}):", file=sys.stderr)
        for pr in problems:
            print(f"  ✗ {pr}", file=sys.stderr)
        print("  (เมนูสด: build_prompt.py --list — ห้ามเดา)", file=sys.stderr)
        return 2

    slots = resolve(slots.get("master", "1"), slots, problems)
    if problems:
        print(f"REFUSED ({len(problems)}):", file=sys.stderr)
        for pr in problems:
            print(f"  ✗ {pr}", file=sys.stderr)
        return 2

    result = render(slots)

    if args.prompt_only:
        output = result["prompt"] + "\nNegative prompt: " + result["negative_prompt"]
        payload = output
    elif args.json:
        payload = json.dumps(result, ensure_ascii=False, indent=2)
    else:
        parts = [
            "=== MotorBoy Generator V.3 ULTRA — PROMPT ===",
            result["prompt"],
            "",
            "=== NEGATIVE PROMPT ===",
            result["negative_prompt"],
        ]
        if args.checklist:
            parts += ["", "=== ULTRATHINK CHECKLIST (ก่อนส่งงาน) ==="]
            parts += [f"[ ] {c}" for c in result["checklist"]]
        payload = "\n".join(parts) + "\n"

    if args.out is not None:
        if args.out.exists() and not args.force:
            print(f"error: exists: {args.out} (use --force)", file=sys.stderr)
            return 2
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8")
        print(f"written: {args.out}")
    else:
        print(payload, end="" if payload.endswith("\n") else "\n")
    return 0


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    sys.exit(main())
