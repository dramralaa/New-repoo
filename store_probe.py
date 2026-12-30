"""فحص خفيف: كل دومين طلبين بالكتير (products.json ثم واجهة ووكومرس) عشان نعرف منصته وهل بيعرض باركود. الناتج في الريبو الخاص."""
import json, re, time
from concurrent.futures import ThreadPoolExecutor
import requests
P = "x/to_3pi/v240_treasure_fill_2026-12-30/"; UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
dig = lambda s: len(re.sub(r"\D", "", str(s or ""))) in (12, 13)
def one(d):
    o = {"domain": d, "platform": "", "barcode": 0, "n": 0}
    try:
        r = requests.get(f"https://{d}/products.json", params={"limit": 50}, headers=UA, timeout=15); o["http"] = r.status_code
        if r.status_code in (403, 429): return o
        try: j = r.json()
        except ValueError: j = None
        if isinstance(j, dict) and "products" in j:
            o["platform"] = "shopify"; v = [x for i in j["products"] for x in i.get("variants") or []]; o["n"] = len(v); o["barcode"] = sum(dig(x.get("barcode")) or dig(x.get("sku")) for x in v); return o
        time.sleep(2); r = requests.get(f"https://{d}/api/v1/products/", params={"page": 1, "page_size": 50}, headers=UA, timeout=15)
        try: j = r.json()
        except ValueError: j = None
        if isinstance(j, dict) and "results" in j: o["platform"] = "zid"; o["n"] = len(j["results"]); o["total"] = j.get("count"); o["barcode"] = sum(dig(x.get("barcode")) or dig(x.get("sku")) for x in j["results"]); return o
        time.sleep(2); r = requests.get(f"https://{d}/wp-json/wc/store/v1/products", params={"per_page": 50}, headers=UA, timeout=15)
        try: j = r.json()
        except ValueError: j = None
        if r.status_code == 200 and isinstance(j, list): o["platform"] = "woo"; o["n"] = len(j); o["barcode"] = sum(dig(x.get("sku")) for x in j)
    except requests.RequestException as e: o["err"] = type(e).__name__
    return o
L = json.load(open(P + "probe_domains.json"))
with ThreadPoolExecutor(12) as ex: R = list(ex.map(one, L))
json.dump(R, open(P + "probe_result.json", "w"), indent=0); print("فحص", len(R), "شوبيفاي", sum(r["platform"] == "shopify" for r in R), "ووكومرس", sum(r["platform"] == "woo" for r in R), "بباركود", sum(r["barcode"] > 0 for r in R))
