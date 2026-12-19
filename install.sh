#!/usr/bin/env bash
# ВЕЛЕССТРОЙ — установка и обновление на VPS (Ubuntu 22.04/24.04 или Debian 12).
# Первый запуск: устанавливает всё и печатает пароли. Повторный запуск: обновляет программу, данные сохраняются.
# Использование:  bash install.sh               — доступ по IP (http://IP)
#                 bash install.sh sklad.example.ru  — свой домен + бесплатный HTTPS (Let's Encrypt)
#                 bash install.sh auto           — HTTPS без своего домена (адрес вида 194-67-116-206.sslip.io)
set -euo pipefail
PB_VERSION="0.39.10"
DOMAIN="${1:-}"
APP=/opt/velesstroy
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT_LOCAL=8090
say(){ echo -e "\n\033[1;33m==> $*\033[0m"; }

[ "$(id -u)" = "0" ] || { echo "Запустите от root (sudo bash install.sh)"; exit 1; }
for d in pb_hooks pb_migrations pb_public; do [ -d "$SRC/$d" ] || { echo "Не найдена папка $SRC/$d — запускайте из папки проекта"; exit 1; }; done

say "Пакеты"
if command -v apt-get >/dev/null; then
  DEBIAN_FRONTEND=noninteractive apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq curl unzip ca-certificates python3 >/dev/null
  # 1.4: чтение заявок со скана (PDF / фото) — работает на сервере, без интернета
  if ! command -v tesseract >/dev/null || ! command -v pdftoppm >/dev/null || ! python3 -c "import cv2" 2>/dev/null; then
    say "Распознавание заявок: tesseract + OpenCV (один раз, 2–5 минут)"
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends tesseract-ocr tesseract-ocr-rus tesseract-ocr-osd poppler-utils python3-opencv python3-numpy >/dev/null \
      || echo "ВНИМАНИЕ: распознавание не установилось — программа работает, но кнопка «Заполнить со скана» будет недоступна."
  fi
  # 1.9: проверка распознавания (заявки и УПД)
  OCR_OK=1
  command -v tesseract >/dev/null || { echo "Распознавание: НЕТ tesseract"; OCR_OK=0; }
  command -v pdftoppm >/dev/null || { echo "Распознавание: НЕТ pdftoppm (poppler-utils)"; OCR_OK=0; }
  python3 -c "import cv2, numpy" 2>/dev/null || { echo "Распознавание: НЕТ OpenCV для Python"; OCR_OK=0; }
  tesseract --list-langs 2>/dev/null | grep -qx rus || { echo "Распознавание: НЕТ русского языка tesseract"; OCR_OK=0; }
  if [ "$OCR_OK" = "1" ]; then echo "Распознавание: OK"; else
    echo "Пробую доустановить…"; DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-rus tesseract-ocr-osd poppler-utils python3-opencv python3-numpy 2>&1 | tail -3
    python3 -c "import cv2, numpy" 2>/dev/null && command -v tesseract >/dev/null && echo "Распознавание: OK" || echo "Распознавание: всё ещё НЕТ — пришлите снимок этого экрана"
  fi
  # 1.9.18: запись АОСР в файл Общего журнала работ (.xlsx)
  python3 -c "import openpyxl" 2>/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends python3-openpyxl >/dev/null 2>&1 || true
  # 1.9.105: чтение таблиц PDF с несколькими заявками (бесплатно, на сервере): pdfplumber — пакетом системы, иначе в $APP/venv
  python3 -c "import pdfplumber" 2>/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends python3-pdfplumber >/dev/null 2>&1 || true
  python3 -c "import pdfplumber" 2>/dev/null || { [ -x "$APP/venv/bin/python3" ] || python3 -m venv "$APP/venv" >/dev/null 2>&1; "$APP/venv/bin/python3" -m pip install -q pdfplumber >/dev/null 2>&1; } || true
  { python3 -c "import pdfplumber" 2>/dev/null || "$APP/venv/bin/python3" -c "import pdfplumber" 2>/dev/null; } && echo "PDF с несколькими заявками: OK" || echo "PDF с несколькими заявками: НЕТ pdfplumber — пришлите снимок этого экрана"
  # 1.9.19: картинки (логотип) на листе «АКТ» в журнале актов сохраняются только с Pillow
  python3 -c "import PIL" 2>/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends python3-pil >/dev/null 2>&1 || true
  # 1.9.72: ОМТС — шрифт с кириллицей для записи в PDF
  [ -f /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf ] || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends fonts-dejavu-core >/dev/null 2>&1 || true
  # 1.9.73: MarkItDown (Microsoft) — документы для помощника: Word/Excel/PDF/PowerPoint → текст.
  # 1.9.85: ставим в отдельное окружение Python ($APP/venv): на Ubuntu 24.04 системный pip запрещён (PEP 668 «externally-managed»).
  # Не получилось — программа работает: встроенный разбор (to_md.py) читает Word, Excel, PowerPoint, PDF.
  if ! python3 -c "import markitdown" 2>/dev/null && ! "$APP/venv/bin/python3" -c "import markitdown" 2>/dev/null; then
    python3 -m venv --help >/dev/null 2>&1 && python3 -c "import ensurepip" 2>/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends python3-venv >/dev/null 2>&1 || true
    MDLOG=$(mktemp)
    if { [ -x "$APP/venv/bin/python3" ] || python3 -m venv "$APP/venv"; } >"$MDLOG" 2>&1 \
       && "$APP/venv/bin/python3" -m pip install -q --upgrade pip >>"$MDLOG" 2>&1 \
       && "$APP/venv/bin/python3" -m pip install -q 'markitdown[docx,xlsx,pptx,pdf]' >>"$MDLOG" 2>&1; then :; else
      echo "Документы для помощника: встроенное чтение (Word, Excel, PowerPoint, PDF) — OK"
      echo "  (MarkItDown не встал на $(python3 --version 2>&1): $(grep -v '^\s*$' "$MDLOG" | tail -1 | cut -c1-150))"
    fi
    rm -f "$MDLOG"
  fi
  { python3 -c "import markitdown" 2>/dev/null || "$APP/venv/bin/python3" -c "import markitdown" 2>/dev/null; } && echo "Документы для помощника: MarkItDown — OK"
  python3 -c "import openpyxl" 2>/dev/null && echo "Журнал работ (.xlsx): OK" || echo "Журнал работ (.xlsx): НЕТ openpyxl — пришлите снимок этого экрана"
