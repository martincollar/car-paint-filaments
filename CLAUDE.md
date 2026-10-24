# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Always use the in-project venv (`./.venv/bin/python`), never the system Python or `~/.venvs/hudson/` from the project's earlier life.

```bash
# One-off setup after a fresh clone
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Full rebuild for one car (measures swatches, measures all filaments, matches, thumbnails, HTML)
scripts/rebuild.sh <car_name>              # defaults to doppler

# HTML-only rebuild (after a filaments.json tweak, build_html.py styling, or car.json edit)
scripts/rebuild_html_only.sh <car_name>

# Re-fetch the whole filament catalog from every shop (slow, hits the networks)
scripts/fetch_all_shops.sh

# Run one stage manually
.venv/bin/python src/<stage>.py --car <car_name>
```

There are no tests. Verification is manual: open `cars/<name>/output/<name>.html` in a browser (or republish the Claude artifact) and check that the primary filament picks look right against the car swatches.

## Architecture

**Two data worlds, one pipeline.** The project matches a car's paint catalog against a filament catalog. The filament catalog is global (one shared pool serves every car); the paint catalog is per-car. The folder layout mirrors that split exactly:

- `filaments/{sources,data}/` — shared product photos and the single `filaments.json`.
- `cars/<name>/{sources,data,output}/` + `car.json` + `card_layout.json` — everything specific to one paint source.

Every script that needs paths imports `src/config.py`, which exposes `FILAMENTS_SOURCES`, `FILAMENTS_JSON`, and `car_sources(name) / car_data(name) / car_output(name) / car_meta(name)`. Nothing else should hard-code paths. `DEFAULT_CAR` reads the `CAR` env var and falls back to `doppler`.

**Pipeline stages, in order:**

1. `fetch_*.py` (one per shop) → `filaments/data/filaments_raw_<shop>.json` + photos in `filaments/sources/`
2. `measure_filaments.py` globs **every** `filaments_raw*.json`, measures each image, dedupes by URL → `filaments/data/filaments.json`
3. `measure_car.py --car <name>` reads `cars/<name>/card_layout.json` (per-swatch cx/cy coordinates), crops each sample from its card scan, writes `cars/<name>/data/car_colors.json`
4. `compute_matches.py --car <name>` → top-K PLA + top-K PETG per color via ΔE2000
5. `prepare_thumbnails.py --car <name>` → inline base64 JPEGs (self-contained HTML)
6. `build_html.py --car <name>` → `cars/<name>/output/<name>.html`

**Adding a new car** must not require editing any code in `src/`. The whole per-car customization is: `cars/<new_name>/car.json` (display name, tagline, years, source URL template, badge label), `cars/<new_name>/card_layout.json` (card images + swatch coordinates), and the card scans in `cars/<new_name>/sources/`. Then `scripts/rebuild.sh <new_name>`. Keep this contract — if a new car requires a code change, that's a bug in the generic pipeline, not a reason to special-case the car.

**Adding a new shop** means a new `src/fetch_<shop>.py` that writes `filaments/data/filaments_raw_<shop>.json`. `measure_filaments.py` picks it up automatically on the next run via glob. The record shape expected downstream: `{slug, brand, material, color_name, shop, url, image_url, local_image, stock}` (no `price`, see below). New shops with distinct brand colors should also get a `.shop-tag.shop-<shopname>` CSS block in `build_html.py` (lowercased shop name). Add the new script to `scripts/fetch_all_shops.sh` so it runs with the rest.

Current shops: Smart3D (aggregator), Prusa3D (Prusament), 3DJake (Fiberlogy), Aurapol (direct), Fillamentum (PLA Extrafill + PETG), FilamentPM (filament-pm.cz), Na3D (FIBER3D PLA+). Total ~240 filaments across all Czech-shop fetchers. All fetchers are **idempotent** — `download_image()` early-returns when the local file exists, so re-running only refreshes product-page HTML (stock) and never re-downloads images.

**No prices, anywhere.** The pipeline deliberately does not scrape, store, hard-code, or display filament prices. That covers no `extract_price()` in fetchers, no `price` key in any record or JSON, no price columns in fetcher logs, and no prices or currency in the HTML. Prices change constantly, discounts make them wrong within days, and the old hard-coded "749 Kč" for Prusament was already stale. The shop link on each candidate is the source of truth. Don't add prices back when writing a new fetcher or touching `build_html.py`.

**Two libraries, side by side.** Every filament record carries a `library` field — `"cz"` for the Czech shop pool (manual slug lists per shop), `"intl"` for FilamentColors.xyz. `compute_matches.py`, `prepare_thumbnails.py` and `build_html.py` all take `--library cz|intl` and write side-by-side artifacts: `cars/<car>/data/matches_<lib>.json`, `thumbnails_<lib>.json`, and `output/<car>.html` (cz, kept legacy name) vs `output/<car>-intl.html`. `scripts/rebuild.sh` runs both. The intl library (`fetch_filamentcolors.py`) is special — it hits a REST API (`/api/swatch/`) and keeps the hex that the API already carries, skipping `filament_rgb()` measurement entirely. `measure_filaments.py` recognises records that already have `rgb+hex` and leaves them untouched. The two libraries never mix in a single HTML; the eventual plan is one JS-driven page with a filter, which is why they share the same `filaments.json` but stay partitioned downstream.

