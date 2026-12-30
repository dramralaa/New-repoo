"""فحص الإقفال: ملفات المكتب في doom-data قدام آخر نسخة عندنا. قراية بس، وبيطبع أعداد بس."""
import base64, collections, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
DEP = "claude/assortment-webhook-discovery-a4mxc6"
def raw(tok, repo, path, ref):
    r = subprocess.run(["curl", "-sf", "--max-time", "60", "-H", "Authorization: Bearer " + os.environ[tok], "-H", "Accept: application/vnd.github.raw", f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}"], capture_output=True).stdout
    return json.loads(r) if r else None
def last(path):
    r = subprocess.run(["curl", "-sf", "-H", "Authorization: Bearer " + os.environ["T"], f"https://api.github.com/repos/3pi-company/doom-data/commits?path={path}&per_page=3"], capture_output=True).stdout
    return " ".join(("احنا" if "doom-data-bot" in c["commit"]["author"]["name"] else "المكتب") + c["commit"]["committer"]["date"][5:16] for c in json.loads(r or b"[]"))
OUR = "dramralaa/juleb-daily-report"
C = "doom_trial_report/data_cache/"
FILES = [  # الاسم، مسار المكتب، مسارنا، الفرع، دالة الصفوف، المفتاح
 ("batch_doom", "data/batch_expiry_doom.json", "data/rest_store/batch_expiry_doom.json", DEP, lambda d: d["rows"], None),
 ("batch_vera", "data/vera/batch_expiry.json", "data/rest_store/batch_expiry_vera.json", DEP, lambda d: d["rows"], None),
 ("offers", "data/live/offers_active.json", "data/live/offers_active.json", "main", lambda d: [dict(r, b=b) for b, l in d["by_branch"].items() for r in l], ("b", "product_code", "promotion_code")),
 ("live_forecast", "data/live/monthly_forecast.json", C + "monthly_forecast.json", DEP, lambda d: d["daily"], ("date", "branch")),
 ("forecast", "data/cache/monthly_forecast.json", C + "monthly_forecast.json", DEP, lambda d: d["daily"], ("date", "branch")),
 ("daily", "data/cache/daily_sales.json", C + "daily_sales.json", DEP, lambda d: d["orders"], ("oid",)),
 ("hourly", "data/cache/hourly_sales.json", C + "hourly_sales.json", DEP, lambda d: d["orders"], ("id",)),
 ("categories", "data/juleb_reports/doom_sales_by_category_mtd.json", "data/juleb_reports/doom_sales_by_category_mtd.json", "main", lambda d: d["rows"], None),
 ("hs_offers", "data/hs_offer_items_doom.json", "data/hs_offer_items_doom.json", "main", None, None)]
def one(f):
    n, op, up, ref, rows, key = f
    try:
        o, u = raw("T", "3pi-company/doom-data", op, "main"), raw("D", OUR, up, ref)
        g = lambda d: next((d[k] for k in ("generated_at", "fetched_at", "at") if d.get(k)), None)
        head = f"{n}: المكتب {g(o)} | احنا {g(u)} | آخر كتابة {last(op)}"
        if not rows:
            r = lambda d: {k: len(v["items"]) for k, v in d["promos"].items() if v.get("active")}
            return f"{head}\n   عروض شغالة في الملف: احنا {len(r(u))} المكتب {len(r(o))} | الملف متطابق {o == u}"
        x, y = rows(u), rows(o)
        if key is None: key = ("id",) if all("id" in r for r in x + y) else None
        if key is None:
            s = lambda l: collections.Counter(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in l); a, b = s(x), s(y)
            return f"{head}\n   صفوف احنا {len(x)} المكتب {len(y)} | متطابق تماما {sum((a & b).values())}"
        k = lambda r: tuple(str(r.get(c)) for c in key); a, b = {k(r): r for r in x}, {k(r): r for r in y}
        d = collections.Counter(c for i in a.keys() & b.keys() for c in set(a[i]) | set(b[i]) if a[i].get(c) != b[i].get(c))
        if n == "daily":
            ph = [(a[i].get("ph"), b[i].get("ph")) for i in a.keys() & b.keys() if a[i].get("ph") != b[i].get("ph")]
            head += f"\n   بايع مختلف: عندنا {len({p for p, _ in ph})} اسم وعندهم {len({q for _, q in ph})} | فاضي عندهم {sum(not q for _, q in ph)} | نفس الاسم بعد التوحيد {sum(str(p).lower().replace('dr ', '').strip() == str(q).lower().replace('dr ', '').strip() for p, q in ph)} | فيه كلمة مدير {sum('مدير' in str(q) or 'manager' in str(q).lower() for _, q in ph)}"
        if n in ("daily", "hourly"): head += "\n   فواتير عندنا بس: " + str([(i[0], a[i].get("date"), a[i].get("hour"), a[i].get("branch")) for i in sorted(a.keys() - b.keys())][:15])
        if n == "offers":
            z = [(a[i], b[i]) for i in a.keys() & b.keys() if a[i].get("price_after") != b[i].get("price_after") or a[i].get("discount_amount") != b[i].get("discount_amount")]
            rat = lambda p, q: round((q.get("price_after") or 0) / (p.get("price_after") or 1), 2)
            head += "\n   فروق العروض: بالعرض " + str(collections.Counter(str(p.get("promotion_code")) for p, _ in z).most_common(8)) + " | بالفرع " + str(collections.Counter(p["b"] for p, _ in z)) + " | أصناف " + str(sorted({str(p.get("product_code")) for p, _ in z})[:30]) + " | نسبة السعر " + str(collections.Counter(rat(p, q) for p, q in z).most_common(8)) + " | فرق أكبر من ريال " + str(sum(abs((p.get("price_after") or 0) - (q.get("price_after") or 0)) > 1 for p, q in z))
        return f"{head}\n   صفوف احنا {len(x)} المكتب {len(y)} | مشترك {len(a.keys() & b.keys())} عندنا بس {len(a.keys() - b.keys())} عندهم بس {len(b.keys() - a.keys())} | حقول مختلفة {dict(d)}"
    except Exception as e: return f"{n}: خطأ {type(e).__name__} {str(e)[:80]}"
A, B = ("".join(os.environ[k].split()) for k in "AB"); print("نفس توكن البوت:", A == B)
def bot(t):
    r = subprocess.run(["curl", "-s", "--max-time", "20", f"https://api.telegram.org/bot{t}/getMe"], capture_output=True).stdout; return (json.loads(r).get("result") or {}).get("id")
print("نفس البوت:", bot(A) == bot(B))
with ThreadPoolExecutor(6) as ex: print("\n".join(ex.map(one, FILES)))
