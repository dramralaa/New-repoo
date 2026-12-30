"""كتالوج شركة رسمي: يلاقي صفحات أكواد محددة ويطلع قصة حوالين كل كود. اللوج أعداد بس."""
import json, os, re, subprocess, sys, urllib.request
import fitz
D = "x/to_3pi/v240_treasure_fill_2026-12-30/pages"; os.makedirs(D + "/cat", exist_ok=True); out = []
for n, c in enumerate(json.load(open(D + "/catalog.json"))):
    r = subprocess.run(["curl", "-sSfL", "--http1.1", "-A", "Mozilla/5.0", "--retry", "8", "--retry-all-errors", "-C", "-", "--max-time", "150", "-o", f"c{n}.pdf", c["url"]], capture_output=True, text=True)
    if r.returncode: print("ما فتحش", n, r.stderr[-120:]); continue
    b = open(f"c{n}.pdf", "rb").read()
    d = fitz.open(stream=b, filetype="pdf"); print("كتالوج", n, "صفحات", len(d), "ميجا", len(b) >> 20)
    for k in c.get("crops", []):  # قصة بدقة عالية: page, box بالنقط, f
        z = 432; d[k["page"]].get_pixmap(dpi=z, clip=fitz.Rect(*k["box"])).save(f"{D}/cat/{k['f']}", jpg_quality=92); print("قصة", k["f"])
    for i, p in enumerate(d):
        t = p.get_text()
        for s in c["codes"]:
            if re.search(r"(?<!\d)" + re.escape(s) + r"(?!\d)", t):
                f = f"{n}_{i}.jpg"; q = p.search_for(s)
                if not os.path.exists(f"{D}/cat/{f}"): p.get_pixmap(dpi=200).save(f"{D}/cat/{f}", jpg_quality=88)
                out.append(dict(cat=n, page=i, code=s, f=f, at=[list(r) for r in q[:3]], w=p.rect.width, h=p.rect.height, text=t[:3000]))
json.dump(out, open(D + "/cat.json", "w"), ensure_ascii=False, indent=0); print("نتايج", len(out), "أكواد", len({o["code"] for o in out}))
