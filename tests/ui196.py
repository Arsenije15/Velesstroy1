#!/usr/bin/env python3
# VELESSTROY 1.9.6 — проверка новых функций в настоящем браузере (Chrome, headless)
import json, os, sys, time, re, urllib.request
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
import openpyxl
B = "http://127.0.0.1:8099"
SPEC = "/mnt/user-data/uploads/787afd72-410003.C____104_____05.10.2026___________1.xlsx"
C = json.load(open("/home/claude/pbtest/ctx.json")); C6 = json.load(open("/home/claude/pbtest/ctx196.json"))
SHOT = "/home/claude/pbtest/shots"; os.makedirs(SHOT, exist_ok=True)
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = tok
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers=h)
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_b": e.read()[:300]}
T = C["tokens"]
# заявка с заявителем (для Excel)
api("POST", "/api/vs/request/create", {"number": "6841", "object": 'ОП "Геленджик Марина"', "recipient": "Попович", "items": [{"material": "Фланец 159", "qty_ordered": 2, "unit": "шт"}]}, T["admin"])

with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    def page_for(user, mobile=False):
        ctx = br.new_context(viewport={"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "favicon" not in m.text and "404" not in m.text and "410" not in m.text else None)
        if user:
            pg.goto(B + "/"); pg.fill("#li", user); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500)
        return pg, errs

    # ---- 1. Спецификация к УПД → акт ----
    pg, errs = page_for("skk1")
    ups = api("GET", "/api/collections/upd_docs/records?filter=" + urllib.request.quote('number="6232"'), None, T["admin"])["items"]
    uid = ups[0]["id"]
    pg.goto(B + "/#/upd/" + uid); pg.wait_for_timeout(2000)
    pg.set_input_files("#updspec", SPEC); pg.wait_for_timeout(3000)
    body = pg.locator("#main").inner_text()
    ok("UI Спецификация: загружена из Excel в просмотре УПД (видно «спец. поз.» и шифр)", "спец. поз. 1" in body and "ВС.24.П0-Э1.4-РД-В2С-ОВ1" in body, body[:300])
    pg.click("#updact"); pg.wait_for_timeout(2500)
    pg.fill("#piq", "отвод 159х4,5 90"); pg.wait_for_timeout(300)
    vis = pg.locator("#modal [data-pil]:visible").count()
    ok("UI Акт: фильтр позиций — слова в любом порядке («отвод 159х4,5 90»)", vis >= 1, vis)
    pg.locator("#modal [data-pil]:visible [data-pi]").first.check(); pg.click("#modal #mok"); pg.wait_for_timeout(500)
    r = pg.locator("[data-ar]").first
    code = r.locator('[data-k="code"]').input_value(); mat = r.locator('[data-k="material"]').input_value()
    ok("UI Акт: шифр РД = шифр объекта из спецификации (поз. 303: ВС.24.П0-Э1.5-РД-V12C-ОВ1)", code == "ВС.24.П0-Э1.5-РД-V12C-ОВ1", code)
    ok("UI Акт: наименование — по спецификации поставщика (кол. D)", "159х4,5" in mat and mat.startswith("Отвод 90"), mat)
    pg.screenshot(path=SHOT + "/6_act_spec.png")
    ok("UI Спецификация/акт: ошибок JS нет", not errs, errs)

    # ---- 2. Поиск: слова не рядом; файлы поставщиков ----
    pa, errsa = page_for("admin")
    pa.goto(B + "/#/topics"); pa.wait_for_timeout(1500)
    pa.fill("#hubq", "отвод 159"); pa.click("#hubb"); pa.wait_for_timeout(2500)
    t1 = pa.locator("#hub").inner_text()
    ok("UI Поиск: «отвод 159» находит УПД 6232 (слова в названии не рядом)", "УПД № 6232" in t1, t1[:300])
    pa.fill("#hubq", "упд 6232"); pa.click("#hubb"); pa.wait_for_timeout(2500)
    pa.click('[data-hubt="files"]'); pa.wait_for_timeout(500)
    t2 = pa.locator("#hub").inner_text()
    ok("UI Файлы поставщиков: найден «УПД 6232 от 02.11.2026.pdf» с папкой и учётчицей", "УПД 6232 от 02.11.2026.pdf" in t2 and "Ольга" in t2 and "Открыть" in t2, t2[:300])
    pa.screenshot(path=SHOT + "/7_files_search.png")
    # пользователи: группа
    pa.goto(B + "/#/users"); pa.wait_for_timeout(1500)
    ok("UI Пользователи: колонка «Группа (задачи)»", "ГРУППА" in pa.locator("#main table").first.inner_text().upper())
    pa.locator('[data-ue]').first.click(); pa.wait_for_timeout(500)
    ok("UI Пользователи: в форме выбор группы (6 групп)", pa.locator("#modal #ug option").count() == 7)
    pa.locator("#modal [data-close]").first.click()
    # ресурсы: общая доска
    pa.goto(B + "/#/resources"); pa.wait_for_timeout(1500)
    pa.click("#rSite"); pa.wait_for_timeout(1200)
    ok("UI Ресурсы: окно общей ссылки склада со ссылкой s.html", "s.html?t=" in pa.locator("#modal input[readonly]").input_value())
    pa.locator("#modal [data-close]").first.click()
    # заявки → Excel: заявитель в листе «Позиции»
    pa.goto(B + "/#/requests"); pa.wait_for_timeout(2000); pa.click('[data-rs="all"]'); pa.wait_for_timeout(1500)   # 1.9.22: новые заявки — «на почте», не в «Открытых»
    with pa.expect_download() as dl: pa.click("#rqx")
    dl.value.save_as(SHOT + "/zayavki.xlsx")
    wb = openpyxl.load_workbook(SHOT + "/zayavki.xlsx"); ws = wb["Позиции"]
    ok("UI Заявки Excel: в «Позиции» колонка «Заявитель (получатель)» = Попович", ws.cell(1, 4).value == "Заявитель (получатель)" and ws.cell(2, 4).value == "Попович", (ws.cell(1, 4).value, ws.cell(2, 4).value))
    ok("UI Пользователи/Ресурсы/Заявки: ошибок JS нет", not errsa, errsa)

    # ---- 3. Акт: печать без служебной строки ----
    acts = api("GET", "/api/collections/skk_acts/records?perPage=1&sort=-created", None, T["admin"])["items"]
    pa.goto(B + "/#/skkact/" + acts[0]["id"]); pa.wait_for_timeout(1500)
    pa.click("#actpr"); pa.wait_for_timeout(800)
    pt = pa.locator("#prt").inner_text()
    ok("UI Печать акта: нет «Сформировано в системе»", "АКТ №" in pt and "Сформировано в системе" not in pt, pt[-200:])
    css = pa.evaluate("document.getElementById('prtcss').textContent")
    ok("UI Печать акта: поля страницы 0 — браузер не печатает «ВЕЛЕССТРОЙ — Склад», дату и адрес", "@page{size:A4 portrait;margin:0}" in css and ".pgsp{height:10mm}" in css, css[:120])
    pa.evaluate("window.print=()=>{window.__t=document.title}"); pa.click("#pfGo"); pa.wait_for_timeout(200)
    ok("UI Печать акта: имя PDF-файла = «Акт № … от …», не «ВЕЛЕССТРОЙ — Склад»", (pa.evaluate("window.__t") or "").startswith("Акт № "), pa.evaluate("window.__t"))

    # ---- 4. Тема: участник (подрядчик) управляет ----
    pc, errsc = page_for("coord1")
    pc.goto(B + "/#/topic/" + C6["t2"]); pc.wait_for_timeout(2000)
    ok("UI Тема (подрядчик-участник): кнопки «Изменить», «Новый участник», «Личные ссылки», «＋ Подтема»", all(pc.locator(s).count() == 1 for s in ["#tped", "#tpnu", "#tplink", "#sbnew"]))
    pc.click("#sbnew"); pc.wait_for_timeout(1500)
    ok("UI Подтема: группы «＋ Руководители / Склад / ОГИ / ОМТС / СКК / Подрядчики»", pc.locator("#modal [data-grp]").count() >= 5, pc.locator("#modal [data-grp]").all_inner_texts())
    pc.click('#modal [data-grp="ruk"]')
    nr = pc.locator('#modal [data-mem][data-g="ruk"]:checked').count()
    ok("UI Подтема: «＋ Руководители» отмечает всю группу", nr == pc.locator('#modal [data-mem][data-g="ruk"]').count() and nr >= 2, nr)
    pc.fill("#sbt", "Согласовать с руководством"); pc.locator('#sbst [data-k="name"]').first.fill("Подписать")
    pc.click("#modal #mok"); pc.wait_for_timeout(1500)
    ok("UI Подтема: сохранена подрядчиком", "Согласовать с руководством" in pc.locator("#main").inner_text())
    pc.click("#tpnu"); pc.wait_for_timeout(500)
    pc.fill("#nmn", "Сидоренко Анна"); pc.select_option("#nmg", "omts"); pc.click("#modal #mok"); pc.wait_for_timeout(1500)
    ok("UI Новый участник: создан, показана личная ссылка", "z.html?t=" in pc.locator("#modal input[readonly]").input_value())
    pc.screenshot(path=SHOT + "/8_new_member.png")
    pc.locator("#modal [data-close]").first.click(); pc.wait_for_timeout(800)
    pc.click("#tplink"); pc.wait_for_timeout(1500)
    ok("UI Ссылки (подрядчик): окно со списком участников и группами", "Сидоренко Анна" in pc.locator("#modal").inner_text() and "ОМТС" in pc.locator("#modal").inner_text())
    pc.locator("#modal [data-close]").first.click()
    ok("UI Тема (подрядчик): ошибок JS нет", not errsc, errsc)

    # ---- 5. z.html: участник по ссылке ----
    pz, errsz = page_for(None, mobile=True)
    pz.goto(B + "/z.html?t=" + C6["nu"]); pz.wait_for_timeout(1500)
    ok("z.html: кнопки «Участники и ссылки» и «＋ Подтема»", pz.locator("#zpeople").count() == 1 and pz.locator("#zsub").count() == 1)
    pz.click("#zsub"); pz.wait_for_timeout(1200)
    pz.fill("#st", "Подтема с телефона"); pz.locator('#sst [data-k="name"]').first.fill("Сделать")
    pz.click('#modal [data-grp="skk"]'); pz.click("#sok"); pz.wait_for_timeout(1500)
    ok("z.html: подтема создана со страницы ссылки", "Подтема с телефона" in pz.locator("#m").inner_text())
    pz.click("#zpeople"); pz.wait_for_timeout(1200)
    pz.locator("#modal [data-lk]").first.click(); pz.wait_for_timeout(1200)
    ok("z.html: ссылка другому участнику — копировать / Telegram / WhatsApp", "z.html?t=" in pz.locator("#modal [data-out] input").first.input_value())
    pz.screenshot(path=SHOT + "/9_z_people.png")
    ok("z.html: ошибок JS нет", not errsz, errsz)

    # ---- 6. s.html: общая доска склада (телефон) ----
    ps, errss = page_for(None, mobile=True)
    ps.goto(B + "/s.html?t=" + C6["TS"]); ps.wait_for_timeout(1500)
    ok("s.html: при первом входе спрашивает имя", ps.locator("#nm").count() == 1)
    ps.fill("#nm", "Мастер Сидоров"); ps.click("#nmok"); ps.wait_for_timeout(400)
    ps.click("#add"); ps.wait_for_timeout(500)
    ps.fill("#ft", "Автокран 50 т"); ps.fill("#fw", "ООО Подъём"); ps.fill("#fp", "Корпус В2, северная сторона")
    ps.fill("#fa", "2030-01-10T08:00"); ps.fill("#fb", "2030-01-10T17:00")
    ps.set_input_files("#fph", SHOT + "/5_z_mobile.png"); ps.click("#fok"); ps.wait_for_timeout(2500)
    txt = ps.locator("#m").inner_text()
    ok("s.html: запись добавлена в «Дальше — план и брони» с фото и именем", "Автокран 50 т" in txt and "Мастер Сидоров" in txt and ps.locator(".ph img").count() >= 1, txt[:400])
    ok("s.html: сводка «Кто когда занят» — кран свободен, дальше 10.01 08:00", "Автокран 50 т" in ps.locator(".sum").inner_text() and "свободен" in ps.locator(".sum").inner_text(), ps.locator(".sum").inner_text()[:300])
    ps.locator("[data-done]").first.click(); ps.wait_for_timeout(1500)
    ok("s.html: «✔ Закончил» переносит в «Закончили»", "Закончил" in ps.locator("#m").inner_text())
    ps.screenshot(path=SHOT + "/10_site_board.png", full_page=True)
    ok("s.html: ошибок JS нет", not errss, errss)
    br.close()
print("\nИТОГ UI 1.9.6: прошло %d из %d" % (sum(1 for r in RES if r[1]), len(RES)))
sys.exit(0 if all(r[1] for r in RES) else 1)
