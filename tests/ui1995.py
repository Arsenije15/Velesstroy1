#!/usr/bin/env python3
# VELESSTROY 1.9.95 — ✉ Почта по слову в теме: «Заявка» / «УПД» / «Чужая» (без слова — не читается, строка «пропущено»),
# УПД текстом (таблица DeepSeek / Алиса) → «Поставки» → приёмка с разобранной таблицей, «Чужая» → «🤝 Чужие заявки»:
# строки «заявка - материал - количество» (позиция по названию), списывается ТОЛЬКО после «Записать выдачу»; 🔔 о письмах.
# Лажный IMAP на 127.0.0.1 (без интернета, без настоящего пароля).
import json, os, socket, socketserver, threading, time, urllib.request, urllib.error, urllib.parse
from email.message import EmailMessage
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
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
def one(col, id_): return api("GET", f"/api/collections/{col}/records/{id_}", None, SU)
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL, VW = user("m95adm", "admin"), user("m95kl", "storekeeper"), user("m95vw", "viewer")

# ---------- лажный IMAP (как в ui1994m) ----------
MAILS = []; PASS = "app-pass-95"
class IH(socketserver.StreamRequestHandler):
    def w(self, s): self.wfile.write(s if isinstance(s, bytes) else s.encode()); self.wfile.flush()
    def handle(self):
        self.w("* OK fake IMAP ready\r\n")
        while True:
            ln = self.rfile.readline()
            if not ln: return
            p = ln.decode().strip().split(" "); tag, cmd = p[0], (p[1].upper() if len(p) > 1 else "")
            if cmd == "CAPABILITY": self.w("* CAPABILITY IMAP4rev1\r\n%s OK done\r\n" % tag)
            elif cmd == "LOGIN": self.w(("%s OK logged in\r\n" if (p[3].strip('"') if len(p) > 3 else "") == PASS else "%s NO [AUTHENTICATIONFAILED] Invalid credentials\r\n") % tag)
            elif cmd in ("SELECT", "EXAMINE"): self.w("* %d EXISTS\r\n* OK [UIDVALIDITY 95] ok\r\n%s OK [READ-ONLY] done\r\n" % (len(MAILS), tag))
            elif cmd == "UID" and p[2].upper() == "SEARCH":
                if p[3].upper() == "UID": lo = int(p[4].split(":")[0]); ids = [u for u, _ in MAILS if u >= lo]
                else: ids = [u for u, _ in MAILS]
                self.w("* SEARCH %s\r\n%s OK done\r\n" % (" ".join(map(str, ids)), tag))
            elif cmd == "UID" and p[2].upper() == "FETCH":
                u = int(p[3]); raw = dict(MAILS).get(u)
                if raw: self.w(b"* 1 FETCH (UID %d BODY[] {%d}\r\n" % (u, len(raw)) + raw + b")\r\n")
                self.w("%s OK done\r\n" % tag)
            elif cmd == "LOGOUT": self.w("* BYE\r\n%s OK bye\r\n" % tag); return
            else: self.w("%s BAD unknown\r\n" % tag)
class TS(socketserver.ThreadingTCPServer): allow_reuse_address = True; daemon_threads = True
s0 = socket.socket(); s0.bind(("127.0.0.1", 0)); PORT = s0.getsockname()[1]; s0.close()
srv = TS(("127.0.0.1", PORT), IH); threading.Thread(target=srv.serve_forever, daemon=True).start()
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
UID = [100]
def mail(frm, subj, text="", att=()):
    UID[0] += 1; m = EmailMessage(); m["From"] = frm; m["To"] = "z95@m.local"; m["Subject"] = subj; m.set_content(text or "см. вложение")
    for fn, data, mt in att: m.add_attachment(data, maintype=mt.split("/")[0], subtype=mt.split("/")[1], filename=fn)
    MAILS.append((UID[0], m.as_bytes())); return UID[0]
def check():
    for _ in range(30):   # если сейчас читает расписание — «уже читается», подождать
        r = api("POST", "/api/vs/mail/check", {}, KL)
        if r.get("skipped") != "уже читается": return r
        time.sleep(5)
    return r
