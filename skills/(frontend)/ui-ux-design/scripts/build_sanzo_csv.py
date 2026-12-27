#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate data/sanzo-wada.csv from data/colors.json (Sanzo Wada's
A Dictionary of Color Combinations — 159 colors, 348 combinations).

Stdlib-only, deterministic output.
Usage: python3 scripts/build_sanzo_csv.py
"""

import colorsys
import csv
import json
from itertools import combinations
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
SOURCE_JSON = DATA_DIR / "colors.json"
OUTPUT_CSV = DATA_DIR / "sanzo-wada.csv"


def _srgb_channel_to_linear(c: float) -> float:
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _relative_luminance(rgb: list[int]) -> float:
    r, g, b = (_srgb_channel_to_linear(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_ratio(rgb1: list[int], rgb2: list[int]) -> float:
    l1 = _relative_luminance(rgb1)
    l2 = _relative_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _classify_color(rgb: list[int]) -> tuple[str, str, str]:
    """Return (hue_family, tone_tag, temperature) from RGB."""
    r, g, b = (v / 255.0 for v in rgb)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    hue_deg = h * 360.0

    # Tone tag
    if l >= 0.88:
        tone = "light"
    elif l <= 0.18:
        tone = "dark"
    elif s <= 0.16:
        tone = "neutral"
    elif l >= 0.70 and s <= 0.65:
        tone = "pastel"
    elif s <= 0.42:
        tone = "muted"
    elif l <= 0.35:
        tone = "deep"
    else:
        tone = "vivid"

    # Hue family & temperature
    if s <= 0.12 or l >= 0.96 or l <= 0.06:
        if l >= 0.96:
            return "white", tone, "neutral"
        if l <= 0.06:
            return "black", tone, "neutral"
        return "gray", tone, "neutral"

    if hue_deg < 15 or hue_deg >= 345:
        family = "pink" if l >= 0.62 else ("brown" if l <= 0.32 and s <= 0.65 else "red")
        temp = "warm"
    elif hue_deg < 42:
        family = "brown" if l <= 0.38 else "orange"
        temp = "warm"
    elif hue_deg < 66:
        family = "olive" if l <= 0.44 else "yellow"
        temp = "warm"
    elif hue_deg < 90:
        family = "olive" if s <= 0.55 or l <= 0.45 else "yellow-green"
        temp = "warm"
    elif hue_deg < 155:
        family = "green"
        temp = "cool"
    elif hue_deg < 195:
        family = "teal"
        temp = "cool"
    elif hue_deg < 232:
        family = "blue"
        temp = "cool"
    elif hue_deg < 262:
        family = "indigo"
        temp = "cool"
    elif hue_deg < 300:
        family = "violet"
        temp = "cool"
    else:
        family = "pink" if l >= 0.58 else "purple"
        temp = "warm" if hue_deg >= 325 else "cool"

    return family, tone, temp


def _best_wcag_pair(colors: list[dict]) -> str:
    best = None
    for a, b in combinations(colors, 2):
        ratio = _contrast_ratio(a["rgb_array"], b["rgb_array"])
        if best is None or ratio > best[0]:
            best = (ratio, a, b)
    if best is None:
        return "n/a"
    ratio, a, b = best
    if ratio >= 7.0:
        grade = "AAA"
    elif ratio >= 4.5:
        grade = "AA"
    elif ratio >= 3.0:
        grade = "AA-large"
    else:
        grade = "decorative-only (<3:1)"
    return f"{a['hex']} / {b['hex']} ({ratio:.1f}:1 {grade})"


def build() -> int:
    data = json.loads(SOURCE_JSON.read_text(encoding="utf-8"))
    colors = data["colors"]

    combos: dict[int, list[dict]] = {}
    for color in colors:
        for cid in color.get("combinations", []):
            combos.setdefault(int(cid), []).append(color)

    fieldnames = [
        "Combination ID",
        "Palette Size",
        "Color Names",
        "Hex Values",
        "Color Families",
        "Best WCAG Pair",
        "Usage Notes",
    ]

    rows = []
    for cid in sorted(combos):
        members = sorted(combos[cid], key=lambda c: c["index"])
        size = len(members)
        names = " + ".join(c["name"] for c in members)
        hexes = ", ".join(c["hex"] for c in members)

        families = []
        tones = []
        temps = {"warm": 0, "cool": 0, "neutral": 0}
        for c in members:
            fam, tone, temp = _classify_color(c["rgb_array"])
            if fam not in families:
                families.append(fam)
            if tone not in tones:
                tones.append(tone)
            temps[temp] += 1

        if temps["warm"] > temps["cool"] and temps["warm"] > 0:
            temp_label = "warm"
        elif temps["cool"] > temps["warm"] and temps["cool"] > 0:
            temp_label = "cool"
        else:
            temp_label = "balanced"

        family_str = ", ".join(families + tones + [temp_label])
        best_pair = _best_wcag_pair(members)

        rows.append({
            "Combination ID": f"SW-{cid:03d}",
            "Palette Size": f"{size}-color",
            "Color Names": names,
            "Hex Values": hexes,
            "Color Families": family_str,
            "Best WCAG Pair": best_pair,
            "Usage Notes": (
                f"Sanzo Wada {size}-color harmony (combo #{cid}). "
                "Use as brand/accent anchors on neutral UI surfaces; "
                "composite or adjust lightness to guarantee >= 4.5:1 text contrast."
            ),
        })

    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return len(rows)


if __name__ == "__main__":
    count = build()
    print(f"Generated {OUTPUT_CSV.name}: {count} Sanzo Wada combinations")
