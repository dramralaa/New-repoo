"""قسم هنجر لكل صنف: نموذجين مختلفين على نفس الدفعة، والمتفق عليه = مؤكد. أسماء منتجات بس. اللوج أعداد."""
import csv, json, os, re, time
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("SHARD", "0"); os.environ.setdefault("SHARDS", "1")
import treasure_fill as T
P = T.OUT; T0 = time.time(); MAXS = int(os.environ.get("MAXSEC", "1500")); LIM = int(os.environ.get("LIMIT", "100")); BS = 50
C = [r for r in csv.DictReader(open("hs_tree.csv", encoding="utf-8-sig")) if r["Sub-Category (en)"]]; IDS = {r["category_id"] for r in C}; TREE = "\n".join(f"{r['category_id']}: {r['Main Category (en)']} > {r['Sub-Category (en)']}" for r in C)
GEM = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemma-4-31b-it", "gemini-3.5-flash", "gemini-3.7-flash"]; GRQ = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"]
def ask(m, q):
    if "/" in m: d = T.post("https://api.groq.com/openai/v1/chat/completions", {"model": m, "messages": [{"role": "user", "content": q}], "temperature": 0, "max_completion_tokens": 2500, "reasoning_effort": "low" if "oss" in m else "none"}, {"Authorization": "Bearer " + T.QK}, m); t = d["choices"][0]["message"].get("content") if d else ""
    else: d = T.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", {"contents": [{"parts": [{"text": q}]}], "generationConfig": {"temperature": 0}}, {"x-goog-api-key": T.GK}, m); t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought")) if d and d.get("candidates") and d["candidates"][0].get("content") else ""
    o = {int(a): b for a, b in re.findall(r"^\W*(\d+)\W+(\d+)\W*$", t or "", re.M) if b in IDS or b == "0"}
    return o
def batch(a):
    i, B = a; q = "Assign each pharmacy product to exactly one category id from the list. Use the product type, not the brand. If the name does not tell what the product is, answer 0.\nCategories:\n" + TREE + "\nProducts:\n" + "\n".join(f"{j}: {e['name']}" for j, e in enumerate(B)) + "\nReply with one line per product and nothing else: product_number=category_id"
    got = []
    M = GEM + GRQ; M = M[i % len(M):] + M[:i % len(M)]
    for m in M:
        if len(got) == 2 or time.time() - T0 > MAXS: break
        if T.stop.get(m): continue
        r = ask(m, q)
        if len(r) >= len(B) * .8: got.append((m, r))
        else: T.inc("short")
    print("دفعة", i, len(got), flush=True)
    return [{"bc": e["bc"], "votes": [[m, r.get(j, "")] for m, r in got]} for j, e in enumerate(B)] if got else []
os.makedirs(P + "/cats", exist_ok=True); seen = {r["bc"] for f in os.listdir(P + "/cats") for r in json.load(open(f"{P}/cats/{f}")) if len(r["votes"]) > 1}
L = [e for e in json.load(open(P + "/cats_input.json")) if e["bc"] not in seen][:LIM]; B = [L[i:i + BS] for i in range(0, len(L), BS)]; print("أصناف", len(L), "دفعات", len(B))
with ThreadPoolExecutor(3) as ex: R = [x for r in ex.map(batch, enumerate(B)) for x in r]
if R: json.dump(R, open(f"{P}/cats/{os.environ['GITHUB_RUN_ID']}.json", "w"), ensure_ascii=False)
ag = sum(len(r["votes"]) > 1 and r["votes"][0][1] == r["votes"][1][1] not in ("", "0") for r in R); print("خلص", len(R), "متفق", ag, json.dumps(T.stat), "ثانية", int(time.time() - T0)); print("وقف", json.dumps(T.stop, ensure_ascii=False)[:1200])
