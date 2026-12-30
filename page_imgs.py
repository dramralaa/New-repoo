"""سحب صور من صفحات محددة (صفحة واحدة لكل صنف). المدخل والناتج في الريبو الخاص. اللوج أعداد بس. 2.5 ثانية بين طلبات نفس الموقع، ووقف الموقع عند 401/403/429."""
import html, io, json, os, re, time, urllib.error, urllib.parse, urllib.request
from PIL import Image
D = "x/to_3pi/v240_treasure_fill_2026-12-30/pages"; os.makedirs(D + "/img", exist_ok=True); os.makedirs(D + "/raw", exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36", "Accept-Language": "en,ar;q=0.8"}
last, off, out = {}, set(), []
def get(u, n=9_000_000):
    h = urllib.parse.urlsplit(u).hostname
    if h in off: return None, "stopped"
    time.sleep(max(0, 2.5 - (time.time() - last.get(h, 0)))); last[h] = time.time()
    p = urllib.parse.urlsplit(u); u = urllib.parse.urlunsplit(p._replace(path=urllib.parse.quote(p.path, safe="/%:@+,;=~!$&'()*"), query=urllib.parse.quote(p.query, safe="=&%+,;:/?@")))
    try: r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25); return r.read(n), r.geturl()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429): off.add(h)
        return None, str(e.code)
    except Exception as e: return None, type(e).__name__
for k, it in enumerate(json.load(open(D + "/input.json"))):
    b, fin = get(it["url"]); r = dict(it, final=fin, imgs=[])
    if b:
        t = b.decode("utf8", "ignore"); r["exact"] = it["bc"].lstrip("0") in t
        r["title"] = html.unescape((re.findall(r"<title[^>]*>(.*?)</title>", t, re.S) or [""])[0]).strip()[:160]
        if it.get("raw"): open(f"{D}/raw/{it['id']}.txt", "w").write(t[:400000])
        else:
            c = []
            for m in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", t, re.S | re.I):
                c += [u.replace("\\/", "/") for u in re.findall(r"\"(?:image|contentUrl|url)\"\s*:\s*\[?\s*\"(https?:[^\"]+?\.(?:jpe?g|png|webp)[^\"]*)", m)]
            for m in re.findall(r"<meta[^>]+>", t):
                if re.search(r"og:image[\"']", m): c += re.findall(r"content=[\"']([^\"']+)", m)
            if it.get("img"): c = re.findall(it["img"], t) + c
            for j, u in enumerate(list(dict.fromkeys(urllib.parse.urljoin(fin, html.unescape(u)) for u in c))[:3]):
                d, _ = get(u)
                try: im = Image.open(io.BytesIO(d)); s = im.size; im = im.convert("RGBA"); g = Image.new("RGB", im.size, "white"); g.paste(im, mask=im.split()[3]); g.thumbnail((1200, 1200)); f = f"{it['bc']}_{it['id']}_{j}.jpg"; g.save(f"{D}/img/{f}", quality=92); r["imgs"].append(dict(f=f, u=u, w=s[0], h=s[1]))
                except Exception: pass
    out.append(r)
json.dump(out, open(f"{D}/res_{os.environ['GITHUB_RUN_ID']}.json", "w"), ensure_ascii=False, indent=0)
print("صفحات", len(out), "اتفتحت", sum("title" in r for r in out), "صور", sum(len(r["imgs"]) for r in out), "مواقع وقفت", len(off))