fi

FIRST=0; [ -f "$APP/pocketbase" ] || FIRST=1
mkdir -p "$APP"
if [ "$FIRST" = "1" ]; then
  say "Скачиваю сервер (PocketBase $PB_VERSION)"
  case "$(uname -m)" in x86_64) ARCH=amd64;; aarch64|arm64) ARCH=arm64;; *) echo "Неизвестная архитектура"; exit 1;; esac
  TMP=$(mktemp -d)
  curl -fL --retry 5 --retry-delay 3 -o "$TMP/pb.zip" \
    "https://github.com/pocketbase/pocketbase/releases/download/v${PB_VERSION}/pocketbase_${PB_VERSION}_linux_${ARCH}.zip"
  unzip -o -q "$TMP/pb.zip" pocketbase -d "$APP"; chmod +x "$APP/pocketbase"; rm -rf "$TMP"
fi

say "Копирую программу (данные в $APP/pb_data не трогаются)"
rm -rf "$APP/pb_hooks" "$APP/pb_migrations" "$APP/pb_public"
cp -r "$SRC/pb_hooks" "$SRC/pb_migrations" "$SRC/pb_public" "$APP/"
id velesstroy >/dev/null 2>&1 || useradd --system --home "$APP" --shell /usr/sbin/nologin velesstroy
mkdir -p "$APP/pb_data"; chown -R velesstroy:velesstroy "$APP" 2>/dev/null || true   # служба работает: временные файлы базы (-wal/-shm) могут исчезнуть во время chown — это не ошибка
chown velesstroy:velesstroy "$APP" "$APP/pb_data" "$APP/pb_data/data.db" 2>/dev/null || true

