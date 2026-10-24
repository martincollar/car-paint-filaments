"""Fetch Filament PM (filament-pm.cz) PLA/PETG line.
Produces filaments/data/filaments_raw_filament_pm.json + photos.
"""
import re, sys, os, json, urllib.parse, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import config

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"
OUT  = config.FILAMENTS_SOURCES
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
        print(f"  IMG fail: {e}"); return None

# Product slugs (/<slug>/p<id>) with chosen name/material
PRODUCTS = [
    ("pla-bila-1-75-mm-1-kg/p61",         "PLA",  "White"),
    ("pla-cerna-1-75-mm-1-kg/p85",        "PLA",  "Black"),
    ("pla-envy-green-1-75-mm-1-kg/p325",  "PLA",  "Envy Green"),
    ("pla-graphite-black-1-75-mm-1-kg/p299","PLA","Graphite Black"),
    ("pla-metallic-violet-1-75-mm-1-kg/p71","PLA","Metallic Violet"),
    ("pla-marblejet-light-1-75-mm-0-5-kg/p164","PLA","Marblejet Light"),
    ("pla-transparentni-1-75-mm-1-kg/p60","PLA",  "Transparent"),
    ("pla-navy-blue-1-75-mm-1-kg/p397",   "PLA",  "Navy Blue"),
    ("pla-race-red-1-75-mm-1-kg/p399",    "PLA",  "Race Red"),
    ("pla-iron-grey-1-75-mm-1-kg/p363",   "PLA",  "Iron Grey"),
    ("pla-viva-magenta-1-75-mm-1-kg/p322","PLA",  "Viva Magenta"),
    ("pla-woodjet-natur-1-75-mm-0-5-kg/p269","PLA","Woodjet Natur"),
    ("pla-lithophane-1-75-mm-1-kg/p320",  "PLA",  "Lithophane"),
    ("pla-skin-edice-skin-477c-1-75-mm-1-kg/p308","PLA","Skin 477C"),
    ("pla-skin-edice-skin-478c-1-75-mm-1-kg/p309","PLA","Skin 478C"),
    ("pla-skin-edice-skin-479c-1-75-mm-1-kg/p310","PLA","Skin 479C"),
    ("pla-skin-edice-skin-480c-1-75-mm-1-kg/p311","PLA","Skin 480C"),
    # PETG
    ("petg-zelena-1-75-mm-1-kg/p327",     "PETG", "Green"),
    ("petg-zluta-1-75-mm-1-kg/p49",       "PETG", "Yellow"),
    ("petg-transparentni-oranzova-1-75-mm-1-kg/p286","PETG","Orange Transparent"),
    ("petg-frjet-samozhasivy-bila-1-75-mm-0-5-kg/p166","PETG","FR-jet White"),
    ("petg-metalicka-edice-zabi-zlato-1-75-mm-1-kg/p345","PETG","Frog Gold"),
    ("petg-metalicka-edice-kavova-bronzova-1-75-mm-1kg/p346","PETG","Coffee Bronze"),
    ("petg-metalicka-edice-bridlicova-stribrna-1-75-mm-1kg/p347","PETG","Slate Silver"),
]

def extract_main_image(html):
    m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html)
    if m: return m.group(1)
    m = re.search(r'<img[^>]+src="([^"]+)"[^>]*(?:class="[^"]*(?:product|photo|main)[^"]*"|id="main[^"]*")', html)
    return m.group(1) if m else None

results = []
for slug, mat, color in PRODUCTS:
    url = f"https://www.filament-pm.cz/{slug}"
    try: html = fetch(url, referer="https://www.filament-pm.cz/")
    except Exception as e: print(f"FAIL  {slug}  ({type(e).__name__})"); continue
    img_url = extract_main_image(html)
    if img_url and img_url.startswith("/"):
        img_url = "https://www.filament-pm.cz" + img_url
    local = None
    if img_url:
        ext = os.path.splitext(urllib.parse.urlparse(img_url).path)[1] or ".jpg"
        slug_short = slug.split("/")[0]
        local = f"filamentpm-{mat.lower()}-{slug_short}{ext}"
        download_image(img_url, local, referer=url)
    if local:
        results.append({"slug": slug.split("/")[-1], "brand": "Filament PM", "material": mat, "color_name": color,
                        "shop": "FilamentPM", "url": url, "image_url": img_url, "local_image": local,
                        "stock": "?"})
        print(f"OK  {mat:4s} {color:28s} {local}")
    time.sleep(0.3)

(DATA / "filaments_raw_filament_pm.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\n{len(results)} Filament PM products")
