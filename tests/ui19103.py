#!/usr/bin/env python3
# VELESSTROY 1.9.103 — ⚡ быстрый ввод чужих заявок (вставка из Excel, без шагов): нет заявки → создаётся (чужая), нет позиции → добавляется;
# чистая таблица Excel (1 строка = 1 выдача, без заголовков сверху) и «📋 Копировать»; ukrštanje: журнал, «🤝 Чужие», Невыданное/список без чужих.
import json, os, io, time, zipfile, re, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, s="created"): return api("GET", f"/api/collections/{col}/records?perPage=500&sort={s}&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("r103kl", "storekeeper"); VW = user("r103vw", "viewer")
# postojeća tuđa zajavka sa jednom pozicijom
NA, NB, NC = "93" + S[-2:] + "1", "93" + S[-2:] + "2", "93" + S[-2:] + "3"
r = api("POST", "/api/vs/request/create", {"number": NA, "object": "Корпус Б" + S, "recipient": "Иванов", "handed": True, "items": [{"material": "Арматура А500 ф12 Б" + S, "qty_ordered": "3", "unit": "т"}, {"material": "Цемент М500 Б" + S, "qty_ordered": "50", "unit": "меш"}]}, KL)
RA = r.get("request"); api("PATCH", "/api/collections/requests/records/" + RA, {"keeper": "Тихон В."}, SU)
T = "\n".join([f"{NA}\tАрматура А500 ф12 Б{S}\t1,5\tт\tБригада Юсупова",
               f"{NA}\tЦемент М500 Б{S}\t20\tмеш\tПетров\tСидоров С.\t05.12.2026",
               f"№ {NB}\tПесок карьерный Б{S}\t2\tм3\tБригада Али",
               f"{NB}\tПесок карьерный Б{S}\t1\tм3\tБригада Али",
               f"{NC}\tЩебень 20-40 Б{S}\t5\tт\tПетров"])
pv = api("POST", "/api/vs/foreign/quick/preview", {"text": T}, VW)
ok("Просмотр: 5 строк, 0 ошибок, 2 новые заявки", pv.get("ok") == 5 and pv.get("bad") == 0 and pv.get("newReq") == 2, pv)
rw = pv.get("rows", [])
ok("Просмотр: строки 1–2 нашли позиции существующей заявки (🟢)", len(rw) == 5 and rw[0].get("item") and rw[1].get("item") and not rw[0].get("newReq"), rw[:2])
ok("Просмотр: «1,5» → 1.5, дата 05.12.2026 → 2026-12-05, «№ » убран", rw[0].get("qty") == 1.5 and rw[1].get("date") == "2026-12-05" and rw[2].get("no") == NB, rw[:3])
bad = api("POST", "/api/vs/foreign/quick/preview", {"text": f"{NA}\tЧто-то\t0\tшт\tX\nпросто текст без колонок"}, KL)
ok("Просмотр: ошибки понятны (кол-во 0, не таблица)", bad.get("bad") == 2 and "больше нуля" in json.dumps(bad, ensure_ascii=False) and "Excel" in json.dumps(bad, ensure_ascii=False), bad)
w0 = api("POST", "/api/vs/foreign/quick", {"text": T + "\nбез колонок"}, KL)
ok("Запись с ошибкой — ничего не пишется, сообщение по строке", w0.get("_err") == 400 and "строка 6" in w0.get("_body", "") and not get("requests", f"number='{NB}'"), w0)
ok("Наблюдатель записывать не может", api("POST", "/api/vs/foreign/quick", {"text": T}, VW).get("_err") in (401, 403))
j = api("POST", "/api/vs/foreign/quick", {"text": T, "keeper": "Петров К.", "date": "2026-12-10", "object": "Корпус Б" + S}, KL)
ok("Запись: 5 строк, создано 2 заявки и 2 позиции", len(j.get("rows", [])) == 5 and j.get("made") == {"req": 2, "item": 2}, j)
FI = get("foreign_issues", f"batch='{j.get('batch')}'")
ok("Журнал: 5 записей, кто выдал из строки или общий, дата из строки или общая",
   len(FI) == 5 and FI[1]["keeper"] == "Сидоров С." and FI[1]["date"].startswith("2026-12-05") and FI[0]["keeper"] == "Петров К." and FI[0]["date"].startswith("2026-12-10"), [(x["keeper"], x["date"]) for x in FI])
IA = {x["material"]: x for x in get("request_items", f"request='{RA}'")}
ok("Существующая заявка: выдано 1.5 т и 20 меш", IA["Арматура А500 ф12 Б" + S]["qty_issued"] == 1.5 and IA["Цемент М500 Б" + S]["qty_issued"] == 20, [(k, v["qty_issued"]) for k, v in IA.items()])
RB = get("requests", f"number='{NB}'")
ok("Новая заявка: чужая (keeper), в работе, получатель, объект", len(RB) == 1 and RB[0]["keeper"] == "Петров К." and RB[0]["status"] == "open" and RB[0]["recipient"] == "Бригада Али" and RB[0]["object"] == "Корпус Б" + S, RB)
IB = get("request_items", f"request='{RB[0]['id']}'") if RB else []
ok("Новая заявка: одна позиция, заказано 3 = выдано 3 (2+1)", len(IB) == 1 and IB[0]["qty_ordered"] == 3 and IB[0]["qty_issued"] == 3, IB)
# ponovni unos na novu zajavku — pozicija se nalazi, ne duplira se
j2 = api("POST", "/api/vs/foreign/quick", {"text": f"{NB}\tПесок карьерный Б{S}\t1\tм3\tБригада Али", "keeper": "Петров К."}, KL)
IB = get("request_items", f"request='{RB[0]['id']}'") if RB else []
ok("Повторный ввод: позиция найдена, не задвоена (выдано 4, сверх заявки)", not j2.get("_err") and len(IB) == 1 and IB[0]["qty_issued"] == 4, (j2, IB))
# zaglavlje: vlastiti izvoz se može vratiti nazad (druga kolona redosled)
H = "Дата\t№ заявки\tМатериал\tКол-во\tЕд.\tКому\tОбъект\tКто выдал\tПримечание\n" + f"09.12.2026\t{NC}\tЩебень 20-40 Б{S}\t2\tт\tПетров\t\tАхмедов\t"
ph = api("POST", "/api/vs/foreign/quick/preview", {"text": H}, KL); hr = (ph.get("rows") or [{}])[0]
ok("Строка заголовков: колонки по названиям (наш же экспорт вставляется обратно)", ph.get("ok") == 1 and hr.get("no") == NC and hr.get("qty") == 2 and hr.get("keeper") == "Ахмедов" and hr.get("date") == "2026-12-09" and hr.get("item"), ph)
# zatvorena zajavka → greška
api("PATCH", "/api/collections/requests/records/" + RA, {"status": "closed"}, SU)
pz = api("POST", "/api/vs/foreign/quick/preview", {"text": f"{NA}\tЦемент М500 Б{S}\t1\tмеш\tПетров"}, KL)
ok("Закрытая заявка — понятная ошибка", pz.get("bad") == 1 and "закрыта" in json.dumps(pz, ensure_ascii=False), pz)
api("PATCH", "/api/collections/requests/records/" + RA, {"status": "open"}, SU)
# ukrštanje: tuđe nove zajavke van glavne liste / Невыданное, a u «🤝 Чужие»
lst = api("GET", "/api/collections/requests/records?perPage=200&filter=" + q(f"keeper='' && number~'93{S[-2:]}'"), None, KL)
ok("Ukrštanje: nove zajavke nisu u mojim (keeper prazan) — 0", lst.get("totalItems") == 0, lst.get("totalItems"))

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True); ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "r103kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/foreign"); pg.wait_for_timeout(3000)
    ok("Ekran «🤝 Чужие»: kartica ⚡ Быстрый ввод, dugmad Excel / 📋 Копировать / Подробно", pg.query_selector("#fqcard") and pg.query_selector("#fgcp") and pg.query_selector("#fgx2"), pg.inner_text("#main")[:300])
    if pg.query_selector("#fqonly") and pg.is_checked("#fqonly"): pg.uncheck("#fqonly"); pg.wait_for_timeout(300)   # 1.9.104: по умолчанию «только завести»
    pg.fill("#fqt", f"{NC}\tЩебень 20-40 Б{S}\t3\tт\tПетров\n{NA}\tНовая позиция Б{S}\t2\tшт\tИванов"); pg.wait_for_timeout(2500); t = pg.inner_text("#fqp")
    ok("Pregled u ekranu: 🟢 postojeća i 🟡 nova pozicija", "🟢" in t and "🟡" in t and "новая позиция" in t, t[:400])
    pg.fill("#fqk", "Каримов"); pg.click("#fqok"); pg.wait_for_timeout(3000)
    ok("✅ ЗАПИСАТЬ: polje očišćeno, zapisi u žurnalu", pg.input_value("#fqt") == "" and len(get("foreign_issues", f"keeper='Каримов' && material~'Б{S}'")) == 2, pg.inner_text("body")[:300])
    t = pg.inner_text("#main")
    ok("Žurnal na ekranu pokazuje novu poziciju i ko je izdao", ("Новая позиция Б" + S) in t and "Каримов" in t, t[:500])
    with pg.expect_download() as d: pg.click("#fgx")
    pth = d.value.path(); z = zipfile.ZipFile(pth); sh = z.read("xl/worksheets/sheet1.xml").decode(); ss = z.read("xl/sharedStrings.xml").decode() if "xl/sharedStrings.xml" in z.namelist() else sh
    wb = z.read("xl/workbook.xml").decode()
    ok("Čist Excel: 1 list, bez merge, filter, prva kolona zaglavlja «Дата»", wb.count("<sheet ") == 1 and "mergeCell" not in sh and "autoFilter" in sh and "Дата" in ss and "Кто выдал" in ss and "Кому" in ss, (wb[:200], sh[:300]))
    ok("Čist Excel: redovi sa materijalom i izdavačem", ("Щебень 20-40 Б" + S) in ss and "Сидоров С." in ss and "Каримов" in ss, ss[:300])
    first = re.search(r'<row r="1".*?</row>', sh, re.S)
    ok("Čist Excel: zaglavlje je red 1 (bez naslova iznad), zamrznut", first is not None and 'ySplit="1"' in sh, sh[:400])
    pg.click("#fgcp"); pg.wait_for_timeout(1500)
    cb = pg.evaluate("navigator.clipboard.readText()")
    ok("📋 Копировать: TSV sa zaglavljem i zarezom u broju", cb.startswith("Дата\t№ заявки\tМатериал") and "\t1,5\t" in cb and ("Щебень 20-40 Б" + S) in cb, cb[:300])
    with pg.expect_download() as d2: pg.click("#fgx2")
    ok("⬇ Подробно: stari izvoz radi (2 lista)", zipfile.ZipFile(d2.value.path()).read("xl/workbook.xml").decode().count("<sheet ") == 2)
    # glavna lista: nove tuđe nisu tu
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2500); pg.click('[data-rs="all"]'); pg.wait_for_timeout(1500); pg.fill("#rqq", "Корпус Б" + S); pg.click("#rqb"); pg.wait_for_timeout(2000); t = pg.inner_text("#main")
    ok("Ukrštanje: lista «Все» bez tuđih (ni stare ni novo stvorene)", NA not in t and NB not in t, t[:300])
    pg.click('[data-rs="fgn"]'); pg.wait_for_timeout(2000); t = pg.inner_text("#main")
    ok("Ukrštanje: «🤝 Чужие» sadrži novo stvorene", NB in t and NC in t, t[:400])
    ok("Bez JS grešaka", not errs, errs)
    br.close()
print(f"\nИТОГ 1.9.103: {sum(1 for _, c in RES if c)} из {len(RES)}")
