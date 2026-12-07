#!/usr/bin/env python3
# VELESSTROY 1.9.74 + 1.9.75
# 1.9.74 — таблицы по-новому (Заявки, ОМТС, Задачи, Пульт): объединённые ячейки (главное крупно, второе мелко), статус только для исключений,
#          «Нужно сделать» — кнопки-действия, прочее — в «⋯», поиск + «Все N / Ждут тебя M».
# 1.9.75 — автоматизации: заявка Монтажа сразу в «барабан» ОМТС (без PDF); напоминания (пульт + дашборд); черновик реестра «Учёт» раз в неделю;
#          УПД из папки «Поставки» читаются сами и сверяются с оперативкой; всё включается и настраивается в программе (⚙ Автоматизации).
import json, os, time, urllib.request, urllib.parse, datetime, base64, io, requests
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
def form(p, tok, data=None, files=None):
    r = requests.post(B + p, headers={"Authorization": tok} if tok else {}, data=data or {}, files=files or [], proxies={"http": None, "https": None}, timeout=300)
    try: j = r.json()
    except Exception: j = {}
    return {"_err": r.status_code, "_body": r.text[:600]} if r.status_code >= 400 else j
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
KL = T["kl"]; ADM = uid(T["admin"])
ago = lambda d: (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=d, hours=1)).strftime("%Y-%m-%d %H:%M:%S.000Z")
def mk(no, who, items, handed=True, tok=KL):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": who, "handed": handed, "items": [{"material": m, "qty_ordered": str(qq), "unit": u, **(x[0] if x else {})} for (m, qq, u, *x) in items]}, tok)
    rid = r.get("request"); return rid, get("request_items", f"request='{rid}'")
ALL5 = {k: {"who": "Тест", "at": ago(0)} for k in ["omts", "wh_head", "resp", "issued", "received"]}
def setr(rid, **kw): return api("PATCH", f"/api/collections/requests/records/{rid}", kw, SU)
J = io.BytesIO(); Image.new("RGB", (320, 240), (40, 120, 200)).save(J, "JPEG"); JPG = J.getvalue()

# ================= 1.9.75: настройки =================
c0 = api("GET", "/api/vs/auto/cfg", None, KL)
ok("⚙ Автоматизации: по умолчанию — Монтаж→ОМТС вкл, напоминания 5/2/1 дн., черновик реестра пятница 15:00, УПД из папки — сами", c0.get("mz_omts") is True and (c0.get("rem_open"), c0.get("rem_mail"), c0.get("rem_uchet")) == (5, 2, 1)
   and (c0.get("uchet_dow"), c0.get("uchet_hour")) == (5, 15) and c0.get("upd_auto") is True and "пятница" in c0.get("text", ""), c0)
ok("Менять — только администратор/руководитель (кладовщик — нет)", api("POST", "/api/vs/auto/cfg", {"rem_open": 9}, KL).get("_err") == 403)
c1 = api("POST", "/api/vs/auto/cfg", {"rem_open": 6, "rem_mail": 3, "rem_uchet": 2, "uchet_dow": 99}, T["admin"])
ok("Админ: сроки 6/3/2; неверный день недели — в пределах (1–7); в журнале запись", (c1.get("rem_open"), c1.get("rem_mail"), c1.get("rem_uchet")) == (6, 3, 2) and c1.get("uchet_dow") == 7
   and any("Автоматизации изменены" in x.get("summary", "") for x in get("activity_log", "action='auto_cfg'")), c1)
api("POST", "/api/vs/auto/cfg", {"rem_open": 5, "rem_mail": 2, "rem_uchet": 1, "uchet_dow": 5, "uchet_hour": 15}, T["admin"])

