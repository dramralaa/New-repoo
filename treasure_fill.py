"""سد نواقص الكنز: Groq (بحث في المتصفح بالباركود) ← سحب صورة الصفحة ← Gemini يقرا العبوة ويطابق.
الناتج في الريبو الخاص treasure-exchange. اللوج: باركودات وأعداد بس. صفحات عامة، 2.5 ثانية بين طلبات نفس الموقع، ووقف الموقع عند 403/429."""
import base64, hashlib, html, io, json, os, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
OUT = "x/to_3pi/v240_treasure_fill_2026-12-30" + ("/" + os.environ["SUB"] if os.environ.get("SUB") else ""); SH, N = int(os.environ["SHARD"]), int(os.environ["SHARDS"]); LIM = int(os.environ.get("LIMIT", "10")); PRI = [int(c) for c in os.environ.get("PRI", "1")]
GK, QK = "".join(os.environ["GEMINI_API_KEY2"].split()), "".join(os.environ["GROQ_API_KEY"].split()); T0 = time.time(); MAXS = int(os.environ.get("MAXSEC", "1200"))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36", "Accept-Language": "ar,en;q=0.8"}
SKIP = re.compile(r"amazon\.|noon\.com|ebay\.|pinterest|facebook|instagram|tiktok|youtube|openfoodfacts|openbeautyfacts|openproductsfacts|alibaba|aliexpress|temu|hungerstation|jahez|barcodelookup|upcitemdb|go-upc|wikipedia|adam\.sa|zh\.sa|mawaredalhijaz|rawatalwatad|openpetfood", re.I)
stat = {}; LK = threading.Lock(); HL, HB = {}, set(); stop = {}
def inc(k):
    with LK: stat[k] = stat.get(k, 0) + 1
def post(url, body, h, tag):
    if stop.get(tag): return None
    for a in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0", **h}), timeout=90)
            if tag not in HL: HL[tag] = {k: v for k, v in r.headers.items() if "ratelimit" in k.lower()}
            return json.load(r)
        except urllib.error.HTTPError as e:
            t = e.read().decode("utf8", "ignore"); inc(f"{tag}_{e.code}")
            if e.code == 429:
                m = re.search(r"(?:try again in|retryDelay\W+)\s*(?:(\d+)h)?(?:(\d+)m(?!s))?([\d.]+)s", t); w = (int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + float(m[3])) if m else 20
                if w > 90 or re.search(r"PerDay|per day|TPD|RPD", t): stop[tag] = re.sub(r"org_\w+", "org", t)[:260]; return None
                time.sleep(w + 1)
            elif e.code >= 500: time.sleep(5)
            else:
                if e.code != 400: stop[tag] = t[:200]
                return None
        except Exception as e: inc(f"{tag}_{type(e).__name__}"); time.sleep(3)
def js(t):
    m = re.search(r"\{.*\}", t or "", re.S)
    try: return json.loads(m[0]) if m else None
    except Exception: return None
def groq(it):
    q = f"Find the retail product with barcode (GTIN/EAN) {it['bc']}. Our label for it: \"{it['name']}\". Search the web for the barcode number first, then for the product name. Prefer the brand's own site or a pharmacy or supermarket product page that shows this exact size and shade. Never guess. Reply with ONLY this JSON as your final answer, no other tools: {{\"found\":true,\"brand\":\"\",\"name_en\":\"\",\"name_ar\":\"\",\"size\":\"\",\"page_urls\":[\"up to 4 direct product page URLs\"]}}"
    d = None
    for m in ("openai/gpt-oss-20b", "openai/gpt-oss-120b"):
        d = post("https://api.groq.com/openai/v1/chat/completions", {"model": m, "messages": [{"role": "user", "content": q}], "tools": [{"type": "browser_search"}], "reasoning_effort": "low", "max_completion_tokens": 3000}, {"Authorization": "Bearer " + QK}, m)
        if d: break
    if all(stop.get(m) for m in ("openai/gpt-oss-20b", "openai/gpt-oss-120b")): stop["groq"] = 1
    if not d: return None
    with LK: stat["groq_tokens"] = stat.get("groq_tokens", 0) + d.get("usage", {}).get("total_tokens", 0)
    return js(d["choices"][0]["message"].get("content"))
