"""جولة ب: مقارنة ملفات المكتب (اللي بيولدها بنفسه من جوليب) بنسختنا من نفس الملفات. قراءة ملفات بس.
python3 c3pi_parity.py <ours: out> <office: dst> <report.json>
كل سجل بيتقارن بمفتاحه. الفرق «توقيت» لو السجل أحدث من أقدم السحبتين، وغير كده «حقيقي».
اللوج أعداد وأسماء ملفات بس؛ التفاصيل في التقرير الخاص."""
import collections, datetime, fnmatch, json, os, re, sys

SKIP = re.compile(r"(^|_)(generated|synced|updated|built|fetched|checked|pushed|created)_?(at|utc|on)?$|^(as_of|source|note|notes|catalog_note|run_id|elapsed.*)$")
KEYS = [("oid", "method"), ("oid",), ("order_id", "product_id", "qty", "net_subtotal"), ("order_id",), ("product_id", "branch"), ("branch", "product_id"), ("id",), ("code",), ("sku",), ("barcode",), ("date", "branch"), ("date",), ("name", "branch"), ("name",), ("ph",)]
TS = ("dt", "date_order", "at", "time", "datetime")

def when(s):
    m = re.match(r"(\d{4}-\d\d-\d\d)[ T](\d\d:\d\d(:\d\d)?)", str(s or ""))
    if not m: return None
    return datetime.datetime.strptime(m[1] + " " + (m[2] if m[3] else m[2] + ":00"), "%Y-%m-%d %H:%M:%S")

def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)

def same(a, b):
    if num(a) and num(b): return abs(a - b) <= 0.011
    if a in (None, "", [], {}, 0, False) and b in (None, "", [], {}, 0, False): return True
    return a == b

class Cmp:
    def __init__(s, cut): s.cut, s.eq, s.real, s.time, s.sum, s.ex, s.cols, s.tot = cut, 0, 0, 0, {}, [], {}, {}
    def put(s, path, a, b, late):
        if late: s.time += 1; return
        s.real += 1; g = re.sub(r"\[[^]]*\]", "[]", re.sub(r"\d{4}-\d\d(-\d\d)?", "D", path)); c = s.sum.setdefault(g, [0, 0.0]); c[0] += 1
        if num(a) and num(b): c[1] = round(c[1] + b - a, 2)
        if len(s.ex) < 400: s.ex.append([path, str(a)[:120], str(b)[:120]])
    def sums(s, p, a, b):
        t = {}
        for k in {k for r in a[:200] + b[:200] for k, v in r.items() if num(v)}:
            x, y = (round(sum(r[k] for r in L if num(r.get(k))), 2) for L in (a, b)); t[k] = [x, y]
        s.tot[p] = {"rows": [len(a), len(b)], "sums": t}
    def late(s, *rs):
        if not s.cut: return False
        for r in rs:
            if isinstance(r, dict):
                for k in TS:
                    t = when(r.get(k))
                    if t and t >= s.cut: return True
                t = when(r.get("date"))
                if t and t >= s.cut: return True
                d = str(r.get("date") or "")
                if len(d) == 10 and d >= s.cut.strftime("%Y-%m-%d"): return True
        return False
    def run(s, a, b, p="", late=False):
        if isinstance(a, dict) and isinstance(b, dict):
            late = late or s.late(a, b)
            for k in sorted(set(a) | set(b), key=str):
                if SKIP.search(str(k)): continue
                q = p + "." + str(k); l2 = late or (s.cut and re.match(r"\d{4}-\d\d-\d\d$", str(k)) and str(k) >= s.cut.strftime("%Y-%m-%d") and not isinstance(a.get(k, b.get(k)), dict))
                if k not in a or k not in b:
                    if not same(a.get(k), b.get(k)): s.put(q, a.get(k, "∅"), b.get(k, "∅"), l2 or s.late(a.get(k), b.get(k)))
                    continue
                s.run(a[k], b[k], q, l2)
        elif isinstance(a, list) and isinstance(b, list):
            rows = a + b
            if rows and all(isinstance(r, dict) for r in rows):
                key = next((k for k in KEYS if all(all(x in r for x in k) for r in rows) and all(len({tuple(str(r[x]) for x in k) for r in L}) >= 0.98 * len(L) for L in (a, b))), None)
                if key:
                    ix = []
                    for L in (a, b):
                        m, n = {}, collections.Counter()
                        for r in L:
                            kk = tuple(str(r[x]) for x in key); n[kk] += 1; m[kk + (n[kk],)] = r
                        ix.append(m)
                    for kk in sorted(set(ix[0]) | set(ix[1])):
                        q = p + "[" + "/".join(map(str, kk[:-1])) + "]"; x, y = ix[0].get(kk), ix[1].get(kk)
                        if x is None or y is None: s.put(q, "∅" if x is None else json.dumps(x, ensure_ascii=False), "∅" if y is None else json.dumps(y, ensure_ascii=False), late or s.late(x, y))
                        else: s.run(x, y, q, late)
                    return
            if a and b and all(isinstance(r, dict) for r in rows):
                ka, kb = set().union(*a), set().union(*b)
                if ka != kb: s.cols[p] = {"ours_only": sorted(ka - kb), "office_only": sorted(kb - ka)}
                com = ka & kb; rnd = lambda r: {k: round(v, 2) if isinstance(v, float) else v for k, v in r.items() if k in com}
                a, b = [rnd(r) for r in a], [rnd(r) for r in b]
                s.sums(p, a, b)
            f = lambda r: json.dumps(r, ensure_ascii=False, sort_keys=True)
            ca, cb = collections.Counter(map(f, a)), collections.Counter(map(f, b)); s.eq += sum((ca & cb).values())
            for L, w in ((ca - cb, 0), (cb - ca, 1)):
                for r, n in L.items():
                    for _ in range(n): s.put(p + "[]", *((r, "∅") if not w else ("∅", r)), late or s.late(json.loads(r)))
        elif same(a, b): s.eq += 1
        else: s.put(p, a, b, late)