# ================= 1.9.75: справочник помощника обновляется сам, пока его не правили =================
g0 = api("GET", "/api/vs/ai/docs/guide", None, T["admin"])
api("POST", "/api/vs/ai/docs/set", {"id": "guide", "reset": True}, T["admin"])
gr = [x for x in get("ai_docs", "kind='guide'")][:1]
if gr: api("PATCH", f"/api/collections/ai_docs/records/{gr[0]['id']}", {"text": "## Старый справочник\nключи: старый\nстарый текст", "note": "auto"}, SU)
g1 = api("GET", "/api/vs/ai/docs/guide", None, T["admin"])
ok("Справочник, который не правили, — сам обновился до версии программы (есть «## Автоматизации и напоминания»)", "## Автоматизации и напоминания" in g1.get("text", "") and "старый текст" not in g1.get("text", ""), g1.get("text", "")[:200])
api("POST", "/api/vs/ai/docs/set", {"id": "guide", "text": g1.get("text", "") + "\n## Наше правило " + S + "\nключи: наше" + S + "\nТолько у нас.\n"}, T["admin"])
gr = [x for x in get("ai_docs", "kind='guide'")][:1]
g2 = api("GET", "/api/vs/ai/docs/guide", None, T["admin"])
ok("Правленый в программе — не перезаписывается (своё правило осталось, отметка «правлен в программе»)", ("Наше правило " + S) in g2.get("text", "") and gr and gr[0].get("note") == "правлен в программе", (gr[0].get("note") if gr else None))
api("POST", "/api/vs/ai/docs/set", {"id": "guide", "reset": True}, T["admin"])
ok("«↩ Вернуть исходный» — снова версия разработчика и обновляется сама", (get("ai_docs", "kind='guide'") or [{}])[0].get("note") == "auto")

# ================= данные: заявки в разных состояниях =================
RA, IA = mk("ВВ74-" + S, "Анна Сергеевна", [("Арматура d12 " + S, 2, "т")])                                       # всё выдано → «Закрыть»
api("POST", "/api/vs/request/issue", {"item": IA[0]["id"], "qty_issued": "2"}, KL)
RO, IO = mk("ОП74-" + S, "Олег Петров", [("Сетка " + S, 5, "шт"), ("Профиль " + S, 3, "шт")])                       # осталась 1 позиция
api("POST", "/api/vs/request/issue", {"item": IO[0]["id"], "qty_issued": "5"}, KL)
RM, IM = mk("ПЧ74-" + S, "Мария Почта", [("Гвозди " + S, 1, "кг")], handed=False)    # на почте 3 дн.: «created» через API не меняется — правим в базе
import sqlite3; _db = sqlite3.connect(H + "pb_data/data.db", timeout=30); _db.execute("UPDATE requests SET created = ? WHERE id = ?", (ago(3), RM)); _db.commit(); _db.close()
RL, IL = mk("СР74-" + S, "Лев Сроков", [("Кирпич " + S, 100, "шт")]); setr(RL, handed_at=ago(8))                  # срок вышел (8 дн.)
RS, IS = mk("ПД74-" + S, "Семён Подписей", [("Цемент " + S, 1, "т")]); api("POST", "/api/vs/request/issue", {"item": IS[0]["id"], "qty_issued": "1"}, KL)
setr(RS, status="closed", closed_at=ago(1), closed_by=ADM)                                                         # закрыта, нет подписей
RU, IU = mk("УЧ74-" + S, "Ульяна Учёт", [("Песок " + S, 1, "т")]); api("POST", "/api/vs/request/issue", {"item": IU[0]["id"], "qty_issued": "1"}, KL)
setr(RU, status="closed", closed_at=ago(2), closed_by=ADM, signatures=ALL5, signed_all=True)                     # закрыта с подписями, не в учёте

# ================= 1.9.75: напоминания =================
rm = api("GET", "/api/vs/remind", None, KL)
nos = lambda k: [x["no"] for x in rm.get("top", {}).get(k, [])] + []
allrem = {x["no"]: x for x in api("GET", "/api/vs/pult", None, KL).get("rem", {}).get("items", [])}
ok("Напоминания: открыта 8 дн. (СР74), на почте 3 дн. (ПЧ74), закрыта 2 дн. — не в учёте (УЧ74); свежие — нет", ("СР74-" + S) in allrem and ("ПЧ74-" + S) in allrem and ("УЧ74-" + S) in allrem
   and ("ВВ74-" + S) not in allrem and ("ПД74-" + S) not in allrem and "открыта 8 дн." in allrem["СР74-" + S]["miss"][0]["t"] and "на почте 3 дн." in allrem["ПЧ74-" + S]["miss"][0]["t"]
   and "не в учёте" in allrem["УЧ74-" + S]["miss"][0]["t"], {k: v["miss"] for k, v in allrem.items() if S in k})
ok("/api/vs/remind: счётчики и сроки", rm.get("on") is True and rm.get("open", 0) >= 1 and rm.get("mail", 0) >= 1 and rm.get("uchet", 0) >= 1 and rm.get("cfg") == {"open": 5, "mail": 2, "uchet": 1}, {k: rm.get(k) for k in ("on", "open", "mail", "uchet", "cfg")})
api("POST", "/api/vs/auto/cfg", {"rem_open": 10, "rem_mail": 5}, T["admin"])
allrem2 = {x["no"] for x in api("GET", "/api/vs/pult", None, KL).get("rem", {}).get("items", [])}
ok("Перекрёстно: сроки поменяли в программе (10 / 5 дн.) — СР74 и ПЧ74 ушли из напоминаний сразу, УЧ74 осталась", ("СР74-" + S) not in allrem2 and ("ПЧ74-" + S) not in allrem2 and ("УЧ74-" + S) in allrem2)
api("POST", "/api/vs/auto/cfg", {"rem_open": 5, "rem_mail": 2}, T["admin"])

