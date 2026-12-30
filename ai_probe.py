"""اختبار مفاتيح Gemini وGroq: الموديلات المتاحة وطلب بحث واحد. ما بيطبعش أي مفتاح."""
import os, json, urllib.request, urllib.error
def call(url, body=None, h=None):
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0", **(h or {})})
    try: return 200, json.load(urllib.request.urlopen(r, timeout=50))
    except urllib.error.HTTPError as e:
        t = e.read().decode("utf8", "ignore")
        try: t = json.loads(t).get("error", {}).get("message", "")
        except Exception: pass
        return e.code, str(t)[:260]
    except Exception as e: return 0, type(e).__name__
Q = "Product barcode 3574661448206. Use web search. Reply only JSON: {\"brand\":\"\",\"name_en\":\"\",\"size\":\"\",\"page_urls\":[]}"
for k in ("GEMINI_API_KEY", "GEMINI_API_KEY2"):
    v = "".join(os.environ.get(k, "").split())
    if not v: print(k, "فاضي"); continue
    H = {"x-goog-api-key": v}; B = "https://generativelanguage.googleapis.com/v1beta/"
    s, d = call(B + "models?pageSize=200", h=H); print(k, s, [m["name"][7:] for m in d.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])] if s == 200 else d)
    for m in ("gemini-3.6-flash", "gemini-2.5-flash", "gemini-2.5-flash-lite"):
        s, d = call(B + f"models/{m}:generateContent", {"contents": [{"parts": [{"text": Q}]}], "tools": [{"google_search": {}}]}, H)
        print(" بحث", m, s, (json.dumps(d["candidates"][0]["content"]["parts"][-1], ensure_ascii=False)[:400], len(d["candidates"][0].get("groundingMetadata", {}).get("groundingChunks", [])), d.get("usageMetadata", {}).get("totalTokenCount")) if s == 200 and d.get("candidates", [{}])[0].get("content", {}).get("parts") else str(d)[:260])
v = "".join(os.environ.get("GROQ_API_KEY", "").split()); H = {"Authorization": "Bearer " + v}
s, d = call("https://api.groq.com/openai/v1/models", h=H); ids = [m["id"] for m in d["data"]] if s == 200 else d; print("GROQ", s, ids)
for m in ("groq/compound", "groq/compound-mini"):
    s, d = call("https://api.groq.com/openai/v1/chat/completions", {"model": m, "messages": [{"role": "user", "content": Q}]}, H); print(" بحث", m, s, d["choices"][0]["message"]["content"][:400] if s == 200 else d)
