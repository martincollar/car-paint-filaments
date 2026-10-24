"""Fetch Na3D FIBER3D PLA+ color thumbnails from the single product page.

Na3D sells the whole FIBER3D PLA+ line as one product with many color photos;
we treat each photo as its own filament entry and name it after the color list
printed on the page.
"""
import re, sys, os, json, time, urllib.request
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

# (url_suffix, color_name, material)
# Picks the best-looking "1" photo per color. These are the pla-nove/ series.
PRODUCTS = [
    ("files/shop/filament/pla-nove/pla-grey-1.jpeg",      "Grey", "PLA+"),
    ("files/shop/filament/pla-nove/pla-red-1.jpeg",       "Red", "PLA+"),
    ("files/shop/filament/pla-nove/pla-rainbow-1.jpeg",   "Rainbow", "PLA+"),
    ("files/shop/filament/pla-nove/pla-transparent-1.jpeg","Transparent", "PLA+"),
    ("files/shop/filament/pla-nove/pla-new-orange-1.jpeg","Orange", "PLA+"),
    ("files/shop/filament/pla-nove/orange-1.jpeg",        "Orange (classic)", "PLA+"),
    ("files/shop/filament/nase-fotky/green-1.jpg",        "Green", "PLA+"),
    ("files/shop/filament/nase-fotky/white-1.jpg",        "White", "PLA+"),
    ("files/shop/filament/prasata/white.jpg",             "White (studio)", "PLA+"),
    ("files/shop/filament/prasata/black.jpg",             "Black", "PLA+"),
    ("files/fiber3d/pla-olive-green.jpg",                 "Olive Green", "PLA+"),
    ("files/fiber3d/pla-olive.jpg",                       "Olive", "PLA+"),
    ("files/shop/4-2022/pla---yellow-mnova-2.jpg",        "Yellow", "PLA+"),
    ("files/shop/3-2023/pla---matt---blue.jpg",           "Matt Blue", "PLA+"),
]

PRODUCT_URL = "https://www.na3d.cz/p/2443/fiber3d-pla-filament-175-mm-1kg"
BASE = "https://www.na3d.cz/"

results = []
for suffix, color, mat in PRODUCTS:
    img_url = f"{BASE}resize/e/800/800/{suffix}"
    local_name = f"na3d-fiber3d-{color.lower().replace(' ','-').replace('(','').replace(')','')}.jpg"
    local = OUT / local_name
    try:
        if not local.exists():
            local.write_bytes(fetch(img_url, binary=True, referer=PRODUCT_URL))
        results.append({"slug": f"fiber3d-pla-{color.lower().replace(' ','-')}", "brand": "FIBER3D",
                        "material": mat, "color_name": color, "shop": "Na3D",
                        "url": PRODUCT_URL, "image_url": img_url, "local_image": local_name,
                        "stock": "?"})
        print(f"OK  {mat:5s} {color:25s} {local_name}")
    except Exception as e:
        print(f"FAIL {color}: {e}")
    time.sleep(0.2)

(DATA / "filaments_raw_na3d.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"\n{len(results)} Na3D FIBER3D products")
