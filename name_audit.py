"""فحص الأسماء العربي المعروضة مقابل الإنجليزي: ترجمة حرفية غلط أو منتج مختلف. أسماء منتجات بس. اللوج أعداد."""
import json, os, re, time
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("SHARD", "0"); os.environ.setdefault("SHARDS", "1")
import treasure_fill as T
from treasure_cats_ask import ask
P = T.OUT + "/name_audit"; T0 = time.time(); MAXS = int(os.environ.get("MAXSEC", "1500")); LIM = int(os.environ.get("LIMIT", "100")); BS = 40
MODELS = ["gemini-3.5-flash-lite", "qwen/qwen3.8-27b", "gemini-3.1-flash-lite", "gemini-3.5-flash", "openai/gpt-oss-120b", "gemma-4-31b-it", "gemini-3.7-flash"]
RUN = os.environ["GITHUB_RUN_ID"]
def batch(a):
    i, n, B = a
    q = """You check Arabic product names shown to shoppers of Saudi pharmacies against the English name of the same item.
Report ONLY serious mistakes, expect fewer than 1 in 12:
- a brand translated by its dictionary meaning instead of written by sound (Pigeon as "الحمام", Parachute as "المظلي", One Alpha as "واحد ألفا")
- a wrong product type or another brand's product (conditioner called shampoo, brush called bottle)
- machine translation nonsense, or a wrong body part or medical word (cervical collar called "عنق الرحم")
- a number that CONTRADICTS the English one: other strength, size, count or shade
Do NOT report: a detail missing from the Arabic name, an extra detail, missing size, spelling variants, capsule/tablet wording, unit spelling, word order, brand missing, English words or digits inside the Arabic, or a benefit described in other words. If the Arabic name still points a shopper to the right product, do not report it.
For each reported item write a corrected Arabic name: brand by sound as Saudi stores write it, right product type, same numbers and size as the English name, Western digits, no commas, no medical claims.
Reply with ONLY a JSON array of {"n":number,"problem":"few words in English","kind":"brand_translated|wrong_product|nonsense|number_mismatch|medical_word","fixed_ar":"..."}. Reply [] when all are fine.
Items:
""" + "\n".join(f"{j} | {e['en']} | {e['ar']}" for j, e in enumerate(B))
    for z in range(len(MODELS)):
        m = MODELS[(i + z) % len(MODELS)]
        if time.time() - T0 > MAXS: return None
        if T.stop.get(m): continue
        t = ask(m, q, 4000); x = re.search(r"\[.*\]", t or "", re.S)
        try: r = json.loads(x[0])
        except Exception: T.inc("retry"); continue
        out = [{"id": B[int(y["n"])]["id"], "en": B[int(y["n"])]["en"], "ar": B[int(y["n"])]["ar"], "problem": str(y.get("problem"))[:90], "kind": str(y.get("kind")), "fixed_ar": str(y.get("fixed_ar") or "").replace("،", " ").replace(",", " "), "by": m} for y in r if isinstance(y, dict) and str(y.get("n", "")).isdigit() and int(y["n"]) < len(B)]
        print("دفعة", n, i, len(out), m, flush=True); return {"client": n, "ids": [e["id"] for e in B], "by": m, "flags": out}
    return None
seen = {}
for f in os.listdir(P):
    if f.startswith("res_"):
        for r in json.load(open(f"{P}/{f}")): seen.setdefault(r["client"], set()).update(r["ids"])
J = []
for n in ("C-0007", "C-0006"):
    L = [e for e in json.load(open(f"{P}/{n}_input.json")) if e["id"] not in seen.get(n, ())]; J += [(n, L[i:i + BS]) for i in range(0, len(L), BS)]
J = J[:LIM]; print("دفعات", len(J))
with ThreadPoolExecutor(4) as ex: R = [r for r in ex.map(batch, [(i, n, b) for i, (n, b) in enumerate(J)]) if r]
if R: json.dump(R, open(f"{P}/res_{RUN}.json", "w"), ensure_ascii=False, indent=0)
print("خلص", len(R), "من", len(J), "ملاحظات", sum(len(r["flags"]) for r in R), json.dumps(T.stat), "ثانية", int(time.time() - T0)); print("وقف", json.dumps(T.stop, ensure_ascii=False)[:1200])
