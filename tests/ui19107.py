#!/usr/bin/env python3
# VELESSTROY 1.9.107 — после падения сервера 12.12 (кончилась память): невозможные количества не записываются ни одним путём;
# большие, но возможные — предупреждение; под нагрузкой (параллельные просмотры, огромные числа) память программы < 800 МБ, сервер жив;
# install.sh: подкачка 2 ГБ без дубля в fstab, vs-diag, ограничения памяти службы.
import json, os, time, threading, subprocess, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
R = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:500]), flush=True)
def api(m, p, b=None, tok=None, to=120):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=to).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
    except Exception as e: return {"_exc": str(e)[:100]}
port = B.rsplit(":", 1)[1]
PID = (subprocess.run(["pgrep", "-f", "pocketbase serve.*" + port], capture_output=True, text=True).stdout.split() or [""])[0]
def rss():
    try:
        for l in open(f"/proc/{PID}/status"):
            if l.startswith("VmRSS"): return int(l.split()[1]) // 1024
    except Exception: return -1
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
if not get("users", 'username = "r107kl"'):
    api("POST", "/api/collections/users/records", {"username": "r107kl", "email": "r107kl@m.local", "name": "R107", "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
KL = api("POST", "/api/collections/users/auth-with-password", {"identity": "r107kl", "password": "Passw0rd1234"})["token"]
P = "96" + S[-2:]
def mk(no, v): return api("POST", "/api/vs/request/create", {"number": no, "object": "О", "recipient": "Р", "keeper": "Колл", "handed": True, "items": [{"material": "Труба Т" + S, "qty_ordered": v, "unit": "шт"}]}, KL)
for v in ["99999999", "1000000000", "1e9", "99999999999999999999"]:
    r = mk(P + "1", v)
    ok(f"Ручной ввод заявки, кол-во {v} → отказ «невозможно большое», ничего не записано", r.get("_err") == 400 and "невозможно большое" in r.get("_body", "") and not get("requests", f"number='{P}1'"), r)
ok("Обычное кол-во 0,5 и 50 — записывается", not mk(P + "2", "0,5").get("_err") and not mk(P + "3", "50").get("_err"))
ok("10 000 000 ровно — ещё можно (граница)", not mk(P + "4", "10000000").get("_err"))
rid = get("requests", f"number='{P}3'")[0]["id"]; it = get("request_items", f"request='{rid}'")[0]
r = api("POST", "/api/vs/foreign/byno", {"request": rid, "keeper": "К", "items": [{"item": it["id"], "qty": "1000000000"}]}, KL)
ok("🔎 выдача 1e9 → отказ, выдано осталось 0", r.get("_err") == 400 and "невозможно большое" in r.get("_body", "") and get("request_items", f"id='{it['id']}'")[0]["qty_issued"] == 0, r)
r = api("POST", "/api/vs/foreign/issue", {"text": f"{P}3 1 99999999", "keeper": "К"}, KL)
ok("Выдача строкой с огромным числом → отказ", r.get("_err") == 400, r)
r = api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": "99999999"}, KL)
ok("Выдача своей формой с огромным числом → отказ (своя проверка «больше заказанного» или «невозможно большое»)", r.get("_err") in (400, 409) and get("request_items", f"id='{it['id']}'")[0]["qty_issued"] == 0, r)
pv = api("POST", "/api/vs/foreign/quick/preview", {"text": f"{P}5\tМат\t99999999\tшт\tX\n{P}5\tМат2\t150000\tшт\tX\n{P}5\tМат3\t12\tшт\tX", "only": True}, KL)
rw = pv.get("rows", [])
ok("Быстрый ввод: 99 999 999 — ошибка строки, 150 000 — предупреждение, 12 — норма", len(rw) == 3 and "невозможно большое" in (rw[0].get("err") or "") and rw[1].get("big") and not rw[2].get("big") and not rw[2].get("err"), rw)
ok("Быстрый ввод с огромным числом — запись целиком отклонена", api("POST", "/api/vs/foreign/quick", {"text": f"{P}5\tМат\t99999999\tшт\tX", "only": True}, KL).get("_err") == 400 and not get("requests", f"number='{P}5'"))
# память под нагрузкой
big = "№ заявки\tМатериал\tКол-во\tЕд.\tКому\n" + "\n".join(f"{P}7\tМатериал {i} Т{S}\t{i % 50 + 1}\tшт\tX" for i in range(700))
peak = [rss()]; stop = [0]
def mon():
    while not stop[0]: peak[0] = max(peak[0], rss()); time.sleep(0.2)
threading.Thread(target=mon, daemon=True).start()
th = [threading.Thread(target=lambda: api("POST", "/api/vs/foreign/quick/preview", {"text": big, "only": True}, KL, 300)) for _ in range(20)]
[x.start() for x in th]; [x.join() for x in th]
for i in range(60): api("POST", "/api/vs/request/create", {"number": P + "8", "keeper": "К", "handed": True, "items": [{"material": "X", "qty_ordered": "9" * (8 + i % 12), "unit": "шт"}]}, KL)
stop[0] = 1
ok(f"Память под нагрузкой (20 параллельных просмотров по 700 строк + 60 огромных чисел) < 800 МБ (пик {peak[0]} МБ)", 0 < peak[0] < 800, peak[0])
ok("Сервер жив после нагрузки", api("GET", "/api/health").get("code") == 200 or "message" in api("GET", "/api/health"))
# install.sh
sh = open(os.path.join(R, "install.sh"), encoding="utf-8").read()
ok("install.sh: подкачка 2 ГБ, если нет; строка в fstab без дубля", "fallocate -l 2G /swapfile" in sh and "swapon --show --noheadings" in sh and "grep -qE '^\\s*/swapfile\\s' /etc/fstab" in sh)
ok("install.sh: служба — GOMEMLIMIT, MemoryHigh/MemoryMax, перезапуск", "GOMEMLIMIT=800MiB" in sh and "MemoryMax=1400M" in sh and "Restart=always" in sh)
diag = sh.split("cat > /usr/local/bin/vs-diag <<'DIAG'\n", 1)[1].split("\nDIAG\n", 1)[0] if "vs-diag" in sh else ""
open("/tmp/vs-diag-test", "w").write(diag.replace("APP=/opt/velesstroy", "APP=" + os.environ.get("PBDATA_PARENT", "/home/claude/pbtest")))
d = subprocess.run(["bash", "/tmp/vs-diag-test"], capture_output=True, text=True, timeout=60)
ok("vs-diag запускается: память, OOM, топ-5, запросы", d.returncode == 0 and all(k in d.stdout for k in ("Память", "OOM", "5 процессов", "запросов")), d.stdout[-400:] + d.stderr[-200:])
print(f"\nИТОГ 1.9.107: {sum(1 for _, c in RES if c)} из {len(RES)}")
