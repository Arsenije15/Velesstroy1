#!/usr/bin/env python3
# VELESSTROY 1.9.94m — «✉ Почта для заявок»: лажный IMAP-сервер на 127.0.0.1 (без интернета, без настоящего пароля).
# Проверка: настройки (только админ, пароль не возвращается, mail.env 600), письма → папка (PDF / фото / текст / HTML-таблица / УПД),
# чужой отправитель — ⚠ и не читается сам, повторная проверка не дублирует, неверный пароль — понятная ошибка,
# ukrštanje: текст письма → очередь папки → «Ждут подтверждения» (разбор 1.9.92) и журнал действий; UI — окно настроек и строка в папке.
import json, os, socket, socketserver, threading, time, base64, glob, urllib.request, urllib.error, urllib.parse
from email.message import EmailMessage
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; H = os.environ.get("H", "/home/claude/pbtest/"); RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL = user("madm", "admin"), user("mkl", "storekeeper")

# ---------- лажный IMAP (только то, что нужно imaplib: LOGIN, SELECT, UID SEARCH, UID FETCH, LOGOUT) ----------
MAILS = []; PASS = "app-pass-123"; SEEN = {"fetch": 0, "store": 0}
class IH(socketserver.StreamRequestHandler):
    def w(self, s): self.wfile.write(s if isinstance(s, bytes) else s.encode()); self.wfile.flush()
    def handle(self):
        self.w("* OK fake IMAP ready\r\n")
        while True:
            ln = self.rfile.readline()
            if not ln: return
            p = ln.decode().strip().split(" "); tag, cmd = p[0], (p[1].upper() if len(p) > 1 else "")
            if cmd == "CAPABILITY": self.w("* CAPABILITY IMAP4rev1\r\n%s OK done\r\n" % tag)
            elif cmd == "LOGIN":
                pw = p[3].strip('"') if len(p) > 3 else ""
                self.w(("%s OK logged in\r\n" if pw == PASS else "%s NO [AUTHENTICATIONFAILED] Invalid credentials\r\n") % tag)
            elif cmd in ("SELECT", "EXAMINE"): self.w("* %d EXISTS\r\n* OK [UIDVALIDITY 77] ok\r\n%s OK [READ-ONLY] done\r\n" % (len(MAILS), tag))
            elif cmd == "UID" and p[2].upper() == "SEARCH":
                if p[3].upper() == "UID": lo = int(p[4].split(":")[0]); ids = [u for u, _ in MAILS if u >= lo]
                else: ids = [u for u, _ in MAILS]
                self.w("* SEARCH %s\r\n%s OK done\r\n" % (" ".join(map(str, ids)), tag))
            elif cmd == "UID" and p[2].upper() == "FETCH":
                u = int(p[3]); SEEN["fetch"] += 1
                if "PEEK" not in ln.decode().upper(): SEEN["store"] += 1   # без PEEK письмо стало бы прочитанным
                raw = dict(MAILS).get(u)
                if raw: self.w(b"* 1 FETCH (UID %d BODY[] {%d}\r\n" % (u, len(raw)) + raw + b")\r\n")
                self.w("%s OK done\r\n" % tag)
            elif cmd == "LOGOUT": self.w("* BYE\r\n%s OK bye\r\n" % tag); return
            else: self.w("%s BAD unknown\r\n" % tag)
class TS(socketserver.ThreadingTCPServer): allow_reuse_address = True; daemon_threads = True
s0 = socket.socket(); s0.bind(("127.0.0.1", 0)); PORT = s0.getsockname()[1]; s0.close()
srv = TS(("127.0.0.1", PORT), IH); threading.Thread(target=srv.serve_forever, daemon=True).start()
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 200 + b"\xff\xd9"
def mail(uid, frm, subj, text="", html=None, att=()):
    m = EmailMessage(); m["From"] = frm; m["To"] = "zajavki@m.local"; m["Subject"] = subj; m.set_content(text or "см. вложение")
    if html: m.add_alternative(html, subtype="html")
    for fn, data, mt in att: m.add_attachment(data, maintype=mt.split("/")[0], subtype=mt.split("/")[1], filename=fn)
    MAILS.append((uid, m.as_bytes()))