def mine(): return get("inbox_files", f'by_name = "✉ Почта" && note ~ "{S}"')

# ---------- 0) заявка коллеги для «Чужая» ----------
N = "95" + S
rq = api("POST", "/api/vs/request/create", {"number": N, "object": "ОП Марина", "recipient": "Прораб " + S, "handed": True, "keeper": "Йованович А.",
    "items": [{"material": m, "qty_ordered": qq, "unit": u} for (m, qq, u) in [("Основит Т-80 клей плиточный", "50", "меш"), ("Геотекстиль 500 г/м2", "1800", "м2"),
                                                                            ("Сетка кладочная 50х50", "100", "шт"), ("Сетка сварная 100х100", "40", "шт")]]}, KL)
RID = rq.get("request"); IT = sorted(get("request_items", f"request='{RID}'"), key=lambda x: x["sort"])
ok("Подготовка: чужая заявка с 4 позициями", RID and len(IT) == 4, rq)

# ---------- 1) настройки: слова в теме ----------
st = api("GET", "/api/vs/mail/status", None, ADM)
# в ланце перед этим ui1994m очищает слова (режим «читать все») — по умолчанию проверяем, только если их никто не менял
ok("Слова по умолчанию: «заявка» / «упд» / «чужая» (или заданные раньше — поля есть в настройках)", all(k in st for k in ("wz", "wu", "wf")) and (st.get("wz") == "" or ("заявка" in st.get("wz", "") and "упд" in st.get("wu", "") and st.get("wf") == "чужая")), st)
r = api("POST", "/api/vs/mail/config", {"on": False, "user": "z95-%s@m.local" % S, "pass": PASS, "host": "127.0.0.1", "port": PORT, "allow": "", "wz": "заявка, zajavka", "wu": "упд, upd", "wf": "чужая"}, ADM)
ok("Настройки сохранены (новый ящик, проверка вручную)", r.get("user") == "z95-%s@m.local" % S and r.get("pass") is True and r.get("wf") == "чужая", r)
r = api("POST", "/api/vs/mail/config", {"wf": "выдача"}, KL)
ok("Слова меняет только администратор", r.get("_err") == 403, r)

# ---------- 2) письма ----------
ZT = f"Заявка № 74{S}\n№ | PID | Проектное наименование | Наименование в 1С | Объект | Ед. изм. | Кол-во\n1 | 61-04545 | Арматура ф12 | Арматура А500С d12 | К2 | т | 1,5"
mail(f"Иванов <ivanov@firma.ru>", f"FW: RE: Заявка {S}", ZT)
mail("ivanov@firma.ru", f"Привет {S}", "как дела", att=[("План.pdf", PDF, "application/pdf")])
UT = f"```\nУПД № | Поставщик | Материал | Количество | Ед. изм.\n83{S} | ООО «Стройбаза» | Арматура А500С d12 | 1,2 | т\n83{S} | ООО «Стройбаза» | Проволока вязальная | 25 | кг\n```"
mail("ivanov@firma.ru", f"УПД от Стройбазы {S}", UT)
FT = f"Заявка {N}:\nОсновит Т-80 - 20 меш\n{N} 2 3"
mail("Петров <petrov@firma.ru>", f"Чужая заявка {S}", FT)
mail("ivanov@firma.ru", f"Заявка 75{S} PDF", att=[(f"З-75{S}.pdf", PDF, "application/pdf")])
r = check()
ok("Проверка: 5 писем, 1 без слова в теме пропущено, 4 файла в папку, 1 «чужая»", r.get("mails") == 5 and r.get("ignored") == 1 and r.get("files") == 4 and r.get("fgn") == 1, r)
F = mine(); K = {x["kind"]: x for x in F}
ok("Письмо без слова в теме — в папку НЕ попало", not any("Привет" in (x.get("note") or "") for x in F), [x["name"] for x in F])
lg = api("GET", "/api/vs/mail/status", None, ADM).get("log", [])
ok("…но в журнале «Последние письма» — строка «пропущено — в теме нет слова»", any(x.get("ignored") and "пропущено" in x.get("skipped", "") and "Привет" in x.get("subject", "") for x in lg), lg[:3])
ok("«FW: RE: Заявка» (текст) → папка «Заявки», в очередь", any(x["kind"] == "zay" and x["name"].startswith("Письмо — FW") and x["status"] in ("queued", "reading", "ready") for x in F), [(x["kind"], x["name"], x["status"]) for x in F])
ok("«Заявка … PDF» с вложением → «Заявки» как раньше (№ из имени файла)", any(x["kind"] == "zay" and x["number"] == "75" + S for x in F), [(x["kind"], x["number"]) for x in F])
u = [x for x in F if x["kind"] == "upd"]
ok("«УПД …» с таблицей в тексте → «Поставки (УПД)», № из таблицы", u and u[0]["number"] == "83" + S and u[0]["status"] == "queued", u)
f = [x for x in F if x["kind"] == "fgn"]
ok("«Чужая заявка» → kind «fgn», сразу ждёт выдачи (ready), № заявки из текста", f and f[0]["status"] == "ready" and f[0]["number"] == N, f)

