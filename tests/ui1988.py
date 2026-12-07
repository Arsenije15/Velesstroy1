#!/usr/bin/env python3
# VELESSTROY 1.9.88 — резервная копия дешевле: каждые 10 минут — только новые файлы, без запроса на каждый старый файл
# и без проверки возраста каждой старой копии базы; ночью — уборка и полная сверка одним списком. Считаем запросы к облаку (тестовый moto S3).
import os, re, time, json, shutil, subprocess
os.environ["no_proxy"] = "*"
RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
R = os.environ.get("R", "/home/claude/arsenije15/velesstroy1")
S3 = "http://127.0.0.1:5000"
import urllib.request
def up():
    try: urllib.request.urlopen(S3, timeout=2); return True
    except urllib.error.HTTPError: return True
    except Exception: return False
if not up(): subprocess.Popen(["moto_server", "-H", "127.0.0.1", "-p", "5000"], cwd="/home/claude/bk", stdout=open("/home/claude/bk/moto.log", "a"), stderr=subprocess.STDOUT, start_new_session=True)
for _ in range(30):
    if up(): break
    time.sleep(1)
for _ in range(0):
    try: urllib.request.urlopen(S3, timeout=2); break
    except Exception: time.sleep(1)
REAL = shutil.which("rclone") or "/home/claude/bk/rclone"
W = "/tmp/vs1988"; shutil.rmtree(W, ignore_errors=True)
DATA, STATE, BIN, LOG = W + "/pb_data", W + "/backup_state", W + "/bin", W + "/rc.log"
os.makedirs(DATA + "/storage", exist_ok=True); os.makedirs(STATE, exist_ok=True); os.makedirs(BIN, exist_ok=True)
# обёртка rclone: тот же rclone, но пишет каждый HTTP-запрос в журнал (чтобы сосчитать запросы к облаку)
open(BIN + "/rclone", "w").write('#!/bin/bash\nargs=(); for a in "$@"; do [ "$a" = "-q" ] || args+=("$a"); done\n'
                                 'case "${args[0]}" in obscure|version) exec ' + REAL + ' "${args[@]}";; esac\n'
                                 'exec ' + REAL + ' "${args[@]}" --dump headers --log-level DEBUG --log-file ' + LOG + '\n'); os.chmod(BIN + "/rclone", 0o755)
import boto3
s3 = boto3.client("s3", endpoint_url=S3, aws_access_key_id="testkey1234", aws_secret_access_key="testsecret1234567890", region_name="ru-central1")
BUCKET = "vs88" + str(int(time.time()))[-6:]
s3.create_bucket(Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "ru-central1"})
open(STATE + "/backup.env", "w").write(f"S3_KEY='testkey1234'\nS3_SECRET='testsecret1234567890'\nS3_BUCKET='{BUCKET}'\nS3_ENDPOINT='{S3}'\n")
old = time.time() - 3 * 86400
for k in range(300):   # 300 старых фото в 100 папках (как в программе: коллекция/запись/файл)
    d = f"{DATA}/storage/col{k % 3}/rec{k // 3}"; os.makedirs(d, exist_ok=True); f = f"{d}/ph{k}.jpg"
    open(f, "wb").write(b"\xff\xd8" + str(k).encode() * 20); os.utime(f, (old, old))
def run(cmd):
    if os.path.exists(LOG): os.remove(LOG)
    r = subprocess.run(["bash", R + "/backup/backup.sh", cmd], capture_output=True, text=True, timeout=600, env={**os.environ, "VS_DATA": DATA, "VS_STATE": STATE, "VS_BIN": BIN})
    txt = open(LOG, encoding="utf-8", errors="replace").read() if os.path.exists(LOG) else ""
    reqs = re.findall(r"\n(?:\S+ \S+ )?DEBUG : (GET|HEAD|PUT|POST|DELETE) (/\S*) HTTP/1\.1", txt)
    return r, reqs
def keys(prefix): return [o["Key"] for p in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix) for o in p.get("Contents", [])]
r, q0 = run("filesfull")
ok("Первая полная сверка («Файлы сейчас» в программе): все 300 старых фото в облаке", len(keys("files/")) == 300, (len(keys("files/")), r.stderr[-300:]))
# как было до 1.9.88: rclone copy без флагов — для сравнения
if os.path.exists(LOG): os.remove(LOG)
subprocess.run([BIN + "/rclone", "copy", DATA + "/storage", "s3:" + BUCKET + "/files", "--transfers", "4"], capture_output=True, timeout=600,
               env={**os.environ, "RCLONE_CONFIG_S3_TYPE": "s3", "RCLONE_CONFIG_S3_PROVIDER": "Other", "RCLONE_CONFIG_S3_ENDPOINT": S3, "RCLONE_CONFIG_S3_REGION": "ru-central1",
                    "RCLONE_CONFIG_S3_ACCESS_KEY_ID": "testkey1234", "RCLONE_CONFIG_S3_SECRET_ACCESS_KEY": "testsecret1234567890", "RCLONE_CONFIG_S3_FORCE_PATH_STYLE": "true"})