# ---------- 1) настройки ----------
r = api("POST", "/api/vs/mail/config", {"user": "zajavki@m.local", "pass": PASS, "on": True}, KL)
ok("настройки почты: кладовщик не может менять (только администратор)", r.get("_err") == 403, r)
r = api("POST", "/api/vs/mail/config", {"user": "не адрес", "pass": PASS}, ADM)
ok("настройки: неверный адрес — понятная ошибка", r.get("_err") == 400 and "Адрес" in r.get("_msg", ""), r)
r = api("POST", "/api/vs/mail/config", {"on": True, "user": "zajavki@m.local"}, ADM)
ok("без пароля приложения включить нельзя — остаётся выключенной (не падает)", r.get("on") is False and r.get("pass") is False, r)
r = api("POST", "/api/vs/mail/config", {"on": True, "user": "Zajavki@M.local", "pass": PASS, "host": "127.0.0.1", "port": PORT, "every": 2, "allow": "ivanov@firma.ru, @velesstroy.ru", "wz": "", "wu": "", "wf": ""}, ADM)   # 1.9.95: слова в теме пустые — читаются все письма (как в 1.9.94)
ok("настройки сохранены: включена, адрес в нижнем регистре, пароль сохранён", r.get("on") is True and r.get("user") == "zajavki@m.local" and r.get("pass") is True, r)
ok("пароль приложения не возвращается в браузер", PASS not in json.dumps(r) and PASS not in json.dumps(api("GET", "/api/vs/mail/status", None, ADM)))
envs = glob.glob(H + "backup_state/mail.env") + glob.glob("/home/claude/**/backup_state/mail.env", recursive=True)
ok("пароль — только в backup_state/mail.env с правами 600", envs and oct(os.stat(envs[0]).st_mode & 0o777) == "0o600" and PASS in open(envs[0]).read(), envs)
ok("пароль не в базе (org_settings)", all(PASS not in json.dumps(x) for x in get("org_settings", 'key = "mail_in"')))

# ---------- 2) письма → папка ----------
mail(11, "Иванов <ivanov@firma.ru>", "Заявка № 7301", att=[("З-7301.pdf", PDF, "application/pdf")])
mail(12, "Петров <petrov@velesstroy.ru>", "Заявка 7302 текстом", text="Здравствуйте! Заявка № 7302\n" +
     "№ | PID | Проектное наименование | Наименование в 1С | Объект | Ед. изм. | Кол-во\n1 | 61-04545 | Арматура ф12 | Арматура А500С d12 | К2 | т | 1,5\n2 | 61-04546 | Сетка 50х50 | Сетка сварная 50×50 | К2 | м2 | 120")
mail(13, "chuzhoy@spam.ru", "Привет", att=[("фото.jpg", JPG, "image/jpeg")])
mail(14, "ivanov@firma.ru", "УПД от поставщика", att=[("УПД-555.pdf", PDF, "application/pdf"), ("договор.docx", b"PK\x03\x04xx", "application/octet-stream")])
mail(15, "ivanov@firma.ru", "Заявка 7303 из Outlook", html="<table><tr><th>№</th><th>Наименование в 1С</th><th>Ед. изм.</th><th>Кол-во</th></tr><tr><td>1</td><td>Бетон В25 П4</td><td>м3</td><td>12</td></tr><tr><td>2</td><td>Цемент М500 мешок</td><td>шт</td><td>40</td></tr></table>")
r = api("POST", "/api/vs/mail/check", {}, KL)
ok("«Проверить сейчас»: 5 писем, 5 файлов в папку, 1 чужой", r.get("mails") == 5 and r.get("files") == 5 and r.get("unknown") == 1 and r.get("queued") == 4, r)
ok("вложение не PDF / не фото пропущено с причиной", any("договор.docx" in s for s in r.get("skipped", [])), r)
ok("письма читаются только с PEEK — на почте не помечаются прочитанными", SEEN["fetch"] == 5 and SEEN["store"] == 0, SEEN)
F = get("inbox_files", 'by_name = "✉ Почта"')
by = {x["number"] or x["name"]: x for x in F}
ok("PDF «З-7301.pdf» → папка «Заявки», № 7301, сразу в очередь чтения", by.get("7301", {}).get("kind") == "zay" and by["7301"].get("status") in ("queued", "reading", "error", "ready"), [(x["number"], x["kind"], x["status"]) for x in F])
ok("в имени файла и в заметке — от кого письмо и тема", "✉ ivanov@firma.ru" in by.get("7301", {}).get("name", "") and "«Заявка № 7301»" in by.get("7301", {}).get("note", ""), by.get("7301"))
ok("«УПД-555.pdf» → папка «Поставки (УПД)», № 555", by.get("555", {}).get("kind") == "upd", [(x["number"], x["kind"]) for x in F])
u = [x for x in F if "chuzhoy" in x["name"]]
ok("чужой отправитель: файл в папке со ⚠, сам не читается (статус «в папке»)", u and u[0]["status"] == "new" and "⚠" in u[0]["name"] and "не в списке" in u[0]["note"], u)
t2 = by.get("7302", {}); t3 = by.get("7303", {})
ok("письмо без вложений → «Письмо — тема.txt», № из темы (7302 / 7303)", t2.get("name", "").startswith("Письмо — Заявка 7302") and t3.get("name", "").startswith("Письмо — Заявка 7303"), [x["name"] for x in F])

