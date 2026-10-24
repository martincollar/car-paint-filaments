"""Fetch Fillamentum PLA Extrafill + PETG from fillamentum.shop (Shopify).
Produces filaments/data/filaments_raw_fillamentum.json + photos.
"""
import re, sys, os, json, urllib.parse, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
OUT = config.FILAMENTS_SOURCES
DATA = config.FILAMENTS_DATA

def fetch(url, binary=False, referer=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **({"Referer": referer} if referer else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read() if binary else r.read().decode("utf-8", errors="replace")

def download_image(img_url, local_name, referer=None):
    local = OUT / local_name
    if local.exists(): return local_name
    try:
        local.write_bytes(fetch(img_url, binary=True, referer=referer))
        return local_name
    except Exception as e:
        print(f"  IMG fail {local_name}: {e}"); return None

# One product per color — slugs picked from collection pages
PRODUCTS = [
    # PLA Extrafill — picked for Hudson/Doppler relevance (greens, teals, blues, creams, reds, yellows, grays)
    ("pla-extrafill-light-ivory-1kg",          "PLA",  "Light Ivory"),
    ("pla-extrafill-natural-1kg",              "PLA",  "Natural"),
    ("pla-extrafill-mint-1kg",                 "PLA",  "Mint"),
    ("pla-extrafill-sky-blue-1kg",             "PLA",  "Sky Blue"),
    ("pla-extrafill-turquoise-blue-1kg",       "PLA",  "Turquoise Blue"),
    ("pla-extrafill-turquoise-green",          "PLA",  "Turquoise Green"),
    ("pla-extrafill-vertigo-jade-1kg",         "PLA",  "Vertigo Jade"),
    ("pla-extrafill-vertigo-grey-1kg",         "PLA",  "Vertigo Grey"),
    ("pla-extrafill-vertigo-cherry-1-kg-1-75-mm", "PLA", "Vertigo Cherry"),
    ("pla-extrafill-vertigo-galaxy-1kg",       "PLA",  "Vertigo Galaxy"),
    ("pla-extrafill-vertigo-starlight-1kg",    "PLA",  "Vertigo Starlight"),
    ("pla-extrafill-cobalt-blue-1kg",          "PLA",  "Cobalt Blue"),
    ("pla-extrafill-noble-blue-1kg",           "PLA",  "Noble Blue"),
    ("pla-extrafill-baby-blue",                "PLA",  "Baby Blue"),
    ("pla-extrafill-pearl-night-blue-1kg",     "PLA",  "Pearl Night Blue"),
    ("pla-extrafill-signal-red-1kg",           "PLA",  "Signal Red"),
    ("pla-extrafill-marrakesh-red",            "PLA",  "Marrakesh Red"),
    ("pla-extrafill-pearl-ruby-red-1kg",       "PLA",  "Pearl Ruby Red"),
    ("pla-extrafill-traffic-red-1kg",          "PLA",  "Traffic Red"),
    ("pla-extrafill-traffic-yellow-1kg",       "PLA",  "Traffic Yellow"),
    ("pla-extrafill-melon-yellow-1kg",         "PLA",  "Melon Yellow"),
    ("pla-extrafill-cairo-gold",               "PLA",  "Cairo Gold"),
    ("pla-extrafill-peppered-mustard",         "PLA",  "Peppered Mustard"),
    ("pla-extrafill-concrete-grey-1kg",        "PLA",  "Concrete Grey"),
    ("pla-extrafill-electric-grey-1kg",        "PLA",  "Electric Grey"),
    ("pla-extrafill-metallic-grey-1kg",        "PLA",  "Metallic Grey"),
    ("pla-extrafill-volcanic-dust",            "PLA",  "Volcanic Dust"),
    ("pla-extrafill-abu-dhabi-green",          "PLA",  "Abu Dhabi Green"),
    ("pla-extrafill-green-grass-1kg",          "PLA",  "Green Grass"),
    ("pla-extrafill-orange-orange-1kg",        "PLA",  "Orange Orange"),
    ("pla-extrafill-rapunzel-silver-1kg",      "PLA",  "Rapunzel Silver"),
    ("pla-extrafill-traffic-white-1kg",        "PLA",  "Traffic White"),
    ("pla-extrafill-traffic-black-1kg",        "PLA",  "Traffic Black"),
    ("pla-extrafill-lilac-1kg",                "PLA",  "Lilac"),
    # PETG — hand-picked
    ("petg-sea-wave",                          "PETG", "Sea Wave"),
    ("petg-aloe-green",                        "PETG", "Aloe Green"),
    ("petg-ghost-white",                       "PETG", "Ghost White"),
    ("petg-koala-grey",                        "PETG", "Koala Grey"),
    ("petg-melon-yellow",                      "PETG", "Melon Yellow"),
    ("petg-calendula-orange",                  "PETG", "Calendula Orange"),
    ("petg-forget-me-not-blue",                "PETG", "Forget-Me-Not Blue"),
    ("petg-natural-1",                         "PETG", "Natural"),
    ("petg-greedy-dragon",                     "PETG", "Greedy Dragon"),
    ("petg-copper-with-me",                    "PETG", "Copper With Me"),
    ("petg-gold-cloud",                        "PETG", "Gold Cloud"),
    ("petg-black-soul",                        "PETG", "Black Soul"),
]

def extract_main_image(html):
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    return m.group(1) if m else None

def extract_stock(html):
    if '"available":true' in html or "In stock" in html or "Skladem" in html: return "Skladem"
    if '"available":false' in html or "Sold out" in html or "Vyprodáno" in html: return "Vyprodáno"
    return "?"

results = []
for slug, mat, color in PRODUCTS:
    url = f"https://fillamentum.shop/products/{slug}"
    try:
        html = fetch(url, referer="https://fillamentum.shop/")
    except Exception as e:
        print(f"FAIL  {slug}  ({type(e).__name__})"); continue
    img_url = extract_main_image(html)
    stock = extract_stock(html)
    local = None
    if img_url:
        ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1] or ".jpg"
        if "?" in ext: ext = ext.split("?")[0]
        local = f"fillamentum-{mat.lower()}-{slug}{ext}"
        download_image(img_url.split("?")[0], local, referer=url)
    if local:
        results.append({"slug": slug, "brand": "Fillamentum", "material": mat, "color_name": color,
                        "shop": "Fillamentum", "url": url, "image_url": img_url, "local_image": local,
                        "stock": stock})
        print(f"OK  {mat:4s} {color:30s} {local}")
    time.sleep(0.3)

(DATA / "filaments_raw_fillamentum.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\n{len(results)} Fillamentum products")
