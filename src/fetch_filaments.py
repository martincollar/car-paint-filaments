"""Stáhne produktové stránky filamentů (Smart3D) a jejich hlavní obrázky."""
import re, sys, os, json, urllib.parse, time
import urllib.request

OUT = "/Users/mkolar/Projects/car-paint-filaments/filaments/sources"
DATA = "/Users/mkolar/Projects/car-paint-filaments/filaments/data"
os.makedirs(OUT, exist_ok=True); os.makedirs(DATA, exist_ok=True)

# (slug, brand, material, color_name)
FILAMENTS = [
    # Pastelové tyrkysové / mentolové
    ("filament-aurapol-pla-cloud-nine-1-75-mm-1-kg",         "AURAPOL",  "PLA",  "Cloud Nine"),
    ("refill-rosa3d-pla-pastel-matova-1-75-mm-1-kg",         "ROSA3D",   "PLA",  "Pastel Mátová"),
    ("filament-aurapol-pla-mint-breeze-castecne-transparentni-1-75-mm-1-kg", "AURAPOL", "PLA", "Mint Breeze"),
    ("filament-aurapol-pla-frosted-mint-1-75-mm-1-kg",       "AURAPOL",  "PLA",  "Frosted Mint"),
    ("filament-aurapol-petg-mint-cream-1-75-mm-1-kg",        "AURAPOL",  "PETG", "Mint Cream"),
    ("filament-azurefilm-petg-pastel-mentolove-zelena-1-75-mm-1-kg", "AZUREFILM", "PETG", "Pastel Mentolová"),
    ("filament-aurapol-petg-pistachio-cream-1-75-mm-1-kg",   "AURAPOL",  "PETG", "Pistachio Cream"),
    # Tyrkysové / aqua
    ("filament-lume-pla-tyrkysova-1-75-mm-1-kg",             "LUME",     "PLA+", "Tyrkysová"),
    ("filament-lume-petg-tyrkysova-1-75-mm-1-kg",            "LUME",     "PETG", "Tyrkysová"),
    ("filament-aurapol-pla-ocean-jade-1-75-mm-1-kg",         "AURAPOL",  "PLA",  "Ocean Jade"),
    ("filament-aurapol-pla-aqua-relic-1-75-mm-1-kg",         "AURAPOL",  "PLA",  "Aqua Relic"),
    ("filament-aurapol-pla-seafoam-blue-1-75-mm-1-kg",       "AURAPOL",  "PLA",  "Seafoam Blue"),
    ("filament-colorfil-pla-modrozelena-teal-1-75-mm-1-kg",  "COLORFIL", "PLA",  "Modrozelená Teal"),
    ("filament-azurefilm-pla-zelena-caribbean-1-75-mm-1-kg", "AZUREFILM","PLA",  "Zelená Caribbean"),
    ("refill-azurefilm-petg-tyrkysove-modra-1-75-mm-1-kg",   "AZUREFILM","PETG", "Tyrkysově modrá (refill)"),
    ("refill-rosa3d-asa-tyrkysova-ral-5018-1-75-mm-1-kg",    "ROSA3D",   "ASA",  "Tyrkysová RAL 5018 (refill)"),
    ("refill-thefilament-ht-pla-tooling-turquoise-1-75-mm-1-kg", "TheFilament","HT-PLA","Tooling Turquoise (refill)"),
    ("refill-bambu-lab-pla-basic-turquoise-1-75-mm-1-kg",    "Bambu Lab","PLA",  "Basic Turquoise (refill)"),
    # Tmavší zelené / smaragdové
    ("filament-lume-pla-smaragdova-1-75-mm-1-kg",            "LUME",     "PLA+", "Smaragdová"),
    ("filament-lume-petg-smaragdova-1-75-mm-1-kg",           "LUME",     "PETG", "Smaragdová"),
    ("filament-lume-pla-tmave-zelena-1-75-mm-1-kg",          "LUME",     "PLA+", "Tmavě zelená"),
    ("filament-lume-petg-tmave-zelena-1-75-mm-1-kg",         "LUME",     "PETG", "Tmavě zelená"),
    ("filament-devil-design-pla-smaragdove-zelena-1-75-mm-1-kg", "DEVIL DESIGN","PLA","Smaragdově zelená"),
    ("filament-devil-design-petg-smaragdove-zelena-1-75-mm-1-kg","DEVIL DESIGN","PETG","Smaragdově zelená"),
    ("filament-aurapol-petg-misty-forest-1-75-mm-1-kg",      "AURAPOL",  "PETG", "Misty Forest"),
    ("filament-aurapol-pla-evergreen-moss-1-75-mm-1-kg",     "AURAPOL",  "PLA",  "Evergreen Moss"),
    ("refill-azurefilm-pla-smaragdova-1-75-mm-1-kg",         "AZUREFILM","PLA",  "Smaragdová (refill)"),
    # Metalické
    ("filament-aurapol-pla-metalicka-tyrkysova-1-75-mm-1-kg","AURAPOL",  "PLA",  "Metalická Tyrkysová"),
]

def fetch(url, binary=False):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Referer": "https://www.smart3d.cz/",
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read() if binary else r.read().decode("utf-8", errors="replace")

def extract_main_image(html):
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    if m: return m.group(1)
    m = re.search(r'<img[^>]+src="(https://smart3d\.s2\.cdn-upgates\.com/[^"]+\.(?:png|jpg|jpeg|webp))"', html)
    return m.group(1) if m else None

def extract_stock(html):
    for key in ["Skladem", "skladem", "Není skladem", "Vyprodáno", "Objednávce", "Dostupné"]:
        if key in html:
            return key
    return None

results = []
for slug, brand, material, color in FILAMENTS:
    url = f"https://www.smart3d.cz/p/{slug}"
    try:
        html = fetch(url)
    except Exception as e:
        print(f"FAIL  {slug}  ({e})")
        results.append({"slug": slug, "brand": brand, "material": material, "color_name": color,
                        "url": url, "error": str(e)})
        continue
    img_url = extract_main_image(html)
    stock = extract_stock(html)
    local = None
    if img_url:
        ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1] or ".png"
        local = f"{slug}{ext}"
        local_path = os.path.join(OUT, local)
        if not os.path.exists(local_path):
            try:
                data = fetch(img_url, binary=True)
                with open(local_path, "wb") as f:
                    f.write(data)
            except Exception as e:
                print(f"IMG fail {slug}  ({e})")
                local = None
    rec = {
        "slug": slug, "brand": brand, "material": material, "color_name": color,
        "url": url, "image_url": img_url, "local_image": local,
        "stock": stock,
    }
    results.append(rec)
    print(f"OK   {brand:14s} {material:6s} {color:28s} {str(stock):15s} {local or '!'}")
    time.sleep(0.3)

with open(f"{DATA}/filaments_raw.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(f"\nUlozeno {len(results)} záznamů -> data/filaments_raw.json")
