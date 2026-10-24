"""Build inline base64 thumbnails for the HTML.

Produces `cars/<car>/data/thumbnails_<library>.json`. For library=cz keeps the
legacy `thumbnails.json` alias so older build_html.py reads keep working.

Usage:
    python prepare_thumbnails.py [--car <name>] [--library cz|intl]
"""
import argparse, json, sys, base64, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from PIL import Image
import config

def to_b64_jpg(img, max_dim=120, quality=72):
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")
    w, h = img.size
    sc = max_dim / max(w, h)
    if sc < 1:
        img = img.resize((int(w*sc), int(h*sc)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--car", default=config.DEFAULT_CAR)
    ap.add_argument("--library", default="cz", choices=["cz", "intl"])
    args = ap.parse_args()

    car_data    = config.car_data(args.car)
    car_sources = config.car_sources(args.car)
    colors    = json.loads((car_data / "car_colors.json").read_text(encoding="utf-8"))
    all_fil   = json.loads(config.FILAMENTS_JSON.read_text(encoding="utf-8"))
    filaments = [f for f in all_fil if f.get("library", "cz") == args.library]

    # Car swatches cropped from the cards
    car_thumb = {}
    for h in colors:
        cx, cy = h["source_pos"]
        path = car_sources / Path(h["source_file"]).name
        im = Image.open(path).convert("RGB")
        W, H = im.size
        l = max(0, cx - 120); r = min(W, cx + 120)
        t = max(0, cy - 40);  b = min(H, cy + 40)
        car_thumb[f"{h['year']}-{h['name']}"] = to_b64_jpg(im.crop((l, t, r, b)), max_dim=200, quality=78)

    # Filament thumbs for only this library
    fil_thumb = {}
    for f in filaments:
        if not f.get("local_image"): continue
        path = config.FILAMENTS_SOURCES / f["local_image"]
        try:
            im = Image.open(path)
            fil_thumb[f["slug"]] = to_b64_jpg(im, max_dim=100, quality=70)
        except Exception as e:
            print(f"thumb fail {f['slug']}: {e}")

    out = car_data / f"thumbnails_{args.library}.json"
    out.write_text(json.dumps({"car": car_thumb, "filaments": fil_thumb}), encoding="utf-8")
    if args.library == "cz":
        (car_data / "thumbnails.json").write_text(
            json.dumps({"car": car_thumb, "filaments": fil_thumb}), encoding="utf-8")
    total_kb = (sum(len(v) for v in car_thumb.values())
                + sum(len(v) for v in fil_thumb.values())) / 1024
    print(f"[{args.car}/{args.library}] {len(car_thumb)} car + {len(fil_thumb)} filament thumbs → {out} ({total_kb:.1f} KB)")

if __name__ == "__main__":
    main()
