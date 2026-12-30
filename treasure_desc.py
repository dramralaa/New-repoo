"""وصف عربي قصير + وصف SEO لأصناف مش دوا، من الاسم والماركة والقسم والمقاس بس (من غير نسخ من متاجر ولا كلام علاجي). اللوج أعداد."""
import json, os, re, time
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("SHARD", "0"); os.environ.setdefault("SHARDS", "1")
import treasure_fill as T
from treasure_brand_lib import ask_raw, GEM, GRQ
P = T.OUT + "/desc"; T0 = time.time(); MAXS = int(os.environ.get("MAXSEC", "1200")); LIM = int(os.environ.get("LIMIT", "200")); BS = 20
BAN = re.compile(r"يعالج|علاج|يشفي|شفاء|يقضي|طبي[اً]? مثبت|مضمون|أفضل|الأفضل|الافضل|نتائج|سحري|آمن تماما|للحوامل|السرطان|الاكزيما|الإكزيما|الصدفية|حب الشباب|التهاب|عدوى|سعر|خصم|عرض|توصيل|شحن|متجر|ريال")
num = lambda s: set(re.findall(r"\d+(?:\.\d+)?", (s or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))))
def ok(e, d):
    if not 40 <= len(d) <= 320: return "طول"
    if BAN.search(d): return "كلام ممنوع"
    if re.search(r"[\u064B-\u0652]", d): return "تشكيل"
    if not num(d) <= num(" ".join(str(v) for v in e.values())): return "رقم مش في الاسم"
    if len(re.findall(r"[A-Za-z]{3,}", d)) > 6: return "إنجليزي كتير"
    return ""
def batch(a):
    i, B = a
    q = ("اكتب لكل منتج وصفا عربيا بسيطا لمتجر إلكتروني من جملتين (من 60 إلى 220 حرف). اعتمد على البيانات المكتوبة فقط: نوع المنتج والماركة والرائحة أو اللون أو الدرجة والمقاس وطريقة الاستخدام البديهية لنوعه. "
         "ممنوع أي ادعاء علاجي أو مكونات أو نتائج أو أرقام غير مكتوبة، وممنوع كلمات أفضل ومضمون، وممنوع التشكيل. لو البيانات لا توضح ما هو المنتج اكتب -.\n"
         "سطر واحد لكل منتج بالشكل: رقم|الوصف\nالمنتجات:\n"
         + "\n".join(f"{j}: {e['ar']} | {e['en']} | الماركة: {e.get('brand','') or '-'} | القسم: {e.get('cat','') or '-'} | المقاس: {e.get('size','') or '-'}" for j, e in enumerate(B)))
    M = GEM + GRQ; M = M[i % len(M):] + M[:i % len(M)]
    for m in M:
        if time.time() - T0 > MAXS: break
        if T.stop.get(m): continue
        t = ask_raw(m, q); r = {int(a): b.strip() for a, b in re.findall(r"^\W*(\d+)\s*\|\s*(.+?)\s*\|?$", t, re.M)}
        if len(r) >= len(B) * .8: return [{"bc": e["bc"], "desc": r.get(j, "").strip("-"), "why": "فاضي" if r.get(j, "-") == "-" else ok({k: v for k, v in e.items() if k != "bc"}, r[j]), "model": m} for j, e in enumerate(B)]
        T.inc("short")
    return []
os.makedirs(P, exist_ok=True); seen = {r["bc"] for f in os.listdir(P) if f != "input.json" for r in json.load(open(f"{P}/{f}"))}
L = [e for e in json.load(open(P + "/input.json")) if e["bc"] not in seen][:LIM]; B = [L[i:i + BS] for i in range(0, len(L), BS)]; print("أصناف", len(L), "دفعات", len(B))
with ThreadPoolExecutor(4) as ex: R = [x for r in ex.map(batch, enumerate(B)) for x in r]
if R: json.dump(R, open(f"{P}/{os.environ['GITHUB_RUN_ID']}.json", "w"), ensure_ascii=False)
c = {}
for r in R: c[r["why"] or "سليم"] = c.get(r["why"] or "سليم", 0) + 1
print("خلص", len(R), json.dumps(c, ensure_ascii=False), json.dumps(T.stat), "ثانية", int(time.time() - T0)); print("وقف", json.dumps(T.stop, ensure_ascii=False)[:1200])
