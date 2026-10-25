"""Export a root-page tile as one PNG per colour and a looping GIF (for posting, e.g. Facebook).

The tile recolours itself in the browser, so it is captured from the built site/index.html in headless Chrome:
hovering the tile steps through its palette every 1.1 s, and each step is photographed once the crossfade is done.
Needs `playwright` + `pillow` (not in requirements.txt; install them in a scratch venv) and Google Chrome.

Usage: python scripts/export_tile_gif.py [--car doppler] [--out exports] [--width 1080] [--ms 1100]
"""
import argparse, functools, http.server, io, threading
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAD = 70          # the car, ribbon and stars spill over the tile frame


def serve(folder):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
    handler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--car", default="doppler")
    ap.add_argument("--out", default="exports")
    ap.add_argument("--width", type=int, default=1080, help="GIF width in px (PNGs stay at full 2x size)")
    ap.add_argument("--ms", type=int, default=1100, help="time each colour is shown in the GIF")
    a = ap.parse_args()
    out = ROOT / a.out
    out.mkdir(exist_ok=True)
    for old in out.glob(f"{a.car}-tile*"):             # the order is shuffled per visit, so file numbers change
        old.unlink()

    srv = serve(ROOT / "site")
    shots = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": 1000, "height": 1100}, device_scale_factor=2)
        pg.goto(f"http://127.0.0.1:{srv.server_port}/")
        tile = pg.locator(f'.tile[data-car="{a.car}"]')
        tile.scroll_into_view_if_needed()
        pg.wait_for_selector(f'.tile[data-car="{a.car}"].ready')
        pg.wait_for_timeout(3000)                      # the page pre-renders every palette colour
        pg.evaluate("""el => {                       // hide the rest of the page: only the tile (and its overflow) is photographed
            document.body.style.paddingTop = '100px';      // room above the tile for the star
            const keep = new Set(); for (let n = el; n; n = n.parentElement) keep.add(n);
            document.querySelectorAll('body *').forEach(n => { if (!keep.has(n) && !el.contains(n)) n.style.visibility = 'hidden'; });
        }""", tile.element_handle())
        tile.scroll_into_view_if_needed()
        box = tile.bounding_box()
        clip = {"x": max(0, box["x"] - PAD), "y": max(0, box["y"] - PAD),
                "width": box["width"] + 2 * PAD, "height": box["height"] + 2 * PAD}
        pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)   # mouseenter: next colour at once
        last = None
        for _ in range(400):                           # poll; photograph 600 ms after each change (crossfade is 380 ms)
            pg.wait_for_timeout(100)
            label = tile.locator(".tile-label").inner_text().strip()
            if label == last:
                continue
            if shots and label == shots[0][0]:
                break                                  # the first colour came round again: one full loop
            last = label
            pg.wait_for_timeout(600)
            shots.append((label, Image.open(io.BytesIO(pg.screenshot(clip=clip))).convert("RGB")))
        b.close()
    srv.shutdown()

    # resting colour first: the loop the tile shows is palette[1..n-1], palette[0]
    shots = shots[-1:] + shots[:-1]
    for n, (label, im) in enumerate(shots, 1):
        name = "".join(c.lower() if c.isascii() and c.isalnum() else "-" for c in label)
        im.save(out / f"{a.car}-tile-{n:02d}-{'-'.join(name.split('-'))[:40].strip('-')}.png")
    h = round(shots[0][1].height * a.width / shots[0][1].width)
    small = [im.resize((a.width, h), Image.LANCZOS) for _, im in shots]
    # one shared palette keeps the background from flickering between frames
    sheet = Image.new("RGB", (a.width, h * len(small)))
    for i, im in enumerate(small):
        sheet.paste(im, (0, i * h))
    pal = sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    frames = [im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for im in small]
    gif = out / f"{a.car}-tile.gif"
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=a.ms, loop=0, optimize=True)
    print(f"{len(shots)} colours: {[l for l, _ in shots]}\n{gif} {gif.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
