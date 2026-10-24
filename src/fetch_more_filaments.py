"""Rozšířené stažení filamentů z více obchodů:
- Smart3D (doplňkové modré + zelené)
- Prusament.com (PLA + PETG katalog)
- 3DJake.cz (Fiberlogy Pastel Mint)
Výsledky se připojí k existujícím filaments_raw.json / filaments.json.
"""
import re, sys, os, json, urllib.parse, time
import urllib.request

OUT = "/Users/mkolar/Projects/car-paint-filaments/filaments/sources"
DATA = "/Users/mkolar/Projects/car-paint-filaments/filaments/data"

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"

def fetch(url, binary=False, referer=None):
    headers = {"User-Agent": UA}
    if referer:
        headers["Referer"] = referer
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read() if binary else r.read().decode("utf-8", errors="replace")

def download_image(img_url, local_name, referer=None):
    local_path = os.path.join(OUT, local_name)
    if os.path.exists(local_path):
        return local_name
    try:
        data = fetch(img_url, binary=True, referer=referer)
        with open(local_path, "wb") as f:
            f.write(data)
        return local_name
    except Exception as e:
        print(f"  IMG fail: {e}")
        return None

results = []

# ============ 1. Smart3D doplňkové sky blue + zelené =================
SMART3D_ADD = [
    # (slug, brand, material, color_name)
    # Sky blue / pastelové modré pro Solitaire Blue
    ("filament-colorfil-pla-svetle-modra-1-75-mm-1-kg",       "COLORFIL",  "PLA",  "Světle modrá"),
    ("filament-lume-pla-svetle-modra-1-75-mm-1-kg",           "LUME",      "PLA+", "Světle modrá"),
    ("filament-lume-petg-svetle-modra-1-75-mm-1-kg",          "LUME",      "PETG", "Světle modrá"),
    ("filament-aurapol-pla-svetle-modra-1-75-mm-1-kg",        "AURAPOL",   "PLA",  "Světle modrá"),
    ("filament-aurapol-pla-baby-blue-1-75-mm-1-kg",           "AURAPOL",   "PLA",  "Baby Blue"),
    ("filament-aurapol-pla-summer-sky-1-75-mm-1-kg",          "AURAPOL",   "PLA",  "Summer Sky"),
    ("filament-aurapol-pla-nordic-blue-1-75-mm-1-kg",         "AURAPOL",   "PLA",  "Nordic Blue"),
    ("filament-aurapol-pla-undercity-sky-1-75-mm-1-kg",       "AURAPOL",   "PLA",  "Undercity Sky"),
    ("filament-nebula-pla-nebesky-modra-1-75-mm-1-kg",        "NEBULA",    "PLA",  "Nebesky modrá"),
    ("filament-nebula-petg-nebesky-modra-1-75-mm-1-kg",       "NEBULA",    "PETG", "Nebesky modrá"),
    ("refill-thefilament-pla-nebesky-modra-1-75-mm-1-kg",     "TheFilament","PLA", "Nebesky modrá (refill)"),
    ("refill-spectrum-pla-pastello-water-blue-1-75-mm-1-kg",  "SPECTRUM",  "PLA",  "Pastello Water Blue (refill)"),
    ("refill-spectrum-pla-pastello-atmospheric-blue-1-75-mm-1-kg","SPECTRUM","PLA","Pastello Atmospheric Blue (refill)"),
    ("refill-azurefilm-petg-baby-blue-pastel-1-75-mm-1-kg",   "AZUREFILM", "PETG", "Baby Blue Pastel (refill)"),
    ("filament-aurapol-petg-modra-baby-1-75-mm-1-kg",         "AURAPOL",   "PETG", "Baby Modrá"),
    ("filament-azurefilm-petg-pastel-modra-baby-1-75-mm-1-kg","AZUREFILM", "PETG", "Baby Modrá Pastel"),
    ("refill-rosa3d-pla-starter-svetle-modra-1-75-mm-1-kg",   "ROSA3D",    "PLA",  "Starter Světle modrá (refill)"),
    ("refill-azurefilm-pla-azurova-1-75-mm-1-kg",             "AZUREFILM", "PLA",  "Azurová (refill)"),
    ("filament-bambu-lab-petg-hf-lake-blue-1-75-mm-1-kg",     "Bambu Lab", "PETG", "HF Lake Blue"),
    ("filament-aurapol-pla-teal-eclipse-1-75-mm-1-kg",        "AURAPOL",   "PLA",  "Teal Eclipse"),
    # Zelené doplňkové pro Gulf/Willow/Spring
    ("refill-rosa3d-pla-speed-matt-zelena-sage-1-75-mm-1-kg", "ROSA3D",    "PLA",  "Speed Matt Sage (refill)"),
    ("refill-rosa3d-pla-speed-matt-bambusove-zelena-1-75-mm-1-kg","ROSA3D","PLA","Speed Matt Bambusová (refill)"),
    ("filament-lume-pla-svetle-zelena-1-75-mm-1-kg",          "LUME",      "PLA+", "Světle zelená"),
    ("filament-lume-petg-svetle-zelena-1-75-mm-1-kg",         "LUME",      "PETG", "Světle zelená"),
    ("filament-lume-pla-limetkova-1-75-mm-1-kg",              "LUME",      "PLA+", "Limetková"),
    ("filament-lume-petg-limetkova-1-75-mm-1-kg",             "LUME",      "PETG", "Limetková"),
    ("refill-azurefilm-pla-silk-olivove-zelena-1-75-mm-1-kg", "AZUREFILM", "PLA",  "Silk Olivově zelená (refill)"),
    ("refill-thefilament-ht-pla-tooling-green-1-75-mm-1-kg",  "TheFilament","HT-PLA","Tooling Green (refill)"),
    ("filament-aurapol-pla-mint-dusk-1-75-mm-1-kg",           "AURAPOL",   "PLA",  "Mint Dusk"),  # guess
    ("filament-lume-pla-vojenska-zelena-1-75-mm-1-kg",        "LUME",      "PLA+", "Vojenská zelená"),
]

