"""مقارنة دورة المكتب التجريبية (plan-only) لهنجر بحالة مزامنتنا الحية. قراءة ملفات بس: صفر طلبات للمنصات أو جوليب.
python3 c3pi_plan_compare.py <plan_dir> <ours_dir> <prev.json|-> <out.json>
plan_dir : plan_only/ من فرع plan-only: base/<vendor>.json (نسخة البداية) + hs/<vendor>/<UTC>.json
           + base/last_run_doom.json و base/last_run_vera.json (اختياري، لحد الكمية الأقصى)
ours_dir : data/ من doom-data main (sync_state/hs_catalog_cache + ملفات آخر تشغيل)
النتيجة: لكل فرع عدد الفروق في متاح/سعر/حد أقصى. «ثابت» = الفرق نفسه كان موجود في المقارنة اللي قبلها بنفس القيم، يعني مش فرق توقيت."""
import datetime, glob, json, os, sys

def load(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return d

def price(v):
    try: return round(float(v), 2)
    except (TypeError, ValueError): return None

def maxes(run, vendor):
    for b in ((run or {}).get("branches") or {}).values():
        if str(b.get("vendor_id")) == vendor: return {k: int(v) for k, v in (b.get("max_qty_sent") or {}).items()}
    return {}

def state(cat, mx):
    return {p["sku"]: {"active": bool(p.get("active")), "price": price(p.get("price")), "max": mx.get(p["sku"])} for p in (cat or {}).get("products", []) if p.get("sku")}

def replay(st, files):
    n = 0
    for f in files:
        for c in (load(f, {}) or {}).get("changes", []):
            s = st.get(c.get("sku")); n += 1
            if s is None: continue
            if "active" in c: s["active"] = bool(c["active"])
            if "price" in c: s["price"] = price(c["price"])
            if "maximum_sales_quantity" in c: s["max"] = int(c["maximum_sales_quantity"])
    return n

def compare(plan, ours, prev):
    out = {"compared_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "vendors": {}}
    for d in sorted(glob.glob(os.path.join(plan, "hs", "*"))):
        v = os.path.basename(d); files = sorted(glob.glob(os.path.join(d, "*.json"))); base = load(os.path.join(plan, "base", v + ".json")); mine = load(os.path.join(ours, "sync_state", "hs_catalog_cache", v + ".json"))
        r = out["vendors"][v] = {"plan_files": len(files), "first": os.path.basename(files[0])[:-5] if files else None, "last": os.path.basename(files[-1])[:-5] if files else None}
        if not base or not mine: r["error"] = "نسخة البداية ناقصة" if not base else "نسختنا ناقصة"; continue
        vera = v in ("149439", "174067"); nm = "vera" if vera else "doom"
        a = state(base, maxes(load(os.path.join(plan, "base", "last_run_%s.json" % nm)), v)); r["changes_replayed"] = replay(a, files)
        b = state(mine, maxes(load(os.path.join(ours, "vera/hungerstation_stock_sync_last_run.json" if vera else "hungerstation_stock_sync_last_run.json")), v))
        r["ours_skus"], r["only_ours"], r["only_plan"] = len(b), len(set(b) - set(a)), len(set(a) - set(b)); diff = {}
        for s in set(a) & set(b):
            for k in ("active", "price", "max"):
                if k == "max" and (a[s][k] is None or b[s][k] is None or not b[s]["active"]): continue
                if a[s][k] != b[s][k]: diff[s + "|" + k] = [a[s][k], b[s][k]]
        old = (((prev or {}).get("vendors") or {}).get(v) or {}).get("diff") or {}
        for k in ("active", "price", "max"):
            ks = [x for x in diff if x.endswith("|" + k)]
            r[k] = {"diff": len(ks), "persistent": sum(old.get(x) == diff[x] for x in ks)}
        r["diff"] = diff   # [المكتب, إحنا]
    return out

if __name__ == "__main__":
    o = compare(sys.argv[1], sys.argv[2], load(sys.argv[3]))
    json.dump(o, open(sys.argv[4], "w", encoding="utf-8"), ensure_ascii=False)
    if not o["vendors"]: print("لسه مفيش نواتج")
    for v, r in o["vendors"].items(): print(v, {k: x for k, x in r.items() if k != "diff"})
