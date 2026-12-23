"""Measure every filament from every `filaments_raw_*.json` and build filaments.json.

Reads all raw shop fetches in `filaments/data/filaments_raw*.json`, measures each
image with `color_tools.filament_rgb()` **unless the raw record already has rgb/hex**,
deduplicates by (url, slug) and writes a single `filaments/data/filaments.json`.

Finishes banned in `shops/_defaults.yaml` (`exclude_finishes`: transparent, natural,
silk) are dropped here too — fetch_all.py already skips them, this also covers any
hand-made raw file.

Manual colors from `filaments/color_overrides.json` ({slug: {hex, note, lift?}}) win over
the measurement; the measured value is kept as `measured_hex` for comparison.

Each record carries `regions` (e.g. ["eu"]), copied from its shop's `regions:` in
shops/<key>.yaml, so downstream scripts can build one match set per region.

Usage:
    python measure_filaments.py
"""
import json, re, sys, glob
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from color_tools import fold, lift_white, filament_rgb, hex_to_rgb, neutral_class, rgb_to_hex, rgb_to_lab, delta_e_2000
import config, shoplib

# filament_rgb() can't measure white/black filaments: white pixels are dropped as studio
# background and near-black ones as shadow, so the median lands on the spool or box.
# Flag records whose name contradicts the measured lightness; fix them in color_overrides.json.
# The name classes are color_tools.neutral_class(), the same words filament_rgb() uses.

def suspicious_neutral(rec):
    if rec.get("confidence") != "measured_dominant_hue" or not rec.get("rgb"):
        return None
    cls = neutral_class(rec.get("color_name"))
    L = float(rgb_to_lab(rec["rgb"])[0])
    if cls == "white" and L < 75:
        return f"named white but L={L:.0f}"
    if cls == "black" and L > 30:
        return f"named black but L={L:.0f}"
    return None

def load_overrides():
    p = config.FILAMENT_COLOR_OVERRIDES
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

def apply_override(rec, ov):
    rgb = hex_to_rgb(ov["hex"])
    if rgb is None:
        raise SystemExit(f"color_overrides.json: bad hex {ov['hex']!r} for {rec.get('slug')}")
    if rec.get("hex"):
        rec["measured_hex"] = rec["hex"]
    rec["rgb"] = rgb
    rec["hex"] = rgb_to_hex(rgb)
    rec["confidence"] = "manual_override"
    if ov.get("lift") is False:        # exact hex: the white lift must leave it alone
        rec["lift"] = False
    rec.pop("error", None)
    return rec

_HINTS = None

def measure_hints(brand, name=None):
    """filament_rgb() options for this brand from shops/_defaults.yaml `measure_hints`.
    A hint may carry `unless_name` (regex on the colour name, diacritics-folded): the hint is
    skipped for colours that legitimately sit in the band it drops (a brown filament on a brand
    whose photos have a kraft spool)."""
    global _HINTS
    if _HINTS is None:
        _HINTS = [(re.compile(rx, re.I), opts) for rx, opts in (shoplib.load_defaults().get("measure_hints") or {}).items()]
    out = {}
    for rx, opts in _HINTS:
        if rx.search(brand or ""):
            opts = dict(opts)
            unless = opts.pop("unless_name", None)
            if unless and name and re.search(unless, fold(name)):
                continue
            out.update(opts)
    return out

def drop_duplicate_listings(rows):
    """Drop another shop's listing of a product the brand's preferred shop (`preferred_shop` in
    shops/_defaults.yaml) also sells. Twins have the same brand + material and a measured colour
    within `dedupe_delta_e`; they are paired one-to-one, closest first, so a colour only the other
    shop stocks stays. Returns (kept rows, [(dropped, kept twin)])."""
    import re
    d = shoplib.load_defaults()
    rules = [(re.compile(rx, re.I), shop) for rx, shop in (d.get("preferred_shop") or {}).items()]
    limit = float(d.get("dedupe_delta_e", 2))
    exclusive = set(d.get("preferred_shop_exclusive") or [])
    pairs, dropped = [], {}
    for rx, shop in rules:
        grp = [r for r in rows if r.get("rgb") and rx.search(r.get("brand") or "")]
        for o in grp:
            if o["shop"] == shop: continue
            for p in grp:
                if p["shop"] == shop and p["material"] == o["material"]:
                    de = delta_e_2000(p["rgb"], o["rgb"])
                    if de <= limit: pairs.append((de, id(o), id(p), o, p))
    taken = set()
    for rx, shop in rules:
        for o in rows:
            if o["shop"] != shop and o.get("material") in exclusive and rx.search(o.get("brand") or ""):
                dropped[id(o)] = (o, next((p for p in rows if p["shop"] == shop and p["material"] == o["material"]), o))
    for de, _, _, o, p in sorted(pairs, key=lambda x: x[:3]):
        if id(o) in dropped or id(p) in taken: continue
        dropped[id(o)] = (o, p); taken.add(id(p))
    return [r for r in rows if id(r) not in dropped], list(dropped.values())

