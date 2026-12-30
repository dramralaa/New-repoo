"""أعمار ملفات بيانات المكتب: آخر commit لكل ملف. قراية بس، وبيطبع أسماء ملفات وأعمار بس."""
import collections, os, subprocess, tempfile, time
now = time.time()
for repo in ("doom-data", "doom-vera-data"):
    d = tempfile.mkdtemp()
    h = "AUTHORIZATION: basic " + __import__("base64").b64encode(("x-access-token:" + "".join(os.environ["T"].split())).encode()).decode()
    r = subprocess.run(["git", "-c", "http.extraheader=" + h, "clone", "-q", "--bare", "--single-branch", "--branch", "main", "--filter=blob:none", "--shallow-since=2026-12-20", f"https://github.com/3pi-company/{repo}.git", d], capture_output=True, text=True)
    if r.returncode: print(repo, "تعذر"); continue
    g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True).stdout
    live = set(g("ls-tree", "-r", "--name-only", "HEAD").splitlines()); last = {}; t = who = None
    for l in g("-c", "core.quotepath=off", "log", "--no-renames", "--name-only", "--format=@%ct|%an").splitlines():
        if l.startswith("@"): t, who = l[1:].split("|", 1); t = int(t)
        elif l and l not in last: last[l] = (t, "احنا" if "data-bot" in who else "المكتب")
    rows = [(last.get(f, (0, "?")), f) for f in live if f.endswith((".json", ".csv", ".parquet", ".gz"))]
    print(f"== {repo}: {len(rows)} ملف | اتحدث في آخر 12 ساعة {sum(now - r[0][0] < 43200 for r in rows)}")
    cut = 1798556400  # 29-12 18:00 الرياض: بعد وقف جدولاتنا
    grp = collections.defaultdict(list)
    for (t, w), f in rows:
        if t < cut: grp[os.path.dirname(f)].append((t, w, os.path.basename(f)))
    for k in sorted(grp):
        v = sorted(grp[k], reverse=True)
        recent = [x for x in v if x[0] > cut - 5 * 86400]
        print(f"-- {k}: {len(v)} واقف (منهم {len(recent)} كان بيتحدث في آخر 5 أيام)")
        for t, w, f in recent[:25]: print("    ", time.strftime("%m-%d %H:%M", time.gmtime(t + 10800)), w, f)