# ---------- 3) УПД текстом: чтение без OCR → «Ждут подтверждения» ----------
for _ in range(15):
    api("POST", "/api/vs/inbox/next", {}, KL)
    t = {x["kind"] + x["number"]: x for x in mine()}
    if t.get("upd83" + S, {}).get("status") == "ready" and all(x["status"] in ("ready", "error") for x in mine() if x["kind"] == "zay" and "PDF" not in x["note"]): break
    time.sleep(1)
iu = api("GET", "/api/vs/inbox/item/" + u[0]["id"], None, KL); res = iu.get("result") or {}
ok("УПД из текста: прочитано сразу (без распознавания) — ready, поставщик, 2 строки", iu.get("status") == "ready" and res.get("dstext") == 1 and res.get("n") == 2 and "Стройбаза" in res.get("seller", "") and not res.get("upd_doc"), iu)
L = api("GET", "/api/vs/inbox/list?kind=upd", None, KL).get("items", [])
ok("Карточка в папке: сводка «из текста письма» (dstext, №, строк)", any((x.get("sum") or {}).get("dstext") and x["sum"].get("number") == "83" + S and x["sum"].get("n") == 2 for x in L), [x.get("sum") for x in L][:3])
iz = [x for x in mine() if x["kind"] == "zay" and x["name"].startswith("Письмo") is False and "FW" in x["name"]]
zr = api("GET", "/api/vs/inbox/item/" + iz[0]["id"], None, KL) if iz else {}
ok("ukrštanje 1.9.92: текст «Заявка» → «Заявка текстом» → ready, 1 позиция", zr.get("status") == "ready" and len((zr.get("result") or {}).get("items", [])) == 1, zr.get("status"))