## Non-obvious details

**`color_tools._load()` must composite transparent PNGs over white before converting to RGB.** PIL's `.convert("RGB")` on a palette PNG with a `transparency` entry returns the first palette color (often green or black), not the actually rendered pixel. Several e-shops ship photos in this format. Any new image-reading code must go through `_load()`, not call `Image.open(...).convert("RGB")` directly.

**`filament_rgb()` branches on average saturation after filtering.** Colored filaments use the saturation²-weighted dominant hue of pixels within ±15° of the peak, excluding studio-white background, brown cardboard boxes (hue 15-45° at v < 0.65), yellow Smart3D watermarks (hue 42-62° at s > 0.4) and gray pixels (s < 0.10, whose "hue" is numerical noise). Neutral filaments (beige, cream, gray, white) fall back to plain median of the remaining pixels — their saturation is too low for the hue approach. Changing these thresholds will shift many filament colors at once; retest with a mix of highly saturated and near-neutral samples.

**`filament_rgb()` cannot measure white or black filaments, and darkens shaded renders.** A white winding is indistinguishable from the studio background (V > 0.93, S < 0.08) and gets dropped, and a black one falls under the shadow cut (V < 0.15). The median then lands on the spool, stand, label or cardboard (e.g. "Aurapol PLA White" measured #2C3035, "LUME Black" measured cardboard brown). Edge-connected background removal doesn't fix this: a white winding sits next to white or grey stands, and a black one next to black flanges. Separately, the hue-window median includes the filament's own shadows (grooves between windings, shaded sides of props), so heavily shaded renders come out darker than the lit surface (Prusament Electric Green: #83C59D measured vs #BFEDCC lit). A global "brighter half" measurement was tested and rejected: it changed the primary pick for 44 of 65 Doppler paints and worsened best ΔE for 42.

**Manual colors go in `filaments/color_overrides.json`** (`{slug: {hex, note}}`, path in `config.FILAMENT_COLOR_OVERRIDES`). `measure_filaments.py` applies them after measuring, sets `confidence: "manual_override"`, keeps the measured value as `measured_hex`, and warns about override slugs that no longer exist. After dedup it also prints `! suspicious measurement` for any measured record whose name says white/black but whose lightness contradicts it (L < 75 / L > 30). Treat each warning as a to-do: crop the winding in the photo, take the median, add an override with a `note` saying where the hex came from. Transparent filaments (e.g. Fillamentum PETG Natural) can't be measured from a photo at all; leave them alone rather than guessing.

**ΔE2000 weights lightness over hue.** A bright yellow may score numerically closer to a beige than a muted peach does. In the HTML, the primary candidate is always shown; secondaries are hidden unless they are within ~2 ΔE of the primary, and the primary itself gets a red "no close match" banner when its ΔE ≥ 12. Don't lower that threshold without visually inspecting the resulting pairs.

**Fetch scripts list product slugs explicitly, no crawling.** Each `src/fetch_<shop>.py` has a hard-coded `PRODUCTS = [...]` list of (slug, material, color_name). Discovery of new products happens interactively in a browser tool (e.g. via a browser pane that can execute JS on the shop's category pages) and the resulting slugs are copy-pasted into the list. The upside is stability — slug changes don't silently break the pipeline, and each add is one reviewable diff line — but it means a new color on an existing shop needs a code edit, not just a re-run. Think of each `fetch_*.py` as the shop's manifest rather than a crawler.

**Single-theme light-only page.** The HTML commits to one paper-cream look, no dark mode. All colors live in `:root` only — do not add `@media (prefers-color-scheme: dark)` or `[data-theme="dark"]` blocks (they were removed on purpose). Years are listed newest-first in the main loop and in year navigation; keep that order.

**No real brands in the published HTML.** The source cards came from a real color standard (Hudson Ditzler cards from autocolorlibrary.com) but the HTML page refers to the car only by its made-up name from `car.json` and never prints the source brand, the lacquer system name, or similar. Raw code numbers from the cards are preserved as "ref. NNNN" purely for internal reference. Filament shop names (Prusament, Aurapol, LUME, etc.) are real products the user buys and must stay. If you add new display copy, keep the trademark line in mind.

**Thumbnails cost context in the HTML.** The page is self-contained with ~500 KB of base64 image data; keep thumbnail max_dim at 100-200 px and quality 70-78, and never embed raw card scans. If size balloons unexpectedly, check for transparent PNGs being compressed poorly after the white composite.

## Other agent configs on this machine

The user has Codex and Gemini CLI user-level configs at `~/.codex/config.toml` and `~/.gemini/settings.json`. If you want to import their MCP servers / slash commands / instructions into Claude Code, reply `/import` to see what's importable, then `/import --yes=<digest>`. Don't read those files or write Claude config by hand.
