"""Stáhne Aurapol vlastní e-shop filamenty — hlavně béžové, krémové, hnědé, červené."""
import re, sys, os, json, urllib.parse, time
import urllib.request

OUT = "/Users/mkolar/Projects/car-paint-filaments/filaments/sources"
DATA = "/Users/mkolar/Projects/car-paint-filaments/filaments/data"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"

def fetch(url, binary=False, referer=None):
    headers = {"User-Agent": UA}
    if referer: headers["Referer"] = referer
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read() if binary else r.read().decode("utf-8", errors="replace")

def download_image(img_url, local_name, referer=None):
    local_path = os.path.join(OUT, local_name)
    if os.path.exists(local_path): return local_name
    try:
        data = fetch(img_url, binary=True, referer=referer)
        with open(local_path, "wb") as f: f.write(data)
        return local_name
    except Exception as e:
        print(f"  IMG fail: {e}"); return None

AURAPOL = [
    # (slug, material, color_name)
    # Béžové / cream / natural
    ("aurapol-pet-g-rose-dust-filament-1-kg-1-75-mm",       "PETG", "Rose Dust"),
    ("aurapol-pla-3d-filament-body-color-1-kg-1-75-mm",     "PLA",  "Body Color"),
    ("aurapol-pla-3d-filament-caramel-champagne-1-kg-1-75-mm","PLA","Caramel Champagne"),
    ("aurapol-pla-3d-filament-l-ego-desert-dune-1-kg-1-75-mm","PLA","L-EGO Desert Dune"),
    ("aurapol-pet-g-recycled-filament-cloud-stone-1-kg-1-75-mm","PETG","Cloud Stone (recycled)"),
    ("aurapol-pet-g-filament-army-desert-storm-1-kg-1-75-mm","PETG","ARMY Desert Storm"),
    # Žluto-béžové (soft)
    ("aurapol-pla-3d-filament-soft-linen-1-kg-1-75-mm",     "PLA",  "Soft Linen"),
    ("aurapol-pla-3d-filament-honey-partially-transparent-1-kg-1-75-mm","PLA","Honey (partially transparent)"),
    ("aurapol-pla-3d-filament-mustard-field-1-kg-1-75-mm",  "PLA",  "Mustard Field"),
    ("aurapol-pet-g-filament-sugar-sunbeam-1-kg-1-75-mm",   "PETG", "Sugar Sunbeam"),
    ("aurapol-pla-3d-filament-wild-honey-1-kg-1-75-mm",     "PLA",  "Wild Honey"),
    # Hnědé / terracotta / taupe
    ("aurapol-pla-3d-filament-toffee-biscuit-1-kg-1-75-mm", "PLA",  "Toffee Biscuit"),
    ("aurapol-pet-g-recycled-filament-earth-taupe-1-kg-1-75-mm","PETG","Earth Taupe (recycled)"),
    ("aurapol-pla-3d-filament-clay-brown-1-kg-1-75-mm",     "PLA",  "Clay Brown"),
    ("aurapol-pla-3d-filament-almond-silk-1-kg-1-75-mm",    "PLA",  "Almond Silk"),
    ("aurapol-pet-g-filament-dusty-brown-1-kg-1-75-mm",     "PETG", "Dusty Brown"),
    ("aurapol-pet-g-filament-copper-brown-1-kg-1-75-mm",    "PETG", "Copper Brown"),
    ("aurapol-pet-g-filament-light-terracotta-1-kg-1-75-mm","PETG", "Light Terracotta"),
    ("aurapol-pla-3d-filament-l-ego-brown-1-kg-1-75-mm",    "PLA",  "L-EGO Brown"),
    # Oranžovo-peach
    ("aurapol-pla-3d-filament-l-ego-nude-color-1-kg-1-75-mm","PLA", "L-EGO Nude Color"),
    ("aurapol-pla-3d-filament-sandy-blush-1-kg-1-75-mm",    "PLA",  "Sandy Blush"),
    ("aurapol-pet-g-filament-sunset-mochi-1-kg-1-75-mm",    "PETG", "Sunset Mochi"),
    ("aurapol-pla-3d-filament-peach-flame-castecne-transparentni-1-kg-1-75-mm","PLA","Peach Flame"),
    # Červené (pro Hudson Royal Red, Toro Red, Grenadier Red)
    ("aurapol-pla-3d-filament-royal-red-1-kg-1-75-mm",      "PLA",  "Royal Red"),
    ("aurapol-pla-3d-filament-lipstick-red-1-kg-1-75-mm",   "PLA",  "Lipstick Red"),
    ("aurapol-pla-3d-filament-vintage-red-1-kg-1-75-mm",    "PLA",  "Vintage Red"),
    ("aurapol-pla-3d-filament-cherry-gleam-1-kg-1-75-mm",   "PLA",  "Cherry Gleam"),
    ("aurapol-pet-g-filament-traffic-red-1-kg-1-75-mm",     "PETG", "Traffic Red"),
    ("aurapol-pla-3d-filament-metallic-red-1-kg-1-75-mm",   "PLA",  "Metallic Red"),
    ("aurapol-pet-g-filament-red-wine-transparent-1-kg-1-75-mm","PETG","Red Wine Transparent"),
    # Bílé/light
    ("aurapol-pla-3d-filament-white-1-kg-1-75-mm",          "PLA",  "White"),
    ("aurapol-pet-g-filament-white-1-kg-1-75-mm",           "PETG", "White"),
    ("aurapol-pla-3d-filament-snowflake-1-kg-1-75-mm",      "PLA",  "Snowflake"),
    ("aurapol-pet-g-filament-bright-white-1-kg-1-75-mm",    "PETG", "Bright White"),
]

def extract_main_image(html):
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    if m: return m.group(1)
    m = re.search(r'<img[^>]+src="(https://aurapol\.s16\.cdn-upgates\.com/[^"]+\.(?:png|jpg|jpeg|webp))"', html)
    return m.group(1) if m else None

def extract_stock(html):
    for key in ["Není skladem", "Vyprodáno", "Skladem", "Objednávce", "Dostupné"]:
        if key in html: return key
    return None

results = []
for slug, mat, color in AURAPOL:
    url = f"https://www.aurapol.com/cz/p/{slug}"
    try:
        html = fetch(url, referer="https://www.aurapol.com/cz/")
    except Exception as e:
        print(f"FAIL  {slug}  ({type(e).__name__})")
        continue
    img_url = extract_main_image(html)
    stock = extract_stock(html)
    local = None
    if img_url:
        ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1] or ".png"
        local = f"aurapol-{slug.replace('aurapol-','').replace('-filament','').replace('-3d','').replace('-1-kg-1-75-mm','').replace('-pla','').replace('-pet-g','').replace('-petg','')}-{mat.lower()}{ext}"
        download_image(img_url, local, referer=url)
    if local:
        results.append({"slug": slug, "brand": "Aurapol", "material": mat, "color_name": color,
                        "shop": "Aurapol", "url": url, "image_url": img_url, "local_image": local,
                        "stock": stock})
        print(f"OK  {mat:5s} {color:34s} {local}")
    time.sleep(0.3)

with open(f"{DATA}/filaments_raw_aurapol.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(f"\nUlozeno {len(results)} záznamů -> data/filaments_raw_aurapol.json")