# ---------- 4) «Чужая»: только после кнопки ----------
FM = api("GET", "/api/vs/foreign/mail", None, KL).get("items", [])
fm = [x for x in FM if x["id"] == f[0]["id"]]
ok("«🤝 Чужие заявки» → «✉ Из почты»: письмо с текстом, от кого, тема", fm and "Основит" in fm[0]["text"] and fm[0]["from"].startswith("Петров") and S in fm[0]["subject"], FM[:2])
iss0 = {x["id"]: x["qty_issued"] for x in get("request_items", f"request='{RID}'")}
ok("До кнопки «Записать выдачу» ничего не списано", all(v == 0 for v in iss0.values()), iss0)
pv = api("POST", "/api/vs/foreign/preview", {"text": FT}, KL); rows = pv.get("rows", [])
ok("Предпросмотр письма: 2 строки верные (Основит по названию → поз. 1, «N 2 3» → поз. 2)", pv.get("ok") == 2 and pv.get("bad") == 0 and rows[0].get("pos") == 1 and rows[0].get("byname") == 1 and rows[0].get("qty") == 20 and rows[1].get("pos") == 2 and rows[1].get("qty") == 3, rows)
pv2 = api("POST", "/api/vs/foreign/preview", {"text": f"Заявка {N} - Сетка - 5 шт\nЗаявка {N} - Кирпич - 5\n{N} - Геотекстиль 500 - 10 шт\n{N} Основит"}, KL); r2 = pv2.get("rows", [])
ok("Похожих позиций несколько («Сетка») — строка с ошибкой: напишите номер позиции", r2 and "несколько" in r2[0].get("err", ""), r2[:1])
ok("Материала нет в заявке («Кирпич») — понятная ошибка", len(r2) > 1 and "не нашёл" in r2[1].get("err", ""), r2[1:2])
ok("Единицы разные (шт / м2) — предупреждение, не запрет", len(r2) > 2 and not r2[2].get("err") and "единицы" in r2[2].get("warn", ""), r2[2:3])
ok("Нет количества — понятная ошибка", len(r2) > 3 and "количества" in r2[3].get("err", ""), r2[3:4])
old = api("POST", "/api/vs/foreign/preview", {"text": f"{N} 3 4\nзаявка {N} поз 4 кол 2 шт"}, KL)
ok("Старый формат «заявка позиция количество» работает как раньше", old.get("ok") == 2 and [x.get("pos") for x in old.get("rows", [])] == [3, 4], old.get("rows"))
j = api("POST", "/api/vs/foreign/issue", {"text": FT, "keeper": "Петров К.", "date": time.strftime("%Y-%m-%d")}, KL)
ok("«Записать выдачу»: 2 строки", len(j.get("rows", [])) == 2, j)
iss1 = {x["id"]: x["qty_issued"] for x in get("request_items", f"request='{RID}'")}
ok("Списано: Основит 20, Геотекстиль 3", iss1[IT[0]["id"]] == 20 and iss1[IT[1]["id"]] == 3, iss1)
d = api("POST", "/api/vs/inbox/done", {"id": f[0]["id"], "ref": j.get("batch"), "no": "2 стр."}, KL)
ok("Письмо отмечено «сделано» (ref = партия выдачи)", d.get("ok") and one("inbox_files", f[0]["id"]).get("status") == "done" and one("inbox_files", f[0]["id"]).get("ref") == j.get("batch"), d)
ok("…и пропало из «✉ Из почты»", not any(x["id"] == f[0]["id"] for x in api("GET", "/api/vs/foreign/mail", None, KL).get("items", [])))
FI = get("foreign_issues", f"batch='{j.get('batch')}'")
ok("ukrštanje 1.9.81: журнал выдачи по чужим — 2 записи, позиция по названию записана номером", len(FI) == 2 and sorted(x["pos"] for x in FI) == [1, 2], [(x["pos"], x["material"]) for x in FI])
ok("ukrštanje: журнал действий — «письмо «Чужая» — выдача записана»", any("Чужая" in x["summary"] for x in get("activity_log", 'action = "inbox_done"')), "")

# ---------- 5) 🔔 ----------
A = api("GET", "/api/vs/mail/alerts", None, KL).get("items", [])
mineA = [x for x in A if S in (x.get("subject") or "")]
ok("🔔 кладовщику: заявка и УПД из почты ждут подтверждения", any(x["kind"] == "upd" and x["status"] == "ready" for x in mineA) and any(x["kind"] == "zay" and x["status"] == "ready" for x in mineA), mineA)
ok("🔔: «Чужая» после записи выдачи — уже не в уведомлениях", not any(x["kind"] == "fgn" for x in mineA), mineA)
ok("🔔: зритель (viewer) не получает (не видит «Папки» для работы)", api("GET", "/api/vs/mail/alerts", None, VW).get("_err") == 403)
api("POST", "/api/vs/mail/config", {"allow": "ivanov@firma.ru"}, ADM)
mail(f"spam{S}@chuzhoy.ru", f"Заявка {S} от чужого", "привет")
check(); A = api("GET", "/api/vs/mail/alerts", None, KL).get("items", [])
ok("🔔: письмо от чужого адреса (⚠) — в списке с known = false (без всплывающего окна)", any(not x["known"] and "chuzhoy" in x["from"] for x in A), A[:3])
api("POST", "/api/vs/mail/config", {"allow": ""}, ADM)
pu = api("GET", "/api/vs/pult", None, KL)
ok("ukrštanje пульт: плитка «Папки» — УПД из письма «ждёт подтверждения»", any(x.get("no") == "УПД 83" + S and x["miss"][0]["k"] == "conf" for x in (pu.get("inb") or {}).get("items", [])), (pu.get("inb") or {}).get("ready"))