def measure_record(r):
    rec = dict(r)
    # If raw already has rgb (hand-made raw file), keep it as-is
    if r.get("rgb") and r.get("hex"):
        rec.setdefault("confidence", "preset_from_source")
        return rec
    if not r.get("local_image"):
        rec["error"] = "no local image"
        return rec
    path = config.FILAMENTS_SOURCES / r["local_image"]
    try:
        rgb, npx = filament_rgb(path, name=r.get("color_name"), **measure_hints(r.get("brand"), r.get("color_name")))
        if rgb is None:
            rec["error"] = "no measurable pixels"
            return rec
        rec["rgb"] = list(rgb)
        rec["hex"] = rgb_to_hex(rgb)
        rec["pixel_count"] = npx
        rec["confidence"] = "measured_dominant_hue"
    except Exception as e:
        rec["error"] = str(e)
    return rec

def main():
    raws = sorted(glob.glob(str(config.FILAMENTS_DATA / "filaments_raw*.json")))
    all_rows, banned = [], {}
    shop_regions = shoplib.shop_regions()
    for p in raws:
        rows = json.loads(Path(p).read_text(encoding="utf-8"))
        kept = []
        for r in rows:
            r.setdefault("shop", "?")
            r["regions"] = shop_regions.get(r["shop"])
            if not r["regions"]:
                sys.exit(f"{Path(p).name}: shop {r['shop']!r} is in no shops/*.yaml, so it has no regions")
            r["neon"] = shoplib.is_neon(r.get("color_name"), r.get("slug"))
            r["finish"] = shoplib.finish_flags(r.get("color_name"), r.get("title"), r.get("slug"))
            finish = shoplib.excluded_finish(r.get("slug"), r.get("color_name"), r.get("title"), r.get("url"))
            if finish:
                banned[finish] = banned.get(finish, 0) + 1
                continue
            kept.append(r)
        all_rows.extend(kept)
        print(f"loaded {len(kept):5d} from {Path(p).name}  ({len(rows) - len(kept)} banned finish)")
    print(f"dropped banned finishes: {banned or 'none'}")

    # Previous measurement, so a changed colour can be reviewed (review_sheet.py "Changed")
    prev = {}
    if config.FILAMENTS_JSON.exists():
        for r in json.loads(config.FILAMENTS_JSON.read_text(encoding="utf-8")):
            if r.get("rgb"):
                prev[(r.get("url"), r.get("slug"))] = r

    measured = [measure_record(r) for r in all_rows]

    measured, dups = drop_duplicate_listings(measured)
    print(f"dropped {len(dups)} duplicate listings of a preferred shop's products")
    for o, p in dups:
        print(f"  = {o['shop']}: {o['slug']}  ->  {p['shop']}: {p['slug']}")

    overrides = load_overrides()
    used = set()
    for r in measured:
        if r.get("slug") in overrides:
            apply_override(r, overrides[r["slug"]])
            used.add(r["slug"])
    print(f"applied {len(used)}/{len(overrides)} color overrides")
    for slug in sorted(set(overrides) - used):
        print(f"  ! override for unknown slug: {slug}")

    # White lift: photos measure white too grey (rules: `white_lift` in shops/_defaults.yaml)
    rules = shoplib.load_defaults().get("white_lift")
    lifted = 0
    for r in measured:
        if not r.get("rgb") or r.get("lift") is False: continue
        new = lift_white(r["rgb"], r.get("color_name"), rules)
        if new != list(r["rgb"]):
            r["pre_lift_hex"] = r["hex"]
            r["rgb"], r["hex"] = new, rgb_to_hex(new)
            lifted += 1
    print(f"white lift moved {lifted} colours")

    # Dedup by (url, slug): keep first (earliest raw file wins).
    # Slug is part of the key because one page can carry many colours (Na3D).
    seen = set(); dedup = []
    for r in measured:
        key = (r.get("url"), r.get("slug"))
        if key[0] and key in seen: continue
        if key[0]: seen.add(key)
        dedup.append(r)

    changed = 0
    for r in dedup:
        old = prev.get((r.get("url"), r.get("slug")))
        if old and r.get("rgb") and delta_e_2000(old["rgb"], r["rgb"]) >= 3:
            r["previous_hex"] = old["hex"]
            changed += 1
    print(f"{changed} colours changed by ΔE ≥ 3 since the last run (see review_sheet.py)")
    for r in dedup:
        why = suspicious_neutral(r)
        if why:
            print(f"  ! suspicious measurement {r['hex']} ({why}): {r.get('slug')} — add to color_overrides.json")

    config.write_json(config.FILAMENTS_JSON, dedup)
    ok = sum(1 for r in dedup if r.get("rgb"))
    for r in dedup:
        if r.get("error"):
            print(f"  ! not measured ({r['error']}): {r.get('slug')}")
    by_region = {}
    for r in dedup:
        for g in r["regions"]:
            by_region[g] = by_region.get(g, 0) + 1
    print(f"→ {config.FILAMENTS_JSON}  ({ok}/{len(dedup)} with RGB)  by region: {by_region}")

if __name__ == "__main__":
    main()
