"""فحص آلي لصور الكنز (قراءة بس). python3 treasure_image_scan.py <img_dir> <part> <parts> <out.json.gz>
لكل صورة: المقاس، الوضوح، نسبة الفراغ، بصمة الصورة، بصمة الأركان الأربعة (لكشف شعار متكرر)، والنص المقروء (لكشف شعارات وأسعار واسم مختلف).
اللوج أعداد بس (الريبو عام)."""
import gzip, json, os, sys, zlib
from multiprocessing import Pool
import numpy as np, pytesseract
from PIL import Image, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = False

def dh(g, n=8):
    a = np.asarray(g.resize((n + 1, n), Image.LANCZOS), dtype=np.int16); b = (a[:, 1:] > a[:, :-1]).flatten()
    return "%0*x" % (n * n // 4, int("".join("1" if x else "0" for x in b), 2))

def one(p):
    r = {"f": os.path.basename(p), "b": os.path.getsize(p)}
    try:
        im = Image.open(p); r["fmt"] = im.format; im.load()
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); im = Image.alpha_composite(bg, im)
        im = im.convert("RGB"); w, h = im.size; r["w"], r["h"] = w, h
        s = im.copy(); s.thumbnail((512, 512)); a = np.asarray(s, dtype=np.float32); g = a.mean(2)
        edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]); bgc = np.median(edge, 0); r["bg"] = [int(x) for x in bgc]
        m = np.abs(a - bgc).max(2) > 18; r["fill"] = round(float(m.mean()), 3)
        if m.any():
            ys, xs = np.where(m); r["box"] = [round(float(v), 3) for v in (xs.min() / g.shape[1], ys.min() / g.shape[0], xs.max() / g.shape[1], ys.max() / g.shape[0])]
        lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
        r["sharp"] = round(float(lap[m[1:-1, 1:-1]].var()) if m[1:-1, 1:-1].any() else 0.0, 1); r["std"] = round(float(g.std()), 1)
        G = Image.fromarray(g.astype(np.uint8)); r["dh"] = dh(G); W, H = G.size; c = max(8, int(min(W, H) * .2)); r["cor"] = []
        for x, y in ((0, 0), (W - c, 0), (0, H - c), (W - c, H - c)):
            q = G.crop((x, y, x + c, y + c)); r["cor"].append(dh(q) if np.asarray(q).std() > 6 else "")
        o = im.copy()
        if max(w, h) > 900: o.thumbnail((900, 900))
        elif max(w, h) < 600: o = o.resize((w * 2, h * 2), Image.LANCZOS)
        t = pytesseract.image_to_data(o, lang="eng+ara", config="--psm 11 --oem 1", output_type=pytesseract.Output.DICT, timeout=25)
        r["t"] = " ".join(x for x, k in zip(t["text"], t["conf"]) if x.strip() and float(k) > 45)[:500]
    except Exception as e: r["err"] = type(e).__name__
    return r

if __name__ == "__main__":
    d, k, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    fs = sorted(x for x in os.listdir(d) if zlib.crc32(x.encode()) % n == k); print("صور الجزء:", len(fs), flush=True)
    R = []
    with Pool(os.cpu_count()) as p:
        for i, r in enumerate(p.imap_unordered(one, [os.path.join(d, x) for x in fs], chunksize=8), 1):
            R.append(r)
            if i % 1000 == 0: print(i, flush=True)
    json.dump(R, gzip.open(out, "wt", encoding="utf-8"), ensure_ascii=False); print("تم", len(R), "أخطاء", sum("err" in r for r in R))
