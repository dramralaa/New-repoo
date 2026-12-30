"""كتالوج شركة رسمي: يلاقي صفحات أكواد محددة ويطلع قصة حوالين كل كود. اللوج أعداد بس."""
import json, os, re, subprocess, sys, urllib.request
import fitz
D = "x/to_3pi/v240_treasure_fill_2026-12-30/pages"; os.makedirs(D + "/cat", exist_ok=True); out = []
for n, c in enumerate(json.load(open(D + "/catalog.json"))):
    try: b = urllib.request.urlopen(urllib.request.Request(c["url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=180).read()
    except Exception as e: print("ما فتحش", n, type(e).__name__, getattr(e, "code", "")); continue
    d = fitz.open(stream=b, filetype="pdf"); print("كتالوج", n, "صفحات", len(d), "ميجا", len(b) >> 20)
    for i, p in enumerate(d):
        t = p.get_text()
        for s in c["codes"]:
            if re.search(r"(?<!\d)" + re.escape(s) + r"(?!\d)", t):
                f = f"{n}_{i}.jpg"; q = p.search_for(s)
                if not os.path.exists(f"{D}/cat/{f}"): p.get_pixmap(dpi=200).save(f"{D}/cat/{f}", jpg_quality=88)
                out.append(dict(cat=n, page=i, code=s, f=f, at=[list(r) for r in q[:3]], w=p.rect.width, h=p.rect.height, text=t[:3000]))
json.dump(out, open(D + "/cat.json", "w"), ensure_ascii=False, indent=0); print("نتايج", len(out), "أكواد", len({o["code"] for o in out}))