last, HK = {}, {}
HINT = json.load(open(OUT + "/hints.json")) if os.environ.get("MODE") == "hints" else {}
def get(u, n=3_000_000):
    h = urllib.parse.urlsplit(u).hostname or ""
    if not u.startswith("http") or h in HB or SKIP.search(u): return None, None
    with LK: k = HK.setdefault(h, threading.Lock())
    with k:
        w = 2.5 - (time.time() - last.get(h, 0)); time.sleep(max(0, w)); last[h] = time.time()
        p = urllib.parse.urlsplit(u); u = urllib.parse.urlunsplit(p._replace(path=urllib.parse.quote(p.path, safe="/%:@+,;=~!$&'()*"), query=urllib.parse.quote(p.query, safe="=&%+,;:/?@"), fragment=""))
        try: r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15); return r.read(n), r.geturl()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429): HB.add(h)
            inc(f"page_{e.code}")
        except Exception as e: inc(f"page_{type(e).__name__}")
    return None, None
def page(u, it):
    b, fin = get(u)
    if not b: return []
    t = b.decode("utf8", "ignore"); cod = [it["bc"].lstrip("0")] + [a.lstrip("0") for a in it.get("alt", [])]; exact = any(c in t or c in (fin or "") for c in cod); im = []; nm = ""
    for m in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", t, re.S | re.I):
        try: d = json.loads(m)
        except Exception: continue
        st = [d]
        while st:
            x = st.pop()
            if isinstance(x, list): st += x
            elif isinstance(x, dict):
                if "Product" in str(x.get("@type")): nm = nm or str(x.get("name") or ""); i = x.get("image"); im += [y if isinstance(y, str) else y.get("url", "") for y in (i if isinstance(i, list) else [i]) if y]
                st += [v for v in x.values() if isinstance(v, (dict, list))]
    for m in re.findall(r"<meta[^>]+>", t):
        if re.search(r"og:image[\"']", m): im += re.findall(r"content=[\"']([^\"']+)", m)
        if not nm and re.search(r"og:title[\"']", m): nm = (re.findall(r"content=[\"']([^\"']+)", m) or [""])[0]
    return [dict(page=fin, title=html.unescape(nm)[:160], exact=exact, img=urllib.parse.urljoin(fin, html.unescape(i))) for i in dict.fromkeys(im) if i][:2]
def vision(it, raw, title):
    q = f"""You check product photos for a pharmacy catalogue. Our label: "{it['name']}" {it.get('ar','')}. Barcode {it['bc']}. Web page title: "{title}".
Read the text printed on the pack in the photo, then reply ONLY with JSON:
{{"same_product":"yes|no|unsure","why":"short","pack_brand":"","pack_text":"main words read on the pack","size_on_pack":"","strength_on_pack":"","size_or_strength_conflict":false,"shade_or_variant_conflict":false,"store_logo_or_watermark":false,"added_badge_or_text":false,"placeholder_or_logo_only":false,"several_products":false,"background":"white|plain|scene","name_en":"clean English name: brand + product + variant + size","name_ar":"clean Arabic name with the same meaning and the same numbers","brand_en":"","brand_ar":"","size":"","form":"","main_category":"one of: Skin Care, Hair Care, Makeup, Oral Care, Personal Care, Baby Care, Baby Milk, Medical Devices, First Aid, Vitamins & Supplements, Medicine, Perfume, Accessories, Food, Other","sub_category":""}}
Use "yes" only if brand, product line, variant and any visible size agree with our label. Leave a field empty instead of guessing."""
    for m in ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite"):
        d = post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", {"contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(raw).decode()}}, {"text": q}]}], "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}, {"x-goog-api-key": GK}, m)
        try: r = js(d["candidates"][0]["content"]["parts"][-1]["text"]); r["by"] = m; return r
        except Exception: continue
