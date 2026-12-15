#!/usr/bin/env python3
# VELESSTROY 1.9.112 — /sverka.html: сверка УПД ЕСО ↔ Входной контроль прямо в браузере (файлы не уходят на сервер).
# Синтетические файлы (openpyxl) по образцу настоящих: ЕСО «Приход собств» (шапка стр.4, «№ (УПД/ ТОРГ-12)»), «Приход давал» (№/Дата под «Документ поставки»),
# ВК «Отчет» (шапка стр.3, «№ М-15», «дата М-15», «Закачик/ Подрядчик»). Проверки: совпало, нет в ВК, нет в ЕСО, опечатка, один номер у разных поставщиков,
# знаки «-» «/», русские/латинские буквы, файлы перепутаны местами, период, «только проектные», Excel. Ukrštanje: плитка «📊 Сверка УПД» на «🚀 Быстро».
import os, time, zipfile, datetime, tempfile, urllib.request, urllib.parse, urllib.error, json
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
import openpyxl
D = lambda s: datetime.datetime.strptime(s, "%d.%m.%Y")
tmp = tempfile.mkdtemp()
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Приход собств"
ws.cell(1, 9, "РЕЕСТР ПРИЕМА -ПЕРЕДАЧИ"); ws.cell(2, 1, "ЕДИНЫЙ СВОДНЫЙ ОТЧЕТ")
H = ["№\nп/п", "ПРОЕКТ", "Дата\nзанесения\nпоставки", "Вид\nпоставки", "Краткое \nнаименование\n", "Организация\n(поставщик)\n/", "№ Договора", "Дата договора", "№ спецификации ", "Дата спец-ии", "№ эл,\nДокумента\nв 1С отгр", "Вид\n(УПД/ ТОРГ-12)", "№ \n(УПД/ ТОРГ-12)", "Дата\n(УПД/ ТОРГ-12)", "Сумма \n(УПД/ ТОРГ-12)"]
for k, h in enumerate(H): ws.cell(4, k + 1, h); ws.cell(5, k + 1, k + 1)
E = [("Проектная", "арматура", "А ГРУПП ООО (ОП в г.Краснодар)", "УПД", "АГАG0110-239", "01.10.2024", 1629340.89),   # совпадёт (ВК: АГАG0110-239 кириллица)
     ("Проектная", "бетон", "Юг-Бетон-Сервис ООО", "УПД", "14521", "03.12.2024", 50000),              # опечатка: ВК 14251
     ("Проектная", "цемент", "НордПромКомплект ООО", "УПД", "230", "25.11.2024", 1000),              # во ВК 230 — другой поставщик → нет в ВК + заметка
     ("Проектная", "металл", "ЭВЕРЕСТ ООО ПКФ", "УПД", "СТ-34670/1", "29.05.2026", 2000),           # ВК «СТ/34670/1» — совпадёт
     ("Не проектная", "кофемашина", "Комус ООО", "УПД", "40677845", "07.11.2024", 167500),          # непроектная, нет в ВК
     ("Проектная", "щебень", "Карьер ООО", "ТОРГ-12", "Щ-77", "10.01.2023", 100),                    # вне периода (при фильтре)
     ("Проектная", "труба", "Северсталь ПАО", "УПД", "100064258", "19.03.2025", 300),              # опечатка: ВК 100054258
     ("Проектная", "лист", "НПК Специальная металлургия-Москва ООО", "УПД", "СММ-ЛРГ009165", "22.06.2026", 10),     # ВК «СМ-ЛРГ009165» — опечатка
     ("Проектная", "лист", "НПК Специальная металлургия-Москва ООО", "УПД", "СММ-ЛРГ009165/1", "30.06.2026", 20),   # «/1» + «СММ/СМ», дата +8 дней — тоже к нему
     ("Проектная", "цемент", "НЦ ОАО", "ТОРГ-12", "00ЦБ-ПР6308", "20.06.2026", 5), ("Проектная", "цемент", "НЦ ОАО", "ТОРГ-12", "00ЦБ-ПР6309", "20.06.2026", 6)]   # соседние номера: 6309 совпадёт, 6308 — НЕ опечатка
for i, (vp, kr, sup, vid, no, d, sm) in enumerate(E):
    r = 6 + i; ws.cell(r, 1, "ГМ-%06d" % (i + 1)); ws.cell(r, 2, "Геленджик Марина"); ws.cell(r, 3, D(d)); ws.cell(r, 4, vp); ws.cell(r, 5, kr); ws.cell(r, 6, sup)
    ws.cell(r, 12, vid); ws.cell(r, 13, no); ws.cell(r, 14, D(d)); ws.cell(r, 15, sm)
    ws.cell(r, 9, "23-РБУ" if no == "14521" else "82")   # 14521 (Юг-Бетон-Сервис) — спецификация РБУ