# 1.9.12: «bash install.sh auto» — бесплатный https-адрес без покупки домена: 194-67-116-206.sslip.io (нужен для работы телефона без интернета)
if [ "$DOMAIN" = "auto" ]; then
  IP=$(curl -fs4 --max-time 5 https://ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}')
  DOMAIN="$(echo "$IP" | tr '.' '-').sslip.io"
  say "Адрес с HTTPS: https://$DOMAIN"
fi
if [ -n "$DOMAIN" ]; then echo "$DOMAIN" > "$APP/.domain"; elif [ -f "$APP/.domain" ]; then DOMAIN=$(cat "$APP/.domain"); fi
if [ -n "$DOMAIN" ]; then SERVE="serve $DOMAIN"; else SERVE="serve --http 0.0.0.0:80"; fi

# 1.9.107: подкачка 2 ГБ, если её нет (сервер 1,9 ГБ памяти; без подкачки нехватка памяти сразу роняет службу). Строка в fstab — один раз.
if ! swapon --show --noheadings 2>/dev/null | grep -q .; then
  if [ ! -f /swapfile ]; then fallocate -l 2G /swapfile 2>/dev/null || dd if=/dev/zero of=/swapfile bs=1M count=2048 status=none; chmod 600 /swapfile; mkswap /swapfile >/dev/null; fi
  swapon /swapfile 2>/dev/null || true
fi
if [ -f /swapfile ] && ! grep -qE '^\s*/swapfile\s' /etc/fstab; then echo '/swapfile none swap sw 0 0' >> /etc/fstab; fi
echo "Подкачка: $(swapon --show --noheadings --bytes 2>/dev/null | awk '{s+=$3} END {printf "%.1f ГБ", s/1073741824}')"
# 1.9.107: vs-diag — память, подкачка, последний сбой по памяти, 5 самых «тяжёлых» процессов, последние запросы к программе
cat > /usr/local/bin/vs-diag <<'DIAG'
#!/bin/bash
APP=/opt/velesstroy
echo "===== Память ====="; free -h
echo; echo "===== Подкачка ====="; swapon --show 2>/dev/null || echo "нет"
echo; echo "===== Последние сбои по памяти (OOM) ====="
{ dmesg -T 2>/dev/null || journalctl -k --no-pager 2>/dev/null; } | grep -iE "out of memory|oom-kill|killed process" | tail -6 || true
echo; echo "===== 5 процессов по памяти ====="; ps -eo pid,rss,etime,comm --sort=-rss | head -6 | awk 'NR==1{printf "%-8s %-9s %-12s %s\n","PID","ПАМЯТЬ","РАБОТАЕТ","ПРОЦЕСС";next}{printf "%-8s %-9s %-12s %s\n",$1,int($2/1024)" МБ",$3,$4}'
echo; echo "===== Распознавание сейчас (очередь) ====="; pgrep -af "ocr_|zay_ocr_pages|to_text.py|to_md.py" | grep -v pgrep | cut -c1-120 || echo "нет"
echo; echo "===== Служба ====="; systemctl status velesstroy --no-pager 2>/dev/null | sed -n '1,8p'
echo; echo "===== Последние 20 запросов к программе ====="
python3 - "$APP/pb_data/auxiliary.db" <<'PY' 2>/dev/null || echo "журнал запросов недоступен"
import sqlite3, sys, json
c = sqlite3.connect("file:" + sys.argv[1] + "?mode=ro", uri=True)
def show(rows):
    for cr, d in rows:
        try: j = json.loads(d)
        except Exception: j = {}
        print(" ", cr[:19], j.get("method", ""), str(j.get("status", "")), str(round(j.get("execTime", 0) or 0)) + " мс", (j.get("url") or "")[:90])
show(c.execute("select created, data from _logs order by created desc limit 20").fetchall())
print("\n===== 10 самых долгих запросов за сутки (время UTC) =====")
show(c.execute("select created, data from _logs where created > datetime('now','-1 day') order by cast(json_extract(data,'$.execTime') as real) desc limit 10").fetchall())
PY
DIAG
chmod 755 /usr/local/bin/vs-diag

# 1.9.108: обёртка python3 для программы — распознавание по одному (очередь), один поток; остальное как раньше
mkdir -p "$APP/bin"
cat > "$APP/bin/python3" <<'PYW'
#!/bin/bash
# VELESSTROY 1.9.108 — тяжёлые скрипты (сканы, OCR, PDF→текст) идут по одному за раз, в один поток и с низким приоритетом.
case "$1" in
  */ocr_*.py|*/zay_ocr_pages.py|*/to_text.py|*/to_md.py)
    export OMP_THREAD_LIMIT=1
    exec flock -w 900 /tmp/velesstroy-ocr.lock nice -n 19 /usr/bin/python3 "$@" ;;
