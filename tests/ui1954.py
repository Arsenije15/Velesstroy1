#!/usr/bin/env python3
# VELESSTROY 1.9.54 — отправка копий базы не может «зависнуть» навсегда (тайм-аут облака), зависание видно на странице,
# неотправленных копий на сервере не больше 12 (диск не переполнится)
import json, os, subprocess, time, glob
os.environ["no_proxy"] = "*"
H = "/home/claude/pbtest/"; R = os.environ.get("R", "/home/claude/arsenije15/velesstroy1"); DATA = H + "pb_data"; STATE = H + "backup_state"; BIN = R + "/bin"; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:300]), flush=True)
REAL = BIN + "/rclone" if os.path.exists(BIN + "/rclone") else subprocess.run(["which", "rclone"], capture_output=True, text=True).stdout.strip()
FB = "/tmp/fakebin54"; os.makedirs(FB, exist_ok=True)
def shim(mode):
    open(FB + "/rclone", "w").write(f'#!/bin/bash\nfor a in "$@"; do [ "$a" = copyto ] && {{ {"sleep 1000" if mode == "hang" else "exit 1"}; }}; done\nexec {REAL} "$@"\n'); os.chmod(FB + "/rclone", 0o755)
def sh(cmd, bin_=BIN, **env): return subprocess.run(["bash", R + "/backup/backup.sh", cmd], capture_output=True, text=True, timeout=600, env={**os.environ, "VS_DATA": DATA, "VS_STATE": STATE, "VS_BIN": bin_, "VS_SERVICE": "nonexistent-svc", **env})
SN = STATE + "/snap"; os.makedirs(SN, exist_ok=True)
for f in glob.glob(SN + "/data-*"): os.remove(f)
def mk(i): b = f"{SN}/data-20260101-{i:06d}.db"; open(b, "wb").write(os.urandom(2000)); open(b + ".json", "w").write(json.dumps({"name": os.path.basename(b), "rows": 1})); return b
def st(): return json.load(open(STATE + "/status.json")).get("db", {})
ok("Ключи облака заданы (из теста 1.9.46)", os.path.exists(STATE + "/backup.env"))
# 1) облако «висит» — отправка заканчивается по тайм-ауту, замок освобождается
for i in range(3): mk(i)
shim("hang"); t = time.time(); r = sh("push", FB, RC_TIMEOUT="3"); dt = time.time() - t
ok("Зависшее облако: отправка прервана по тайм-ауту, а не висит", dt < 120, dt)
ok("…копии остались на сервере, на странице — ошибка «не уходят»", len(glob.glob(SN + "/data-*.db")) == 3 and not st().get("ok") and "не уходят" in st().get("msg", ""), st())
ok("…замок свободен для следующей отправки", subprocess.run(["flock", "-n", STATE + "/push.lock", "true"]).returncode == 0)
# 2) облако недоступно долго — больше 12 копий не копится
for i in range(3, 16): mk(i)
shim("fail"); sh("push", FB)
left = sorted(os.path.basename(x) for x in glob.glob(SN + "/data-*.db"))
ok("Не больше 12 неотправленных копий, оставлены самые новые", len(left) == 12 and left[-1] == "data-20260101-000015.db" and left[0] == "data-20260101-000004.db", left)
ok("…и об этом запись в журнале копирования", "оставлены последние 12" in open(STATE + "/backup.log").read())
# 3) чужая отправка держит замок больше 30 мин — видно на странице
p = subprocess.Popen(["flock", STATE + "/push.lock", "sleep", "30"], start_new_session=True); time.sleep(1)
subprocess.run(["touch", "-d", "40 minutes ago", STATE + "/push.lock"])
t = time.time(); sh("push"); dt = time.time() - t
ok("Замок занят 40 мин: отправка не ждёт, на странице «зависла»", dt < 30 and "зависла" in st().get("msg", ""), (dt, st()))
os.killpg(p.pid, 9); p.wait(); time.sleep(0.5)
# 4) облако снова работает — всё уходит
r = sh("push")
ok("Облако снова доступно: все 12 копий отправлены, на сервере пусто, статус зелёный", not glob.glob(SN + "/data-*.db") and st().get("ok") and st().get("pending") == 0, (r.stderr[-300:], st()))
# 5) 1.9.54: копия 3 раза в день — тревога только если копии нет больше 16 ч
import urllib.request, datetime
TK = json.load(open(H + "ctx.json"))["tokens"]["admin"]
def cst(): return json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8099/api/vs/backup/cloud", headers={"Authorization": TK}), timeout=30).read())
def setage(h):
    d = json.load(open(STATE + "/status.json")); t = (datetime.datetime.utcnow() - datetime.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    d["db"].update({"ok": True, "last_ok": t, "at": t}); json.dump(d, open(STATE + "/status.json", "w"))
setage(10); a10 = [x for x in cst().get("alarm", []) if "Копия базы" in x]
ok("Копия базы 10 ч назад (ночь между 21:00 и 12:00) — тревоги нет", not a10, a10)
setage(17); a17 = [x for x in cst().get("alarm", []) if "Копия базы" in x]
ok("17 ч без копии базы — тревога «… 17 ч»", a17 and "17 ч" in a17[0], a17)
setage(0)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
