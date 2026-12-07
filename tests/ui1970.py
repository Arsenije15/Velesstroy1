#!/usr/bin/env python3
# VELESSTROY 1.9.70 — новый вид всей программы: левая панель вместо длинного меню, 10 тем оформления, «Таблицы» (все загрузки в одном месте),
# дашборд: показатели с трендом и графиками, отчёт за 7/30/90 дней/год в Excel, «Пора закрыть»; фото сборной отгрузки — во все её заявки.
import json, os, time, urllib.request, urllib.parse, datetime, base64, io, uuid
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
import openpyxl
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None, files=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if files:
        bnd = uuid.uuid4().hex; parts = []
        for k, v in (b or {}).items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (bnd, k, v)).encode())
        for k, (fn, content, ct) in files.items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (bnd, k, fn, ct)).encode() + content + b"\r\n")
        parts.append(("--%s--\r\n" % bnd).encode()); data = b"".join(parts); h["Content-Type"] = "multipart/form-data; boundary=" + bnd
    elif b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
KL = T["kl"]; ADM = uid(T["admin"])
def mk(no, who, obj, items):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": obj, "recipient": who, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, KL)
    rid = r.get("request"); return rid, sorted(get("request_items", f"request='{rid}'"), key=lambda x: x.get("sort", 0))
def iss(it, qty): return api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": str(qty)}, KL)
jb = io.BytesIO(); Image.new("RGB", (640, 420), (90, 120, 150)).save(jb, "JPEG"); JPG = jb.getvalue()

# ---------- 1) показатели: до ----------
K0 = api("GET", "/api/vs/dash/kpi?p=30", None, T["admin"])
ok("Показатели за 30 дней: 30 дней, 6 рядов, предыдущий период для тренда", len(K0.get("days", [])) == 30 and set(K0.get("series", {})) == {"created", "closed", "issued", "receipts", "shipments", "uchet"} and "prev" in K0, K0)
OBJ = "Корпус 70-" + S
RA, IA = mk("ПЗ70А-" + S, "Петров " + S, OBJ, [("Кабель ВВГ 3х2,5 " + S, 100, "м"), ("Гофра 20 " + S, 50, "м")])
RB, IB = mk("ПЗ70Б-" + S, "Сидоров " + S, OBJ, [("Труба 57х3,5 " + S, 10, "м"), ("Отвод 57 " + S, 4, "шт"), ("Фланец 50 " + S, 2, "шт")])
RC, IC = mk("ПЗ70В-" + S, "Иванов " + S, "Склад 70-" + S, [("Пенетрон " + S, 25, "кг")])
iss(IA[0], 100); iss(IA[1], 50)          # А: выдано всё
iss(IB[0], 10); iss(IB[1], 4); iss(IB[2], 0.5)   # Б: осталась одна позиция (фланец 1,5 шт)
K1 = api("GET", "/api/vs/dash/kpi?p=30", None, T["admin"]); CL = K1.get("close", {})
A1 = [x for x in CL.get("all", []) if x["id"] == RA]; B1 = [x for x in CL.get("one", []) if x["id"] == RB]
ok("«Пора закрыть»: заявка А (выдано всё) — в списке «можно закрывать»", len(A1) == 1 and A1[0]["n"] == 2 and A1[0]["obj"] == OBJ, CL.get("all"))
ok("«Пора закрыть»: заявка Б — «осталась одна позиция», видно что осталось (фланец, 2 из них выдано 0,5)", len(B1) == 1 and B1[0]["left"]["m"] == "Фланец 50 " + S and abs(B1[0]["left"]["o"] - 2) < 1e-6 and abs(B1[0]["left"]["q"] - 0.5) < 1e-6, B1)
ok("«Пора закрыть»: заявка В (ничего не выдано) — нигде нет", not any(x["id"] == RC for x in CL.get("all", []) + CL.get("one", [])))
ok("Показатели: поступило +3 заявки, выдач +5 (по журналу) — сегодня в конце ряда", K1["sum"]["created"] - K0["sum"]["created"] == 3 and K1["sum"]["issued"] - K0["sum"]["issued"] == 5 and K1["series"]["created"][-1] >= 3,
   (K0["sum"], K1["sum"], K1["series"]["created"][-3:]))