esac
exec /usr/bin/python3 "$@"
PYW
chmod 755 "$APP/bin/python3"; chown -R velesstroy:velesstroy "$APP/bin" 2>/dev/null || true

say "Служба автозапуска"
cat > /etc/systemd/system/velesstroy.service <<EOF
[Unit]
Description=VELESSTROY warehouse
After=network-online.target
Wants=network-online.target
[Service]
User=velesstroy
WorkingDirectory=$APP
Environment=VS_TZ_OFFSET_MIN=180
Environment=PYTHONDONTWRITEBYTECODE=1
# 1.9.107 (падение 12.12 — кончилась память): Go чаще чистит память у 800 МБ; служба не может съесть весь сервер —
# при 1100 МБ система сама поджимает её, при 1400 МБ перезапускает только программу (через 3 с), SSH и остальное живы.
Environment=GOMEMLIMIT=800MiB
# 1.9.108: распознавание сканов (tesseract) брало оба процессора → запросы ждали минутами и копились в памяти (падение 12.12 ~14:00).
# Теперь: тяжёлое распознавание — по одному за раз и в один поток (обёртка $APP/bin/python3), программе всегда остаётся процессор.
Environment=OMP_THREAD_LIMIT=1
Environment=PATH=$APP/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
MemoryHigh=1100M
MemoryMax=1400M
ExecStart=$APP/pocketbase $SERVE --dir $APP/pb_data --hooksDir $APP/pb_hooks --migrationsDir $APP/pb_migrations --publicDir $APP/pb_public --hooksPool 8
Restart=always
RestartSec=3
AmbientCapabilities=CAP_NET_BIND_SERVICE
LimitNOFILE=65535
[Install]
WantedBy=multi-user.target
EOF

if [ "$FIRST" = "1" ]; then
  say "Создаю базу и учётные записи"
  sudo -u velesstroy "$APP/pocketbase" migrate up --dir "$APP/pb_data" --migrationsDir "$APP/pb_migrations" --hooksDir "$APP/pb_hooks" >/dev/null
  GEN(){ python3 -c "import secrets,string;a='ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789';print(''.join(secrets.choice(a) for _ in range($1)))"; }
  SU_PASS=$(GEN 16); ADM_PASS=$(GEN 12)
  sudo -u velesstroy "$APP/pocketbase" superuser upsert "root@velesstroy.local" "$SU_PASS" --dir "$APP/pb_data" >/dev/null
fi

systemctl daemon-reload
systemctl enable velesstroy >/dev/null 2>&1
rm -rf "$APP/pb_hooks/__pycache__"   # 1.9.63: кэш Python в папке хуков перезапускал сервер посреди работы
systemctl restart velesstroy

# 1.9.46/1.9.48: ПЛАН Б — копия базы и файлов в облако. Копию базы делает сам сервер (каждые 5 минут при изменениях),
# rclone только отправляет готовые файлы. Ключи вводятся в программе: «Пользователи» → «💾 Резервные копии».
say "Резервная копия в облако (план Б)"
RC_V="v1.68.2"
case "$(uname -m)" in x86_64) BA=amd64;; aarch64|arm64) BA=arm64;; *) BA=amd64;; esac
# 1.9.48: Litestream убран — с этой сборкой PocketBase он может повредить служебные файлы работающей базы
systemctl disable --now velesstroy-litestream velesstroy-backup-conf.path >/dev/null 2>&1 || true
rm -f /etc/systemd/system/velesstroy-litestream.service /etc/systemd/system/velesstroy-backup-conf.path /etc/systemd/system/velesstroy-backup-conf.service "$APP/bin/litestream" "$APP/backup_state/litestream.yml"
mkdir -p "$APP/bin" "$APP/backup" "$APP/backup_state"
cp "$SRC/backup/"*.sh "$APP/backup/"; chmod 755 "$APP/backup/"*.sh
if ! "$APP/bin/rclone" version 2>/dev/null | grep -q "$RC_V"; then
  T=$(mktemp -d); curl -fsSL --retry 5 -o "$T/rc.zip" "https://github.com/rclone/rclone/releases/download/$RC_V/rclone-$RC_V-linux-$BA.zip" \
    && unzip -q -o "$T/rc.zip" -d "$T" && install -m 755 "$T/rclone-$RC_V-linux-$BA/rclone" "$APP/bin/rclone" || echo "ВНИМАНИЕ: rclone не скачался — пришлите снимок экрана"; rm -rf "$T"
