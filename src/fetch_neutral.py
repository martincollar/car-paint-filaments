"""Doplnit filamenty ostatních barev (beige, brown, white, black, grey, red, yellow, orange)
pro Hudson Toro Red, Honey Cream, Pearl Gray, Ebony Black apod."""
import re, sys, os, json, urllib.parse, time
import urllib.request

OUT = "/Users/mkolar/Projects/car-paint-filaments/filaments/sources"
DATA = "/Users/mkolar/Projects/car-paint-filaments/filaments/data"
UA = "Mozilla/5.0"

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

results = []

# ============ Prusament remaining colors =================
PRUSAMENT_MORE = [
    # PLA — béžové/hnědé/bílé/šedé/černé/červené/žluté/oranžové/růžové/fialové
    ("Noctua Beige", "PLA", "https://www.prusa3d.com/product/prusament-pla-noctua-beige-1kg-nfc/",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2025/12/7f401b4e-noctua-beige-fan-transparent.png"),
    ("Noctua Brown", "PLA", "https://www.prusa3d.com/product/prusament-pla-noctua-brown-1kg-nfc/",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2025/12/60ddab82-noctua-brown-fan-transparent.png"),
    ("Pristine White", "PLA", "https://www.prusa3d.com/product/prusament-pla-pristine-white-1kg/",
     "https://prusament.com/wp-content/uploads/2023/01/pla_white_produkt_tr-256x236.png"),
    ("Vanilla White", "PLA", "https://www.prusa3d.com/product/prusament-pla-vanilla-white-1kg/",
     "https://prusament.com/wp-content/uploads/2018/09/VanillaWhite-256x236.png"),
    ("Pearl White (Blend)", "PLA", "https://www.prusa3d.com/product/prusament-pla-pearl-white-blend-970g/",
     "https://prusament.com/wp-content/uploads/2022/04/pearl_white_product_trans-256x236.png"),
    ("Jet Black", "PLA", "https://shop.prusa3d.com/prusament/959-prusament-pla-jet-black-1kg.html",
     "https://prusament.com/wp-content/uploads/2018/09/jet_black-256x236.png"),
    ("Prusa Galaxy Black", "PLA", "https://www.prusa3d.com/product/prusament-pla-prusa-galaxy-black-1kg/",
     "https://prusament.com/wp-content/uploads/2023/04/galaxy_black_produkt_tr-256x236.png"),
    ("Gentleman's Grey", "PLA", "https://www.prusa3d.com/product/prusament-pla-gentleman-s-grey-1kg/",
     "https://prusament.com/wp-content/uploads/2022/10/gentlemans_grey_update_2-1-256x236.png"),
    ("Marble Grey", "PLA", "https://www.prusa3d.com/product/prusament-pla-marble-grey-1kg/",
     "https://prusament.com/wp-content/uploads/2022/05/pla_marble_grey_spool-256x236.png"),
    ("Gravity Grey", "PLA", "https://www.prusa3d.com/product/prusament-pla-gravity-grey-1kg/",
     "https://prusament.com/wp-content/uploads/2021/08/gravity_grey-256x236.png"),
    ("Anthracite Grey", "PLA", "https://www.prusa3d.com/product/prusament-pla-anthracite-grey-1kg",
     "https://prusament.com/wp-content/uploads/2025/10/16cc98bc-9783-471a-998a-e91468ed78d8.jpg"),
    ("Galaxy Silver", "PLA", "https://www.prusa3d.com/product/prusament-pla-galaxy-silver-1kg/",
     "https://prusament.com/wp-content/uploads/2018/07/prusament_web_silver-256x236.png"),
    ("Pearl Mouse", "PLA", "https://www.prusa3d.com/product/prusament-pla-pearl-mouse-1kg/",
     "https://prusament.com/wp-content/uploads/2018/09/PearlMouse-1-256x236.png"),
    ("Mystic Brown", "PLA", "https://www.prusa3d.com/product/prusament-premium-pla-mystic-brown-1kg-2/",
     "https://prusament.com/wp-content/uploads/2018/09/mystic_brown_split-256x236.png"),
    ("Viva La Bronze (Blend)", "PLA", "https://www.prusa3d.com/product/prusament-pla-viva-la-bronze-blend-970g/",
     "https://prusament.com/wp-content/uploads/2020/11/viva_la_bronze-256x236.png"),
    ("Oh My Gold (Blend)", "PLA", "https://www.prusa3d.com/product/prusament-pla-oh-my-gold-blend-970g/",
     "https://prusament.com/wp-content/uploads/2020/11/oh_my_gold-256x236.png"),
    ("Prusa Orange", "PLA", "https://www.prusa3d.com/product/prusament-pla-prusa-orange-1kg/",
     "https://prusament.com/wp-content/uploads/2018/09/prusa_orange-1-256x236.png"),
    ("Pineapple Yellow", "PLA", "https://shop.prusa3d.com/prusament/1078-prusament-pla-pineapple-yellow-1kg.html",
     "https://prusament.com/wp-content/uploads/2018/09/pineapple_yellow-256x236.png"),
    ("Lipstick Red", "PLA", "https://www.prusa3d.com/product/prusament-pla-lipstick-red-1kg/",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2023/10/3c013741-pla-lipstick-red-product-256x236.jpeg"),
    ("Galaxy Red", "PLA", "https://www.prusa3d.com/product/prusament-pla-galaxy-red-1kg/",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2025/02/c049bff9-obrazek_2025-02-05_125945831-256x236.png"),
    ("Ms. Pink (Blend)", "PLA", "https://www.prusa3d.com/product/prusament-pla-ms-pink-blend-970g/",
     "https://prusament.com/wp-content/uploads/2018/09/Prusament_PINK_lion_v4-256x236.png"),
    ("Galaxy Purple", "PLA", "https://www.prusa3d.com/product/prusament-pla-galaxy-purple-1kg/",
     "https://prusament.com/wp-content/uploads/2019/05/purple-256x236.png"),
    ("Natural", "PLA", "https://www.prusa3d.com/product/prusament-pla-natural-1kg/",
     "https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-prusament-prod/2025/02/95bff7d3-obrazek_2025-02-05_130832087-256x236.png"),
    # PETG — základní
    ("Signal White", "PETG", "https://www.prusa3d.com/product/prusament-petg-signal-white-1kg/",
     "https://prusament.com/wp-content/uploads/2020/06/signal_white-256x236.png"),
    ("Urban Grey", "PETG", "https://www.prusa3d.com/product/prusament-petg-urban-grey-1kg/",
     "https://prusament.com/wp-content/uploads/2019/02/urban_grey-256x236.png"),
    ("Anthracite Grey", "PETG", "https://www.prusa3d.com/product/prusament-petg-anthracite-grey-1kg/",
     "https://prusament.com/wp-content/uploads/2022/09/antracit_grey_new-256x236.png"),
    ("Jet Black", "PETG", "https://www.prusa3d.com/product/prusament-petg-jet-black-1kg/",
     "https://prusament.com/wp-content/uploads/2018/11/jet_black-256x236.png"),
    ("Matte Black", "PETG", "https://www.prusa3d.com/product/prusament-petg-matte-black-1kg/",
     "https://prusament.com/wp-content/uploads/2022/12/matte_black_tr-256x236.png"),
    ("Mango Yellow", "PETG", "https://www.prusa3d.com/product/prusament-petg-mango-yellow-1kg/",
     "https://prusament.com/wp-content/uploads/2020/10/mango_yellow-256x236.png"),
    ("Yellow Gold", "PETG", "https://www.prusa3d.com/product/prusament-petg-yellow-gold-1kg/",
     "https://prusament.com/wp-content/uploads/2019/06/gold-256x236.png"),
    ("Prusa Orange", "PETG", "https://www.prusa3d.com/product/prusament-petg-prusa-orange-1kg/",
     "https://prusament.com/wp-content/uploads/2018/11/prusa_orange-256x236.png"),
    ("Terracotta Light", "PETG", "https://www.prusa3d.com/product/prusament-petg-terracotta-light-1kg/",
     "https://prusament.com/wp-content/uploads/2020/08/terracotta_light-256x236.png"),
    ("Lipstick Red", "PETG", "https://www.prusa3d.com/product/prusament-petg-lipstick-red-1kg/",
     "https://prusament.com/wp-content/uploads/2021/06/lipstick_red-256x236.png"),
    ("Carmine Red Transparent", "PETG", "https://www.prusa3d.com/product/prusament-petg-carmine-red-transparent-1kg/",
     "https://prusament.com/wp-content/uploads/2019/02/carmine_red2-256x236.png"),
    ("Clear", "PETG", "https://www.prusa3d.com/product/prusament-petg-clear-1kg/",
     "https://prusament.com/wp-content/uploads/2020/02/clear-256x236.png"),
]

print("=== Prusament more colors ===")
for color, mat, url, img_url in PRUSAMENT_MORE:
    local_name = f"prusament-{mat.lower()}-{color.lower().replace(' ','-').replace('(','').replace(')','').replace(chr(39),'')}.jpg"
    local = download_image(img_url, local_name, referer="https://prusament.com/")
    if local:
        results.append({"slug": local_name.replace('.jpg',''), "brand": "Prusament", "material": mat,
                        "color_name": color, "shop": "Prusa3D",
                        "url": url, "image_url": img_url, "local_image": local,
                        "stock": "Skladem"})
        print(f"OK   {mat:6s} {color:30s} {local}")

# ============ Smart3D základní barvy (nejpopulárnější Lume) =================
SMART3D_MORE = [
    # Lume + některé další — základní barvy
    ("filament-lume-pla-cervena-1-75-mm-1-kg",             "LUME", "PLA+", "Red"),
    ("filament-lume-petg-cervena-1-75-mm-1-kg",            "LUME", "PETG", "Red"),
    ("filament-lume-pla-vinove-cervena-1-75-mm-1-kg",      "LUME", "PLA+", "Wine Red"),
    ("filament-lume-petg-vinove-cervena-1-75-mm-1-kg",     "LUME", "PETG", "Wine Red"),
    ("filament-lume-pla-oranzova-1-75-mm-1-kg",            "LUME", "PLA+", "Orange"),
    ("filament-lume-petg-oranzova-1-75-mm-1-kg",           "LUME", "PETG", "Orange"),
    ("filament-lume-pla-zluta-1-75-mm-1-kg",               "LUME", "PLA+", "Yellow"),
    ("filament-lume-petg-zluta-1-75-mm-1-kg",              "LUME", "PETG", "Yellow"),
    ("filament-lume-pla-bezova-1-75-mm-1-kg",              "LUME", "PLA+", "Beige"),
    ("filament-lume-petg-bezova-1-75-mm-1-kg",             "LUME", "PETG", "Beige"),
    ("filament-lume-pla-hneda-1-75-mm-1-kg",               "LUME", "PLA+", "Brown"),
    ("filament-lume-petg-hneda-1-75-mm-1-kg",              "LUME", "PETG", "Brown"),
    ("filament-lume-pla-seda-1-75-mm-1-kg",                "LUME", "PLA+", "Gray"),
    ("filament-lume-petg-seda-1-75-mm-1-kg",               "LUME", "PETG", "Gray"),
    ("filament-lume-pla-svetle-seda-1-75-mm-1-kg",         "LUME", "PLA+", "Light Gray"),
    ("filament-lume-petg-svetle-seda-1-75-mm-1-kg",        "LUME", "PETG", "Light Gray"),
    ("filament-lume-pla-cerna-1-75-mm-1-kg",               "LUME", "PLA+", "Black"),
    ("filament-lume-petg-cerna-1-75-mm-1-kg",              "LUME", "PETG", "Black"),
    ("filament-lume-pla-bila-1-75-mm-1-kg",                "LUME", "PLA+", "White"),
    ("filament-lume-petg-bila-1-75-mm-1-kg",               "LUME", "PETG", "White"),
    # Aurapol special pastel/premium
    ("filament-aurapol-pla-pastel-cream-1-75-mm-1-kg",     "AURAPOL", "PLA", "Pastel Cream"),
    ("filament-aurapol-pla-pastel-peach-1-75-mm-1-kg",     "AURAPOL", "PLA", "Pastel Peach"),
    ("filament-aurapol-pla-honey-1-75-mm-1-kg",            "AURAPOL", "PLA", "Honey"),
    ("filament-aurapol-pla-dirty-silver-1-75-mm-1-kg",     "AURAPOL", "PLA", "Dirty Silver"),
    ("filament-aurapol-petg-cream-1-75-mm-1-kg",           "AURAPOL", "PETG", "Cream"),
    ("filament-aurapol-pla-vintage-ivory-1-75-mm-1-kg",    "AURAPOL", "PLA", "Vintage Ivory"),
]

def extract_main_image(html):
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    if m: return m.group(1)
    m = re.search(r'<img[^>]+src="(https://smart3d\.s2\.cdn-upgates\.com/[^"]+\.(?:png|jpg|jpeg|webp))"', html)
    return m.group(1) if m else None

def extract_stock_smart3d(html):
    for key in ["Není skladem", "Vyprodáno", "Skladem", "Objednávce", "Dostupné"]:
        if key in html: return key
    return None

print("\n=== Smart3D neutral colors ===")
for slug, brand, mat, color in SMART3D_MORE:
    url = f"https://www.smart3d.cz/p/{slug}"
    try:
        html = fetch(url)
    except Exception as e:
        print(f"skip  {slug}  ({type(e).__name__})")
        continue
    img_url = extract_main_image(html)
    stock = extract_stock_smart3d(html)
    local = None
    if img_url:
        ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1] or ".png"
        local = f"{slug}{ext}"
        download_image(img_url, local, referer="https://www.smart3d.cz/")
    if local:
        results.append({"slug": slug, "brand": brand, "material": mat, "color_name": color,
                        "shop": "Smart3D", "url": url, "image_url": img_url, "local_image": local,
                        "stock": stock})
        print(f"OK   {brand:12s} {mat:6s} {color:28s}")
    time.sleep(0.2)

# Uložit přírůstek
with open(f"{DATA}/filaments_raw_neutral.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(f"\nUlozeno {len(results)} nových záznamů")