def gen(d):
    """وقت السحبة بتوقيت الرياض"""
    if not isinstance(d, dict): return None
    v = d.get("orders_synced_at") or d.get("generated_at") or d.get("built_at"); t = when(v)
    return t + datetime.timedelta(hours=3) if t and re.search(r"(Z|\+00:00)$", str(v)) else t

def alias(ours, off):
    """المكتب بيكتب «DOOM Manager» مكان اسم المدير (إخفاء هوية مقصود). بنستنتج الاسم من الملفات عشان ما يتكتبش في كود عام."""
    try: a, b = ({x["id"]: x.get("config") or "" for x in json.load(open(os.path.join(r, "data/doom_shifts.json"), encoding="utf-8"))["shifts"]} for r in (ours, off))
    except Exception: return None
    for k, v in b.items():
        m = re.search(r"\((.+)\)", a.get(k, ""))
        if "(DOOM Manager)" in v and m and m[1] != "DOOM Manager": return m[1]

def sales(ours, off, al):
    """كل فاتورة ديسمبر ببنودها (pos_sales + open_orders) عندنا وعندهم: الصافي والتكلفة والكمية والعمولة والفرع والصيدلي."""
    S = []; cut = None
    for r in (ours, off):
        O = {}; J = lambda f: json.loads(open(os.path.join(r, f), encoding="utf-8").read().replace(al or "\0", "DOOM Manager"))
        d = J("data/pos_sales/2026-12.json"); o = J("data/pos_sales/open_orders.json"); g = min(x for x in (gen(d), gen(o)) if x); cut = min(cut or g, g)
        def add(oid, l, dt, br, ph):
            x = O.setdefault(int(oid), {"date": dt, "branch": br, "ph": ph, "net": 0.0, "cost": 0.0, "qty": 0.0, "comm": 0.0, "nocost": 0})
            x["net"] += l.get("net_subtotal") or 0; x["qty"] += l.get("qty") or 0; x["cost"] += (l.get("qty") or 0) * (l.get("cost_unit") or 0); x["comm"] += l.get("commission") or 0; x["nocost"] += l.get("cost_unit") in (None, "")
        for l in d["lines"]: add(l["order_id"], l, l["date"], l["branch"], l["pharmacist"])
        have = set(O)
        for q in o["orders"]:
            if int(q["order_id"]) in have: continue
            for l in q.get("lines") or []: add(q["order_id"], l, q["date"], q["branch"], q["pharmacist"])
        S.append(O)
    cut -= datetime.timedelta(minutes=5); a, b = ({k: v for k, v in x.items() if when(v["date"]) and when(v["date"]) < cut} for x in S)
    out = {"cut": str(cut), "orders": [len(a), len(b)], "only_ours": sorted(set(a) - set(b))[:50], "only_office": sorted(set(b) - set(a))[:50], "field_diffs": {}, "cost_not_recorded_yet": [0, 0], "examples": [], "by_day": {}, "by_branch": {}}
    for k in set(a) & set(b):
        for f in ("branch", "ph", "net", "qty", "cost", "comm"):
            x, y = a[k][f], b[k][f]
            if f == "cost" and (a[k]["nocost"] or b[k]["nocost"]): out["cost_not_recorded_yet"][0 if a[k]["nocost"] else 1] += 1; continue
            if (abs(x - y) > 0.02) if num(x) else x != y:
                c = out["field_diffs"].setdefault(f, [0, 0.0]); c[0] += 1
                if num(x): c[1] = round(c[1] + y - x, 2)
                if len(out["examples"]) < 60: out["examples"].append([k, a[k]["date"], a[k]["branch"], f, x, y])
    for key, fn in (("by_branch", lambda v: v["branch"]), ("by_day", lambda v: v["date"][:10] + " " + v["branch"])):
        t = {}
        for i, O in enumerate((a, b)):
            for v in O.values():
                e = t.setdefault(fn(v), {f: [0, 0] for f in ("n", "net", "cost", "comm")}); e["n"][i] += 1
                for f in ("net", "cost", "comm"): e[f][i] = round(e[f][i] + v[f], 4)
        out[key] = t if key == "by_branch" else {k: v for k, v in sorted(t.items()) if any(abs(x[0] - x[1]) > 0.05 for x in v.values())}
    return out