fi
command -v flock >/dev/null || apt-get install -y util-linux >/dev/null 2>&1 || true
chown -R velesstroy:velesstroy "$APP/backup" "$APP/backup_state" "$APP/bin"; chmod 700 "$APP/backup_state"
for J in "files|*:0/10|файлы каждые 10 минут" "daily|*-*-* 00:30:00|ночная копия (03:30 МСК)" "restoretest|Sun *-*-* 01:30:00|проверка восстановления (вс 04:30 МСК)"; do
  IFS="|" read -r N CAL DESC <<< "$J"
  cat > /etc/systemd/system/velesstroy-backup-$N.service <<EOF
[Unit]
Description=VELESSTROY: $DESC
[Service]
Type=oneshot
User=velesstroy
Environment=VS_DATA=$APP/pb_data VS_STATE=$APP/backup_state
ExecStart=/bin/bash $APP/backup/backup.sh $N
EOF
  cat > /etc/systemd/system/velesstroy-backup-$N.timer <<EOF
[Unit]
Description=VELESSTROY: $DESC
[Timer]
OnCalendar=$CAL
Persistent=true
RandomizedDelaySec=60
[Install]
WantedBy=timers.target
EOF
done
systemctl daemon-reload
systemctl enable --now velesstroy-backup-files.timer velesstroy-backup-daily.timer velesstroy-backup-restoretest.timer >/dev/null 2>&1 || true
if [ -f "$APP/backup_state/cloud.off" ]; then echo "Копия в облако: ВЫКЛЮЧЕНА в программе («Пользователи» → «💾 Резервные копии») — в облако ничего не отправляется"
elif [ -f "$APP/backup_state/backup.env" ]; then echo "Копия в облако: включена (база — 3 раза в день: 12:00, 16:00, 21:00 МСК, файлы — каждые 10 минут)"
else echo "Копия в облако: ключи ещё не введены — программа → «Пользователи» → «💾 Резервные копии»"; fi
command -v ufw >/dev/null && ufw status | grep -q active && { ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; }

# 1.9.120: кнопка «🔄 Обновить программу» (только админ). Программа (пользователь velesstroy) кладёт файл-запрос
# backup_state/update.request, служба velesstroy-update (root) делает то же, что команда в Termius: git pull + bash install.sh.
# Скрипт лежит в /usr/local/sbin (принадлежит root) — программа не может его изменить. Пишется через mv (новый файл), чтобы не ломать идущее обновление.
if [ -d "$SRC/.git" ]; then
  T=$(mktemp)
  cat > "$T" <<UPD
#!/bin/bash
R="$APP/backup_state"; SRC="$SRC"
rm -f "\$R/update.request"; touch "\$R/update.running"; chown velesstroy:velesstroy "\$R/update.running" 2>/dev/null
{ echo "=== \$(date -u '+%Y-%m-%d %H:%M:%S') UTC — обновление из программы"; cd "\$SRC" && git pull && bash ./install.sh; } > "\$R/update.log" 2>&1; C=\$?
H=\$(git -C "\$SRC" log -1 --format='%h %s' 2>/dev/null | tr -d '"\\\\')
printf '{"at":"%s","ok":%s,"commit":"%s"}\n' "\$(date -u '+%Y-%m-%d %H:%M:%S')" "\$([ \$C = 0 ] && echo true || echo false)" "\$H" > "\$R/update.done"
rm -f "\$R/update.running"; chown velesstroy:velesstroy "\$R/update.log" "\$R/update.done" 2>/dev/null; chmod 600 "\$R/update.log" "\$R/update.done"
UPD
  install -m 755 -o root -g root "$T" /usr/local/sbin/vs-update; rm -f "$T"
  cat > /etc/systemd/system/velesstroy-update.service <<EOF