def extract_main_image(html):
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    if m: return m.group(1)
    m = re.search(r'<img[^>]+src="(https://smart3d\.s2\.cdn-upgates\.com/[^"]+\.(?:png|jpg|jpeg|webp))"', html)
    return m.group(1) if m else None

def extract_stock_smart3d(html):
    for key in ["Není skladem", "Vyprodáno", "Skladem", "Objednávce", "Dostupné"]:
        if key in html:
            return key
    return None

print("=== Smart3D doplňkové ===")
for slug, brand, mat, color in SMART3D_ADD:
    url = f"https://www.smart3d.cz/p/{slug}"
    try:
        html = fetch(url)
    except Exception as e:
        print(f"FAIL  {slug}  ({e})")
        continue
    img_url = extract_main_image(html)
    stock = extract_stock_smart3d(html)
    local = None
    if img_url:
        ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1] or ".png"
        local = f"{slug}{ext}"
        download_image(img_url, local, referer="https://www.smart3d.cz/")
    results.append({"slug": slug, "brand": brand, "material": mat, "color_name": color,
                    "shop": "Smart3D", "url": url, "image_url": img_url, "local_image": local,
                    "stock": stock})
    print(f"OK  {brand:12s} {mat:6s} {color:34s} {local or '!'}")
    time.sleep(0.25)