w2 = wb.create_sheet("Приход давал"); w2.cell(5, 5, "Документ поставки"); w2.cell(5, 2, "Дата\nпринятия\nгруза"); w2.cell(5, 3, "Наименование ТМЦ"); w2.cell(5, 4, "Заказчик")
for k, h in enumerate(["Наим-ние", "№", "Дата", "Сумма", "Вид\nдок-та"]): w2.cell(6, 5 + k, h)
for k in range(1, 12): w2.cell(7, k, k)
w2.cell(8, 3, "Кабель"); w2.cell(8, 4, "АО «Черномортранснефть»"); w2.cell(8, 5, "ТН"); w2.cell(8, 6, "ДВ-15"); w2.cell(8, 7, D("05.06.2025"))
eco = os.path.join(tmp, "ECO_test.xlsx"); wb.save(eco)
wv = openpyxl.Workbook(); a = wv.active; a.title = "Чек-Лист ВК"; a.cell(1, 1, "Отчет"); v = wv.create_sheet("Отчет")
v.cell(2, 28, "Спецификация"); v.cell(2, 30, "Поступление ")
for c, h in {1: "№ п/п\n", 2: "Проект", 28: "Номер", 29: "дата", 30: "Закачик/\nПодрядчик", 31: "№ М-15", 32: "дата М-15", 33: "Фактическая дата поступления"}.items(): v.cell(3, c, h)
V = [("Угол 50х50", "А ГРУПП", "АГАG0110-239", "01.10.2024"), ("Труба 40х40", "А ГРУПП", "АГАG0110-239", "01.10.2024"),
     ("Бетон В25", "Юг Бетон Сервис", "14251", "03.12.2024"), ("Кабель", "ТД Энергетические системы", "230", "13.03.2026"),
     ("Лист", "ЭВЕРЕСТ", "СТ/34670/1", "29.05.2026"), ("Труба 159", "Северсталь", "100054258", "19.03.2025"),
     ("Плита", "Блок-ЮГ", "ЦБ-527", "18.02.2025"), ("Кабель ВВГ", "Черномортранснефть", "ДВ-15", "05.06.2025"),
     ("Лист Ст3 14х1500", "НПК СПЕЦИАЛЬНАЯ МЕТАЛЛУРГИЯ", "СМ-ЛРГ009165", "22.06.2026"), ("Цемент ЦЕМ I", "НЦ", "00ЦБ-ПР6309", "20.06.2026")]
for i, (m, sup, no, d) in enumerate(V):
    r = 4 + i; v.cell(r, 1, i + 1); v.cell(r, 2, m); v.cell(r, 28, "20-РБУ" if no == "ЦБ-527" else "82"); v.cell(r, 30, sup); v.cell(r, 31, no); v.cell(r, 32, D(d)); v.cell(r, 33, D(d))
