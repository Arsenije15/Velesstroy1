#!/usr/bin/env python3
# VELESSTROY 1.9.9 — акт СКК как на бланке (объединённые ячейки, «Приложение», «5 шт.»), правка на листе
import json, os, re, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
iss = "Отсутствуют документы качества. Требование СП 48.13330.2019 п. 9.1.7"
dec = "Предоставить оригиналы сопроводительной документации"
rows = [{"material": "Монтажная петля ПМ2 (тобщ.=3077,16 кг)", "volume": "5 шт.", "code": "Заявка № 132301-УХБО ТК № 26 от 30.09.2026", "issue": iss, "decision": dec},
        {"material": "Монтажная петля ПМ3 (тобщ.=1033,96 кг)", "volume": "2 шт.", "code": "Заявка № 132301-УХБО ТК № 26 от 30.09.2026", "issue": iss, "decision": dec},
        {"material": "Монтажная петля ПМ4 (тобщ.=523,16 кг)", "volume": "1 шт.", "code": "Заявка № 132301-УХБО ТК № 26 от 30.09.2026", "issue": iss, "decision": dec},
        {"material": "Лист 3х1250х2500 ст.3", "volume": "0,075 т.", "code": "ВС.24.П0-Э1.2-РД-ЭЦ-ЭС", "issue": "Другое", "decision": dec}]
a = api("POST", "/api/vs/skk/act/save", {"number": "П-1228", "date": "2026-10-29", "supplier": 'ООО "А1 Петрол Пайп"', "upds": [C["uid"]], "upd_line": "УПД 541; 542 от 28.10.2026 ООО \"ТК МЕТКОНЦЕПТ\"",
        "appendix": "фото 001; фото 002; чертёж 4504-КМД-162", "rows": rows}, T["skk1"])