# ---------- 3) повтор и ошибки ----------
r = api("POST", "/api/vs/mail/check", {}, KL)
ok("повторная проверка: старые письма не дублируются", r.get("mails") == 0 and len(get("inbox_files", 'by_name = "✉ Почта"')) == 5, r)
mail(16, "ivanov@firma.ru", "Заявка 7304", att=[("7304.pdf", PDF, "application/pdf")])
r = api("POST", "/api/vs/mail/check", {}, KL)
ok("новое письмо после проверки — берётся только оно", r.get("mails") == 1 and r.get("files") == 1, r)
api("POST", "/api/vs/mail/config", {"pass": "wrong-pass"}, ADM)
r = api("POST", "/api/vs/mail/check", {}, KL)
ok("неверный пароль — понятная ошибка, видна в настройках", r.get("_err") == 400 and "пароль" in r.get("_msg", "").lower() and api("GET", "/api/vs/mail/status", None, ADM).get("last_error"), r)
api("POST", "/api/vs/mail/config", {"pass": PASS}, ADM)
st = api("GET", "/api/vs/mail/status", None, ADM)
ok("после правильного пароля ошибка исчезает; журнал последних писем (6)", not st.get("last_error") and len(st.get("log", [])) == 6, st)

# ---------- 4) ukrštanje: очередь папки (1.9.65) + «Заявка текстом» (1.9.92) → «Ждут подтверждения» ----------
for _ in range(12):
    api("POST", "/api/vs/inbox/next", {}, KL)
    t = {x["number"]: x for x in get("inbox_files", 'by_name = "✉ Почта"')}
    if t.get("7302", {}).get("status") in ("ready", "error") and t.get("7303", {}).get("status") in ("ready", "error"): break
    time.sleep(1)
it = api("GET", "/api/vs/inbox/item/" + t["7302"]["id"], None, KL)
res = it.get("result") or {}
ok("ukrštanje: текст письма прочитан разбором «Заявка текстом» → «Ждут подтверждения», 2 позиции", it.get("status") == "ready" and len(res.get("items", [])) == 2 and (res.get("header") or {}).get("number") == "7302", it)
ok("ukrštanje: оба наименования (проектное и в 1С) из письма", res.get("items") and res["items"][0].get("project") == "Арматура ф12" and res["items"][0].get("name1c") == "Арматура А500С d12", res.get("items"))
it3 = api("GET", "/api/vs/inbox/item/" + t["7303"]["id"], None, KL); r3 = it3.get("result") or {}
ok("ukrštanje: HTML-таблица из Outlook → 2 позиции (Бетон 12 м3, Цемент 40 шт)", it3.get("status") == "ready" and [(x.get("material"), x.get("qty")) for x in r3.get("items", [])] == [("Бетон В25 П4", 12), ("Цемент М500 мешок", 40)], it3)
L = api("GET", "/api/vs/inbox/list?kind=zay", None, KL).get("items", [])
ok("ukrštanje: список папки отдаёт заметку «✉ …» (видно в карточке)", any((x.get("note") or "").startswith("✉") for x in L), L[:2])
lg = get("activity_log", 'action = "mail_in"')
ok("ukrštanje: каждое письмо — в журнале действий", len(lg) == 6 and any("⚠ отправитель не в списке" in x["summary"] for x in lg), [x["summary"] for x in lg])

# ---------- 5) по расписанию и отключение ----------
api("POST", "/api/vs/mail/config", {"every": 2}, ADM)
mail(17, "ivanov@firma.ru", "Заявка 7305", att=[("З-7305.pdf", PDF, "application/pdf")])
got = False
if os.environ.get("SKIP_CRON") != "1":
    for _ in range(40):   # cron раз в минуту; интервал 2 мин от последней проверки
        if any(x["number"] == "7305" for x in get("inbox_files", 'by_name = "✉ Почта"')): got = True; break
        time.sleep(5)
    ok("по расписанию: новое письмо само попадает в папку (без кнопки)", got)
r = api("POST", "/api/vs/mail/forget", {}, ADM)
ok("«Отключить и удалить пароль»: выключено, файла mail.env нет", r.get("on") is False and r.get("pass") is False and not os.path.exists(envs[0]), r)
r = api("POST", "/api/vs/mail/check", {}, KL)
ok("после отключения «Проверить сейчас» — понятное сообщение", r.get("_err") == 400 and "не подключена" in r.get("_msg", ""), r)

# ---------- 6) UI ----------
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None; print("SKIP UI: нет playwright для python")
if sync_playwright:
    api("POST", "/api/vs/mail/config", {"on": True, "pass": PASS}, ADM)
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(B + "/"); pg.fill("#li", "madm"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlMail"); pg.wait_for_timeout(1000)
        m = pg.inner_text("#modal") if pg.query_selector("#modal") else ""
        ok("UI: «Инструменты» → «✉ Почта для заявок» — окно с адресом, журналом писем, без пароля", "Почта для заявок" in m and "Последние письма" in m and pg.input_value("#mlu") == "zajavki@m.local" and pg.input_value("#mlp") == "", m[:300])
        pg.goto(B + "/#/inbox/zay"); pg.wait_for_timeout(2500)
        t = pg.inner_text("#main")
        ok("UI: папка «Заявки» — строка «✉ Или письмом на …» и от кого письмо у файла", "Или письмом на" in t and "zajavki@m.local" in t and "✉ ivanov@firma.ru" in t, t[:600])
        ok("UI: без ошибок JavaScript", not errs, errs)
        br.close()
srv.shutdown()
print("\nИТОГ 1.9.94m: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