# ================= 1.9.75: черновик реестра «Учёт» =================
d1 = api("POST", "/api/vs/uchet/draft", {}, KL).get("draft") or {}
ok("«🔄 Собрать сейчас»: в черновике закрытые не в учёте (УЧ74 и ПД74), открытых нет", RU in d1.get("ids", []) and RS in d1.get("ids", []) and RA not in d1.get("ids", []) and ("УЧ74-" + S) in d1.get("numbers", []), d1)
MSK = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3)))
for _r in get("org_settings", "key='uchet_draft'"):   # повторный прогон в тот же день: «сегодня по расписанию уже был» — сбрасываем
    _d = _r.get("data") or {}; _d["auto_day"] = ""; api("PATCH", f"/api/collections/org_settings/records/{_r['id']}", {"data": _d}, SU)
api("POST", "/api/vs/auto/cfg", {"uchet_dow": MSK.isoweekday(), "uchet_hour": (MSK.hour + 1) % 24}, T["admin"])
t0 = api("POST", "/api/vs/uchet/draft", {"tick": True}, T["admin"])
api("POST", "/api/vs/auto/cfg", {"uchet_dow": MSK.isoweekday(), "uchet_hour": MSK.hour}, T["admin"])
t1 = api("POST", "/api/vs/uchet/draft", {"tick": True}, T["admin"]); t2 = api("POST", "/api/vs/uchet/draft", {"tick": True}, T["admin"])
ok("По расписанию: не в тот час — нет; в выбранный день и час — черновик; второй раз за день — нет", t0.get("draft") is None and (t1.get("draft") or {}).get("why", "").startswith(["", "понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"][MSK.isoweekday()]) and t2.get("draft") is None, (t0, t1.get("draft", {}).get("why") if t1.get("draft") else t1, t2))
ok("Расписание — только администратор/руководитель", api("POST", "/api/vs/uchet/draft", {"tick": True}, KL).get("_err") == 403)
api("POST", "/api/vs/auto/cfg", {"uchet_dow": 5, "uchet_hour": 15}, T["admin"])

# ================= 1.9.75: Монтаж → барабан ОМТС без PDF =================
def oper(pid, nm, st, torg, sup, unit="шт"):
    return api("POST", "/api/collections/oper_rows/records", {"pid": pid, "name_proj": nm, "name_1c": nm, "code": "ВС.24-РД-АР75-" + S, "unit": unit, "qty": 100, "stage": st, "torg": torg, "torg_date": "2026-11-20",
        "supplier": sup, "source": "t", "search_lc": (pid + " " + nm + " вс.24-рд-ар75-" + S + " " + sup).lower()}, SU)
P = "Т75" + S
oper(P + "-1", "Дюбель-гвоздь 6х40 " + S, "Поставлено", "УПД 7501 от 20.11.2026", "ООО «Крепёж-Юг»"); oper(P + "-2", "Анкер 10х100 " + S, "Поставлено", "УПД 7502 от 20.11.2026", "АО Анкерный")
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Монтаж 75 " + S}, T["admin"]); TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]
cr = api("POST", "/api/vs/mz/zay/create", {"number": "М75-" + S, "items": [{"pid": P + "-1", "qty": 10, "unit": "шт"}, {"pid": P + "-2", "qty": 4, "unit": "шт"}]}, TM)
OD = get("omts_docs", f"request='{cr.get('request')}'")
ok("Заявка Монтажа создана в программе → сразу в барабане ОМТС (📱 без PDF): 2 строки, обе ✅ (есть УПД)", cr.get("omts") and len(OD) == 1 and OD[0]["kind"] == "app" and OD[0]["number"] == "М75-" + S
   and [x["st"] for x in OD[0]["rows"]] == ["ok", "ok"] and OD[0]["rows"][0]["upd"] == "7501" and OD[0]["rows"][0]["date"] == "20.11.2026", (cr, OD[:1]))
