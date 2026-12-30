"""أسماء عربية وماركة وحجم وقسم هنجر للأصناف الناقصة: دفعات 20 صنف لنماذج مجانية، وفحص الأرقام. الناتج في الريبو الخاص، واللوج أعداد بس."""
import csv, json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("SHARD", "0"); os.environ.setdefault("SHARDS", "1")
import treasure_fill as T
P = T.OUT; T0 = time.time(); MAXS = int(os.environ.get("MAXSEC", "1500")); LIM = int(os.environ.get("LIMIT", "40")); PRI = [int(c) for c in os.environ.get("PRI", "1")]
C = [r for r in csv.DictReader(open("hs_tree.csv", encoding="utf-8-sig")) if r["Sub-Category (en)"]]; IDS = {r["category_id"] for r in C}; TREE = "\n".join(f"{r['category_id']}: {r['Main Category (en)']} > {r['Sub-Category (en)']}" for r in C)
MODELS = ["groq:qwen/qwen3.8-27b", "groq:openai/gpt-oss-120b", "gem:gemini-3.1-flash-lite", "gem:gemini-3.5-flash-lite", "gem:gemma-4-31b-it", "gem:gemini-3.5-flash", "gem:gemini-3.7-flash"]
def ask(m, q):
    k, n = m.split(":", 1)
    if k == "groq": d = T.post("https://api.groq.com/openai/v1/chat/completions", {"model": n, "messages": [{"role": "user", "content": q}], "temperature": 0, "max_completion_tokens": 5500, "reasoning_effort": "low" if "oss" in n else "none"}, {"Authorization": "Bearer " + T.QK}, m); t = d["choices"][0]["message"].get("content") if d else ""
    else: d = T.post(f"https://generativelanguage.googleapis.com/v1beta/models/{n}:generateContent", {"contents": [{"parts": [{"text": q}]}], "generationConfig": {"temperature": 0}}, {"x-goog-api-key": T.GK}, m); t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought")) if d and d.get("candidates") and d["candidates"][0].get("content") else ""
    x = re.search(r"\[.*\]", t or "", re.S)
    try: return json.loads(x[0]) if x else None
    except Exception: T.inc("bad_json"); return None
def batch(a):
    i, B = a; items = "\n".join(json.dumps({"n": j, "name": e["name"], "cat": e["cat"], "store_ar": e["store_ar"][:1]}, ensure_ascii=False) for j, e in enumerate(B))
    q = f"""You write product names for a Saudi pharmacy's online catalogue. For every item return an object with:
n (same number), name_en (clean English: brand, product, variant, form, size. Fix spelling only when sure. Keep every number, strength, shade and size exactly), name_ar (natural Arabic retail name with the same brand, variant, numbers and size. Brand written the way Saudi stores write it. Western digits. No commas. No medical claims), brand_en, brand_ar, size (with unit or empty), hs_category_id (one id from the list or empty when unsure), confidence (high, medium, low).
"store_ar" is the Arabic name another store uses for the same barcode. Use it when it agrees with our name, and set confidence low when it is a different product. If the short name is not clear, set confidence low instead of guessing. Drop price or stock notes such as dates and * marks.
Categories:
{TREE}
Items:
{items}
Reply with ONLY a JSON array."""
    for z in range(len(MODELS)):
        m = MODELS[(i + z) % len(MODELS)]
        if time.time() - T0 > MAXS: return []
        if T.stop.get(m): continue
        r = ask(m, q)
        if not isinstance(r, list): T.inc("retry"); continue
        out = []
        for x in r:
            if not isinstance(x, dict) or not str(x.get("n", "")).isdigit() or int(x["n"]) >= len(B): continue
            e = B[int(x["n"])]; y = {k: str(x.get(k) or "").replace("،", " ").replace(",", " ").strip() for k in ("name_en", "name_ar", "brand_en", "brand_ar", "size", "hs_category_id", "confidence")}
            if y["hs_category_id"] not in IDS: y["hs_category_id"] = ""
            out.append({"bc": e["bc"], "src": e["name"], "store_ar": e["store_ar"][:1], **y, "by": m.split(":")[1]})
        if len(out) >= len(B) * .8: print("دفعة", i, len(out), m.split(":")[1], flush=True); return out
    return []
seen = set(); os.makedirs(P + "/names", exist_ok=True)
for f in os.listdir(P + "/names"): seen |= {r["bc"] for r in json.load(open(f"{P}/names/{f}"))}
L = [e for e in json.load(open(P + "/names_input.json")) if e["p"] in PRI and e["bc"] not in seen][:LIM]; B = [L[i:i + 20] for i in range(0, len(L), 20)]; print("أصناف", len(L), "دفعات", len(B))
with ThreadPoolExecutor(3) as ex: R = [x for r in ex.map(batch, enumerate(B)) for x in r]
if R: json.dump(R, open(f"{P}/names/{os.environ['GITHUB_RUN_ID']}.json", "w"), ensure_ascii=False, indent=0)
print("خلص", len(R), json.dumps(T.stat), "ثانية", int(time.time() - T0)); print("وقف", json.dumps(T.stop, ensure_ascii=False)[:1500])