# ---------- 6) слова меняются в программе; все пусто — как раньше ----------
api("POST", "/api/vs/mail/config", {"wf": "выдача, чужая"}, ADM)
mail("ivanov@firma.ru", f"Выдача {S}", f"{N} 2 1")
r = check()
ok("Своё слово «Выдача» → тоже «Чужая» (слова из программы)", r.get("fgn") == 1, r)
api("POST", "/api/vs/mail/config", {"wz": "", "wu": "", "wf": ""}, ADM)
mail("ivanov@firma.ru", f"Без слова {S}", att=[("ZZ.pdf", PDF, "application/pdf")])
r = check()
ok("Все три поля пустые — читаются все письма (как в 1.9.94)", r.get("files") == 1 and not r.get("ignored"), r)
api("POST", "/api/vs/mail/config", {"wz": "заявка, zajavka", "wu": "упд, upd", "wf": "чужая"}, ADM)

# ---------- 7) UI ----------
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None; print("SKIP UI: нет playwright для python")
if sync_playwright:
    with sync_playwright() as p:
        br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(B + "/"); pg.fill("#li", "m95adm"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlMail"); pg.wait_for_timeout(1000)
        m = pg.inner_text("#modal") if pg.query_selector("#modal") else ""
        ok("UI: окно почты — «Слово в теме письма», три поля, «⏭ пропущено» в журнале", "Слово в теме письма" in m and pg.input_value("#mlwf") == "чужая" and "заявка" in pg.input_value("#mlwz") and "⏭" in m, m[:400])
        pg.fill("#mlwu", "упд, upd, накладная"); pg.click("#mlsv"); pg.wait_for_timeout(1200)
        ok("UI: слово меняется в программе и сохраняется", "накладная" in api("GET", "/api/vs/mail/status", None, ADM).get("wu", ""))
        api("POST", "/api/vs/mail/config", {"wu": "упд, upd"}, ADM)
        pg.evaluate("closeModal()"); pg.goto(B + "/#/inbox/upd"); pg.wait_for_timeout(2500)
        t = pg.inner_text("#main")
        ok("UI папка «Поставки»: карточка «таблица из текста письма», УПД № и поставщик", "таблица из текста письма" in t and "83" + S in t and "Стройбаза" in t, t[:600])
        pg.click(f'[data-inbok="{u[0]["id"]}"]'); pg.wait_for_timeout(3000)
        tun = pg.inner_text("#tun") if pg.query_selector("#tun") else ""
        ok("UI: «Проверить и подтвердить» → «Новая приёмка» с разобранной таблицей (УПД №, 2 поз.)", f"УПД № 83{S}" in tun and "2 поз." in tun and pg.input_value("#tu") == "83" + S, tun[:500])
        pg.goto(B + "/"); pg.wait_for_timeout(1500)
        mail("Петров <petrov@firma.ru>", f"Чужая {S} вторая", f"Заявка {N}:\nСетка сварная 100х100 - 2 шт"); check()
        pg.goto(B + "/#/foreign"); pg.wait_for_timeout(2500)
        t = pg.inner_text("#main")
        ok("UI «🤝 Чужие заявки»: карточка «✉ Из почты — ждут выдачи» с текстом письма", "Из почты — ждут выдачи" in t and "Сетка сварная 100х100 - 2 шт" in t, t[:600])
        pg.click("[data-fgmo]"); pg.wait_for_timeout(2500)
        ok("UI: «➜ В выдачу» — строки в поле выдачи, предпросмотр «по названию», ничего не списано", "Сетка сварная" in pg.input_value("#fgt") and "по названию" in pg.inner_text("#fgp")
           and one("request_items", IT[3]["id"])["qty_issued"] == 0, pg.inner_text("#fgp")[:300])
        pg.click("#fgok"); pg.wait_for_timeout(3000)
        ok("UI: «Записать выдачу» — списано 2 шт, письмо из почты «сделано»", one("request_items", IT[3]["id"])["qty_issued"] == 2 and not any(S in (x.get("subject") or "") and "вторая" in x["subject"] for x in api("GET", "/api/vs/foreign/mail", None, KL).get("items", [])))
        # 🔔: новое письмо, пока программа открыта → всплывающее окно с кнопкой и цифра на колокольчике
        pg.goto(B + "/#/home"); pg.wait_for_timeout(2500); pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500)
        mail("ivanov@firma.ru", f"Заявка {S} 🔔", f"Заявка № 76{S}\n№ | Наименование в 1С | Ед. изм. | Кол-во\n1 | Цемент М500 | меш | 10")
        check()
        for _ in range(10):
            api("POST", "/api/vs/inbox/next", {}, KL)
            if any(x["status"] == "ready" and "🔔" in x["note"] for x in mine()): break
            time.sleep(1)
        pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500)
        ts = pg.inner_text("#toast")
        ok("UI 🔔: всплывающее окно «✉ Заявка по почте … ждёт подтверждения» с кнопкой «Открыть папку»", "Заявка по почте" in ts and "Открыть папку" in ts, ts)
        ok("UI 🔔: цифра на колокольчике", pg.is_visible("#ntfn"), "")
        pg.click("#ntfb"); pg.wait_for_timeout(800)
        mt = pg.inner_text("#modal")
        ok("UI 🔔: в списке уведомлений — письмо, от кого и тема; ⚠ чужой — с пометкой", "✉ Заявка по почте" in mt and "ivanov@firma.ru" in mt and "чужой отправитель" in mt, mt[:500])
        # поиск в «Заявках»: общее поле — материал по обоим наименованиям (проектное и в 1С)
        NS = "96" + S
        api("POST", "/api/vs/request/create", {"number": NS, "object": "ОП Марина", "recipient": "Сидоров " + S, "handed": True,
            "items": [{"material": "Арматура ф12 пр" + S, "project_name": "Арматура ф12 пр" + S, "name1c": "Стержень А500С d12 скл" + S, "qty_ordered": "1,5", "unit": "т"}]}, KL)
        pg.evaluate("closeModal()"); pg.goto(B + "/#/requests"); pg.wait_for_timeout(2500)
        lbl = pg.inner_text("#main")
        ok("UI «Заявки»: поле «№ заявки, материал, объект или получатель»", "№ заявки, материал, объект или получатель" in lbl, lbl[:300])
        pg.fill("#rqq", "стержень скл" + S); pg.click("#rqb"); pg.wait_for_timeout(2500); t1 = pg.inner_text("#rql") if pg.query_selector("#rql") else ""
        ok("Поиск в общем поле по наименованию в 1С → заявка найдена, позиция видна с «(1С: …)»", NS in t1 and "1С: Стержень А500С d12 скл" + S in t1, t1[:400])
        pg.fill("#rqq", "арматура пр" + S); pg.click("#rqb"); pg.wait_for_timeout(2500); t2 = pg.inner_text("#rql")
        ok("Поиск в общем поле по проектному наименованию → найдена", NS in t2 and "Арматура ф12 пр" + S in t2, t2[:400])
        pg.fill("#rqq", NS); pg.click("#rqb"); pg.wait_for_timeout(2500); t3 = pg.inner_text("#rql")
        ok("По номеру заявки — как раньше", NS in t3, t3[:300])
        pg.fill("#rqq", "Сидоров " + S); pg.click("#rqb"); pg.wait_for_timeout(2500); t4 = pg.inner_text("#rql")
        ok("По тому, кто заявил — как раньше", NS in t4, t4[:300])
        pg.fill("#rqq", ""); pg.fill("#rqm", "стержень скл" + S); pg.click("#rqb"); pg.wait_for_timeout(2500); t5 = pg.inner_text("#rql")
        ok("Поле «Материал» по наименованию в 1С — найдено, позиция с «(1С: …)»", NS in t5 and "1С:" in t5, t5[:300])
        pg.fill("#rqm", "")
        ok("UI: без ошибок JavaScript", not errs, errs)
        br.close()
api("POST", "/api/vs/mail/forget", {}, ADM)   # не оставлять пароль тестового ящика следующим тестам
srv.shutdown()
print("\nИТОГ 1.9.95: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