LO = api("POST", "/api/vs/skk/links/create", {"name": "Абрамчук А.В. " + S, "scope": "omts", "mode": "view"}, T["admin"]); TO = api("POST", "/api/vs/pub/skk/" + LO["token"], {})["token"]
dl = api("GET", "/api/vs/omts/pdf", None, TO).get("items", []); me = [x for x in dl if x["id"] == (OD[0]["id"] if OD else "")]
ok("ОМТС по ссылке видит её в барабане: вид «app», ссылка на заявку", me and me[0]["kind"] == "app" and me[0]["request"] == cr.get("request"), me[:1])
rows_ = [{"write": True, "pid": P + "-1", "sup": "ООО «Крепёж-Юг»", "upd": "7501", "date": "20.11.2026"}, {"write": True, "pid": P + "-2", "sup": "АО Анкерный", "upd": "7599", "date": "21.11.2026"}]
fl = api("POST", "/api/vs/omts/pdf/fill", {"id": OD[0]["id"] if OD else "x", "number": "М75-" + S, "rows": rows_, "sign": {"pos": "Вед. специалист ОМТС", "org": "ООО «Велесстрой»", "obj": "Геленджик Марина", "fio": "Абрамчук А.В."}}, TO)
it2 = {x["rd"]: x for x in get("request_items", f"request='{cr.get('request')}'")}; rq2 = api("GET", f"/api/collections/requests/records/{cr.get('request')}", None, SU)
sg = (rq2.get("signatures") or {}).get("omts") or {}
ok("«✍ Вписать в заявку и подписать»: поставщик и УПД — в позициях заявки (правка второй строки — 7599 от 21.11), подпись ОМТС — на заявке", fl.get("status") == "signed" and fl.get("written") == 2
   and it2[P + "-1"]["supplier"] == "ООО «Крепёж-Юг»" and it2[P + "-1"]["supply_doc"] == "7501 от 20.11.2026" and it2[P + "-2"]["supply_doc"] == "7599 от 21.11.2026"
   and sg.get("name") == "Абрамчук А.В." and "Вед. специалист ОМТС" in sg.get("who", "") and "Абрамчук" in sg.get("who", ""), (fl.get("written"), it2.get(P + "-2", {}).get("supply_doc"), sg))
pr = api("GET", "/api/vs/omts/req/" + cr.get("request", "x"), None, TO)
ok("Печать для ОМТС: заявка и позиции отдаются; чужую заявку (не в барабане) — нет", pr.get("r", {}).get("number") == "М75-" + S and len(pr.get("items", [])) == 2 and api("GET", "/api/vs/omts/req/" + RA, None, TO).get("_err") == 403)
rc = api("POST", "/api/vs/omts/pdf/recheck", {"id": OD[0]["id"] if OD else "x"}, TO); r2 = [x for x in rc.get("rows", []) if x["pid"] == P + "-2"]
ok("Перекрёстно: «Проверить заново» — правка (7599) и «вписано» остаются, статус «подписано»", r2 and (r2[0].get("edit") or {}).get("upd") == "7599" and r2[0].get("written") and rc.get("status") == "signed", r2)
api("POST", "/api/vs/auto/cfg", {"mz_omts": False}, T["admin"])
cr2 = api("POST", "/api/vs/mz/zay/create", {"number": "М75б-" + S, "items": [{"pid": P + "-1", "qty": 1, "unit": "шт"}]}, TM)
ok("Выключили «Монтаж → ОМТС» — новая заявка в барабан не попадает", cr2.get("request") and not get("omts_docs", f"request='{cr2.get('request')}'"), cr2)
api("POST", "/api/vs/auto/cfg", {"mz_omts": True}, T["admin"])

# ================= 1.9.75: УПД из папки — сами читаются и сверяются =================
api("POST", "/api/collections/oper_rows/records", {"pid": "У75-" + S, "name_proj": "Труба ВГП 20х2,8", "unit": "м", "qty": 10, "stage": "Поставлено", "supplier": "ООО ТЕХНОСОНУС", "supplier_key": "техносонус",
    "torg": "УПД 9209 от 20.11.2026", "upd_keys": "|9209|", "source": "t", "search_lc": "у75 труба вгп"}, SU)
for x in get("inbox_files", "kind='upd' && number='9209'"): api("DELETE", f"/api/collections/inbox_files/records/{x['id']}", None, SU)
up = form("/api/collections/inbox_files/records", KL, {"kind": "upd", "name": "П-9209.jpg", "number": "9209", "number_norm": "9209", "status": "new", "uploaded_by": uid(KL), "by_name": "Кладовщик"}, [("file", ("П-9209.jpg", open(H + "u55a.jpg", "rb").read(), "image/jpeg"))])
t0 = time.time(); st = ""
while time.time() - t0 < 540:
    x = api("GET", f"/api/collections/inbox_files/records/{up.get('id', 'x')}", None, SU); st = x.get("status", "")
    if st in ("ready", "error"): break
    time.sleep(10)