def managers(ours, off, al):
    o = {}
    for w, r in (("ours", ours), ("office", off)):
        try: d = json.loads(open(os.path.join(r, "data/cache/profit_ratio_cur.json"), encoding="utf-8").read())
        except (OSError, ValueError): return {"error": "مش موجود"}
        hit = lambda k: [x for x in d.get(k) or [] if x.get("ph") in (al, "DOOM Manager")]
        o[w] = {k: [len(hit(k)), round(sum(x.get("net") or 0 for x in hit(k)), 2)] for k in ("orders", "manager_orders")}
    return o

def compare(ours, off):
    pats = [x.strip().lstrip("./") for x in open(os.path.join(off, "_office/publish.txt"), encoding="utf-8") if x.strip() and not x.lstrip().startswith("#")]
    rep = {"at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "files": {}, "office_missing": [], "ours_missing": []}
    def files(root): return {os.path.relpath(os.path.join(r, f), root).replace(os.sep, "/") for r, _, fs in os.walk(root) for f in fs if "/.git" not in r}
    A, B = files(ours), files(off); al = alias(ours, off); rep["manager_alias"] = bool(al)
    rep["managers"] = managers(ours, off, al)
    try: rep["sales"] = sales(ours, off, al)
    except Exception as e: rep["sales"] = {"error": type(e).__name__ + str(e)[:80]}
    for f in sorted(x for x in A | B if x.startswith("data/") and any(fnmatch.fnmatchcase(x, q) for q in pats)):
        if f not in B: rep["office_missing"].append(f); continue
        if f not in A: rep["ours_missing"].append(f); continue
        try:
            ta, tb = (open(os.path.join(r, f), encoding="utf-8").read() for r in (ours, off)); n0 = ta.count(al) if al else 0
            a, b = json.loads(ta.replace(al, "DOOM Manager") if al else ta), json.loads(tb)
        except ValueError: rep["files"][f] = {"error": "مش JSON"}; continue
        ga, gb = gen(a), gen(b); cut = min(ga, gb) - datetime.timedelta(minutes=5) if ga and gb else None
        c = Cmp(cut); c.run(a, b)
        rep["files"][f] = {"ours_at": str(ga), "office_at": str(gb), "equal": c.eq, "timing": c.time, "real": c.real, "groups": dict(sorted(c.sum.items(), key=lambda x: -x[1][0])[:15]), "examples": c.ex, "columns": c.cols, "totals": c.tot}
    rep["same_bytes_by_design"] = sum(1 for f in A if f not in rep["files"] and f in B)
    return rep

def boards(roots, tol=1.0):
    """أرقام البوردات وشيفتي: expected_X (مننا) قصاد actual_X (المكتب بيطلعها من كوده هو). السماح ريال للمبالغ وصفر للأعداد."""
    out = {}
    def walk(e, a, p):
        if isinstance(e, dict):
            if not isinstance(a, dict): yield p, "شكل مختلف", None, None; return
            for k, v in e.items():
                if k in ("note", "source", "built_at", "generated_at", "months"): continue
                if k not in a: yield p + "/" + k, "ما اتجربش", None, None
                else: yield from walk(v, a[k], p + "/" + k)
            for k in a:
                if k not in e and k not in ("note", "source", "built_at", "generated_at", "months"): yield p + "/" + k, "زيادة", None, str(a[k])[:80]
        elif isinstance(e, list):
            if not isinstance(a, list) or len(a) != len(e): yield p, "عدد مختلف", len(e), len(a) if isinstance(a, list) else None; return
            for i, (x, y) in enumerate(zip(e, a)): yield from walk(x, y, "%s[%d]" % (p, i))
        elif num(e): yield p, ("مطابق" if num(a) and abs(e - a) <= (tol if isinstance(e, float) else 0.0 if e == a else tol if e > 1000 else 0) else "فرق"), e, a
        else: yield p, ("مطابق" if same(e, a) else "فرق"), e, a
    exp = os.path.join(roots[0], "data/transfer_tests")
    for f in sorted(os.listdir(exp)) if os.path.isdir(exp) else []:
        if not f.startswith("expected_"): continue
        n = f[9:-5]; act = next((q for q in (os.path.join(r, "data/transfer_tests/actual_%s.json" % n) for r in roots) if os.path.exists(q)), None)
        if not act: out[n] = {"status": "لسه مفيش actual"}; continue
        try:
            e, c = json.load(open(os.path.join(exp, f), encoding="utf-8")), json.load(open(act, encoding="utf-8"))
            if n == "d03_dec" and "by_pharmacist" not in c and c.get("rows"):   # شكل المكتب: صفوف
                t = {}
                for x in c["rows"]: t.setdefault(x["pharmacist"], {})[str(x["tier"]).split()[0]] = [x.get("sales"), x.get("commission")]
                e = {"by_pharmacist": e["by_pharmacist"], "total": e["total"]}; c = {"by_pharmacist": t, "total": [round(sum(x.get(k) or 0 for x in c["rows"]), 2) for k in ("sales", "commission")]}
            rows = list(walk(e, c, ""))
        except ValueError: out[n] = {"status": "مش JSON"}; continue
        out[n] = {"counts": dict(collections.Counter(s for _, s, _, _ in rows)), "examples": [[p, s, x, y] for p, s, x, y in rows if s != "مطابق"][:300]}
    return out

if __name__ == "__main__":
    r = compare(sys.argv[1], sys.argv[2]); r["boards"] = boards(sys.argv[2:3] + sys.argv[4:]); json.dump(r, open(sys.argv[3], "w", encoding="utf-8"), ensure_ascii=False)
    for f, x in r["files"].items(): print(f, {k: x.get(k) for k in ("equal", "timing", "real", "error") if x.get(k) is not None})
    print("ناقص عند المكتب:", r["office_missing"], "| ناقص عندنا:", r["ours_missing"], "| ملفات بندفعها إحنا:", r["same_bytes_by_design"])
    for n, x in r["boards"].items(): print("بورد", n, x.get("counts") or x.get("status"))
    x = r["sales"]; print("فواتير ديسمبر", {k: x.get(k) if k in ("orders", "field_diffs", "cost_not_recorded_yet", "error") else len(x.get(k) or []) for k in ("orders", "only_ours", "only_office", "field_diffs", "cost_not_recorded_yet", "by_day", "error")})
    print("فواتير المدير [عدد، صافي]", r["managers"])
