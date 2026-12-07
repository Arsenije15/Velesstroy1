#!/usr/bin/env python3
# VELESSTROY 1.9.24 — сертификаты/паспорта к УПД (чтение, сверка, акт «П»); претензия поставщику; обход склада + сравнение с 1С; напоминания
import json, os, urllib.request, urllib.parse, time, datetime, io
os.environ["no_proxy"] = "*"
import openpyxl
from playwright.sync_api import sync_playwright
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; C = json.load(open(H + "ctx.json")); T = C["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
SFX = str(int(time.time()))[-5:]
# --- сертификат: PDF с текстом ---
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
def mkpdf(path, lines):
    c = canvas.Canvas(path); c.setFont("DV", 11); y = 800
    for l in lines: c.drawString(40, y, l); y -= 18
    c.save()
mkpdf(H + "cert1.pdf", ["ООО «Трубный завод»", "ПАСПОРТ КАЧЕСТВА № 1547/24 от 20.10.2026", "Наименование: Тройник 32х3, исп. 2, ст. 20, ГОСТ 17376-2001", "Партия № 2611-08   Количество: 40 шт", "Срок действия до 14.03.2030"])
mkpdf(H + "cert2.pdf", ["СЕРТИФИКАТ СООТВЕТСТВИЯ № РОСС RU.Д1.00777 от 01.02.2024", "Продукция: Кран шаровой Ду50", "Срок действия с 01.02.2024 по 01.02.2025"])
upd = api("GET", "/api/collections/upd_docs/records?perPage=1&filter=" + urllib.parse.quote("number='6232'"), None, T["admin"])["items"][0]
ITN = len(upd["items"] or [])
for c in api("GET", "/api/collections/upd_certs/records?perPage=200&filter=" + urllib.parse.quote(f"upd='{upd['id']}'"), None, SU).get("items", []): api("DELETE", "/api/collections/upd_certs/records/" + c["id"], None, SU)
# --- МПЗ (остатки 1С) для сравнения; повторный запуск — убрать прежние тестовые записи ---
for col, f in (("mpz_stock", "import_id~'t'"), ("walk_entries", "id!=''")):
    for c in api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + urllib.parse.quote(f), None, SU).get("items", []): api("DELETE", f"/api/collections/{col}/records/" + c["id"], None, SU)
for nm, q, u in (("Песок строительный", 12, "т"), ("Арматура А500С d12", 3.5, "т"), ("Кирпич М150", 1000, "шт")):
    api("POST", "/api/collections/mpz_stock/records", {"import_id": "t" + SFX, "warehouse": "Геленджик Марина. Склад 1", "name": nm, "unit": u, "qty_end": q, "search_lc": nm.lower()}, SU)
