"""عينة صور من كل متجر عام في ورقة واحدة لفحص الشعارات بالعين. اللوج أعداد بس."""
import csv, glob, gzip, io, os, random, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
P = "x/to_3pi/v240_treasure_fill_2026-12-30/"; K = 14; W = 150; random.seed(7)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"}
def img(u):
    p = urllib.parse.urlsplit(u); u = urllib.parse.urlunsplit(p._replace(path=urllib.parse.quote(p.path, safe="/%:@+,;=~!$&'()*")))
    b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read(9_000_000); i = Image.open(io.BytesIO(b)); s = i.size; i = i.convert("RGBA"); g = Image.new("RGB", i.size, "white"); g.paste(i, mask=i.split()[3]); g.thumbnail((W - 4, W - 4)); return g, s
def row(f):
    R = [r for r in csv.DictReader(gzip.open(f, "rt", encoding="utf-8")) if r["images"]]; n = os.path.basename(f)[:-7]
    if len(R) < 100: return None
    o, sm = Image.new("RGB", (W * K, W + 16), "white"), 0; d = ImageDraw.Draw(o); ok = 0
    for j, r in enumerate(random.sample(R, K)):
        try: g, s = img(r["images"].split("|")[0]); o.paste(g, (j * W, 16)); ok += 1; sm += min(s) < 500
        except Exception as e: d.text((j * W, 60), type(e).__name__, fill="red")
        time.sleep(1.5)
    d.text((3, 2), f"{n}  n={len(R)}  small(<500)={sm}/{ok}", fill="red"); print(n, len(R), ok, "صغيرة", sm, flush=True); return o
with ThreadPoolExecutor(12) as ex: S = [s for s in ex.map(row, sorted(glob.glob(P + "stores/*.csv.gz"))) if s]
os.makedirs(P + "check", exist_ok=True)
for q in range(0, len(S), 9):
    im = Image.new("RGB", (W * K, (W + 16) * len(S[q:q + 9])), "white")
    for i, s in enumerate(S[q:q + 9]): im.paste(s, (0, i * (W + 16)))
    im.save(f"{P}check/stores_{q // 9}.jpg", quality=80)
