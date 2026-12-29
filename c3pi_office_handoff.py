"""تسليم ملفات doom-data من الدفع عندنا للمكتب (3pi) من غير فجوة.
python3 c3pi_office_handoff.py <dst> <out>
- لو <dst>/_office/publish.txt موجود: أي ملف مكتوب فيه (مسار كامل أو نمط glob، يبدأ بـdata/) بيتشال من out، يعني إحنا ما بنكتبهوش.
- حماية: لو data/live/live_days.json المنشور أقدم من 45 دقيقة يبقى نشر المكتب واقف، وبنرجع ندفع كله.
- غياب الملف = الوضع العادي. أي خطأ = الوضع العادي."""
import datetime, fnmatch, json, os, sys
MAX_AGE_MIN = 45
KEEP = {"data/health/doom_data_push.json"}   # علامة الدفع بتاعتنا

# 29-12: المكتب بينشرهم بنفسه ومصدرهم عندنا وقف أو هيقف، فما بيتدفعوش أبدًا (حتى لو نشر المكتب اتأخر). طلب المكتب 29-12 05:25
RETIRED = {"data/vera/jahez_sync.json", "data/vera/delivery_audit.json", "data/vera/jahez_cancelled_orders.json", "data/vera/platform_orders.json",
           "data/live/live_days.json", "data/stock_balance.json", "data/scraps_doom.json"}
# 29-12: ملفات ثابتة أو مصدرها وقف. الدفع كان بيكتب نسختنا القديمة فوق أي تعديل من المكتب. النسخة الموجودة في doom-data بتفضل مكانها (ما بنمسحش)
FROZEN = ["data/doom_rules/*", "data/vera/rules/*", "data/transfer_tests/*", "data/shifty_export/*", "data/delta/*", "data/hs_campaigns/*",
          "data/juleb_reports/doom_product_taxes*", "data/juleb_reports/doom_pos_sales_details_2026_10.json", "data/juleb_reports/doom_gtin_list.json",
          "data/doom_supplier_*", "data/cost_corrections.json", "data/hungerstation_invoice_price_audit.json", "data/hs_price_gate.json",
          "data/hs_orders_recon.json", "data/vera/hs_orders_recon.json", "data/vera/jahez_reconciliation.json",
          "data/health/hs_*", "data/health/jahez_*", "data/health/shifty*", "data/health/juleb_*", "data/health/vera_*",
          "data/vera/health/vera_*", "data/vera/health/juleb_*",
          "data/cache/pareto_top50_medicines.json", "data/cache/branch_incentive_config.json", "data/financial/*", "data/health/purchase_receipts.json",
          "data/hs_offer_items_doom.json", "data/juleb_reports/commission_list_changes.json", "data/vera/fin_lines_2026.json",
          "data/vera/monthly_sales_2026.json", "data/vera/offer_ledger.json", "data/vera/orders_index_2026.json", "data/vera/shifts.json"]

def retire(out):
    gone = [r for r in sorted(RETIRED) if os.path.exists(os.path.join(out, r))]
    for r in gone: os.remove(os.path.join(out, r))
    print("retired: %d ملف ما بندفعهمش: %s" % (len(gone), " ".join(gone)))
    n = 0
    for r, _, fs in os.walk(out):
        for f in fs:
            full = os.path.join(r, f); rel = os.path.relpath(full, out).replace(os.sep, "/")
            if any(fnmatch.fnmatchcase(rel, q) for q in FROZEN): os.remove(full); n += 1
    print("frozen: %d ملف ثابت سايبينه زي ما هو" % n)

def left(out):
    fs = sorted(os.path.relpath(os.path.join(r, f), out) for r, _, x in os.walk(out) for f in x)
    print("left: %d ملف لسه من عندنا: %s" % (len(fs), " ".join(x[5:] for x in fs)))

def main(dst, out, now=None):
    p = os.path.join(dst, "_office", "publish.txt")
    if not os.path.exists(p): print("handoff: مفيش publish.txt (الوضع العادي)"); return 0
    pats = [x.strip().lstrip("./") for x in open(p, encoding="utf-8") if x.strip() and not x.lstrip().startswith("#")]
    pats = [x for x in pats if x.startswith("data/")]
    now = now or datetime.datetime.utcnow() + datetime.timedelta(hours=3)
    gen = str(json.load(open(os.path.join(dst, "data/live/live_days.json"), encoding="utf-8"))["generated_at"])[:19].replace("T", " ")
    age = (now - datetime.datetime.strptime(gen, "%Y-%m-%d %H:%M:%S")).total_seconds() / 60
    if age > MAX_AGE_MIN: print("::warning::handoff: LIVE المنشور عمره %d دقيقة - بندفع كله" % age); return 0
    n = 0
    for r, _, fs in os.walk(out):
        for f in fs:
            full = os.path.join(r, f); rel = os.path.relpath(full, out).replace(os.sep, "/")
            if rel not in KEEP and any(fnmatch.fnmatchcase(rel, q) for q in pats): os.remove(full); n += 1
    print("handoff: %d ملف سايبينه للمكتب (%d سطر في القايمة، عمر LIVE %d د)" % (n, len(pats), age)); return n

if __name__ == "__main__":
    retire(sys.argv[2])
    try: main(sys.argv[1], sys.argv[2])
    except Exception as e: print("::warning::handoff اتخطى:", type(e).__name__)
    left(sys.argv[2])