# ============ 2. Prusament PLA + PETG =================
PRUSAMENT = [
    # (name, material, url_product, image_url)
    # PLA (vybráno zelené / modré / tyrkysové / sky)
    ("Pistachio Green", "PLA", "https://www.prusa3d.com/product/prusament-pla-pistachio-green-1kg",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2025/10/93bef0f3-261b-4593-b0f5-44f17e4f8ddf-256x236.jpg"),
    ("Chalky Blue", "PLA", "https://www.prusa3d.com/product/prusament-pla-chalky-blue-1kg",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2025/10/945a684f-3b2b-4627-8726-2ca319a5ee44-scaled.jpg"),
    ("Azure Blue", "PLA", "https://www.prusa3d.com/product/prusament-pla-azure-blue-1kg/",
     "https://prusament.com/wp-content/uploads/2018/09/prusament_web_blue-256x236.png"),
    ("Royal Blue (Blend)", "PLA", "https://www.prusa3d.com/product/prusament-pla-royal-blue-blend-970g/",
     "https://prusament.com/wp-content/uploads/2018/09/royal_blue-256x236.png"),
    ("Prusa Pro Green", "PLA", "https://www.prusa3d.com/cs/produkt/prusament-pla-prusa-pro-green-1kg/",
     "https://prusament.com/wp-content/uploads/2025/04/6b0606aa-pla-prusament-green-1.jpg"),
    ("Opal Green", "PLA", "https://www.prusa3d.com/product/prusament-pla-opal-green-1kg/",
     "https://prusament.com/wp-content/uploads/2019/06/opal_green-256x236.png"),
    ("Mystic Green", "PLA", "https://www.prusa3d.com/product/prusament-premium-pla-mystic-green-1kg-2/",
     "https://prusament.com/wp-content/uploads/2018/12/mystic_green_split-256x236.png"),
    ("Simply Green", "PLA", "https://www.prusa3d.com/product/prusament-pla-simply-green-1kg/",
     "https://prusament.com/wp-content/uploads/2021/12/prusament_pla_simply_green-256x236.png"),
    ("Galaxy Green", "PLA", "https://www.prusa3d.com/product/prusament-pla-galaxy-green-1kg/",
     "https://prusament.com/wp-content/uploads/2021/09/galaxy_green_produkt_tr_reduced-256x236.png"),
    ("Army Green", "PLA", "https://www.prusa3d.com/product/prusament-pla-army-green-1kg/",
     "https://prusament.com/wp-content/uploads/2018/09/green-256x236.png"),
    ("Lime Green (Blend)", "PLA", "https://www.prusa3d.com/product/prusament-pla-lime-green-blend-970g/",
     "https://prusament.com/wp-content/uploads/2020/06/lime_green-1-256x236.png"),
    ("Electric Green", "PLA", "https://www.prusa3d.com/cs/produkt/prusament-pla-electric-green-1kg-nfc/",
     "https://www.prusa3d.com/content/images/product/ce55fca2-4631-44c6-b37c-5d1ab9888f2d.png"),
    ("Emerald Green", "PLA", "https://www.prusa3d.com/cs/produkt/prusament-pla-emerald-green-1kg-nfc/",
     "https://www.prusa3d.com/content/images/product/4b4c0f4b-be7c-48ac-acb5-4230a5c373a5.png"),
    # PETG
    ("Sky Blue", "PETG", "https://www.prusa3d.com/product/prusament-petg-sky-blue-1kg-nfc",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2025/11/9f5f81e9-dbc8-4320-906e-09748375d52b-256x236.jpg"),
    ("Chalky Blue", "PETG", "https://www.prusa3d.com/product/prusament-petg-chalky-blue-1kg/",
     "https://prusament.com/wp-content/uploads/2020/09/chalky_blue-256x236.png"),
    ("Ocean Blue", "PETG", "https://www.prusa3d.com/product/prusament-petg-ocean-blue-1kg/",
     "https://prusament.com/wp-content/uploads/2020/10/ocean_blue-256x236.png"),
    ("Pistachio Green", "PETG", "https://www.prusa3d.com/product/prusament-petg-pistachio-green-1kg/",
     "https://prusament.com/wp-content/uploads/2020/07/pistacio_green-1-256x236.png"),
    ("Jungle Green", "PETG", "https://www.prusa3d.com/product/prusament-petg-jungle-green-1kg/",
     "https://prusament.com/wp-content/uploads/2020/10/jungle_green-256x236.png"),
    ("Prusa Pro Green", "PETG", "https://www.prusa3d.com/product/prusament-petg-prusa-pro-green-1kg/",
     "https://prusament.com/wp-content/uploads/2025/04/eb1bba91-petg-prusament-green-1.jpg"),
]

print("\n=== Prusament ===")
for color, mat, url, img_url in PRUSAMENT:
    local_name = f"prusament-{mat.lower()}-{color.lower().replace(' ','-').replace('(','').replace(')','')}.jpg"
    local = download_image(img_url, local_name, referer="https://prusament.com/")
    results.append({"slug": url.rsplit('/',2)[-2] if url.endswith('/') else url.rsplit('/',1)[-1],
                    "brand": "Prusament", "material": mat, "color_name": color, "shop": "Prusa3D",
                    "url": url, "image_url": img_url, "local_image": local,
                    "stock": "Skladem"})
    print(f"OK  Prusament   {mat:6s} {color:28s} {local or '!'}")
    time.sleep(0.2)

# ============ 3. 3DJake Fiberlogy =================
JAKE = [
    # (slug, name, material)
    ("easy-pla-pastel-mint",       "Fiberlogy Easy PLA Pastel Mint",  "PLA"),
    ("easy-petg-pastel-mint",      "Fiberlogy Easy PETG Pastel Mint", "PETG"),
    ("easy-pla-pastel-blue",       "Fiberlogy Easy PLA Pastel Blue",  "PLA"),
    ("easy-petg-pastel-blue",      "Fiberlogy Easy PETG Pastel Blue", "PETG"),
    ("easy-pla-green",             "Fiberlogy Easy PLA Green",        "PLA"),
    ("easy-petg-green",            "Fiberlogy Easy PETG Green",       "PETG"),
    ("easy-pla-light-blue",        "Fiberlogy Easy PLA Light Blue",   "PLA"),
    ("easy-petg-light-blue",       "Fiberlogy Easy PETG Light Blue",  "PETG"),
    ("easy-pla-mint",              "Fiberlogy Easy PLA Mint",         "PLA"),
    ("easy-petg-mint",             "Fiberlogy Easy PETG Mint",        "PETG"),
]

print("\n=== 3DJake Fiberlogy ===")
for slug, name, mat in JAKE:
    url = f"https://www.3djake.cz/fiberlogy/{slug}"
    try:
        html = fetch(url)
    except urllib.error.HTTPError as e:
        print(f"FAIL  {slug}  HTTP {e.code}")
        continue
    except Exception as e:
        print(f"FAIL  {slug}  ({e})")
        continue
    # og:image
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    img_url = m.group(1) if m else None
    local = None
    if img_url:
        ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1] or ".jpg"
        local_name = f"fiberlogy-{slug}{ext}"
        local = download_image(img_url, local_name, referer="https://www.3djake.cz/")
    # Pouze pokud fotka opravdu existuje
    if local:
        results.append({"slug": slug, "brand": "Fiberlogy", "material": mat,
                        "color_name": name.replace("Fiberlogy Easy ", "").replace(f"{mat} ", ""),
                        "shop": "3DJake", "url": url, "image_url": img_url, "local_image": local,
                        "stock": "Skladem"})
        print(f"OK  Fiberlogy   {mat:6s} {name:38s} {local}")
    else:
        print(f"skip  {slug}  (no image)")
    time.sleep(0.3)

# Uložit jako přírůstek
with open(f"{DATA}/filaments_raw_more.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(f"\nUlozeno {len(results)} nových záznamů -> data/filaments_raw_more.json")