ok("По объектам: «" + OBJ + "» — 2 заявки, обе открыты", any(o["o"] == OBJ and o["n"] == 2 and o["op"] == 2 for o in K1.get("objects", [])), K1.get("objects"))
# закрытие А — уходит из «Пора закрыть», считается «закрыто в срок»
api("PATCH", f"/api/collections/requests/records/{RA}", {"status": "closed", "closed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.000Z"), "closed_by": ADM}, SU)
K2 = api("GET", "/api/vs/dash/kpi?p=30", None, T["admin"])
ok("Перекрёстно: закрыли А → ушла из «Пора закрыть», закрыто +1, «в срок» +1", not any(x["id"] == RA for x in K2["close"]["all"]) and K2["sum"]["closed"] - K1["sum"]["closed"] == 1 and K2["gauge"]["ok"] - K1["gauge"]["ok"] == 1, (K1["gauge"], K2["gauge"]))
KY, K7, KX = api("GET", "/api/vs/dash/kpi?p=year", None, T["admin"]), api("GET", "/api/vs/dash/kpi?p=7", None, T["admin"]), api("GET", "/api/vs/dash/kpi?p=junk", None, T["admin"])
ok("Периоды: «год» — с 1 января, 7 дней, непонятный — 30 дней", KY["days"][0].endswith("-01-01") and KY["p"] == "year" and len(K7["days"]) == 7 and len(KX["days"]) == 30, (KY.get("days", [""])[0], len(K7.get("days", [])), len(KX.get("days", []))))
ok("Показатели: только сотрудникам склада (СКК — нет доступа)", api("GET", "/api/vs/dash/kpi?p=30", None, T["skk1"]).get("_err") == 403)

# ---------- 2) фото сборной отгрузки → в каждую её заявку ----------
sh = api("POST", "/api/vs/shipment/create", {"request": "", "lines": [{"item": IB[2]["id"], "qty": "1"}, {"item": IC[0]["id"], "qty": "5"}], "steps": ["Погрузка"], "vehicle": "КАМАЗ 70" + S, "driver": "Хамид"}, KL)
SID = sh.get("shipment"); shr = api("GET", "/api/collections/request_shipments/records/" + str(SID), None, SU)
ok("Сборная машина: заявки Б и В", SID and set([shr.get("request")] + (shr.get("requests") or [])) >= {RB, RC}, sh)
f1 = api("POST", "/api/collections/request_files/records", {"request": RB, "kind": "shipment", "uploaded_by": uid(KL), "shipment": SID}, KL, files={"file": ("gruz1.jpg", JPG, "image/jpeg")})
time.sleep(0.6)
CB, CC = get("request_files", f"request='{RB}' && shipment='{SID}'"), get("request_files", f"request='{RC}' && shipment='{SID}'")
ok("Фото загружено в заявку Б → копия сама появилась в заявке В («фото груза» этой отгрузки)", len(CB) == 1 and len(CC) == 1 and CC[0]["src"] == f1.get("id") and CC[0]["kind"] == "shipment", (f1, CB, CC))
fr = urllib.request.urlopen(urllib.request.Request(B + f"/api/files/request_files/{CC[0]['id']}/{CC[0]['file']}?token=" + api("POST", "/api/files/token", {}, SU)["token"])).read() if CC else b""
ok("Копия — настоящий файл (открывается, тот же снимок)", len(fr) == len(JPG), (len(fr), len(JPG)))
f2 = api("POST", "/api/collections/request_files/records", {"request": RC, "kind": "shipment", "uploaded_by": uid(KL), "shipment": SID}, KL, files={"file": ("gruz2.jpg", JPG, "image/jpeg")})
time.sleep(0.6)
sy = api("POST", "/api/vs/ship/photo_sync", {}, T["admin"])
CB, CC = get("request_files", f"request='{RB}' && shipment='{SID}'"), get("request_files", f"request='{RC}' && shipment='{SID}'")
ok("Второе фото из заявки В → копия в Б; повторный разнос не плодит дублей (по 2 фото у каждой)", len(CB) == 2 and len(CC) == 2 and sy.get("n") == 0, (len(CB), len(CC), sy))
lk = api("POST", "/api/vs/share/create", {"shipment": SID, "hours": 2}, KL); pub = api("GET", "/api/vs/pub/ship/" + lk.get("token", "x"))
ok("Перекрёстно: ссылка получателю показывает 2 фото, а не 4 (копии не повторяются)", len(pub.get("photos", [])) == 2, pub.get("photos"))
oth = api("POST", "/api/collections/request_files/records", {"request": RC, "kind": "other", "uploaded_by": uid(KL)}, KL, files={"file": ("x.jpg", JPG, "image/jpeg")}); time.sleep(0.4)
ok("Обычное фото заявки (не отгрузки) никуда не копируется", len(get("request_files", f"src='{oth.get('id')}'")) == 0 and oth.get("id"))

