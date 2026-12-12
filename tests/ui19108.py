#!/usr/bin/env python3
# VELESSTROY 1.9.108 — после разбора падения 12.12 (vs-diag: 13:18 и 13:33 распознавание сканов по 130–140 с, в 13:36 обычные запросы ждали 60–150 с):
# тяжёлое распознавание — по одному за раз (очередь), один поток (OMP_THREAD_LIMIT=1), низкий приоритет; лёгкие скрипты не ждут.
import os, subprocess, time, tempfile, re
R = os.environ.get("R", "/home/claude/vs_snap"); RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
sh = open(os.path.join(R, "install.sh"), encoding="utf-8").read()
ok("Служба: OMP_THREAD_LIMIT=1 и PATH с обёрткой $APP/bin первым", "Environment=OMP_THREAD_LIMIT=1" in sh and "Environment=PATH=$APP/bin:" in sh)
w = sh.split("cat > \"$APP/bin/python3\" <<'PYW'\n", 1)[1].split("\nPYW\n", 1)[0]
ok("Обёртка: ocr_*/zay_ocr_pages/to_text/to_md — через flock + nice 19 + один поток", "flock -w 900" in w and "nice -n 19" in w and "OMP_THREAD_LIMIT=1" in w and "zay_ocr_pages.py" in w)
d = tempfile.mkdtemp(); lock = os.path.join(d, "lock")
open(os.path.join(d, "python3"), "w").write(w.replace("/tmp/velesstroy-ocr.lock", lock)); os.chmod(os.path.join(d, "python3"), 0o755)
for name in ("ocr_fake.py", "light.py"):
    open(os.path.join(d, name), "w").write("import time,os,sys\nt=time.time();time.sleep(2);print(round(t,2),round(time.time(),2),os.environ.get('OMP_THREAD_LIMIT',''))\n")
def run(name, n):
    ps = [subprocess.Popen([os.path.join(d, "python3"), os.path.join(d, name)], stdout=subprocess.PIPE, text=True) for _ in range(n)]
    return [tuple(p.communicate()[0].split()) for p in ps]
t0 = time.time(); H = run("ocr_fake.py", 3); th = time.time() - t0
S = sorted((float(a), float(b)) for a, b, *_ in H)
ok(f"3 тяжёлых одновременно → идут по очереди ({th:.1f} с)", th >= 5.5 and all(S[i + 1][0] >= S[i][1] - 0.05 for i in range(2)), S)
ok("Тяжёлые получают OMP_THREAD_LIMIT=1", all(len(x) == 3 and x[2] == "1" for x in H), H)
t0 = time.time(); Lr = run("light.py", 3); tl = time.time() - t0
ok(f"Лёгкие скрипты (почта, штамп фото) не ждут очереди ({tl:.1f} с)", tl < 3.5, tl)
# zay_ocr_pages вызывает ocr_zayavka через свой интерпретатор (sys.executable), а не через обёртку — без взаимной блокировки
src = open(os.path.join(R, "pb_hooks", "zay_ocr_pages.py"), encoding="utf-8").read()
ok("zay_ocr_pages → ocr_zayavka через sys.executable (не ждёт сам себя в очереди)", "sys.executable" in src)
ok("vs-diag показывает распознавание в очереди", "Распознавание сейчас (очередь)" in sh)
print(f"\nИТОГ 1.9.108: {sum(1 for _, c in RES if c)} из {len(RES)}")