ok("API: акт П-1228 с «Приложением» сохранён", a.get("id"), a)
rec = api("GET", "/api/collections/skk_acts/records/" + a.get("id", "x"), None, T["admin"])
ok("API: «Приложение» хранится", rec.get("appendix") == "фото 001; фото 002; чертёж 4504-КМД-162", rec.get("appendix"))
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "skk1"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500)
    ok("Объём: qtyUnit «5 шт.», «0,075 т.», «12,5 м»", pg.evaluate('[qtyUnit(5,"шт"),qtyUnit("0.075","т"),qtyUnit(12.5,"м"),qtyUnit(3,"шт.")].join("|")') == "5 шт.|0,075 т.|12,5 м|3 шт.")
    pg.goto(B + "/#/skkact/" + a["id"]); pg.wait_for_timeout(1500)
    ok("Просмотр акта: видно «Приложение»", "Приложение: фото 001" in pg.locator("#main").inner_text())
    pg.click("#actpr"); pg.wait_for_timeout(800)
    tb = pg.locator("#prt table.ap-t")
    ok("Печать: 4 строки, без пустых строк-заглушек", tb.locator("tbody tr").count() == 4, tb.locator("tbody tr").count())
    ok("Печать (по умолчанию, как П-1030): в каждой строке свой шифр, несоответствие и решение — без объединения", tb.locator("td[rowspan]").count() == 0 and all(tb.locator("tbody tr").nth(i).locator("td").count() == 7 for i in range(4)))
    pg.check("#pfMg"); pg.wait_for_timeout(300)
    ok("Печать с галочкой «Объединять»: шифр и несоответствие у 3 петель — rowspan 3, решение у всех 4 — rowspan 4", tb.locator('td[rowspan="3"]').count() == 2 and tb.locator('td[rowspan="4"]').count() == 1, (tb.locator('td[rowspan="3"]').count(), tb.locator('td[rowspan="4"]').count()))
    pg.uncheck("#pfMg"); pg.wait_for_timeout(300)
    ok("Печать: галочку сняли — снова в каждой строке свой шифр", tb.locator("td[rowspan]").count() == 0)
    ok("Печать: в строке листа своя ячейка шифра (не объединена с петлями)", "ВС.24.П0-Э1.2-РД-ЭЦ-ЭС" in tb.locator("tbody tr").nth(3).inner_text())
    ok("Печать: объём одной колонкой «5 шт.» / «0,075 т.»", tb.locator("tbody tr").nth(0).locator("td").nth(2).inner_text() == "5 шт." and tb.locator("tbody tr").nth(3).locator("td").nth(2).inner_text() == "0,075 т.")
    pt = pg.locator("#prt .pf").inner_text()
    ok("Печать: под таблицей «Приложение», потом строка УПД, потом Заключение", pt.index("фото 001; фото 002") < pt.rindex("УПД 541; 542") < pt.index("Заключение"), pt[-500:])
    ok("Печать: лист можно править перед печатью (contenteditable)", pg.locator('#prt .pf[contenteditable="true"]').count() == 1)
    pg.locator("#prt table.ap-t tbody tr").nth(0).locator("td").nth(1).click()
    pg.keyboard.press("End"); pg.keyboard.type(" ИСПР")
    ok("Печать: правка на листе видна", "ИСПР" in pg.locator("#prt table.ap-t").inner_text())
    pg.click("#pfX"); pg.wait_for_timeout(300)
    rec = api("GET", "/api/collections/skk_acts/records/" + a["id"], None, T["admin"])
    ok("Печать: правка на листе не меняет сохранённый акт", "ИСПР" not in json.dumps(rec, ensure_ascii=False))
    # редактор: поле «Приложение», «Объём (кол-во и ед. изм.)»
    pg.goto(B + "/#/skkactedit/" + a["id"]); pg.wait_for_timeout(1500)
    ok("Редактор: поле «Приложение» с сохранённым текстом", pg.locator("#aeap").input_value() == "фото 001; фото 002; чертёж 4504-КМД-162")
    ok("Редактор: «Объём (кол-во и ед. изм.)» одним полем", pg.locator("label.f", has_text="Объём (кол-во и ед. изм.)").count() == 4)
    pg.fill("#aeap", "Согласно приложению.")
    pg.locator('[data-ar="0"] [data-k="volume"]').fill("6 шт.")
    pg.click("#aesave"); pg.wait_for_timeout(1500)
    rec = api("GET", "/api/collections/skk_acts/records/" + a["id"], None, T["admin"])
    ok("Редактор: изменённые «Приложение» и объём сохранены", rec.get("appendix") == "Согласно приложению." and rec["rows"][0]["volume"] == "6 шт.", (rec.get("appendix"), rec["rows"][0].get("volume")))
    # новый акт — «Приложение» по умолчанию
    pg.goto(B + "/#/skkactedit/new"); pg.wait_for_timeout(1500)
    ok("Новый акт: «Приложение» по умолчанию «Согласно приложению.»", pg.locator("#aeap").count() == 1 and pg.locator("#aeap").input_value() == "Согласно приложению.")
    ok("Новый акт: представители ОСК / склада / ОМТС заполнены", all(pg.locator(x).input_value().strip() for x in ["#ae1", "#ae2", "#ae3"]), [pg.locator(x).input_value() for x in ["#ae1", "#ae2", "#ae3"]])
    # Excel акта — «Приложение» (перекрёстно с выгрузкой)
    pg.goto(B + "/#/skkact/" + a["id"]); pg.wait_for_timeout(1500)
    with pg.expect_download() as dl: pg.click("#actxl")
    dl.value.save_as("/home/claude/pbtest/shots/act199.xlsx")
    import openpyxl
    ws = openpyxl.load_workbook("/home/claude/pbtest/shots/act199.xlsx").active
    vals = [[c for c in r] for r in ws.iter_rows(values_only=True)]
    ok("Перекрёстно Excel акта: строка «Приложение» и объём «6 шт.»", any(r[0] == "Приложение" and r[1] == "Согласно приложению." for r in vals) and any(r[2] == "6 шт." for r in vals))
    # 1.9.11: большой акт (79 строк, как П-1317) — таблица начинается на 1-й странице, в каждой строке свой шифр/несоответствие/решение
    big = [{"material": f"Отвод 90, 26,9х3,2 поз {i+1}", "volume": "2 шт", "code": "ВС.24.П0-Э1.4-РД-В1-ОВ1" if i < 40 else "ВС.24.П0-Э1.5-РД-V1-ОВ1", "issue": "Отсутствуют документы качества", "decision": "Предоставить оригиналы"} for i in range(79)]
    b = api("POST", "/api/vs/skk/act/save", {"number": "П-1317", "date": "2026-11-11", "supplier": 'ООО "А1 Петрол Пайп"', "upds": [C["uid"]], "upd_line": "УПД 6232 от 02.11.2026", "rows": big}, T["skk1"])
    pg.goto(B + "/#/skkact/" + b["id"]); pg.wait_for_timeout(1500)
    rp = api("GET", "/api/collections/skk_acts/records/" + b["id"], None, T["admin"])
    pg.click("#actpr"); pg.wait_for_timeout(800); pg.emulate_media(media="print")
    pg.evaluate("document.body.classList.add('printing')")
    pg.pdf(path="/home/claude/pbtest/shots/p1317.pdf", format="A4", print_background=True)
    pg.emulate_media(media="screen")
    import subprocess
    pages = subprocess.run(["pdftotext", "-layout", "/home/claude/pbtest/shots/p1317.pdf", "-"], capture_output=True, text=True).stdout.split("\f")
    pages = [x for x in pages if x.strip()]
    ok("PDF большого акта: таблица начинается на 1-й странице (поз. 1 на стр. 1)", "поз 1" in pages[0], pages[0][-400:])
    ok("PDF большого акта: «Несоответствие» в каждой из 79 строк", sum(x.count("Отсутствуют документы") for x in pages) == 79, sum(x.count("Отсутствуют документы") for x in pages))
    ok("PDF большого акта: шифр в каждой строке", sum(x.count("ОВ1") for x in pages) == 79, sum(x.count("ОВ1") for x in pages))
    # переименование колонки в Настройках → печать
    pa = ctx.new_page(); pa.goto(B + "/"); pa.evaluate("localStorage.clear()"); pa.goto(B + "/")
    ok("Без ошибок JS", not errs, errs)
    br.close()
# переименовать «Объём» в строке акта и проверить шапку печати
defs = api("GET", "/api/vs/fields", None, T["admin"])
vol = None
for d in (defs.get("defs", {}).get("act_row") or []):
    if d.get("builtin") and d.get("key") == "volume": vol = d
r = api("POST", "/api/vs/fields/save", {"form": "act_row", "builtin": True, "key": "volume", "label": "Кол-во, ед. изм.", **({"id": vol["id"]} if vol and vol.get("id") else {})}, T["admin"])
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    pg = br.new_page(); pg.goto(B + "/"); pg.fill("#li", "skk1"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500)
    pg.goto(B + "/#/skkact/" + a["id"]); pg.wait_for_timeout(1500); pg.click("#actpr"); pg.wait_for_timeout(800)
    h = pg.locator("#prt table.ap-t thead").inner_text()
    ok("Настройки: переименованная колонка «Кол-во, ед. изм.» в шапке печати", "Кол-во, ед. изм." in h, (r, h))
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
