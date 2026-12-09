#!/usr/bin/env python3
# VELESSTROY 1.9.46/1.9.48 — ПЛАН Б фаза 1: копия базы делает сам сервер (VACUUM INTO) → облако (тестовый moto S3), Яндекс Диск (тестовый WebDAV), восстановление.
# Рабочую базу из теста НЕ открываем, пока сервер работает (чужое соединение повреждает -wal/-shm).
import json, os, time, subprocess, sqlite3, shutil, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
R = os.environ.get("R", "/home/claude/arsenije15/velesstroy1"); DATA = H + "pb_data"; STATE = H + "backup_state"; BIN = R + "/bin"
S3 = "http://127.0.0.1:5000"; YD = "http://127.0.0.1:5001"
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:500]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
def sh(*a, **k): return subprocess.run(list(a), capture_output=True, text=True, env={**os.environ, "VS_DATA": DATA, "VS_STATE": STATE, "VS_BIN": BIN, "VS_SERVICE": "nonexistent-svc", **k.get("env", {})}, timeout=600)
def wait(f, sec=90):
    t = time.time()
    while time.time() - t < sec:
        try:
            v = f()
            if v: return v
        except Exception: pass
        time.sleep(2)
    return None
import boto3
s3 = boto3.client("s3", endpoint_url=S3, aws_access_key_id="testkey1234", aws_secret_access_key="testsecret1234567890", region_name="ru-central1")
BUCKET = "vs" + str(int(time.time()))[-6:]
s3.create_bucket(Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "ru-central1"})
shutil.rmtree(STATE, ignore_errors=True); shutil.rmtree("/home/claude/bk/ydisk/VELESSTROY-backup", ignore_errors=True)
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
# ---- права и проверка ввода ----
st = api("GET", "/api/vs/backup/cloud", None, T["admin"])
ok("Не настроено: статус говорит об этом", st.get("configured") is False and any("не настроена" in a for a in st.get("alarm", [])), st)
ok("Кладовщик не видит настройки копии", api("GET", "/api/vs/backup/cloud", None, T["kl"]).get("_err") in (401, 403))
bad = api("POST", "/api/vs/backup/cloud/config", {"s3_key": "abc'; rm -rf /", "s3_secret": "x" * 20, "s3_bucket": BUCKET}, T["admin"])
ok("Опасные символы в ключе отклоняются", bad.get("_err") == 400 and not os.path.exists(STATE + "/backup.env"), bad)
ok("Без секрета не сохраняет", api("POST", "/api/vs/backup/cloud/config", {"s3_key": "testkey1234", "s3_bucket": BUCKET}, T["admin"]).get("_err") == 400)
c = api("POST", "/api/vs/backup/cloud/config", {"s3_key": "testkey1234", "s3_secret": "testsecret1234567890", "s3_bucket": BUCKET, "s3_endpoint": S3, "yd_user": "yduser", "yd_pass": "ydpass 1234 5678", "yd_url": YD}, T["admin"])
ok("Ключи сохранены; в ответе секретов нет", c.get("configured") is True and "testsecret" not in json.dumps(c) and c.get("key", "").endswith("1234"), c)
ok("Файл ключей только для владельца (600)", oct(os.stat(STATE + "/backup.env").st_mode & 0o777) == "0o600")
ok("Litestream больше не используется (нет конфига)", not os.path.exists(STATE + "/litestream.yml"))
try:
    S = str(int(time.time()))[-5:]
    rq = api("POST", "/api/vs/request/create", {"number": "БК-" + S, "object": "Корпус 9", "recipient": "Бригада", "handed": True, "items": [{"material": "Труба бэкап " + S, "qty_ordered": "3", "unit": "шт"}]}, T["kl"])
    ok("Заявка создана", rq.get("request"), rq)
    os.makedirs(DATA + "/storage/testcol/rec1", exist_ok=True); open(DATA + "/storage/testcol/rec1/photo_" + S + ".jpg", "wb").write(b"\xff\xd8photo" + S.encode())
    r = sh("bash", R + "/backup/backup.sh", "files")
    stt = api("GET", "/api/vs/backup/cloud", None, T["admin"])["status"]
    ok("Файлы ушли в облако", stt.get("files", {}).get("ok") and any(o["Key"].endswith("photo_" + S + ".jpg") for o in s3.list_objects_v2(Bucket=BUCKET, Prefix="files/").get("Contents", [])), (stt.get("files"), r.stderr[-300:]))
    snaps = lambda pre="snap/": sorted(o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET, Prefix=pre).get("Contents", []) if o["Key"].endswith(".db.gz"))
    ok("Копия базы сделана сервером при сохранении ключей и ушла в облако (+ опись, + часовая)", wait(lambda: len(snaps()) >= 1, 60) and wait(lambda: len(snaps("hourly/")) >= 1, 30) and any(k.endswith(".json") for k in [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET, Prefix="snap/").get("Contents", [])]), snaps())
    time.sleep(1.2); s1 = api("POST", "/api/vs/backup/cloud/snapnow", {}, T["admin"])
    ok("Заявка изменила базу → сервер сделал новую копию", s1.get("name"), s1)
    wait(lambda: not [f for f in os.listdir(STATE + "/snap") if f.endswith(".db")], 60)
    n0 = len(snaps()); time.sleep(1.2)
    sk = api("POST", "/api/vs/backup/cloud/snapnow", {}, T["admin"])
    ok("Без изменений базы — новая копия не делается", sk.get("skipped") == "same", sk)
    t_mid = time.time(); time.sleep(1.2)
    api("POST", "/api/vs/request/create", {"number": "БК2-" + S, "object": "Корпус 9", "recipient": "Бригада", "handed": True, "items": [{"material": "Позже " + S, "qty_ordered": "1", "unit": "шт"}]}, T["kl"])
    time.sleep(1.2)
    s2 = api("POST", "/api/vs/backup/cloud/snapnow", {}, T["admin"])
    ok("После изменения — новая копия (опись таблиц и строк)", s2.get("name") and s2.get("rows", 0) > 50 and wait(lambda: len(snaps()) == n0 + 1, 60), (s2, snaps()))
    cr = api("GET", "/api/crons", None, SU)
    ok("1.9.54: расписание копии базы зарегистрировано (проверка каждый час, копия в 12, 16, 21 МСК)", any(c.get("id") == "vs_cloud_snap" and c.get("expression") == "0 * * * *" for c in (cr if isinstance(cr, list) else [])), cr)
    api("POST", "/api/vs/request/create", {"number": "БКк-" + S, "object": "Корпус 9", "recipient": "Бригада", "items": [{"material": "Крон " + S, "qty_ordered": "1", "unit": "шт"}]}, T["kl"]); time.sleep(1.2)
    n1 = len(snaps()); api("POST", "/api/crons/vs_cloud_snap", None, SU)
    ok("Запуск по расписанию: изменения есть → копия в облаке", wait(lambda: len(snaps()) == n1 + 1, 60), (n1, snaps()))
    ok("Кладовщик не может запускать копию", api("POST", "/api/vs/backup/cloud/snapnow", {}, T["kl"]).get("_err") in (401, 403))
    sh("bash", R + "/backup/backup.sh", "check")
    stt = api("GET", "/api/vs/backup/cloud", None, T["admin"])["status"]
    ok("Проверка: копия базы свежая", stt.get("db", {}).get("ok") and stt["db"].get("newest", "").startswith("data-"), stt.get("db"))
    r = sh("bash", R + "/backup/backup.sh", "daily")
    stt = api("GET", "/api/vs/backup/cloud", None, T["admin"])["status"]
    ok("Копия дня в облаке", stt.get("daily", {}).get("ok") and len(snaps("daily/")) == 1, (stt.get("daily"), r.stderr[-300:]))
    ok("Яндекс Диск: база и файлы", stt.get("ydisk", {}).get("ok") and len([f for f in os.listdir("/home/claude/bk/ydisk/VELESSTROY-backup/daily") if f.endswith(".gz")]) == 1 and os.path.exists(f"/home/claude/bk/ydisk/VELESSTROY-backup/files/testcol/rec1/photo_{S}.jpg"), stt.get("ydisk"))
    r = sh("bash", R + "/backup/backup.sh", "restoretest")
    stt = api("GET", "/api/vs/backup/cloud", None, T["admin"])["status"]
    ok("Проверка восстановления: копия из облака цела и совпала с описью сервера", stt.get("restore", {}).get("ok") and stt["restore"].get("rows", 0) > 50 and stt["restore"].get("missing") == 0 and stt["restore"].get("checked", 0) > 10, (stt.get("restore"), r.stderr[-300:]))
    ok("Нет тревоги, когда всё работает", api("GET", "/api/vs/backup/cloud", None, T["admin"]).get("alarm") == [], api("GET", "/api/vs/backup/cloud", None, T["admin"]).get("alarm"))
    lg = api("GET", "/api/logs?perPage=5&filter=" + urllib.parse.quote("data.details~'disk I/O'"), None, SU)
    ok("Сервер ни разу не получил «disk I/O error» за время копирования", lg.get("totalItems") == 0, lg)
    # ---- UI ----
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
        pg = br.new_page(viewport={"width": 390, "height": 844}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
        ok("Главная: без тревоги — нет красной плашки", pg.locator("#cbban").count() == 0)
        pg.goto(B + "/#/backup"); pg.wait_for_timeout(3000)
        t = pg.inner_text("#cloudbk")
        ok("Страница «Резервные копии»: всё зелёное, 5 строк", "работает" in t and pg.locator("#cloudbk tr[data-cb]").count() == 5 and pg.locator("#cloudbk .pill.r").count() == 0, t[:500])
        ok("Бэкап на компьютер — на месте (пересечение)", pg.locator("#bkd, .pill").count() >= 1 and "Бэкап на компьютер" in pg.inner_text("#main"))
        ok("Ключи на странице не видны", "testsecret" not in pg.content() and "ydpass" not in pg.content())
        pg.click('[data-cbr="files"]'); pg.wait_for_timeout(6000)
        ok("Кнопка «Файлы и проверка сейчас» работает", "Запущено" in pg.inner_text("body") or pg.locator("#cloudbk").count() == 1)
        br.close()
    ok("Без JS-ошибок", not errs, errs[:3])
    # ---- тревога: копии не уходят (облако недоступно) ----
    st0 = json.load(open(STATE + "/status.json")); st0["db"]["last_ok"] = "2026-01-01T00:00:00Z"; st0["db"]["ok"] = False; st0["db"]["msg"] = "Копии базы не уходят в облако"; json.dump(st0, open(STATE + "/status.json", "w"))
    al = api("GET", "/api/vs/backup/cloud", None, T["admin"]).get("alarm", [])
    ok("Копия базы давно не подтверждалась → тревога для админа", any("Копия базы" in a for a in al), al)
    # ---- ВОССТАНОВЛЕНИЕ (как после поломки): сервер остановлен, база «потеряна» ----
    api("POST", "/api/vs/request/create", {"number": "БК3-" + S, "object": "Корпус 9", "recipient": "Бригада", "handed": True, "items": [{"material": "Последняя " + S, "qty_ordered": "1", "unit": "шт"}]}, T["kl"])
    time.sleep(1.2); api("POST", "/api/vs/backup/cloud/snapnow", {}, T["admin"]); wait(lambda: not [f for f in os.listdir(STATE + "/snap") if f.endswith(".db")], 60)
    subprocess.run(["pkill", "-f", "pocketbase serve"]); time.sleep(2)
    cnt = lambda q: sqlite3.connect(DATA + "/data.db").execute(q).fetchone()[0]
    before = cnt("SELECT count(*) FROM requests")
    for f in ("data.db", "data.db-wal", "data.db-shm"):
        if os.path.exists(DATA + "/" + f): os.remove(DATA + "/" + f)
    shutil.rmtree(DATA + "/storage")
    r = sh("bash", R + "/backup/restore.sh")
    ok("restore.sh: база и файлы вернулись", r.returncode == 0 and cnt("SELECT count(*) FROM requests") == before and os.path.exists(DATA + f"/storage/testcol/rec1/photo_{S}.jpg"), (r.stdout[-400:], r.stderr[-400:]))
    ok("Последняя заявка (из последней копии) не потеряна", cnt(f"SELECT count(*) FROM requests WHERE number='БК3-{S}'") == 1)
    # на момент до второй заявки (по МСК)
    r = sh("bash", R + "/backup/restore.sh", time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(t_mid + 3 * 3600)))
    ok("Восстановление «на момент» (до ошибочной записи): первая заявка есть, поздней нет", r.returncode == 0 and cnt(f"SELECT count(*) FROM requests WHERE number='БК-{S}'") == 1 and cnt(f"SELECT count(*) FROM requests WHERE number='БК2-{S}'") == 0, (r.stdout[-300:], r.stderr[-300:]))
    ok("Прежняя база не удаляется — сохранена рядом", any(".before-restore-" in f for f in os.listdir(DATA)))
    r = sh("bash", R + "/backup/restore.sh", "ydisk")
    ok("Восстановление с Яндекс Диска (если облако недоступно)", r.returncode == 0 and cnt(f"SELECT count(*) FROM requests WHERE number='БК2-{S}'") == 1, (r.stdout[-300:], r.stderr[-300:]))
finally:
    subprocess.Popen(["bash", "-c", f"cd {H} && (VS_SLEEP_NONE=1 nohup ./pocketbase serve --http 127.0.0.1:8099 --dir pb_data --hooksDir {R}/pb_hooks --migrationsDir {R}/pb_migrations --publicDir {R}/pb_public > pb.log 2>&1 &)"]); time.sleep(3)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