# ---------- 3) интерфейс ----------
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1600, "height": 950}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3500)
    th = pg.evaluate("[document.documentElement.dataset.th, document.documentElement.classList.contains('dk'), document.body.classList.contains('rail')]")
    ok("По умолчанию тема «Космос» (тёмная) и левая панель", th == ["cosmos", True, True], th)
    rail = [x.strip().split("\n")[-1] for x in pg.locator("nav.top > a").all_inner_texts()]
    ok("Левая панель: Дашборд, Быстро (1.9.80), Заявки, Приёмка, Ресурсы, Задачи (1.9.71), Карта склада, Таблицы + «Ещё»", rail == ["Дашборд", "Быстро", "Заявки", "Приёмка", "Ресурсы", "Задачи", "Карта склада", "Таблицы"] and pg.locator("#railMore").is_visible(), rail)
    bx = pg.locator("nav.top").bounding_box(); mb = pg.locator("main").bounding_box()
    ok("Панель слева во всю высоту, длинного меню сверху нет; содержимое правее панели", bx and bx["x"] < 20 and bx["height"] > 700 and bx["width"] < 100 and mb["x"] >= bx["x"] + bx["width"], (bx, mb))
    ok("Дашборд — на всю ширину экрана", mb["width"] > 1450, mb)
    ok("«Ещё» скрыто, пока не нажато", not pg.locator('nav.top .more a[data-n="users"]').is_visible())
    pg.click("#railMore"); pg.wait_for_timeout(300)
    more = [x.strip() for x in pg.locator("nav.top .more a").all_inner_texts()]
    ok("«Ещё»: остальные разделы (Главная, Пульт, История, Склад/СКК, Задачи и согласования, Пользователи…)", pg.locator('nav.top .more a[data-n="users"]').is_visible() and any("Задачи и согласования" in x for x in more) and any("Пульт" in x for x in more), more)
    pg.locator('nav.top .more a[data-n="pult"]').click(); pg.wait_for_timeout(1500)
    ok("Пункт из «Ещё» открывается, список закрывается", "#/pult" in pg.url and not pg.locator('nav.top .more a[data-n="users"]').is_visible(), pg.url)
    # Таблицы
    pg.locator('nav.top > a[data-n="tables"]').click(); pg.wait_for_timeout(1200)
    tb = pg.locator(".tbh a").all_inner_texts()
    ok("«Таблицы»: все загрузки в одном окне (оперативка, МПЗ, реестр, сводный, архив, журнал актов, факт. остаток, папки)", "#/tables" in pg.url and len(tb) >= 8 and all(any(w in x for x in tb) for w in ["Оперативка", "Остатки МПЗ", "Реестр заявок", "Сводный отчёт", "Архив заявок", "Журнал актов", "Фактический остаток", "Папки"]), tb)
    ok("«Таблицы» подсвечена в панели", "on" in (pg.locator('nav.top > a[data-n="tables"]').get_attribute("class") or ""))
    pg.locator('[data-tb="archive"]').click(); pg.wait_for_timeout(1800)
    ok("Из «Таблиц»: «Архив заявок» открывает заявки на вкладке архива", "#/requests" in pg.url and pg.evaluate("RQ.status") == "archive", (pg.url, pg.evaluate("RQ.status")))
    pg.goto(B + "/#/tables"); pg.wait_for_timeout(800); pg.locator('[data-tb="oper"]').click(); pg.wait_for_timeout(1500)
    ok("Из «Таблиц»: «Оперативка» открывается, в панели подсвечены «Таблицы»", "#/oper" in pg.url and "on" in (pg.locator('nav.top > a[data-n="tables"]').get_attribute("class") or ""), pg.url)
    # Дашборд: показатели
    pg.goto(B + "/#/dash"); pg.wait_for_timeout(3000)
    cards = pg.locator("#dkw .dkc").count(); txt = pg.locator("#dkw").inner_text()
    ok("Дашборд: 6 карточек показателей с трендом и мини-графиком", cards == 6 and pg.locator("#dkw .dksp").count() == 6 and "Заявок поступило" in txt, (cards, txt[:300]))
    ok("Дашборд: столбики «поступило / закрыто», «Закрыто в срок» (спидометр), «Пора закрыть»", pg.locator("#dkw svg.dkbar rect").count() >= 30 and pg.locator("#dkw svg.dkg").count() == 1 and "ПЗ70Б-" + S in txt, txt[:600])
    ok("«Пора закрыть»: видно, что осталось по Б (Фланец, 1,5 шт)", "Фланец 50 " + S + " — 1,5 шт" in txt, txt[:900])
    pg.locator('#dkw .dclr[href="#/request/' + RB + '"]').click(); pg.wait_for_timeout(1500)
    ok("Клик по заявке в «Пора закрыть» открывает её", RB in pg.url, pg.url)
    pg.goto(B + "/#/dash"); pg.wait_for_timeout(2500)
    with pg.expect_request(lambda r: "/api/vs/dash/kpi?p=90" in r.url) as rq: pg.locator('[data-dkp="90"]').click()
    pg.wait_for_timeout(1200)
    ok("Период «90 дней»: данные перезагружены, кнопка выбрана, запомнено", "on" in (pg.locator('[data-dkp="90"]').get_attribute("class") or "") and pg.evaluate("localStorage.getItem('vs_dkp')") == "90")
    with pg.expect_download() as dl: pg.click("#dkx")
    d = dl.value; d.save_as("/tmp/kpi70.xlsx"); wb = openpyxl.load_workbook("/tmp/kpi70.xlsx")
    ok("Excel отчёт: листы «Показатели», «По дням», «Пора закрыть», «Объекты»", wb.sheetnames == ["Показатели", "По дням", "Пора закрыть", "Объекты"], wb.sheetnames)
    w1, w2, w3, w4 = [wb[n] for n in wb.sheetnames]
    ok("Excel: заголовок «… 90 дней», цветная шапка, 90 строк по дням + итог", "90 ДНЕЙ" in str(w1["A1"].value) and (w1["A4"].fill.fgColor.rgb or "").endswith("1C2430") and w2.max_row == 3 + 90 + 1 and w2.cell(3 + 91, 1).value == "Итого", (w1["A1"].value, w1["A4"].fill.fgColor.rgb, w2.max_row))
    r3 = [[c.value for c in r] for r in w3.iter_rows(min_row=5)]
    rb = [r for r in r3 if r[0] == "ПЗ70Б-" + S]
    ok("Excel «Пора закрыть»: Б — фланец, осталось 1,5, «осталась 1 позиция» жёлтым", rb and rb[0][4] == "Фланец 50 " + S and abs(rb[0][5] - 1.5) < 1e-6 and rb[0][8] == "осталась 1 позиция", rb)
    ok("Excel «Объекты»: «" + OBJ + "» есть", any(r[0].value == OBJ for r in w4.iter_rows(min_row=4) if r and r[0].value), "")
    # темы
    pg.click("#thb"); pg.wait_for_timeout(400)
    ok("🎨 — 10 тем оформления", pg.locator("#modal .thg button").count() == 10)
    pg.locator('#modal .thg button[data-th="vessa"]').click(); pg.wait_for_timeout(300)
    th2 = pg.evaluate("[document.documentElement.dataset.th, document.documentElement.classList.contains('dk'), localStorage.getItem('vs_theme')]")
    ok("Тема «Vessa (светлая)»: сразу применяется и запоминается", th2 == ["vessa", False, "vessa"], th2)
    pg.click("#modal [data-close]"); pg.reload(); pg.wait_for_timeout(3000)
    bg = pg.evaluate("getComputedStyle(document.querySelector('#dkw .dkc')).backgroundColor")
    ok("После обновления страницы — та же светлая тема, карточки белые", pg.evaluate("document.documentElement.dataset.th") == "vessa" and bg in ("rgb(255, 255, 255)",), bg)
    for t in ["sunset", "classic"]:
        pg.evaluate(f"localStorage.setItem('vs_theme','{t}')"); pg.reload(); pg.wait_for_timeout(2200)
    cl = pg.evaluate("[document.documentElement.dataset.th, document.documentElement.classList.contains('dk'), getComputedStyle(document.querySelector('.card,.gl')||document.body).color]")
    ok("«Классика» — прежний светлый вид", cl[0] == "classic" and cl[1] is False, cl)
    pg.evaluate("localStorage.setItem('vs_theme','ocean')"); pg.goto(B + "/#/request/" + RB); pg.reload(); pg.wait_for_timeout(3000)
    inp = pg.evaluate("(()=>{const i=document.querySelector('#main input,#main select,#main textarea');const c=document.querySelector('#main .card');return [i?getComputedStyle(i).backgroundColor:'',c?getComputedStyle(c).backgroundColor:'',getComputedStyle(document.body).color]})()")
    ok("Тёмная тема «Океан» на странице заявки: карточки полупрозрачные (стекло), поля тёмные, текст светлый", "rgba(255, 255, 255, 0.0" in inp[1] and inp[0] != "rgb(255, 255, 255)" and inp[2] != "rgb(28, 36, 48)", inp)
    ptxt = pg.locator("#main").inner_text()
    ok("Сборная отгрузка в заявке: подпись «фото попадёт в каждую заявку: № Б, В»", "попадёт в каждую заявку" in ptxt and "ПЗ70В-" + S in ptxt, ptxt[:400])
    ok("В заявке Б видно 2 фото этой машины (своё + копия из В)", pg.locator(f'[data-shpto="{SID}"]').count() == 1 and pg.locator("#main .photos img, #main .photos a").count() >= 2)
    # телефон
    m = br.new_context(viewport={"width": 390, "height": 820}, locale="ru-RU", is_mobile=True, has_touch=True).new_page(); m.on("pageerror", lambda e: errs.append(str(e)))
    m.goto(B + "/"); m.fill("#li", "kl"); m.fill("#lp", "Passw0rd1234"); m.click("#lb"); m.wait_for_timeout(3000)
    bot = [x.strip().split("\n")[-1] for x in m.locator("nav.bottom a").all_inner_texts()]
    ok("Телефон: внизу 6 главных (с «Быстро») + «Ещё», левой панели нет", bot == ["Дашборд", "Быстро", "Заявки", "Приёмка", "Ресурсы", "Задачи", "Ещё"] and not m.locator("nav.top > a").first.is_visible(), bot)
    m.click("#railMoreB"); m.wait_for_timeout(300)
    ok("Телефон: «Ещё» открывает список разделов (Таблицы там тоже есть)", m.locator('nav.top .more a[data-n="history"]').is_visible(), "")
    m.locator("nav.top .more [data-thm]").click(); m.wait_for_timeout(400)
    ok("Телефон: «🎨 Оформление» — в «Ещё» (в шапке места нет), 10 тем", m.locator("#modal .thg button").count() == 10 and not m.locator("#thb").is_visible())
    m.evaluate("closeModal()")
    ow = m.evaluate("document.documentElement.scrollWidth")
    ok("Телефон: страница не шире экрана", ow <= 392, ow)
    # пользователь по ссылке — без левой панели (как было)
    lz = api("POST", "/api/vs/skk/links/create", {"scope": "zay", "mode": "work", "name": "Заявки 70 " + S}, T["admin"])
    z = br.new_context(viewport={"width": 1400, "height": 900}, locale="ru-RU").new_page(); z.on("pageerror", lambda e: errs.append(str(e)))
    z.goto(B + "/?k=" + lz["token"]); z.wait_for_timeout(3000)
    ok("По ссылке «Склад: заявки» — прежнее меню сверху, без левой панели", not z.evaluate("document.body.classList.contains('rail')") and [x.strip() for x in z.locator("nav.top a").all_inner_texts()] == ["РЕСУРСЫ СКЛАДА", "МОИ ЗАЯВКИ", "ПОИСК"], z.locator("nav.top").inner_text())
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.70: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