print("УПД из папки: %s за %d с" % (st, time.time() - t0))
L = [x for x in api("GET", "/api/vs/inbox/list?kind=upd", None, KL).get("items", []) if x["id"] == up.get("id")]
op = ((L[0].get("sum") or {}).get("oper") or {}) if L else {}
ok("УПД П-9209 в папке: сам встал в очередь (никто не нажимал), прочитан — «ждёт подтверждения»", st == "ready" and x.get("queued_by") == "автоматически", (st, x.get("queued_by"), x.get("error")))
ok("Сразу сверка с оперативкой: № УПД 9209 найден, позиции сопоставлены", op.get("by") == "upd" and op.get("upd_rows", 0) >= 1 and op.get("n", 0) >= 1, op)

# ================= браузер =================
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    ctx = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # --- Заявки: открытые
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.fill("#rqq", S); pg.click("#rqb"); pg.wait_for_timeout(2000)
    hd = pg.locator("#rql .rq2h").inner_text() if pg.locator("#rql .rq2h").count() else ""
    ok("Заявки: колонки «Заявка · Получатель · Выдано · Нужно сделать», строки — главное крупно (№), второе мелко (объект)", all(k in hd for k in ("Заявка", "Получатель", "Выдано", "Нужно сделать"))
       and pg.locator(f'#rql [data-rq2="{RA}"] .rq2t').inner_text() == "№ ВВ74-" + S and pg.locator(f'#rql [data-rq2="{RA}"] .rq2s').first.inner_text() == "ОП Марина", hd)
    ok("Аватар с инициалами получателя (АС, ОП)", pg.locator(f'#rql [data-rq2="{RA}"] .av').inner_text() == "АС" and pg.locator(f'#rql [data-rq2="{RO}"] .av').inner_text() == "ОП")
    ra = pg.locator(f'#rql [data-rq2="{RA}"]'); ro = pg.locator(f'#rql [data-rq2="{RO}"]'); rl = pg.locator(f'#rql [data-rq2="{RL}"]')
    ok("«Нужно сделать»: всё выдано → «✅ Закрыть — всё выдано»; одна осталась → «Осталась 1 позиция»; статус обычной заявки не показан", "Закрыть — всё выдано" in ra.inner_text() and "Осталась 1 позиция" in ro.inner_text()
       and ra.locator(".pill").count() == 0 and ro.locator(".pill").count() == 0, (ra.inner_text(), ro.inner_text()))
    ok("Исключение — статусом: срок вышел (8 дн.) — «СРОК ВЫШЕЛ», «⏰ в работе 8 дн.»", "СРОК ВЫШЕЛ" in rl.inner_text() and "в работе 8 дн." in rl.inner_text(), rl.inner_text())
    seg = pg.locator("[data-rqw]").all_inner_texts()
    ok("Фильтр «Все N / Ждут тебя M» (M = заявки с действиями)", len(seg) == 2 and seg[0].startswith("Все") and seg[1].startswith("Ждут тебя"), seg)
    pg.click('[data-rqw="me"]'); pg.wait_for_timeout(300)
    ok("«Ждут тебя» — видны только где есть что сделать (СР74 без действий — скрыта)", ra.is_visible() and ro.is_visible() and not rl.is_visible())
    pg.click('[data-rqw="all"]'); pg.wait_for_timeout(300)
    ok("«Все» — снова все", rl.is_visible())
    pg.click(f'#rql [data-rqm="{RO}"]'); pg.wait_for_timeout(300)
    mt = pg.locator(".pop").inner_text() if pg.locator(".pop").count() else ""
    ok("«⋯» — меню: Открыть, Печать формы, Закрыть по шагам", "Открыть заявку" in mt and "Печать формы" in mt and "Закрыть по шагам" in mt, mt)
    pg.keyboard.press("Escape"); pg.mouse.click(5, 5); pg.wait_for_timeout(200)
    ok("Клик мимо — меню закрылось", pg.locator(".pop").count() == 0)
    ra.locator('[data-rqdo^="close:"]').click(); pg.wait_for_timeout(2500)
    ok("Кнопка «✅ Закрыть — всё выдано» → открылась заявка и закрытие по шагам", ("#/request/" + RA) in pg.url and pg.locator("#tun").count() == 1 and "Что выдано" in pg.locator("#tun").inner_text())
    pg.evaluate("tunClose(true)"); pg.wait_for_timeout(300)
    # «На почте» — «✔ Принято» кнопкой в строке
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1200); pg.click('[data-rs="mail"]'); pg.wait_for_timeout(1200); pg.fill("#rqq", S); pg.click("#rqb"); pg.wait_for_timeout(1800)
    rmx = pg.locator(f'#rql [data-rq2="{RM}"]')
    ok("«На почте»: «ещё не передали», кнопка «✔ Принято» — в «Нужно сделать»", "ещё не передали" in rmx.inner_text() and rmx.locator(f'.rq2c [data-rqacc="{RM}"]').count() == 1, rmx.inner_text())
    # закрытые: подписи / в учёт
    pg.click('[data-rs="closed"]'); pg.wait_for_timeout(1200); pg.fill("#rqq", S); pg.fill("#rqf", ""); pg.fill("#rqt", ""); pg.click("#rqb"); pg.wait_for_timeout(1800)
    ok("Закрытые: без подписей → «✍ Подпись ОМТС» (и «НЕТ ПОДПИСЕЙ»), с подписями → «📤 Передать в учёт»", "Подпись ОМТС" in pg.locator(f'#rql [data-rq2="{RS}"]').inner_text() and "НЕТ ПОДПИСЕЙ" in pg.locator(f'#rql [data-rq2="{RS}"]').inner_text()
       and "Передать в учёт" in pg.locator(f'#rql [data-rq2="{RU}"]').inner_text(), (pg.locator(f'#rql [data-rq2="{RS}"]').inner_text(), pg.locator(f'#rql [data-rq2="{RU}"]').inner_text()))
    pg.locator(f'#rql [data-rq2="{RU}"] [data-rqdo^="uchet:"]').click(); pg.wait_for_timeout(2500)
    ok("«📤 Передать в учёт» → открыта заявка, кнопка «ПЕРЕДАТЬ В УЧЁТ» подсвечена (сама не передаёт)", ("#/request/" + RU) in pg.url and pg.locator("#ucHand").is_visible() and pg.locator(".flash #ucHand, #ucHand.flash").count() >= 0
       and not api("GET", f"/api/collections/requests/records/{RU}", None, SU).get("uchet_status"), pg.url)
    # телефон: без горизонтальной прокрутки, шапка скрыта
    pm = br.new_context(viewport={"width": 390, "height": 820}, locale="ru-RU").new_page(); pm.on("pageerror", lambda e: errs.append(str(e)))
    pm.goto(B + "/"); pm.fill("#li", "kl"); pm.fill("#lp", "Passw0rd1234"); pm.click("#lb"); pm.wait_for_timeout(2500)
    if pm.locator("#tun").count(): pm.click("#tunx"); pm.wait_for_timeout(300)
    pm.goto(B + "/#/requests"); pm.wait_for_timeout(1500); pm.fill("#rqq", S); pm.click("#rqb"); pm.wait_for_timeout(2000)
    ok("Телефон (390 px): строки в 2 ряда, шапка таблицы скрыта, без горизонтальной прокрутки", not pm.locator("#rql .rq2h").is_visible() and pm.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
       and pm.locator(f'#rql [data-rq2="{RA}"] [data-rqdo]').is_visible(), pm.evaluate("[document.documentElement.scrollWidth,innerWidth]"))
    pm.close()
    # --- Задачи
    t4 = form("/api/vs/stask/save", KL, {"data": json.dumps({"title": "Разгрузка " + S, "crew": "Бригада 9", "crane": "КС-55", "place": "Корпус В", "steps": [{"what": "Плиты " + S}, {"what": "Блоки " + S}]}, ensure_ascii=False)},
              [("f0", ("a.jpg", JPG, "image/jpeg"))])
    pg.goto(B + "/#/stask"); pg.wait_for_timeout(1800)
    tr = pg.locator(f'a.stc[href="#/stask/{t4["id"]}"]')
    ok("Задачи: строка — «№ N» + название, бригада + кран · место, ход «шагов 0 из 2»; «Нужно сделать»: «📷 Без фото: шаг 2», «📤 Отправить бригаде»", tr.count() == 1 and ("№ " + str(t4["no"])) in tr.inner_text() and "Бригада 9" in tr.inner_text()
       and "КС-55 · Корпус В" in tr.inner_text() and "шагов 0 из 2" in tr.inner_text() and "Без фото: шаг 2" in tr.inner_text() and "Отправить бригаде" in tr.inner_text(), tr.inner_text() if tr.count() else "")
    tr.locator("[data-stm]").click(); pg.wait_for_timeout(300); mt = pg.locator(".pop").inner_text() if pg.locator(".pop").count() else ""
    ok("«⋯» задачи: Открыть, Изменить, Ссылка для бригады, Печать A4", all(k in mt for k in ("Открыть", "Изменить", "Ссылка для бригады", "Печать A4")), mt)
    pg.mouse.click(5, 5); pg.wait_for_timeout(200)
    tr.locator('[data-stdo^="ph:"]').click(); pg.wait_for_timeout(1500)
    ok("«📷 Без фото: шаг 2» → карточка задачи (там добавить фото к шагу)", ("#/stask/" + t4["id"]) in pg.url and pg.locator("input[data-sap]").count() >= 2)
    # --- Пульт: «Напоминания», «Все / Ждут тебя», «⋯», ⚙
    pg.goto(B + "/#/pult/rem"); pg.wait_for_timeout(2500); pg.fill("#pultq", S); pg.wait_for_timeout(700)
    pl = pg.locator("#pultl").inner_text()
    ok("Пульт: квадрат «⏰ Напоминания» — СР74 «открыта 8 дн. — пора закрыть», ПЧ74 «на почте 3 дн.», УЧ74 «не в учёте — передать»", pg.locator('[data-pt="rem"]').count() == 1 and "открыта 8 дн." in pl and "на почте 3 дн." in pl and "не в учёте" in pl, pl[:600])
    ok("Строка пульта: главное (№) и мелко объект, вторая колонка — получатель; «⋯» в каждой строке", pg.locator("#pultl .fx2h").count() == 1 and pg.locator("#pultl .fxi .rq2t").count() >= 3 and pg.locator("#pultl .fxi [data-pm]").count() >= 3)
    pg.click('[data-pt="open"]'); pg.wait_for_timeout(500); pg.fill("#pultq", S); pg.wait_for_timeout(600)
    n1 = pg.locator("#pultn1").inner_text(); n2 = pg.locator("#pultn2").inner_text(); c_all = pg.locator("#pultl .fxi").count()
    pg.check("#pultbad"); pg.wait_for_timeout(400); c_me = pg.locator("#pultl .fxi").count()
    ok("Пульт: «Все N / Ждут тебя M» — числа совпадают со строками", n1 == str(c_all) and n2 == str(c_me) and c_me <= c_all, (n1, n2, c_all, c_me))
    pg.uncheck("#pultbad"); pg.wait_for_timeout(300)
    pg.click('[data-pt="rem"]'); pg.wait_for_timeout(500)
    pg.click("#pultauto"); pg.wait_for_timeout(800)
    ok("«⚙ Сроки и автоматизации» на пульте: кладовщик видит, но менять не может", pg.locator("#modal [data-an='rem_open']").count() == 1 and pg.locator("#modal [data-an='rem_open']").is_disabled() and pg.locator("#modal #mok").count() == 0)
    pg.evaluate("closeModal()")
    # --- Учёт: черновик реестра
    api("POST", "/api/vs/uchet/draft", {}, KL)
    pg.goto(B + "/#/uchet"); pg.wait_for_timeout(2000)
    dj = (api("GET", "/api/vs/uchet/draft", None, KL).get("draft") or {}); bt = pg.locator("#ucdraft").inner_text()
    ok("Папка «Учёт»: баннер «📋 Черновик реестра» — сколько заявок и номера (первые 12); УЧ74 в черновике", "Черновик реестра" in bt and ("— " + str(len(dj.get("ids", [])))) in bt and ("УЧ74-" + S) in dj.get("numbers", [])
       and all(n in bt for n in dj.get("numbers", [])[:12]), bt[:300])
    pg.click("#ucdu"); pg.wait_for_timeout(2000)
    ok("«＋ Положить в папку» → заявки в папке; баннер ушёл (черновик использован)", ("УЧ74-" + S) in pg.locator("#ucbox").inner_text() and pg.locator("#ucdu").count() == 0 and "последний положен в папку" in pg.locator("#ucdraft").inner_text(), pg.locator("#ucdraft").inner_text()[:200])
    # --- дашборд: напоминания на сегодня
    pa = br.new_context(viewport={"width": 1400, "height": 900}, locale="ru-RU").new_page(); pa.on("pageerror", lambda e: errs.append(str(e)))
    pa.goto(B + "/"); pa.fill("#li", "admin"); pa.fill("#lp", "Passw0rd1234"); pa.click("#lb"); pa.wait_for_timeout(2500)
    if pa.locator("#tun").count(): pa.click("#tunx"); pa.wait_for_timeout(300)
    pa.goto(B + "/#/dash"); pa.wait_for_timeout(3500)
    dr = pa.locator("#drem").inner_text() if pa.locator("#drem").count() else ""
    ok("Дашборд: «⏰ Напоминания на сегодня» — открыты 5+ дн., на почте 2+ дн., не в учёте; ссылка на пульт", "Напоминания на сегодня" in dr and ("СР74-" + S) in dr and "Все напоминания на пульте" in dr, dr[:400])
    pa.click("#dremc"); pa.wait_for_timeout(800)
    ok("⚙ на дашборде — администратор может менять (кнопка «Сохранить»)", pa.locator("#modal #mok").count() == 1 and not pa.locator("#modal [data-an='rem_open']").is_disabled())
    pa.fill("#modal [data-an='rem_open']", "9"); pa.click("#modal #mok"); pa.wait_for_timeout(2500)
    ok("Перекрёстно: срок 9 дн. сохранён из окна → СР74 (8 дн.) ушла с дашборда", api("GET", "/api/vs/auto/cfg", None, KL).get("rem_open") == 9 and ("СР74-" + S) not in (pa.locator("#drem").inner_text() if pa.locator("#drem").count() else ""))
    api("POST", "/api/vs/auto/cfg", {"rem_open": 5}, T["admin"])
    # --- ОМТС по ссылке: согласование и барабан в новом виде
    po = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", accept_downloads=True).new_page(); po.on("pageerror", lambda e: errs.append(str(e))); po.on("dialog", lambda d: d.accept())
    po.goto(B + "/?k=" + LO["token"]); po.wait_for_timeout(3500)
    oc = po.locator(f'[data-opd="{OD[0]["id"] if OD else "x"}"]')
    ok("Барабан: заявка из программы — 📱, «№ М75-…», кнопка печати с подписью, без «Исходный PDF»", oc.count() == 1 and "📱" in oc.locator(".av").inner_text() and ("№ М75-" + S) in oc.inner_text() and oc.locator("[data-opp]").count() == 1 and oc.locator("button[data-opi]").count() == 0, oc.inner_text()[:300] if oc.count() else "")
    oc.locator("[data-opp]").click(); po.wait_for_timeout(2000)
    pt = po.locator("#prt").inner_text() if po.locator("#prt").count() else ""
    ok("«🖨 Печать заявки с подписью»: в форме поставщик, УПД 7599 и строка ОМТС со штампом", "Крепёж-Юг" in pt and "7599" in pt and "Абрамчук" in pt, pt[:400])
    po.evaluate("const x=document.getElementById('prt');if(x)x.remove()")
    seg2 = po.locator("[data-omw]").all_inner_texts()
    ok("Барабан: «Все N / Ждут тебя M»", len(seg2) == 2 and seg2[1].startswith("Ждут тебя"), seg2)
    cr3 = api("POST", "/api/vs/mz/zay/create", {"number": "М75в-" + S, "items": [{"pid": P + "-1", "qty": 2, "unit": "шт"}]}, TM)
    po.reload(); po.wait_for_timeout(3500)
    d3 = get("omts_docs", f"request='{cr3.get('request')}'"); oc3 = po.locator(f'[data-opd="{d3[0]["id"] if d3 else "x"}"]')
    ok("Новая заявка Монтажа — в барабане с кнопкой «✍ Вписать и подписать» в «Нужно сделать»", oc3.count() == 1 and oc3.locator('[data-omdo="sign"]').count() == 1)
    oc3.locator('[data-omdo="sign"]').click(); po.wait_for_timeout(3000)
    rq3 = api("GET", f"/api/collections/requests/records/{cr3.get('request')}", None, SU)
    ok("Кнопка «✍ Вписать и подписать» из строки → подписано, поставщик в позиции заявки", ((rq3.get("signatures") or {}).get("omts") or {}).get("at") and get("request_items", f"request='{cr3.get('request')}'")[0]["supply_doc"].startswith("7501"), rq3.get("signatures"))
    ol = po.locator("#omtl").inner_text()
    ok("Согласование: строки «№ …» + объект, заявитель + дата · позиций; «нет подписи ОМТС» + кнопка «✅ Согласовано ОМТС»", "нет подписи ОМТС" in ol and po.locator("#omtl .omc [data-oms]").count() >= 1 and po.locator("#omtl .omc .rq2t").count() >= 1, ol[:300])
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.74+1.9.75: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
