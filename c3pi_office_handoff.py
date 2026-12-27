"""تسليم ملفات doom-data من الدفع عندنا للمكتب (3pi) من غير فجوة.
python3 c3pi_office_handoff.py <dst> <out>
- لو <dst>/_office/publish.txt موجود: أي ملف مكتوب فيه (مسار كامل أو نمط glob، يبدأ بـdata/) بيتشال من out، يعني إحنا ما بنكتبهوش.
- حماية: لو data/live/live_days.json المنشور أقدم من 45 دقيقة يبقى نشر المكتب واقف، وبنرجع ندفع كله.
- غياب الملف = الوضع العادي. أي خطأ = الوضع العادي."""
import datetime, fnmatch, json, os, sys
MAX_AGE_MIN = 45
KEEP = {"data/health/doom_data_push.json"}   # علامة الدفع بتاعتنا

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
    try: main(sys.argv[1], sys.argv[2])
    except Exception as e: print("::warning::handoff اتخطى:", type(e).__name__)
