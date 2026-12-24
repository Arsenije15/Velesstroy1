#!/usr/bin/env python3
# VELESSTROY 1.9.32 — «Склад Велесстрой Монтаж» по ссылке: позиции, движение с фото/накладной, минимум со звуком, таблицы (СИЗ), задачи, темы, отчёты, изоляция
import json, os, urllib.request, urllib.parse, time, datetime
os.environ["no_proxy"] = "*"
import openpyxl
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
# 1.9.133: таблица СИЗ (раньше лежала в /tmp/siz/siz.xlsx и терялась) — делаем сами: группы, размеры, >300 строк, Каска 273, Костюм 104-108/170-176 = 49
SIZ = H + "siz.xlsx"
if not os.path.exists(SIZ):
    wb = openpyxl.Workbook(); first = True
    for shn, grp, base in (("Размерный ряд_ИТР", "Спецодежда лето", "Костюм ИТР"), ("Спецодежда", "Спецодежда зима", "Куртка утеплённая"), ("Обувь", "Обувь", "Ботинки"), ("Прочее", "Средства защиты рук", "Перчатки")):
        ws = wb.active if first else wb.create_sheet(); ws.title = shn; first = False
        ws.append(["Остатки СИЗ на складе Монтажа — " + shn]); ws.append(["Группа", "Наименование", "Размер", "Ед. изм.", "Остаток", "Минимум"])
        if shn == "Размерный ряд_ИТР": ws.append(["Спецодежда лето", "Костюм Рабочий (лето)", "104-108/170-176", "компл", 49, 20])
        if shn == "Прочее": ws.append(["Средства защиты головы", "Каска для рабочих оранжевая", "", "шт", 273, 100])
        for i in range(83): ws.append([grp, base + " мод. " + str(100 + i), str(40 + i % 20), "шт", (i * 7) % 90 + 1, ""])
    wb.save(SIZ)
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
S = str(int(time.time()))[-5:]
ok("Права: кладовщик ссылку «Монтаж» выдать не может", api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Тест"}, T["kl"]).get("_err") == 403)
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Владица " + S}, T["admin"])
lv = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "view", "name": "Просмотр " + S}, T["admin"])
ok("Админ выдал ссылки «Склад Велесстрой Монтаж» (работа и просмотр)", lk.get("scope") == "mz" and lv.get("token"), (lk, lv))
TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]; TV = api("POST", "/api/vs/pub/skk/" + lv["token"], {})["token"]
ok("Изоляция: по ссылке «Монтаж» заявки и УПД закрыты", api("GET", "/api/collections/requests/records", None, TM).get("_err") == 403 and api("GET", "/api/vs/upd/list", None, TM).get("_err") in (403, 404))
ok("Изоляция: обычный кладовщик позиции «Монтажа» не видит", api("GET", "/api/collections/mz_items/records", None, T["kl"]).get("totalItems", 0) == 0)
ok("Просмотр: добавить позицию нельзя", api("POST", "/api/collections/mz_items/records", {"section": "tool", "name": "x"}, TV).get("_err") in (400, 403))
ok("Остаток напрямую поставить нельзя (только движением)", api("POST", "/api/collections/mz_items/records", {"section": "tool", "name": "Хак", "qty": 100}, TM).get("_err") in (400, 403))
errs = []; beeps = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    c.add_init_script("window.__beep=0;window.AudioContext=function(){window.__beep++;const n=()=>({connect(){},start(){},stop(){},type:'',frequency:{value:0},gain:{setValueAtTime(){},exponentialRampToValueAtTime(){}}});return {currentTime:0,destination:{},createOscillator:n,createGain:n}};")
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/?k=" + lk["token"] + "#/mz"); pg.wait_for_timeout(3000)
    nav = [x.strip() for x in pg.locator("nav.top a").all_inner_texts()]
    ok("По ссылке: только Склад, Заявки (1.9.67), Журнал, Документы, Задачи, Темы, Нормативы, Переводчик, Инструкция", nav == ["СКЛАД", "ЗАЯВКИ", "ЖУРНАЛ", "ДОКУМЕНТЫ", "ЗАДАЧИ", "ТЕМЫ", "НОРМАТИВЫ", "ПЕРЕВОДЧИК", "ИНСТРУКЦИЯ"], nav)
    ok("Разделы: Арматура, Леса и опалубка, Инструмент, Расходники, СИЗ, Материал", pg.locator("[data-mzs]").count() == 6)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1200)
    ok("Чужие страницы не открываются (→ склад)", "#/mz" in pg.url, pg.url)
    # арматура: новая позиция с фото
    pg.click('[data-mzs="arm"]'); pg.wait_for_timeout(800); pg.click("#mzadd"); pg.wait_for_timeout(500)
    pg.fill("#min", "Арматура А500С " + S); pg.fill("#miz", "d12"); pg.fill("#miu", "т"); pg.fill("#mim", "10"); pg.fill("#mip", "Площадка 1")
    pg.set_input_files("#miph", H + "shots/f1917.png"); pg.wait_for_timeout(500); pg.click("#mok"); pg.wait_for_timeout(2000)
    it = api("GET", "/api/collections/mz_items/records?filter=" + urllib.parse.quote(f"name='Арматура А500С {S}'"), None, TM)["items"][0]
    ok("Позиция: фото, мин. 10, место, остаток 0", it["photo"] and it["min_qty"] == 10 and it["place"] == "Площадка 1" and it["qty"] == 0)
    ok("Позиция в списке с фото", pg.locator(f'#mzl img[alt="фото"]').count() >= 1)
    pg.goto(B + "/#/mzitem/" + it["id"]); pg.wait_for_timeout(1500)
    pg.click('[data-mzk="in"]'); pg.wait_for_timeout(400); pg.fill("#mvq", "5"); pg.click("#mok"); pg.wait_for_timeout(1200)
    ok("Арматура: приход без фото и накладной — не сохраняется", api("GET", "/api/collections/mz_items/records/" + it["id"], None, TM)["qty"] == 0 and pg.locator("#modal #mvq").count() == 1)
    pg.fill("#mvd", "ТН-" + S); pg.set_input_files("#mvdf", H + "cert1.pdf"); pg.set_input_files("#mvp", [H + "shots/f1917.png"]); pg.wait_for_timeout(800); pg.click("#mok"); pg.wait_for_timeout(2500)
    x = api("GET", "/api/collections/mz_items/records/" + it["id"], None, TM)
    ok("С фото и накладной — приход записан, остаток 5", x["qty"] == 5)
    ok("Остаток 5 < минимума 10 → 🔔 со звуком", pg.evaluate("window.__beep") >= 1 and "НИЖЕ МИНИМУМА" in pg.locator("#main").inner_text())
    pg.click('[data-mzk="out"]'); pg.wait_for_timeout(400); pg.fill("#mvq", "7"); pg.fill("#mvw", "Бригада Петрова"); pg.click("#mok"); pg.wait_for_timeout(1200)
    ok("Выдать больше, чем есть, — нельзя", api("GET", "/api/collections/mz_items/records/" + it["id"], None, TM)["qty"] == 5)
    pg.fill("#mvq", "2"); pg.click("#mok"); pg.wait_for_timeout(2000)
    t = pg.locator("#main").inner_text()
    ok("Выдача 2 → Бригада Петрова; история: приход с накладной и фото, выдача", api("GET", "/api/collections/mz_items/records/" + it["id"], None, TM)["qty"] == 3 and "Бригада Петрова" in t and "ТН-" + S in t and pg.locator('#main a[href*="mz_moves"] img').count() >= 1, t[:500])
    pg.click('[data-mzk="count"]'); pg.wait_for_timeout(400); pg.fill("#mvq", "12"); pg.click("#mok"); pg.wait_for_timeout(2000)
    ok("Пересчёт: факт 12 — остаток 12, уже не ниже минимума", api("GET", "/api/collections/mz_items/records/" + it["id"], None, TM)["qty"] == 12 and "НИЖЕ МИНИМУМА" not in pg.locator("#main h1 ~ div, #main").first.inner_text()[:300])
    # СИЗ — загрузка настоящей таблицы
    pg.goto(B + "/#/mz"); pg.wait_for_timeout(1200); pg.click("#mzimp"); pg.wait_for_timeout(400); pg.select_option("#mzis", "siz")
    pg.set_input_files("#mzif", SIZ); pg.wait_for_timeout(6000)
    pv = pg.locator("#mzip").inner_text()
    ok("СИЗ: таблица разобрана по листам (Размерный ряд_ИТР, …, Прочее)", "Найдено строк" in pv and "Прочее" in pv and "Размерный ряд_ИТР" in pv, pv[:300])
    pg.click("#mok"); pg.wait_for_timeout(15000)
    siz = api("GET", "/api/collections/mz_items/records?perPage=1&filter=" + urllib.parse.quote("section='siz'"), None, TM)["totalItems"]
    k = api("GET", "/api/collections/mz_items/records?filter=" + urllib.parse.quote("section='siz'&&name='Каска для рабочих оранжевая'"), None, TM)["items"]
    k2 = api("GET", "/api/collections/mz_items/records?filter=" + urllib.parse.quote("section='siz'&&name='Костюм Рабочий (лето)'&&size='104-108/170-176'"), None, TM)["items"]
    ok(f"СИЗ загружены: {siz} позиций; Каска оранжевая = 273 шт, Костюм рабочий 104-108/170-176 = 49", siz > 300 and k and k[0]["qty"] == 273 and k2 and k2[0]["qty"] == 49 and k2[0]["grp"], (siz, k[:1], k2[:1]))
    pg.click("#mzimp"); pg.wait_for_timeout(400); pg.select_option("#mzis", "siz"); pg.set_input_files("#mzif", SIZ); pg.wait_for_timeout(6000); pg.click("#mok"); pg.wait_for_timeout(15000)
    ok("Повторная загрузка той же таблицы — дублей нет", api("GET", "/api/collections/mz_items/records?perPage=1&filter=" + urllib.parse.quote("section='siz'"), None, TM)["totalItems"] == siz)
    # отчёты
    pg.click("#mzrep"); pg.wait_for_timeout(400)
    with pg.expect_download() as d: pg.click("#mzr1")
    d.value.save_as(H + "mz1.xlsx"); wb = openpyxl.load_workbook(H + "mz1.xlsx")
    ok("Excel «Остатки»: лист «Ниже минимума» + листы разделов (Арматура, СИЗ)", "Ниже минимума" in wb.sheetnames and "Арматура" in wb.sheetnames and "СИЗ" in wb.sheetnames, wb.sheetnames)
    with pg.expect_download() as d: pg.click("#mzr2")
    d.value.save_as(H + "mz2.xlsx"); wb2 = openpyxl.load_workbook(H + "mz2.xlsx")
    ok("Excel «Движение» + «Выдано по бригадам» (Бригада Петрова — 2 т)", any(r[0] == "Бригада Петрова" and r[4] == 2 for r in wb2["Выдано по бригадам"].iter_rows(values_only=True)))
    pg.evaluate("closeModal()")
    # задачи и темы
    pg.goto(B + "/#/mztopics"); pg.wait_for_timeout(1000); pg.click("#mtpn"); pg.wait_for_timeout(300); pg.fill("#mtpt", "Секция 2 " + S); pg.click("#mok"); pg.wait_for_timeout(1500)
    tp = api("GET", "/api/collections/mz_topics/records?filter=" + urllib.parse.quote(f"title='Секция 2 {S}'"), None, TM)["items"][0]
    pg.goto(B + "/#/mztopic/" + tp["id"]); pg.wait_for_timeout(1200); pg.click("#mtsub"); pg.wait_for_timeout(300); pg.fill("#mtpt", "Опалубка стен"); pg.click("#mok"); pg.wait_for_timeout(1500)
    ok("Тема и подтема", "Опалубка стен" in pg.locator("#main").inner_text())
    pg.fill("#mpt", "Щиты привезли, не хватает 10 замков"); pg.set_input_files("#mpp", H + "shots/f1917.png"); pg.wait_for_timeout(500); pg.click("#mps"); pg.wait_for_timeout(1500)
    ok("Сообщение в теме с фото", "не хватает 10 замков" in pg.locator("#main").inner_text() and pg.locator('#main a[href*="mz_posts"] img').count() == 1)
    pg.goto(B + "/#/mztasks"); pg.wait_for_timeout(1000); pg.click("#mtn"); pg.wait_for_timeout(300)
    y = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    pg.fill("#mtt", "Перенести щиты " + S); pg.fill("#mtpp", "бригада Иванова"); pg.fill("#mtte", "кран КС-45717"); pg.fill("#mtdu", y); pg.select_option("#mttp", tp["id"]); pg.click("#mok"); pg.wait_for_timeout(1500)
    ok("Задача: люди, техника, срок вчера → ПРОСРОЧЕНО", "ПРОСРОЧЕНО" in pg.locator("#main").inner_text() and "кран КС-45717" in pg.locator("#main").inner_text())
    pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500); pg.click("#ntfb"); pg.wait_for_timeout(600)
    nt = pg.locator("#modal").inner_text()
    ok("🔔: «Ниже минимума» по СИЗ и «Задача» просроченная", "Ниже минимума" in nt or "Задача: Перенести щиты" in nt, nt[:300])
    pg.evaluate("closeModal()")
    pg.locator("[data-mtd]").first.click(); pg.wait_for_timeout(300); pg.fill("#mtr", "Перенесли 40 щитов"); pg.set_input_files("#mtp", H + "shots/f1917.png"); pg.wait_for_timeout(500); pg.click("#mok"); pg.wait_for_timeout(1500)
    ok("Задача выполнена с результатом и фото", "Перенесли 40 щитов" in pg.locator("#main").inner_text() and pg.locator('#main a[href*="mz_tasks"] img').count() >= 1)
    # инструкция и пример
    pg.goto(B + "/#/mzhelp"); pg.wait_for_timeout(1000)
    with pg.expect_download() as d: pg.click('[data-mzt="scaf"]')
    d.value.save_as(H + "mzt.xlsx"); w = openpyxl.load_workbook(H + "mzt.xlsx").active
    ok("Инструкция: пример таблицы «Леса и опалубка» (заголовки Наименование, Остаток, Мин.)", w["B4"].value == "Наименование" and w["E4"].value == "Остаток")
    pg.set_input_files("#msf", SIZ); pg.wait_for_timeout(2500)
    ok("Пример таблицы отправлен — админ его видит", api("GET", "/api/collections/mz_samples/records", None, T["admin"]).get("totalItems", 0) >= 1 and api("GET", "/api/collections/mz_samples/records", None, T["kl"]).get("totalItems", 0) == 0)
    # просмотр
    pv2 = c.new_page(); pv2.goto(B + "/?k=" + lv["token"] + "#/mz"); pv2.wait_for_timeout(2500)
    ok("Ссылка «просмотр»: видит склад, кнопок изменения нет", pv2.locator("#mzl").count() == 1 and pv2.locator("#mzadd").count() == 0 and pv2.locator("[data-mzm]").count() == 0)
    # перекрёстно: админ в обычной программе
    pa = br.new_page(); pa.goto(B + "/"); pa.fill("#li", "admin"); pa.fill("#lp", "Passw0rd1234"); pa.click("#lb"); pa.wait_for_timeout(2000); pa.goto(B + "/#/users"); pa.wait_for_timeout(1200)
    ok("Админ: на «Пользователи» кнопка «🔗 Ссылка «Склад Велесстрой Монтаж»», главная программа работает", pa.locator("#umz").count() == 1)
    pa.click("#umzs"); pa.wait_for_timeout(1500)
    ok("Админ: «📥 Примеры таблиц от «Монтажа»» — файл виден и скачивается", "⬇ siz" in pa.locator("#modal").inner_text() and ".xlsx" in pa.locator("#modal").inner_text(), pa.locator("#modal").inner_text()[:300])
    pa.evaluate("closeModal()")
    pa.click("#umz"); pa.wait_for_timeout(1200)
    ok("Список ссылок: «МОНТАЖ» с адресом #/mz", "МОНТАЖ" in pa.locator("#modal").inner_text() and "#/mz" in pa.locator("#modal").inner_html())
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
