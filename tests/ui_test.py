#!/usr/bin/env python3
# VELESSTROY 1.9.4 — проверка интерфейса в настоящем браузере (Chrome, headless)
import json, os, sys, time, re
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"
PDF = "/mnt/user-data/uploads/2b75cabb-___________1___6232____02________2026__.pdf"
C = json.load(open("/home/claude/pbtest/ctx.json"))
import urllib.request
def _su():
    r = urllib.request.Request(B + "/api/collections/_superusers/auth-with-password", data=json.dumps({"identity": "root@t.local", "password": "Passw0rd1234"}).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return json.load(urllib.request.urlopen(r))["token"]
_t = _su()
urllib.request.urlopen(urllib.request.Request(B + "/api/collections/upd_docs/records/" + C["uid"], data=json.dumps({"number": "6232-old"}).encode(), headers={"Content-Type": "application/json", "Authorization": _t}, method="PATCH"))
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
SHOT = "/home/claude/pbtest/shots"; os.makedirs(SHOT, exist_ok=True)

with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    def page_for(user, mobile=False):
        ctx = br.new_context(viewport={"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}, locale="ru-RU")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "favicon" not in m.text else None)
        if user:
            pg.goto(B + "/"); pg.fill("#li", user); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500)
        return pg, errs

    # ---- 1. Загрузка УПД через интерфейс (СКК) ----
    pg, errs = page_for("skk1")
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500)
    pg.set_input_files("#updf", PDF)
    seen_page = False; t0 = time.time()
    while time.time() - t0 < 300:
        pg.wait_for_timeout(1500)
        txt = pg.locator("#updp").inner_text() if pg.locator("#updp").count() else ""
        if re.search(r"лист \d+ из 24", txt): seen_page = True
        if "updedit/" in pg.url: break
    ok("UI УПД: виден ход чтения «лист N из 24»", seen_page)
    pg.wait_for_selector("#uerows tr", timeout=30000)
    n = pg.locator("#uerows tr").count()
    ok("UI УПД: в форме 301 строка", n == 301, n)
    heads = pg.locator("#ueform table tr").first.inner_text()
    ok("UI УПД: колонки только № / Наименование / Кол-во / Ед.", re.sub(r"\s+", " ", heads).strip().lower() == "№ наименование кол-во ед.", heads)
    ban = pg.locator(".banner").first.inner_text()
    ok("UI УПД: зелёная сводка «301 … без пропусков … сверено 301 … = Всего к оплате»", "301" in ban and "без пропусков" in ban and "сверено" in ban and "404 134,19" in ban.replace("\u00a0"," ") and "ни одна строка не потеряна" in ban, ban)
    ok("UI УПД: жёлтых предупреждений нет", pg.locator(".banner").count() == 1, pg.locator(".banner").all_inner_texts())
    ok("UI УПД: нет полей ИНН/КПП/Основание/Спецификация в форме", pg.locator("#uei, #uek, #ueb, #uesp, #uet").count() == 0)
    ok("UI УПД: № / дата / поставщик подставлены", pg.input_value("#uen") == "6232" and pg.input_value("#ued") == "2026-11-02" and "Петрол Пайп" in pg.input_value("#ues"),
       (pg.input_value("#uen"), pg.input_value("#ued"), pg.input_value("#ues")))
    r201 = pg.locator("#uerows tr").nth(200)
    ok("UI УПД: строка 201 — наименование и кол-во в своих полях", r201.locator('[data-k="name"]').input_value() == "Переход К 108х4-89х3,5, исп. 2, ст. 20, ГОСТ 17378-2001" and r201.locator('[data-k="qty"]').input_value() == "2",
       (r201.locator('[data-k="name"]').input_value(), r201.locator('[data-k="qty"]').input_value()))
    pg.screenshot(path=SHOT + "/1_upd_form.png")
    # Excel из формы (до сохранения)
    with pg.expect_download() as dl: pg.click("#uexl")
    dl.value.save_as(SHOT + "/upd_draft.xlsx")
    ok("UI Excel (черновик): имя файла UPD_6232_2026-11-02.xlsx", dl.value.suggested_filename == "UPD_6232_2026-11-02.xlsx", dl.value.suggested_filename)
    import openpyxl
    QN = lambda v: float(str(v).split()[0].replace(",", "."))
    QS = lambda n: (str(int(n)) if n == int(n) else str(round(n, 3)).replace(".", ",")) + " шт."
    wb = openpyxl.load_workbook(SHOT + "/upd_draft.xlsx"); ws = wb["Позиции"]
    ok("UI Excel (черновик): 301 строка, № 201 и № 301 — наименование и «кол-во ед.» в одной колонке", ws.cell(206, 1).value == 201 and ws.cell(206, 2).value == "Переход К 108х4-89х3,5, исп. 2, ст. 20, ГОСТ 17378-2001" and ws.cell(206, 3).value == "2 шт." and ws.cell(306, 1).value == 301 and ws.cell(306, 3).value == "43 шт.",
       (ws.cell(206, 1).value, ws.cell(206, 2).value, ws.cell(206, 3).value, ws.cell(306, 1).value, ws.cell(306, 3).value))
    pg.locator("#uerows tr").nth(0).locator('[data-k="qty"]').fill("5")
    with pg.expect_download() as dl2: pg.click("#uexl")
    dl2.value.save_as(SHOT + "/upd_draft2.xlsx")
    ok("UI Excel (черновик): берёт исправленное на экране (кол-во строки 1 = 5)", openpyxl.load_workbook(SHOT + "/upd_draft2.xlsx")["Позиции"].cell(6, 3).value == "5 шт.")
    pg.locator("#uerows tr").nth(0).locator('[data-k="qty"]').fill("2")
    pg.click("#uesave"); pg.wait_for_timeout(2500)
    with pg.expect_download() as dl3: pg.click("#updxl")
    dl3.value.save_as(SHOT + "/upd.xlsx")
    wb = openpyxl.load_workbook(SHOT + "/upd.xlsx"); ws = wb["Позиции"]; sv = wb["Сводка"]
    tot = [r for r in ws.iter_rows(values_only=True) if r[1] and str(r[1]).startswith("ИТОГО")]
    ok("UI Excel (сохранённый УПД): шапка, 300 строк, итог по шт = сумме строк", ws["A1"].value == "УПД № 6232 от 02.11.2026" and "Петрол Пайп" in ws["A2"].value and tot and tot[0][2] == QS(sum(QN(ws.cell(r, 3).value) for r in range(6, 307))), (ws["A1"].value, tot))
    ok("UI Excel: лист «Сводка» — одинаковые наименования сложены, сумма та же", sv.max_row - 5 < 300 and QS(sum(QN(sv.cell(r, 3).value) for r in range(6, sv.max_row + 1))) == tot[0][2], (sv.max_row, ))
    ok("UI Excel: закреплена шапка и стоит фильтр", ws.freeze_panes == "A6" and ws.auto_filter.ref == "A5:C306", (ws.freeze_panes, ws.auto_filter.ref))
    ok("UI УПД: сохранён, открыт просмотр", "#/upd/" in pg.url, pg.url)
    body = pg.locator("#main").inner_text()
    ok("UI УПД: в просмотре «Позиции (301)», без колонок цены", "Позиции (301)" in body and "Цена" not in pg.locator("#main table").last.inner_text(), body[:200])
    upd_id = pg.url.split("/")[-1]
    # ---- 2. Акт из УПД: выбор позиций, поля на своих местах ----
    pg.click("#updact"); pg.wait_for_timeout(2500)
    ok("UI Акт: при 301 позиции сразу открыт выбор позиций", pg.locator("#modal #piall").count() == 1)
    pg.fill("#piq", "108х4-89"); pg.wait_for_timeout(300)
    pg.check("#piall"); checked = pg.locator("#modal [data-pi]:checked").count()
    ok("UI Акт: фильтр + «Отметить все» отмечают только найденное", checked == 1, checked)
    pg.click("#modal #mok"); pg.wait_for_timeout(500)
    rows = pg.locator("[data-ar]")
    ok("UI Акт: добавлена 1 строка", rows.count() == 1, rows.count())
    mat = rows.first.locator('[data-k="material"]').input_value(); vol = rows.first.locator('[data-k="volume"]').input_value(); code = rows.first.locator('[data-k="code"]').input_value()
    ok("UI Акт: «Наименование материала» = позиция УПД (не «УПД 6232»)", mat == "Переход К 108х4-89х3,5, исп. 2, ст. 20, ГОСТ 17378-2001", mat)
    ok("UI Акт: «Объём» = 2 шт. (кол-во и ед. изм. одной колонкой)", vol == "2 шт.", vol)
    ok("UI Акт: «Шифр РД» не заполнен номером спецификации", "спецификац" not in code.lower(), code)
    ok("UI Акт: строка «полученных по накладной» = УПД 6232 от 02.11.2026 + поставщик", pg.input_value("#ael").startswith("УПД 6232 от 02.11.2026"), pg.input_value("#ael"))
    pg.click("#aeaddw"); pg.wait_for_timeout(300)
    w = pg.locator("[data-ar]").nth(1).locator('[data-k="material"]').input_value()
    ok("UI Акт: «＋ Строка на весь УПД» — наименования материалов, а не номер УПД", not w.startswith("УПД") and "Тройник" in w and "наим." in w, w)
    pg.fill("#ae1", "Инженер ОСК Логачев В.И."); pg.fill("#aes", 'ООО "А1 Петрол Пайп"')
    pg.screenshot(path=SHOT + "/2_act_form.png", full_page=False)
    pg.click("#aesave"); pg.wait_for_timeout(2500)
    ok("UI Акт: сохранён", "#/skkact/" in pg.url, (pg.url, pg.locator(".toast, #toast").all_inner_texts() if pg.locator(".toast, #toast").count() else ""))
    ok("UI УПД+Акт: ошибок JS нет", not errs, errs)

    # ---- 3. Маленький УПД (≤3 позиций): строки акта сразу из позиций ----
    pg2, errs2 = page_for("skk1")
    pg2.goto(B + "/#/skk"); pg2.wait_for_timeout(1200)
    pg2.click("#updman"); pg2.wait_for_timeout(1500)
    pg2.fill("#uen", "УТ-4361"); pg2.fill("#ued", "2026-11-08"); pg2.fill("#ues", 'ООО "А1 Петрол Пайп"')
    pg2.click("#ueadd"); pg2.locator("#uerows tr").last.locator('[data-k="name"]').fill("Труба 57х3,5 ГОСТ 10704-91"); pg2.locator("#uerows tr").last.locator('[data-k="qty"]').fill("12"); pg2.locator("#uerows tr").last.locator('[data-k="unit"]').fill("м")
    pg2.click("#uesave"); pg2.wait_for_timeout(2000)
    pg2.click("#updact"); pg2.wait_for_timeout(2500)
    r = pg2.locator("[data-ar]")
    ok("UI Акт (малый УПД): 1 строка без окна выбора", r.count() == 1 and pg2.locator("#modal").count() == 0, r.count())
    ok("UI Акт (малый УПД): наименование «Труба…», объём «12 м»", r.first.locator('[data-k="material"]').input_value() == "Труба 57х3,5 ГОСТ 10704-91" and r.first.locator('[data-k="volume"]').input_value() == "12 м",
       (r.first.locator('[data-k="material"]').input_value(), r.first.locator('[data-k="volume"]').input_value()))
    pg2.screenshot(path=SHOT + "/3_act_small.png")
    ok("UI малый УПД: ошибок JS нет", not errs2, errs2)

    # ---- 4. Руководитель: личные ссылки ----
    pg3, errs3 = page_for("boss")
    pg3.goto(B + "/#/topic/" + C["tid"]); pg3.wait_for_timeout(2000)
    ok("UI Тема: кнопка «Личные ссылки участникам»", pg3.locator("#tplink").count() == 1)
    pg3.click("#tplink"); pg3.wait_for_timeout(1200)
    mtxt = pg3.locator("#modal").inner_text()
    ok("UI Ссылки: окно со списком участников", "Иванов" in mtxt and "Сидоров" in mtxt, mtxt[:300])
    if pg3.locator("#modal [data-tln1]").count():
        pg3.locator("#modal [data-tln1]").first.click(); pg3.wait_for_timeout(1200)
    ok("UI Ссылки: после создания видны «Копировать / Telegram / WhatsApp / Отключить»", pg3.locator("#modal [data-tlc]").count() >= 1 and pg3.locator("#modal [data-tlr]").count() >= 1)
    href = pg3.locator('#modal a[href*="wa.me"]').first.get_attribute("href")
    ok("UI Ссылки: WhatsApp-ссылка ведёт на /z.html?t=…", "z.html%3Ft%3D" in href, href)
    pg3.screenshot(path=SHOT + "/4_links_modal.png")
    tok = re.search(r"z\.html%3Ft%3D([A-Za-z0-9]+)", href).group(1)
    ok("UI Тема: ошибок JS нет", not errs3, errs3)

    # ---- 5. Страница участника (телефон) ----
    pz, errsz = page_for(None, mobile=True)
    pz.goto(B + "/z.html?t=" + tok); pz.wait_for_timeout(1500)
    zt = pz.locator("#m").inner_text()
    ok("z.html: открыта без входа, тема и «Вы вошли как»", "Поставка отводов" in zt and "Вы вошли как" in zt, zt[:200])
    ok("z.html: нет меню основной программы", pz.locator("nav, .nav, #nav").count() == 0)
    inp = pz.locator("[data-in]").first
    if inp.count():
        inp.fill("Тест с телефона"); pz.locator("[data-send]").first.click(); pz.wait_for_timeout(1500)
        ok("z.html: сообщение отправлено и видно", "Тест с телефона" in pz.locator("#m").inner_text())
    else:
        ok("z.html: поле сообщения есть", False, zt[:300])
    cb = pz.locator("[data-stage]").first
    if cb.count() and not cb.is_disabled():
        before = cb.is_checked(); cb.click(); pz.wait_for_timeout(1500)
        ok("z.html: этап переключается", pz.locator("[data-stage]").first.is_checked() != before)
    pz.fill("#fq", "108х4"); pz.click("#fb"); pz.wait_for_timeout(1500)
    ok("z.html: поиск материалов показывает УПД 6232", "УПД № 6232" in pz.locator("#m").inner_text())
    pz.screenshot(path=SHOT + "/5_z_mobile.png", full_page=True)
    ok("z.html: ошибок JS нет", not errsz, errsz)
    # отключение ссылки → страница сообщает
    pg3.locator("#modal [data-tlr]").first.click() if False else None

    # ---- 6. Участник согласований в самой программе — по-прежнему только темы ----
    pc, errsc = page_for("coord1")
    pc.goto(B + "/#/skk"); pc.wait_for_timeout(1500)
    ok("Программа (coord): переадресация на темы", "#/topics" in pc.url, pc.url)
    ok("Программа (coord): ошибок JS нет", not errsc, errsc)
    br.close()
print("\nИТОГ UI: прошло %d из %d" % (sum(1 for r in RES if r[1]), len(RES)))
sys.exit(0 if all(r[1] for r in RES) else 1)