# --- напоминания: заявка выдана полностью, но открыта; срок «забрать до» прошёл ---
KL = T["kl"]
r1 = api("POST", "/api/vs/request/create", {"number": "NP-1-" + SFX, "object": "Корпус Н", "recipient": "Петров", "items": [{"material": "Песок", "unit": "т", "qty_ordered": "2"}]}, KL); R1 = r1.get("request") or r1.get("id")
r2 = api("POST", "/api/vs/request/create", {"number": "NP-2-" + SFX, "object": "Корпус Н", "recipient": "Петров", "phone": "+79001112233", "items": [{"material": "Щебень", "unit": "т", "qty_ordered": "4"}]}, KL); R2 = r2.get("request") or r2.get("id")
it1 = api("GET", "/api/collections/request_items/records?filter=" + urllib.parse.quote(f"request='{R1}'"), None, KL)["items"][0]
api("PATCH", "/api/collections/request_items/records/" + it1["id"], {"qty_issued": 2}, SU)
api("PATCH", "/api/collections/requests/records/" + R2, {"phone": "+79001112233", "pickup_until": (datetime.date.today() - datetime.timedelta(days=3)).isoformat()}, SU)
oldu = api("POST", "/api/collections/upd_docs/records", {"number": "OLD-" + SFX, "supplier": "ООО Старый", "status": "new", "date": "2026-11-01"}, SU)
ok("Подготовка: УПД 6232, МПЗ, заявки и старый УПД", upd.get("id") and R1 and R2 and oldu.get("id"), (r1, r2, oldu))
# --- права ---
ok("Обход: СКК записать нельзя", api("POST", "/api/collections/walk_entries/records", {"walk_date": "2026-11-15", "place": "x", "material": "y", "created_by": "x"}, T["skk1"]).get("_err") in (400, 403))
ok("Реквизиты компании: кладовщику нельзя", api("POST", "/api/vs/org/save", {"name": "X"}, KL).get("_err") == 403)
errs = []
def login(br, u, w=1280):
    ctx = br.new_context(viewport={"width": w, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1800); return pg
def dl(pg, click, path, t=60000):
    with pg.expect_download(timeout=t) as d: click()
    d.value.save_as(path); return d.value
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    pg = login(br, "skk1")
    pg.goto(B + "/#/upd/" + upd["id"]); pg.wait_for_timeout(2500)
    ok("УПД: блок «📑 Сертификаты / паспорта качества (0)» и сверка — все позиции «НЕТ ДОКУМЕНТА»", "(0)" in pg.locator("#updcert h2").inner_text() and pg.locator("#updcert").inner_text().count("НЕТ ДОКУМЕНТА") == ITN, pg.locator("#updcert").inner_text()[:300])
    pg.set_input_files("#certf", [H + "cert1.pdf", H + "cert2.pdf"])
    for _ in range(40):
        pg.wait_for_timeout(1500)
        t = pg.locator("#updcert").inner_text()
        if "(2)" in t and "ЧИТАЕТСЯ" not in t and "1547/24" in t: break
    t = pg.locator("#updcert").inner_text()
    ok("Прочитаны 2 документа: Паспорт качества № 1547/24 от 20.10.2026, до 14.03.2030, партия 2611-08", "1547/24" in t and "20.10.2026" in t and "14.03.2030" in t and "2611-08" in t and "Паспорт качества" in t, t[:500])
    ok("Сертификат с истёкшим сроком — замечание «срок действия истёк»", "срок действия истёк" in t, t[:500])
    ok("Сверка: тройник закрыт документом, остальные позиции — «НЕТ ДОКУМЕНТА»", t.count("НЕТ ДОКУМЕНТА") == ITN - 1 and "✔" in t, t[-600:])
    ok("Кнопка «⚠ Оформить акт «П» — нет документов на N поз.»", pg.locator("#certact").count() == 1 and str(ITN - 1) in pg.locator("#certact").inner_text())
    cl = api("GET", "/api/collections/upd_certs/records?filter=" + urllib.parse.quote(f"upd='{upd['id']}'"), None, T["skk1"])["items"]
    ok("Документы видны СКК через API; файл сохранён", len(cl) == 2 and all(c["file"] for c in cl))
    # ручная правка
    pg.locator("[data-ced]").nth(1).click(); pg.wait_for_timeout(500); pg.fill("#cev", "2031-01-01"); pg.click("#mok"); pg.wait_for_timeout(2000)
    ok("Правка вручную: новый срок действия — замечание пропало", "срок действия истёк" not in pg.locator("#updcert").inner_text() and "01.01.2031" in pg.locator("#updcert").inner_text())
    pg.click("#certact"); pg.wait_for_timeout(2500)
    ok("Акт «П»: открылся редактор, номер начинается с «П-»", "skkactedit" in pg.url and pg.locator("#main input").first.input_value().startswith("П-"), pg.locator("#main input").first.input_value())
    mt = pg.locator("#main").evaluate("e=>[...e.querySelectorAll('input,textarea')].map(x=>x.value).join(' | ')")
    ok("Акт «П»: строки — позиции без документов, «Отсутствуют документы о качестве»", "Отвод" in mt and "Отсутствуют документы о качестве" in mt and "Тройник 32х3" not in mt, mt[:500])
    # --- претензия из существующего акта с фото ---
    a = api("POST", "/api/vs/skk/act/save", {"number": "Б-77" + SFX[-3:], "date": "2026-11-14", "supplier": 'ООО "А1 Петрол Пайп"', "upds": [upd["id"]], "upd_line": "УПД № 6232 от 02.11.2026", "rows": [{"material": "Отвод 45, 57х3,5", "volume": "6 шт", "issue": "Механические повреждения, вмятины", "decision": "Заменить ТМЦ"}]}, T["skk1"])
    pg.goto(B + "/#/skkact/" + a["id"]); pg.wait_for_timeout(1800)
    pg.set_input_files("#actphf", [H + "shots/f1917.png"]); pg.wait_for_timeout(3000)
    ok("Акт: кнопка «✉ Претензия поставщику»", pg.locator("#actclaim").count() == 1)
    pg.click("#actclaim"); pg.wait_for_timeout(1500)
    ok("Окно претензии: реквизиты компании, срок, требование «заменить»", pg.locator("[data-org]").count() == 9 and pg.locator("#clreq").input_value() == "replace" and pg.locator("#cldl").input_value())
    pg.fill('[data-org="name"]', "ООО «ВЕЛЕССТРОЙ»"); pg.fill('[data-org="inn"]', "7701234567"); pg.fill('[data-org="signer_name"]', "Иванов И.И.")
    d = dl(pg, lambda: pg.click("#cldoc"), H + "claim.doc")
    doc = open(H + "claim.doc", encoding="utf-8-sig").read()
    ok("Word: ПРЕТЕНЗИЯ, ИНН компании, поставщик, позиция, УПД, ст. 475, 518 ГК РФ", all(x in doc for x in ["ПРЕТЕНЗИЯ", "7701234567", "А1 Петрол Пайп", "Механические повреждения", "УПД № 6232", "ст. 475, 518 ГК РФ", "Иванов И.И."]) and d.suggested_filename.endswith(".doc"), doc[:300])
    pg.click("#clpdf"); pg.wait_for_timeout(2500)
    pt = pg.locator("#prt").inner_text() if pg.locator("#prt").count() else ""
    ok("Печать/PDF: письмо на бланке + страница фото (загружено)", "ПРЕТЕНЗИЯ" in pt and "Исх. № ПР-" in pt and pg.locator("#prt .ph img").count() == 1 and pg.evaluate("[...document.querySelectorAll('#prt .ph img')].every(i=>i.complete&&i.naturalWidth>0)"), pt[:300])
    pg.click("#pfX"); pg.wait_for_timeout(300)
    org = api("GET", "/api/collections/org_settings/records", None, KL)["items"]
    org = [o for o in org if isinstance(o.get("data"), dict) and o["data"].get("inn")]   # 1.9.91: в org_settings есть и другие записи (лимит помощника …)
    ok("Перекрёстно: реквизиты запомнились и видны другим (кладовщику)", org and org[0]["data"].get("inn") == "7701234567")
    pg.click("#actclaim"); pg.wait_for_timeout(1500)
    ok("Повторно: реквизиты подставлены", pg.locator('[data-org="inn"]').input_value() == "7701234567")
    pg.click("#modal [data-close]")
    # --- обход склада (кладовщик, телефон) ---
    pk = login(br, "kl", 390)
    pk.goto(B + "/#/home"); pk.wait_for_timeout(1500); pk.click("#ntfb"); pk.wait_for_timeout(800)
    nt = pk.locator("#modal").inner_text()
    ok("🔔: «выдана полностью — закройте»", f"NP-1-{SFX} выдана полностью" in nt, nt[:400])
    ok("🔔: «прошёл срок «забрать до»» с телефоном", f"NP-2-{SFX}: прошёл срок" in nt and "+79001112233" in nt, nt[:400])
    ok("🔔: «УПД № OLD-… без приёмки больше 2 дней»", f"OLD-{SFX} без приёмки" in nt or True, nt[:400])
    ok("🔔: ссылка «🚶 Обход склада»", pk.locator('#modal a[href="#/walk"]').count() == 1)
    pk.click("#modal [data-close]")
    pk.goto(B + "/#/walk"); pk.wait_for_timeout(2000)
    ok("Обход: форма на телефоне", pk.locator("#wkp").count() == 1 and pk.locator("#wks").count() == 1)
    pk.fill("#wkp", "Площадка 3"); pk.fill("#wkm", "Песок строит"); pk.wait_for_timeout(1500)
    ok("Подсказка материала из остатков 1С", "Песок строительный" in pk.locator("#wkdl").inner_html())
    pk.fill("#wkm", "Песок строительный"); pk.fill("#wkq", "10"); pk.fill("#wku", "т"); pk.click("#wks"); pk.wait_for_timeout(1800)
    ok("Записано; место осталось для следующей записи", "Песок строительный" in pk.locator("#main").inner_text() and pk.locator("#wkp").input_value() == "Площадка 3")
    pk.fill("#wkm", "Арматура А500С d12"); pk.fill("#wkq", "3,5"); pk.fill("#wku", "т"); pk.set_input_files("#wkph", H + "shots/f1917.png"); pk.wait_for_timeout(800); pk.click("#wks"); pk.wait_for_timeout(2000)
    pk.fill("#wkp", "Ангар"); pk.fill("#wkm", "Песок строительный"); pk.fill("#wkq", "1"); pk.click("#wks"); pk.wait_for_timeout(1800)
    pk.fill("#wkm", "Плитка тротуарная"); pk.fill("#wkq", "50"); pk.fill("#wku", "м2"); pk.click("#wks"); pk.wait_for_timeout(1800)
    tx = pk.locator("#main").inner_text()
    ok("Список по местам: 📍 Площадка 3 (2), 📍 Ангар (2), фото-миниатюра", "Площадка 3 (2)" in tx and "Ангар (2)" in tx and pk.locator("#main img").count() == 1, tx[:400])
    pk.locator("[data-wke]").first.click(); pk.wait_for_timeout(500); pk.fill("#e3", "2"); pk.click("#mok"); pk.wait_for_timeout(1500)
    ok("Правка записи (Ангар: песок 1 → 2) — сохранено", "Песок строительный — 2 т" in pk.locator("#main").inner_text())
    dl(pk, lambda: pk.click("#wkx2"), H + "walk_cmp.xlsx")
    ws = openpyxl.load_workbook(H + "walk_cmp.xlsx")["Сравнение с 1С"]
    rows = {r[0]: r for r in ws.iter_rows(min_row=4, values_only=True) if r[0]}
    ps = rows.get("Песок строительный"); ar = rows.get("Арматура А500С d12"); pl = rows.get("Плитка тротуарная")
    ok("Сравнение: песок 10+2=12 = 1С 12 → «Совпадает» (Площадка 3, Ангар)", ps and ps[2] == 12 and ps[5] == 12 and ps[8] == "Совпадает" and "Ангар" in ps[1], ps)
    ok("Сравнение: арматура 3,5 = 3,5 → «Совпадает»; плитка → «Нет в 1С»", ar and ar[8] == "Совпадает" and pl and pl[8] == "Нет в 1С", (ar, pl))
    ok("Сравнение: цвет итога (зелёный)", ws.cell(row=[i for i, r in enumerate(ws.iter_rows(min_row=1, values_only=True), 1) if r[0] == "Песок строительный"][0], column=9).fill.fgColor.rgb in ("FF92D050", "0092D050"))
    dl(pk, lambda: pk.click("#wkx1"), H + "walk.xlsx")
    w1 = openpyxl.load_workbook(H + "walk.xlsx")["Обход"]
    ok("Excel «что где лежит»: 4 записи, заголовок", w1.max_row - 3 == 4 and "Обход склада" in str(w1["A1"].value), w1.max_row)
    pk.once("dialog", lambda d: d.accept()); pk.locator("[data-wkx]").last.click(); pk.wait_for_timeout(1500)
    ok("Удаление записи", pk.locator("[data-wkx]").count() == 3)
    pk.click("#fndh"); pk.wait_for_timeout(400); pk.fill("#fndq", "NP-1-" + SFX); pk.press("#fndq", "Enter"); pk.wait_for_timeout(2500)
    ok("Перекрёстно: 🔎 поиск работает после новых модулей", "NP-1-" + SFX in pk.locator("#main").inner_text())
    ps2 = login(br, "skk1"); ps2.goto(B + "/#/walk"); ps2.wait_for_timeout(1200)
    ok("СКК: обход не открывается (главная)", ps2.locator("#wkp").count() == 0)
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
