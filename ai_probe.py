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
import base64
from concurrent.futures import ThreadPoolExecutor
Q = "Product barcode 3574661448206. Use web search. Reply only JSON: {\"brand\":\"\",\"name_en\":\"\",\"size\":\"\",\"page_urls\":[]}"
v = "".join(os.environ["GEMINI_API_KEY2"].split()); H = {"x-goog-api-key": v}; B = "https://generativelanguage.googleapis.com/v1beta/models/"
img = base64.b64encode(urllib.request.urlopen(urllib.request.Request("https://img.3pico.com/p/cd4fe7770d93d633.jpg", headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()).decode()
def g(a):
    m, kind = a
    body = {"contents": [{"parts": [{"text": Q}]}], "tools": [{"google_search": {}}]} if kind == "search" else {"contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": img}}, {"text": "Read the pack. JSON only: {brand,name_en,name_ar,size,strength}"}]}]}
    s, d = call(B + m + ":generateContent", body, H)
    if s != 200: return f"G {m} {kind} {s} {str(d)[:110]}"
    c = (d.get("candidates") or [{}])[0]; t = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))
    return f"G {m} {kind} 200 chunks={len(c.get('groundingMetadata', {}).get('groundingChunks', []))} tok={d.get('usageMetadata', {}).get('totalTokenCount')} " + " ".join(t.split())[:230]
MS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.7-flash", "gemini-3.8-flash", "gemini-3.1-flash-lite", "gemini-flash-lite-latest", "gemini-4-neon", "gemini-4-helium", "gemma-4-31b-it"]
with ThreadPoolExecutor(6) as ex:
    for l in ex.map(g, [(m, k) for k in ("search", "vision") for m in MS]): print(l)
v = "".join(os.environ["GROQ_API_KEY"].split()); H2 = {"Authorization": "Bearer " + v}; U = "https://api.groq.com/openai/v1/chat/completions"
for m, extra in (("openai/gpt-oss-120b", {"tools": [{"type": "browser_search"}]}), ("openai/gpt-oss-20b", {"tools": [{"type": "browser_search"}]})):
    s, d = call(U, {"model": m, "messages": [{"role": "user", "content": Q}], **extra}, H2); print("Q", m, "search", s, " ".join(str(d["choices"][0]["message"]["content"]).split())[:350] if s == 200 else d, d.get("usage", {}).get("total_tokens") if s == 200 else "")
s, d = call(U, {"model": "qwen/qwen3.8-27b", "messages": [{"role": "user", "content": [{"type": "text", "text": "Read the pack. JSON only: {brand,name_en,name_ar,size,strength}"}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}}]}]}, H2); print("Q qwen vision", s, " ".join(str(d["choices"][0]["message"]["content"]).split())[-300:] if s == 200 else d)
