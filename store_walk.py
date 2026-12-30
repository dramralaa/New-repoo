"""حصاد كتالوج متجر عام (سلة/زد/شوبيفاي/ووكومرس): باركود واسم وماركة وقسم وحجم ورابط صورة. من غير أسعار ومن غير تنزيل صور.
طلب كل 2 ثانية، ووقف نهائي عند 403/429. الناتج في الريبو الخاص. اللوج أعداد بس."""
import csv, gzip, html, json, os, re, time
import requests
D = os.environ["DOMAIN"].strip().lower(); OUT = "x/to_3pi/v240_treasure_fill_2026-12-30/stores"; T0 = time.time(); MAXS = int(os.environ.get("MAXSEC", "3000"))
UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}; rep = {"domain": D, "platform": None, "products": 0, "with_barcode": 0, "with_image": 0, "stop": ""}
TAG = re.compile(r"<[^>]+>"); AR = re.compile("[\u0600-\u06ff]"); S = requests.Session()
def gtin(s):
    s = re.sub(r"\D", "", str(s or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")))
    if len(s) not in (12, 13, 14): return ""
    d = [int(c) for c in s]; return s.zfill(13)[-13:] if (10 - sum(x * (3 if i % 2 == 0 else 1) for i, x in enumerate(reversed(d[:-1]))) % 10) % 10 == d[-1] and len(set(s)) > 2 and (len(s) < 14 or s[0] == "0") else ""
def get(u, h=None, p=None):
    if time.time() - T0 > MAXS: rep["stop"] = rep["stop"] or "time"; return None
    for a in range(3):
        time.sleep(2)
        try: r = S.get(u, headers={**UA, **(h or {})}, params=p, timeout=35)
        except requests.RequestException: time.sleep(8 * (a + 1)); continue
        if r.status_code in (403, 429): rep["stop"] = str(r.status_code); return None
        if r.status_code >= 500: time.sleep(8 * (a + 1)); continue
        return r
    rep["stop"] = "conn"; return None
def J(r):
    try: return r.json() if r is not None and r.status_code == 200 else None
    except ValueError: return None
R, seen = {}, set()
def add(k, **f):
    if k in seen: return False
    seen.add(k); rep["products"] += 1; b = next((g for g in map(gtin, f.pop("codes")) if g), ""); im = [i for i in f.pop("imgs") if i][:3]
    rep["with_barcode"] += bool(b); rep["with_image"] += bool(b and im)
    if b: n = html.unescape(str(f.pop("name") or "")).strip(); R[k] = {"barcode": b, "name_ar": n if AR.search(n) else "", "name_en": "" if AR.search(n) else n, **{a: TAG.sub(" ", html.unescape(str(v or ""))).strip()[:400] for a, v in f.items()}, "images": "|".join(im), "store": D}
    return True
def salla(sid):
    H = {"store-identifier": sid, "Accept-Language": "ar"}; A = "https://api.salla.dev/store/v1/"
    def walk(u, p):
        for _ in range(900):
            j = J(get(u, H, p)); new = 0
            if not j: return
            for i in j.get("data") or []:
                br, c, im = i.get("brand") or {}, i.get("category"), i.get("image") or {}
                new += add(i.get("id"), codes=[i.get("gtin"), i.get("sku"), i.get("mpn")], name=i.get("name"), brand=br.get("name") if isinstance(br, dict) else "", category=c.get("name") if isinstance(c, dict) else "", weight=i.get("weight") if not isinstance(i.get("weight"), dict) else "", desc=i.get("description"), url=i.get("url"), imgs=[im.get("url") if isinstance(im, dict) else im] + [x.get("url") for x in i.get("images") or [] if isinstance(x, dict)])
            n = (j.get("cursor") or {}).get("next")
            if not n or not new: return
            u, p = n, None
    walk(A + "products", {"per_page": 65})
    if len(seen) >= 9800 and not rep["stop"]:
        ids = []; st = list((J(get(A + "categories", H)) or {}).get("data") or [])
        while st: n = st.pop(); ids.append(n.get("id")); st += n.get("sub_categories") or []
        for c in ids:
            if rep["stop"]: break
            walk(A + "products", {"per_page": 65, "category": c})
def main():
    try: t = S.get(f"https://{D}/ar", headers={"User-Agent": UA["User-Agent"]}, timeout=30); t = t.text if t.status_code == 200 else S.get(f"https://{D}/", headers={"User-Agent": UA["User-Agent"]}, timeout=30).text
    except requests.RequestException: rep["stop"] = "unreachable"; return
    m = re.search(r'"store":\{"id":(\d+)', t)
    if m:
        rep["platform"] = "salla"   # 30-12: واجهة سلة بترد 429 بعد صفحة واحدة، فالسحب منها واقف لحد ما يتقرر غير كده
        if os.environ.get("SALLA") != "1": rep["stop"] = "salla_paused"; return
        return salla(m[1])
    j = J(get(f"https://{D}/products.json", p={"limit": 250, "page": 1}))
    if isinstance(j, dict) and "products" in j:
        rep["platform"] = "shopify"; pg = 1
        while j and j.get("products"):
            for i in j["products"]:
                for v in i.get("variants") or [{}]: add((i["id"], v.get("id")), codes=[v.get("barcode"), v.get("sku")], name=i.get("title") + (" " + v["title"] if v.get("title") not in (None, "Default Title") else ""), brand=i.get("vendor"), category=i.get("product_type"), weight=v.get("grams"), desc=i.get("body_html"), url=f"https://{D}/products/{i.get('handle')}", imgs=[(v.get("featured_image") or {}).get("src")] + [x.get("src") for x in i.get("images") or []])
            pg += 1; j = J(get(f"https://{D}/products.json", p={"limit": 250, "page": pg}))
        return
    if rep["stop"]: return
    j = J(get(f"https://{D}/api/v1/products/", p={"page": 1, "page_size": 50}))
    if isinstance(j, dict) and "results" in j:
        rep["platform"] = "zid"; pg = 1; ml = lambda x: (x.get("ar") or x.get("en") or "") if isinstance(x, dict) else x
        while j and j.get("results"):
            new = 0
            for i in j["results"]: new += add(i.get("id"), codes=[i.get("barcode"), i.get("gtin"), i.get("sku")], name=ml(i.get("name")), brand=ml((i.get("brand") or {}).get("name")) if isinstance(i.get("brand"), dict) else "", category=ml(((i.get("categories") or [{}])[0] or {}).get("name")), weight="", desc=ml(i.get("short_description")), url=i.get("html_url"), imgs=[((x.get("image") or {}).get("full_size") if isinstance(x.get("image"), dict) else x.get("image")) for x in i.get("images") or []])
            if not new or not j.get("next"): return
            pg += 1; j = J(get(f"https://{D}/api/v1/products/", p={"page": pg, "page_size": 50}))
        return
    if rep["stop"]: return
    j = J(get(f"https://{D}/wp-json/wc/store/v1/products", p={"per_page": 100, "page": 1}))
    if isinstance(j, list) and j:
        rep["platform"] = "woo"; pg = 1
        while j:
            new = 0
            for i in j: new += add(i.get("id"), codes=[i.get("sku"), i.get("global_unique_id")], name=i.get("name"), brand=((i.get("brands") or [{}])[0] or {}).get("name"), category=((i.get("categories") or [{}])[0] or {}).get("name"), weight="", desc=i.get("short_description"), url=i.get("permalink"), imgs=[x.get("src") for x in i.get("images") or []])
            if not new: return
            pg += 1; j = J(get(f"https://{D}/wp-json/wc/store/v1/products", p={"per_page": 100, "page": pg}))
main(); os.makedirs(OUT, exist_ok=True); g = re.sub(r"[^a-z0-9]+", "_", D); rep["seconds"] = int(time.time() - T0)
if R:
    v = list(R.values())
    with gzip.open(f"{OUT}/{g}.csv.gz", "wt", encoding="utf-8", newline="") as f: w = csv.DictWriter(f, fieldnames=list(v[0])); w.writeheader(); w.writerows(v)
json.dump(rep, open(f"{OUT}/{g}.report.json", "w"), ensure_ascii=False); print("REP", json.dumps(rep))
