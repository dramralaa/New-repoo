"""مقارنة ناتجين من plan_cycle: python3 plan_diff.py <ours_out> <office_out> <prev.json|-> <report.json>
الفرق بيتقارن على الحالة المستهدفة لكل صنف (متاح/سعر/حد، ونافد/مخفي في جاهز). «ثابت» = نفس الفرق كان في المقارنة اللي قبلها."""
import datetime, json, os, sys
def load(p):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return None
A, B, prev = sys.argv[1], sys.argv[2], load(sys.argv[3]) or {}
R = {"at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "ours_steps": load(A + "/status.json")["steps"], "office_steps": load(B + "/status.json")["steps"], "platforms": {}}
F = {"hs": ("active", "price", "max"), "jahez": ("sku", "soldout", "hidden", "price")}
for pl in F:
    for f in sorted(set(os.listdir(os.path.join(A, pl)) if os.path.isdir(os.path.join(A, pl)) else []) | set(os.listdir(os.path.join(B, pl)) if os.path.isdir(os.path.join(B, pl)) else [])):
        a, b = load(os.path.join(A, pl, f)), load(os.path.join(B, pl, f)); k = pl + " " + f[:-5]
        if not a or not b: R["platforms"][k] = {"error": "ناقص " + ("عندنا" if not a else "عند المكتب")}; continue
        x, y = a["target"], b["target"]; d = {}
        for s in set(x) & set(y):
            for i, n in enumerate(F[pl]):
                if n == "max" and not (x[s][0] and y[s][0]): continue
                if x[s][i] != y[s][i]: d[s + "|" + n] = [x[s][i], y[s][i]]
        if pl == "jahez":   # السعر المقترح
            p = lambda z: {str(o.get("sku")): next((o.get(q) for q in ("price_new", "new_price", "target_price", "target") if o.get(q) is not None), None) for o in z["price_plan"]}
            u, v = p(a), p(b)
            for s in set(u) | set(v):
                if u.get(s) != v.get(s): d[s + "|price_plan"] = [u.get(s), v.get(s)]
        old = ((prev.get("platforms") or {}).get(k) or {}).get("diff") or {}
        c = {}
        for q in d: n = q.split("|")[-1]; e = c.setdefault(n, [0, 0]); e[0] += 1; e[1] += old.get(q) == d[q]
        R["platforms"][k] = {"items": len(set(x) & set(y)), "only_one_side": len(set(x) ^ set(y)), "ours_changes": len(a["changes"]), "office_changes": len(b["changes"]), "diff_counts [كل، ثابت]": c, "diff": dict(sorted(d.items())[:1500])}
json.dump(R, open(sys.argv[4], "w", encoding="utf-8"), ensure_ascii=False)
print("خطوات فشلت:", {k: v for z in ("ours_steps", "office_steps") for k, v in R[z].items() if isinstance(v, str)})
for k, v in R["platforms"].items(): print(k, {q: w for q, w in v.items() if q != "diff"})