vk = os.path.join(tmp, "VK_test.xlsm"); wv.save(vk)
vk2 = os.path.join(tmp, "VK_compressed.xlsx")   # как «сжатый» файл: <v xml:space="preserve">, текст прямо в ячейке (t="str"), без sharedStrings
with zipfile.ZipFile(vk) as zi, zipfile.ZipFile(vk2, "w", zipfile.ZIP_DEFLATED) as zo:
    import re as _re
    sst = zi.read("xl/sharedStrings.xml").decode() if "xl/sharedStrings.xml" in zi.namelist() else ""
    SS = [_re.sub(r"<[^>]+>", "", m) for m in _re.findall(r"<si>(.*?)</si>", sst, _re.S)]
    for it in zi.infolist():
        b = zi.read(it.filename)
        if it.filename.startswith("xl/worksheets/sheet"):
            x = b.decode()
            x = _re.sub(r'<c r="([A-Z]+\d+)"([^>]*?) t="s"([^>]*)><v>(\d+)</v></c>', lambda m: f'<c r="{m.group(1)}"{m.group(2)} t="str"{m.group(3)}><v xml:space="preserve">{SS[int(m.group(4))]}</v></c>', x)
            x = x.replace("<v>", '<v xml:space="preserve">'); b = x.encode()
        zo.writestr(it, b)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(accept_downloads=True, viewport={"width": 1280, "height": 900}); ctx.add_init_script("try{localStorage.setItem('vs_sverka_exp','')}catch(e){}"); pg = ctx.new_page()   # 1.9.114: без исключения поставщиков (его проверяет ui19114)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); sent = []
    pg.on("request", lambda r: sent.append(r.url) if r.method != "GET" else None)
    pg.goto(B + "/sverka.html"); pg.wait_for_timeout(800)
    ok("Страница /sverka.html открывается без входа", pg.query_selector("#go") is not None and "Сверка УПД" in pg.title())
    ok("По умолчанию (1.9.113): «Не считать материалы» пусто, «только проектные» снято; спецификации «РБУ»", pg.input_value("#ex") == "" and not pg.is_checked("#pr") and pg.input_value("#exs") == "РБУ")
    pg.fill("#ex", ""); pg.fill("#exs", "")
    pg.set_input_files("#ecof", vk); pg.set_input_files("#vkf", eco)   # перепутаны местами
    pg.uncheck("#pr"); pg.click("#go"); pg.wait_for_function("/Готово|❌/.test(document.querySelector('#st').textContent)", timeout=120000)
    ok("Готово; файлы перепутаны — программа сама поменяла местами", "Готово" in pg.inner_text("#st") and "ECO_test" in pg.inner_text("#econ"), pg.inner_text("#st"))
    R = pg.evaluate("({eco:ST.R.eco.length,vk:ST.R.vk.length,ok:ST.R.ok,noVk:ST.R.noVk.map(e=>e.no),noEco:ST.R.noEco.map(v=>v.no),typo:ST.R.typo.map(x=>[x.e.no,x.v.no]),notes:ST.R.noVk.map(e=>e.note||'')})")
    ok("ЕСО: 12 документов (11 «Приход собств» + 1 «Приход давал»), ВК: 9 документов (2 строки одного УПД — один)", R["eco"] == 12 and R["vk"] == 9, R)
    ok("Совпало 4: кириллица/латиница «АГАG», знаки «СТ-34670/1» = «СТ/34670/1», давальческий «ДВ-15», «00ЦБ-ПР6309»", R["ok"] == 4, R)
    ok("Опечатки: 14521 ↔ 14251, 100064258 ↔ 100054258, СММ-ЛРГ009165 и …/1 ↔ СМ-ЛРГ009165", sorted(map(tuple, R["typo"])) == [("100064258", "100054258"), ("14521", "14251"), ("СММ-ЛРГ009165", "СМ-ЛРГ009165"), ("СММ-ЛРГ009165/1", "СМ-ЛРГ009165")], R["typo"])
    ok("Нет во входном контроле: 230 (другой поставщик), Комус, Щ-77, 00ЦБ-ПР6308 (соседний номер — не опечатка)", sorted(R["noVk"]) == sorted(["230", "40677845", "Щ-77", "00ЦБ-ПР6308"]), R["noVk"])
    ok("Заметка: «во ВК есть № 230 — другой поставщик»", any("другой поставщик" in n and "Энергетические" in n for n in R["notes"]), R["notes"])
    ok("Нет в ЕСО: ЦБ-527 и 230 другого поставщика", sorted(R["noEco"]) == ["230", "ЦБ-527"], R["noEco"])
    pg.check("#pr"); pg.wait_for_timeout(500)
    ok("«Только проектные» убирает Комус", "40677845" not in pg.evaluate("ST.R.noVk.map(e=>e.no)"))
    pg.fill("#df", "2024-01-01"); pg.dispatch_event("#df", "change"); pg.wait_for_timeout(500)
    ok("Период с 01.01.2024 убирает Щ-77 (2023)", "Щ-77" not in pg.evaluate("ST.R.noVk.map(e=>e.no)"))
    pg.fill("#ex", "цемент, бетон"); pg.dispatch_event("#ex", "change"); pg.wait_for_timeout(500)
    R3 = pg.evaluate("({noVk:ST.R.noVk.map(e=>e.no),skipped:ST.R.skipped,eco:ST.R.eco.length})")
    ok("«Не считать: цемент, бетон» — убраны 00ЦБ-ПР6308 (цемент) и 14521 (бетон)", "00ЦБ-ПР6308" not in R3["noVk"] and R3["skipped"] >= 3, R3)
    pg.fill("#ex", ""); pg.dispatch_event("#ex", "change"); pg.wait_for_timeout(300)
    pg.fill("#exs", "РБУ"); pg.dispatch_event("#exs", "change"); pg.wait_for_timeout(400)
    R4 = pg.evaluate("({typo:ST.R.typo.map(x=>x.e.no),noEco:ST.R.noEco.map(v=>v.no),spec:(ST.R.noVk.find(e=>e.no==='230')||{}).spec})")
    ok("«Не считать спецификации: РБУ» — 14521 (23-РБУ) убран из ЕСО, ЦБ-527 (20-РБУ) из ВК; № спецификации в списке", "14521" not in R4["typo"] and "ЦБ-527" not in R4["noEco"] and R4["spec"] == "82", R4)
    ok("Колонка «№ спец.» на экране", "№ спец." in pg.inner_text("#res"))
    pg.fill("#exs", ""); pg.dispatch_event("#exs", "change"); pg.wait_for_timeout(300)
    with pg.expect_download() as d: pg.click("#xl")
    z = zipfile.ZipFile(d.value.path()); xs = {n: z.read(n).decode() for n in z.namelist() if n.endswith(".xml")}
    allx = "".join(xs.values())
    ok("Excel: 4 листа (Итог, Нет во входном контроле, Нет в ЕСО, Опечатки), цветной, с номерами и «№ спецификации»", len([n for n in xs if n.startswith("xl/worksheets/")]) == 4 and "Опечатки" in allx and "14251" in allx and "ЦБ-527" in allx and "№ спецификации" in allx and "fill" in xs.get("xl/styles.xml", ""))
    ok("Файлы никуда не отправлялись (ни одного POST/PUT)", not sent, sent)
    pg.goto(B + "/sverka.html"); pg.set_input_files("#ecof", eco); pg.set_input_files("#vkf", eco); pg.click("#go"); pg.wait_for_function("/Готово|❌/.test(document.querySelector('#st').textContent)", timeout=60000)
    ok("Два раза ЕСО — понятная ошибка про лист «№ М-15»", "М-15" in pg.inner_text("#st"), pg.inner_text("#st"))
    bad = os.path.join(tmp, "bad.xlsx"); open(bad, "wb").write(b"PK\x03\x04garbage" * 100)
    pg.goto(B + "/sverka.html"); pg.set_input_files("#ecof", bad); pg.set_input_files("#vkf", vk); pg.click("#go"); pg.wait_for_function("/Готово|❌/.test(document.querySelector('#st').textContent)", timeout=60000)
    ok("Повреждённый файл — понятная ошибка", "❌" in pg.inner_text("#st") and ("не открывается" in pg.inner_text("#st") or "повреждён" in pg.inner_text("#st")), pg.inner_text("#st"))
    pg.goto(B + "/sverka.html"); pg.set_input_files("#ecof", eco); pg.set_input_files("#vkf", vk2); pg.uncheck("#pr"); pg.fill("#ex", ""); pg.fill("#exs", ""); pg.click("#go"); pg.wait_for_function("/Готово|❌/.test(document.querySelector('#st').textContent)", timeout=60000)
    R2 = pg.evaluate("({ok:ST.R.ok,typo:ST.R.typo.length,noEco:ST.R.noEco.length,sup:ST.V.docs.filter(v=>v.sup).length})")
    ok("«Сжатый» файл (xml:space, текст в ячейке) — тот же результат, поставщики прочитаны", R2 == {"ok": 4, "typo": 4, "noEco": 2, "sup": 9}, R2)
    ok("Bez JS grešaka", not errs, errs)
    # ukrštanje: плитка в приложении
    SU = json.loads(urllib.request.urlopen(urllib.request.Request(B + "/api/collections/_superusers/auth-with-password", data=json.dumps({"identity": "root@t.local", "password": "Passw0rd1234"}).encode(), headers={"Content-Type": "application/json"})).read())["token"]
    def apij(m, p, b=None, tok=None):
        h = {"Content-Type": "application/json"}; h.update({"Authorization": tok} if tok else {})
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers=h)).read() or b"{}")
        except urllib.error.HTTPError as e: return {"_err": e.code}
    if not apij("GET", "/api/collections/users/records?filter=" + urllib.parse.quote('username="c112kl"'), None, SU).get("items"):
        apij("POST", "/api/collections/users/records", {"username": "c112kl", "email": "c112kl@m.local", "name": "C112", "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    pg.goto(B + "/"); pg.fill("#li", "c112kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    ok("Ukrštanje 🚀 Быстро: плитка «📊 Сверка УПД» есть в списке плиток", pg.evaluate("!!(QK_ACT.sverka&&QK_ACT.sverka[4]())"))
    br.close()
print(f"\nИТОГ 1.9.112: {sum(1 for _, c in RES if c)} из {len(RES)}")
