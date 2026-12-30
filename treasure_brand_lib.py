import treasure_fill as T
GEM = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemma-4-31b-it", "gemini-3.5-flash", "gemini-3.7-flash"]; GRQ = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"]
def ask_raw(m, q, mx=4000):
    if "/" in m: d = T.post("https://api.groq.com/openai/v1/chat/completions", {"model": m, "messages": [{"role": "user", "content": q}], "temperature": 0, "max_completion_tokens": mx, "reasoning_effort": "low" if "oss" in m else "none"}, {"Authorization": "Bearer " + T.QK}, m); return (d["choices"][0]["message"].get("content") or "") if d else ""
    d = T.post(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent", {"contents": [{"parts": [{"text": q}]}], "generationConfig": {"temperature": 0}}, {"x-goog-api-key": T.GK}, m); return "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"] if not p.get("thought")) if d and d.get("candidates") and d["candidates"][0].get("content") else ""
