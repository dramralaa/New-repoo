"""ماركة + شكل المنتج (+ مادة فعالة للأدوية) من اسم المنتج: نموذجين مختلفين على نفس الدفعة. أسماء منتجات بس. اللوج أعداد."""
import json, os, re, time
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("SHARD", "0"); os.environ.setdefault("SHARDS", "1")
import treasure_fill as T
P = T.OUT + "/brands"; T0 = time.time(); MAXS = int(os.environ.get("MAXSEC", "1200")); LIM = int(os.environ.get("LIMIT", "400")); BS = 40
GEM = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemma-4-31b-it", "gemini-3.5-flash", "gemini-3.7-flash"]; GRQ = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"]
def ask(m, q):
    if "/" in m: d = T.post("https://api.groq.com/openai/v1/chat/completions", {"model": m, "messages": [{"role": "user", "content": q}], "temperature": 0, "max_completion_tokens": 4000, "reasoning_effort": "low" if "oss" in m else "none"}, {"Authorization": "Bearer " + T.QK}, m); t = d["choices"][0]["message"].get("content") if d else ""
    else: d = T.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", {"contents": [{"parts": [{"text": q}]}], "generationConfig": {"temperature": 0}}, {"x-goog-api-key": T.GK}, m); t = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought")) if d and d.get("candidates") and d["candidates"][0].get("content") else ""
    o = {}
    for l in (t or "").splitlines():
        f = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(f) == 5 and re.fullmatch(r"\d+", f[0]): o[int(f[0])] = ["" if x in ("-", "?") else x for x in f[1:]]
    return o
def batch(a):
    i, B = a
    q = ("For each pharmacy product label, extract details for an online store in Saudi Arabia. Output one line per product, exactly 5 fields separated by | and nothing else:\n"
         "number|brand in English|brand in Arabic as printed or commonly written|product form in Arabic (كريم, شامبو, أقراص, شراب, فرشاة ...)|active ingredient(s) in English, only for medicines\n"
         "Brand = the trade name or maker name that is written in the label; for a medicine use its trade name without strength. If the label has no brand (generic item) write -. Never invent a brand that is not in the label. If unsure of any field write -.\nProducts:\n"
         + "\n".join(f"{j}: {e['name']}" for j, e in enumerate(B)))
    got = []; M = GEM + GRQ; M = M[i % len(M):] + M[:i % len(M)]
    for m in M:
        if len(got) == 2 or time.time() - T0 > MAXS: break
        if T.stop.get(m): continue
        r = ask(m, q)
        if len(r) >= len(B) * .8: got.append((m, r))
        else: T.inc("short")
    print("دفعة", i, len(got), flush=True)
    return [{"bc": e["bc"], "votes": [[m, r.get(j)] for m, r in got]} for j, e in enumerate(B)] if got else []
os.makedirs(P, exist_ok=True); seen = {r["bc"] for f in os.listdir(P) if f != "input.json" for r in json.load(open(f"{P}/{f}")) if len(r["votes"]) > 1}
L = [e for e in json.load(open(P + "/input.json")) if e["bc"] not in seen][:LIM]; B = [L[i:i + BS] for i in range(0, len(L), BS)]; print("أصناف", len(L), "دفعات", len(B))
with ThreadPoolExecutor(4) as ex: R = [x for r in ex.map(batch, enumerate(B)) for x in r]
if R: json.dump(R, open(f"{P}/{os.environ['GITHUB_RUN_ID']}.json", "w"), ensure_ascii=False)
print("خلص", len(R), "برأيين", sum(len(r["votes"]) > 1 for r in R), json.dumps(T.stat), "ثانية", int(time.time() - T0)); print("وقف", json.dumps(T.stop, ensure_ascii=False)[:1200])
