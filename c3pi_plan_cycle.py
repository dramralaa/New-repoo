"""دورة المنصات التجريبية (plan-only) لهنجر وجاهز، دوم وفيرا. صفر طلبات شبكة: أي اتصال بيترفض.
python3 plan_cycle.py <code_dir> <state_dir> <out_dir>
code_dir : نسخة الكود التشغيلي + data/ (سياسات وقوايم). بيتكتب جواها، فلازم نسخة مؤقتة.
state_dir: مدخلات الدورة. اللي موجود فيه بيحل محل نسخة code_dir/data:
   stock_balance.json products.json vera_stock_balance.json vera_products.json   (رصيد وكروت صاحب التشغيل)
   hungerstation_stock_sync_last_run.json vera_hungerstation_stock_sync_last_run.json hs_catalog_cache/ jahez_cache/ jahez_sync.json vera_jahez_sync.json
out_dir  : hs/<vendor>.json و jahez/<doom|vera>.json: الحالة المستهدفة لكل صنف + التغييرات المقترحة.
مش محتاج أي سر. نفس دوال المزامنة الحية بالظبط، والمستبدل بس: التوكن، والقراية من النسخة المحفوظة، والكتابة."""
import datetime, json, os, shutil, socket, sys, time, traceback

def load(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return d

def dump(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, default=str)

class Offline(RuntimeError): pass
def _no(*a, **k): raise Offline("plan-only: مفيش شبكة")

def main(code, state, out):
    code, state, out = map(os.path.abspath, (code, state, out)); data = os.path.join(code, "data")
    for n in os.listdir(state):
        s, d = os.path.join(state, n), os.path.join(data, n)
        shutil.copytree(s, d, dirs_exist_ok=True) if os.path.isdir(s) else shutil.copy(s, d)
    for k in list(os.environ):
        if any(x in k for x in ("TOKEN", "SECRET", "PASS", "WRITE_ENABLED")): os.environ.pop(k)
    os.environ.update(JAHEZ_CATALOG_MAX_AGE_MIN="100000000", SNAPSHOT_LIVE_FALLBACK="0", DOOM_FULL_LEDGER_BRANCHES=os.environ.get("DOOM_FULL_LEDGER_BRANCHES", ""))
    os.environ.setdefault("STOCK_MAX_AGE_MIN", "120")
    os.chdir(code); sys.path.insert(0, code)
    socket.socket.connect = _no; socket.create_connection = _no; socket.getaddrinfo = _no
    used = set()   # كل ملف اتقرا فعلا (كود وبيانات): قايمة الملفات اللازمة بالظبط
    def hook(ev, a):
        if ev == "open" and isinstance(a[0], str) and "r" in str(a[1] or "r") and "__pycache__" not in a[0]:
            p = os.path.abspath(a[0])
            if p.startswith(code + os.sep) and os.path.isfile(p): used.add(os.path.relpath(p, code))
    sys.addaudithook(hook)
    import hs_api_rules as H
    cap, status = {}, {}
    H.CATALOG_MAX_AGE_HOURS = 10 ** 5
    class R: status_code = 202; text = "PLAN"
    def put(url, token, products): cap[url.split("?")[0]] = products; return R()
    H.put_catalog = put
    prices = os.environ.get("PLAN_PRICES", "1") == "1"   # نحسب الأسعار في أي وقت، مش بس في نافذة الفجر (عرض بس)
    if prices: H.price_sync_due = lambda *a, **k: True; H.mark_price_sync_done = lambda *a, **k: None
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    def hs(name, mod, tok):
        H.reset_guard(); cap.clear(); m = __import__(mod); setattr(m, tok, lambda *a, **k: "PLAN")
        if name == "doom" and prices: m.daily_modes = lambda *a, **k: (True, False, True)
        run = m.run_sync() if hasattr(m, "run_sync") else None
        if run is None:
            os.environ["VERA_HS_WRITE_ENABLED"] = "1"
            if prices: os.environ["VERA_HS_PRICE_WRITE_ENABLED"] = "1"
            try: m.main()
            finally: os.environ.pop("VERA_HS_WRITE_ENABLED"); os.environ.pop("VERA_HS_PRICE_WRITE_ENABLED", None)
            run = load(os.path.join(data, "vera_hungerstation_stock_sync_last_run.json"))
        for b in run["branches"].values():
            v = str(b["vendor_id"]); ch = next((c for u, c in cap.items() if v in u), []); cat = load(os.path.join(data, "hs_catalog_cache", v + ".json"), {}).get("products", []); mx = b.get("max_qty_sent") or {}
            dump(os.path.join(out, "hs", v + ".json"), {"planned_at": now, "vendor_id": v, "full_push": b.get("full_push"), "changes": ch,
                 "target": {p["sku"]: [bool(p.get("active")), p.get("price"), mx.get(p["sku"])] for p in cat if p.get("sku")}})
            status["hs " + v] = [len(cat), len(ch)]
    def jz(name, mod, store):
        import jahez_client as jc, jahez_sync_engine as E, jahez_catalog_cache as jcc
        m = __import__(mod); live = load(os.path.join(data, ("vera_" if name == "vera" else "") + "jahez_sync.json")); jc.fetch_branches = lambda *a, **k: live["jahez_branches"]
        if hasattr(m, "_run_reconciliation"): m._run_reconciliation = lambda *a, **k: {"skipped": "plan-only"}
        r = m.run_sync("PLAN", store); assert not r.get("error"), r.get("message")
        items = jcc.load(store)["items"]; ops = {str(o["integration_id"]): o for o in r["write_plan"]}; pr = {str(o.get("integration_id") or o.get("integrationId")): o for o in r["price_plan"]}; t = {}
        for p in items:
            i = str(p.get("integrationId") or p.get("id")); o = ops.get(i) or {}
            t[i] = [str(p.get("sku")), sorted(o.get("new_soldout", E._read_soldout(p))), sorted(o.get("hidden_branches") if o.get("hidden_branches") is not None else E.branch_ids(p.get("hiddenBranches"))), p.get("price")]
        dump(os.path.join(out, "jahez", name + ".json"), {"planned_at": now, "store": store, "catalog_fetched_at": jcc.load(store)["fetched_at"], "changes": r["write_plan"], "price_plan": r["price_plan"], "target": t})
        status["jahez " + name] = [len(t), len(r["write_plan"]), len(r["price_plan"])]
    for f, a in ((hs, ("doom", "hungerstation_stock_sync", "get_hs_token")), (hs, ("vera", "vera_hungerstation_stock_sync", "get_hs_token")), (jz, ("doom", "jahez_sync_run", "8856")), (jz, ("vera", "vera_jahez_sync", "2206"))):
        k = f.__name__ + "_" + a[0]
        try: f(*a)
        except SystemExit as e: status[k] = "اتخطت (exit %s) - رصيد قديم؟" % e.code
        except Exception as e: status[k] = "فشل %s: %s" % (type(e).__name__, str(e)[:160]); traceback.print_exc(limit=3)
    dump(os.path.join(out, "status.json"), {"planned_at": now, "steps": status, "files_read": sorted(used | {os.path.relpath(m.__file__, code) for m in list(sys.modules.values()) if (getattr(m, "__file__", None) or "").startswith(code + os.sep)})}); print(json.dumps(status, ensure_ascii=False, indent=1)); return status

if __name__ == "__main__": main(*sys.argv[1:4])