qold = re.findall(r"DEBUG : (GET|HEAD|PUT|POST|DELETE) (/\S*) HTTP/1\.1", open(LOG, encoding="utf-8", errors="replace").read())
# в облаке уже есть копия базы (как на рабочем сервере); первая проверка один раз спросит облако и запомнит её
s3.put_object(Bucket=BUCKET, Key="snap/data-20261206-060000.db.gz", Body=b"x"); run("check")
ok("Первая проверка запомнила самую новую копию базы на сервере (дальше облако не спрашивает)", open(STATE + "/last_push").read().strip() == "snap/data-20261206-060000.db.gz", "")
# 2 новых фото и запуск «каждые 10 минут»
for k in range(2):
    d = f"{DATA}/storage/col0/new{k}"; os.makedirs(d, exist_ok=True); open(f"{d}/n{k}.jpg", "wb").write(b"\xff\xd8new" + str(k).encode())
r, q1 = run("files")
heads1 = [x for x in q1 if x[0] == "HEAD"]; lists1 = [x for x in q1 if x[0] == "GET" and ("list-type" in x[1] or "delimiter" in x[1] or x[1].endswith("?") or "prefix=" in x[1])]
ok("Запуск «каждые 10 минут»: 2 новых фото ушли в облако", len(keys("files/")) == 302, len(keys("files/")))
ok(f"…запросов к облаку: {len(q1)} (было бы {len(qold)} — на каждый из 300 старых файлов отдельный запрос)", len(q1) <= 8 and len(qold) >= 300, (len(q1), len(qold), q1[:12]))
ok("…старые файлы не трогает: ни списка облака, ни запроса на каждый файл (только 2 новых: проверка, отправка, контроль)", not lists1 and len(heads1) <= 5, (lists1[:3], len(heads1)))
st = json.load(open(STATE + "/status.json"))
ok("Статус «Файлы» в программе — ок, «Файлов: 302»", st.get("files", {}).get("ok") and "302" in st.get("files", {}).get("msg", ""), st.get("files"))
# файл старше окна, который не успел уйти (облако было недоступно) — догонит ночная сверка
d = f"{DATA}/storage/col1/miss"; os.makedirs(d, exist_ok=True); f = d + "/m.jpg"; open(f, "wb").write(b"\xff\xd8miss"); os.utime(f, (old, old))
r, q2 = run("files")
ok("Файл, пропущенный, пока облако «лежало» (старше 6 ч), днём не берётся", not any(k.endswith("miss/m.jpg") for k in keys("files/")), "")
# старые копии базы в облаке: уборка — только ночью и без запроса на каждую копию
for k in range(40): s3.put_object(Bucket=BUCKET, Key=f"hourly/data-2026-11-0{k % 9 + 1}T{k:02d}.db.gz", Body=b"x")
r, q3 = run("push")
ok("Отправка копии базы (3 раза в день) больше не проверяет возраст каждой старой копии", not [x for x in q3 if x[0] == "HEAD"] and len(q3) <= 3, q3[:6])
r, q4 = run("daily")
ok("Ночью: полная сверка догнала пропущенный файл", any(k.endswith("miss/m.jpg") for k in keys("files/")), r.stderr[-300:])
heads4 = [x for x in q4 if x[0] == "HEAD" and "/files/" in x[1]]
ok(f"…ночная сверка 303 файлов — без запроса на каждый файл (HEAD по файлам: {len(heads4)}), всего запросов {len(q4)}", len(heads4) <= 3 and len(q4) <= 30, (len(heads4), len(q4), q4[:15]))
ok("Свежие копии базы (загружены сейчас) ночная уборка не удалила (возраст — по времени загрузки)", len(keys("hourly/")) == 40, len(keys("hourly/")))
src = open(R + "/backup/backup.sh", encoding="utf-8").read(); lib = open(R + "/pb_hooks/lib1946.js", encoding="utf-8").read()
ok("Кнопка «Файлы сейчас» в программе — полная сверка (filesfull); по таймеру — только новые", 'what === "files" ? "filesfull"' in lib and "filesfull) cmd_files full" in src, "")
ok("Скрипт без ошибок bash", subprocess.run(["bash", "-n", R + "/backup/backup.sh"]).returncode == 0)
n_ok = sum(1 for _, c in RES if c)
print(f"ИТОГ: {n_ok}/{len(RES)} passed", flush=True)