def one(it):
    if time.time() - T0 > MAXS or stop.get("groq"): return None
    hs = HINT.get(it["bc"]) or []; g = None
    if not HINT:
        g = groq(it)
        if g is None and stop.get("groq"): return None
    res = {"bc": it["bc"], "g": g, "status": "not_found"}; cands = []
    if hs: res["stores"] = hs
    for x in hs:
        cands += [dict(page=x["url"], title=x["name"], exact=True, img=i) for i in x["imgs"][:1]] or [{**c, "exact": True} for c in (page(x["url"], it) if x["url"] else [])[:1]]
        if len(cands) >= 3: break
    for u in [u for u in (g or {}).get("page_urls") or [] if isinstance(u, str)][:4]:
        cands += page(u, it)
        if any(c["exact"] for c in cands): break
    res["pages"] = [{k: c[k] for k in ("page", "title", "exact")} for c in cands]
    for c in sorted(cands, key=lambda c: not c["exact"])[:3]:
        b, _ = get(c["img"], 9_000_000)
        try: im = Image.open(io.BytesIO(b)); w, h = im.size; im = im.convert("RGBA"); bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[3])
        except Exception: inc("bad_image"); continue
        if min(w, h) < 300: inc("small"); continue
        bg.thumbnail((1000, 1000)); o = io.BytesIO(); bg.save(o, "JPEG", quality=88); raw = o.getvalue(); v = vision(it, raw, c["title"])
        cur = {"image_url": c["img"], "page": c["page"], "title": c["title"], "exact": c["exact"], "w": w, "h": h, "sha256": hashlib.sha256(raw).hexdigest(), "v": v}
        bad = v and (v.get("same_product") == "no" or any(v.get(k) is True for k in ("size_or_strength_conflict", "shade_or_variant_conflict", "placeholder_or_logo_only", "store_logo_or_watermark")))
        s = "reject" if bad else "ready" if v and v.get("same_product") == "yes" and c["exact"] and min(w, h) >= 500 and not v.get("added_badge_or_text") and not v.get("several_products") else "review"
        rk = {"ready": 3, "review": 2, "reject": 1, "not_found": 0}
        if rk[s] > rk[res["status"]]:
            res.update(cur, status=s)
            if s != "reject": os.makedirs(OUT + "/img", exist_ok=True); open(f"{OUT}/img/{it['bc']}.jpg", "wb").write(raw)
        if s == "ready": break
    inc("R_" + res["status"]); print(it["bc"], res["status"], len(cands), flush=True); return res
if __name__ == "__main__":
    L = [e for e in json.load(open(OUT + "/input.json")) if e["p"] in PRI]; seen = set(); os.makedirs(OUT + "/res", exist_ok=True)
    for f in os.listdir(OUT + "/res"): seen |= {r["bc"] for r in json.load(open(f"{OUT}/res/{f}")) if HINT and (r.get("stores") or r["status"] == "ready") or not HINT}
    if HINT: L = [e for e in L if e["bc"] in HINT]
    L = [e for i, e in enumerate(L) if i % N == SH and e["bc"] not in seen][:LIM]; print("هيتشغل على", len(L))
    with ThreadPoolExecutor(int(os.environ.get("PAR", "3"))) as ex: R = [r for r in ex.map(one, L) if r]
    json.dump(R, open(f"{OUT}/res/{os.environ['GITHUB_RUN_ID']}_{SH}.json", "w"), ensure_ascii=False, indent=0)
    print("خلص", len(R), json.dumps(stat), "ثانية", int(time.time() - T0)); print("حدود", json.dumps(HL)); print("وقف", json.dumps(stop, ensure_ascii=False)); print("مواقع رفضت", len(HB))