[Unit]
Description=VELESSTROY: обновление из программы (git pull + install.sh)
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/vs-update
EOF
  cat > /etc/systemd/system/velesstroy-update.path <<EOF
[Unit]
Description=VELESSTROY: ждёт запрос на обновление из программы
[Path]
PathExists=$APP/backup_state/update.request
[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable --now velesstroy-update.path >/dev/null 2>&1 || true
  touch "$APP/backup_state/update.unit"
  git -C "$SRC" log -1 --format='%h · %s · %cd' --date=format:'%d.%m.%Y %H:%M' > "$APP/backup_state/version.txt" 2>/dev/null || true
  chown velesstroy:velesstroy "$APP/backup_state/update.unit" "$APP/backup_state/version.txt" 2>/dev/null || true
fi

# ждём запуска
for i in $(seq 1 30); do curl --noproxy "*" -fs "http://127.0.0.1:80/api/health" >/dev/null 2>&1 && break; \
  [ -n "$DOMAIN" ] && curl --noproxy "*" -fsk "https://127.0.0.1/api/health" -H "Host: $DOMAIN" >/dev/null 2>&1 && break; sleep 1; done

if [ "$FIRST" = "1" ]; then
  BASE="http://127.0.0.1:80"; curl --noproxy "*" -fs "$BASE/api/health" >/dev/null 2>&1 || BASE="https://$DOMAIN"
  J(){ python3 -c "import sys,json;print(json.load(sys.stdin)$1)"; }
  TOK=$(curl --noproxy "*" -fsS -X POST "$BASE/api/collections/_superusers/auth-with-password" -H 'Content-Type: application/json' \
        -d "{\"identity\":\"root@velesstroy.local\",\"password\":\"$SU_PASS\"}" | J "['token']")
  curl --noproxy "*" -fsS -X POST "$BASE/api/collections/users/records" -H "Authorization: $TOK" -H 'Content-Type: application/json' \
    -d "{\"username\":\"admin\",\"email\":\"admin@velesstroy.local\",\"name\":\"Администратор\",\"role\":\"admin\",\"active\":true,\"password\":\"$ADM_PASS\",\"passwordConfirm\":\"$ADM_PASS\"}" >/dev/null
  # ежедневная резервная копия в 03:00 МСК (00:00 UTC), хранить 14 штук
  curl --noproxy "*" -fsS -X PATCH "$BASE/api/settings" -H "Authorization: $TOK" -H 'Content-Type: application/json' \
    -d '{"meta":{"appName":"ВЕЛЕССТРОЙ"},"backups":{"cron":"0 0 * * *","cronMaxKeep":14}}' >/dev/null
  IP=$(curl -fs4 --max-time 5 https://ifconfig.me 2>/dev/null || hostname -I | awk '{print $1}')
  URL=$([ -n "$DOMAIN" ] && echo "https://$DOMAIN" || echo "http://$IP")
  cat > "$APP/ПАРОЛИ.txt" <<EOF
ВЕЛЕССТРОЙ — доступы (сохраните и удалите этот файл)
Ссылка для всех:        $URL
Вход в программу:       логин admin   пароль $ADM_PASS
Техническая панель:     $URL/_/   e-mail root@velesstroy.local   пароль $SU_PASS
EOF
  chmod 600 "$APP/ПАРОЛИ.txt"
  say "ГОТОВО"
  cat "$APP/ПАРОЛИ.txt"
else
  say "ОБНОВЛЕНО — данные сохранены"
  [ -n "$DOMAIN" ] && echo "Адрес программы: https://$DOMAIN" || echo "Адрес программы: http://<IP>  (для работы телефона без интернета запустите: bash install.sh auto)"
fi
systemctl is-active --quiet velesstroy && echo "Служба работает." || { echo "ОШИБКА: служба не запустилась. Журнал:"; journalctl -u velesstroy -n 30 --no-pager; exit 1; }
