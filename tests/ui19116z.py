#!/usr/bin/env python3
# VELESSTROY 1.9.116 — «🧾 УПД → ЖВК» (zhvk.html): УПД Excel формы ЭДО (2 листа, колонки по строке «А·1·1а…3»), спецификация (шифр объекта),
# ЖВК (лист «Отчет»: уже внесённое не повторяется, колонки по названиям), копирование / Excel в колонках ЖВК, опции. PDF — сервер /api/vs/zhvk/pdf.
# Ukrštanje: вход в программу (PDF только с входом), журнал действий, плитка в программе, ocr_upd.py — «Итого» по листу не обрывает чтение.
import os, json, time, tempfile, urllib.request, urllib.error, subprocess
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Content-Type": "application/json"}; h.update({"Authorization": tok} if tok else {})
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers=h), timeout=300).read() or b"{}")
    except urllib.error.HTTPError as e: return {"_err": e.code, "_msg": e.read().decode()[:300]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
U = "zv" + S
api("POST", "/api/collections/users/records", {"username": U, "email": U + "@m.local", "name": "СКК " + S, "role": "viewer", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
import openpyxl
from openpyxl.utils import column_index_from_string as CI
T = tempfile.mkdtemp()
NO = "22" + S
def upd_xlsx():
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Лист_1"
    ws["G3"] = "Счет-фактура №"; ws["S3"] = NO; ws["AB3"] = "от"; ws["AG3"] = "11 декабря 2026 г."
    ws["H6"] = "Продавец:"; ws["V6"] = ' ООО "ВОЗДУШНЫЕ МАГИСТРАЛИ"'; ws["BL6"] = "(2)"
    ws["F16"] = "№\nп/п"; ws["J16"] = "Наименование товара (описание выполненных работ)"; ws["AJ16"] = "Коли-\nчество"
    for c, v in zip(["B", "F", "J", "U", "AC", "AF", "AJ", "AO", "BA"], ["А", "1", "1а", "1б", "2", "2а", "3", "4", "5"]): ws[c + "18"] = v
    rows1 = [("1", "Решетка INBG-1 500x150 Z (RAL9010)", "шт", 13), ("2", "Клапан обратный 1100x1100 (ОКС)", "шт", 10)]
    for i, (n, nm, u, q) in enumerate(rows1): r = 19 + i; ws["B%d" % r] = "00-1"; ws["F%d" % r] = n; ws["J%d" % r] = nm; ws["AC%d" % r] = "796"; ws["AF%d" % r] = u; ws["AJ%d" % r] = q; ws["AO%d" % r] = 100
    ws["F21"] = "Итого"; ws["AN21"] = 2300
    ws["B23"] = "Код товара/ работ, услуг"
    for c, v in zip(["B", "F", "J", "S", "W", "Y", "AB", "AE"], ["А", "1", "1а", "1б", "2", "2а", "3", "4"]): ws[c + "25"] = v   # лист 2 — колонки сдвинуты
    ws["B26"] = "00-2"; ws["F26"] = "3"; ws["J26"] = "Решётка РН 945x705-40/50-SO (RAL9010)"; ws["W26"] = "796"; ws["Y26"] = "шт"; ws["AB26"] = 2.5
    ws["F27"] = "Всего к оплате (9)"; ws["AN27"] = 9999
    ws["W30"] = "Договор поставки №1 от 02.02.2021, спецификация № 77 от 30.11.2026"
    p = os.path.join(T, f"УПД_{NO}.xlsx"); wb.save(p); return p
def spec_xlsx():
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Спецификация"
    ws["A4"] = "Спецификация № 77 от 30.11.2026г.\nк Договору поставки"
    for c, v in zip("ABCDEFG", ["№ поз.", "Шифр объекта", "Наименование Продукции (в соответствии проектной документацией)", "Наименование Продукции* (в соответствии с номенклатурой Поставщика)", "Марка, Тип, Гост, ТУ", "Ед. изм.", "Кол-во, всего"]): ws[c + "22"] = v
    data = [("1", "ВС.24.П1-ОВ-01", "Решетка вентиляционная INBG-1 500х150", "Решетка INBG-1 500x150 Z", "RAL9010", "шт", 13),
            ("2", "ВС.24.П1-ОВ-02", "Решетка РН 945х705", "Решётка РН 945x705-40/50-SO", "", "шт", 5),
            ("3", "ВС.24.П1-ОВ-03", "Решетка РН 945х705 (секция 2)", "Решётка РН 945x705-40/50-SO", "", "шт", 5)]
    for i, r in enumerate(data):
        for c, v in zip("ABCDEFG", r): ws["%s%d" % (c, 25 + i)] = v
    ws["A28"] = "ИТОГО:"
    p = os.path.join(T, "Спецификация_77.xlsx"); wb.save(p); return p
def vk_xlsx():
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Отчет"
    ws["AB2"] = "Спецификация"; ws["AD2"] = "Поступление "
    H = {"A": "№ п/п\n", "B": "Проект", "M": "шифр объекта", "P": "колво", "Q": "ед изм", "V": "Соответствие проверил.\nОформил", "AB": "Номер", "AC": "дата", "AD": "Закачик/ Подрядчик", "AE": "№ М-15", "AF": "дата М-15", "AG": "Фактическая дата поступления", "CC": "x", "CV": "Рабочая документация"}
    for c, v in H.items(): ws[c + "3"] = v
    ws["A4"] = 41; ws["B4"] = "Клапан обратный 1100x1100 (ОКС)"; ws["AE4"] = NO; ws["AD4"] = "ВОЗДУШНЫЕ МАГИСТРАЛИ"
    p = os.path.join(T, "ЖВК.xlsx"); wb.save(p); return p
PU, PS, PV = upd_xlsx(), spec_xlsx(), vk_xlsx()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/zhvk.html"); pg.wait_for_selector("#updz"); pg.evaluate("try{localStorage.removeItem('vs_zhvk_opt')}catch(e){}"); pg.reload(); pg.wait_for_selector("#updz")
    pg.set_input_files("#updf", [PU]); pg.wait_for_function("ZH.ST.docs.length===1", timeout=30000)
    D = pg.evaluate("ZH.ST.docs.map(d=>({no:d.no,date:d.date&&d.date.toISOString().slice(0,10),seller:d.seller,spec:d.specNo,items:d.items}))")[0]
    ok("УПД Excel (ЭДО): №, дата «11 декабря 2026 г.», продавец", D["no"] == NO and D["date"] == "2026-12-11" and "ВОЗДУШНЫЕ МАГИСТРАЛИ" in D["seller"], D)
    ok("Два листа: 3 позиции (на 2-м листе колонки сдвинуты, «Итого» листа не обрывает)", [(x["name"][:12], x["qty"]) for x in D["items"]] == [("Решетка INBG", 13), ("Клапан обрат", 10), ("Решётка РН 9", 2.5)], D["items"])
    ok("Спецификация из УПД (после «Всего к оплате»): № 77", D["spec"] == "77", D["spec"])
    ok("Без спецификации — «без спецификации», не красное", "без спецификации" in pg.inner_text("#res") and "нет в спецификации" not in pg.inner_text("#res"))
    ok("1.9.117: в УПД указана спецификация № 77, а её нет — предупреждение «загрузите её»", "указана спецификация № 77" in pg.inner_text("#res"))
    pg.set_input_files("#specf", [PS]); pg.wait_for_function("ZH.ST.specs.length===1", timeout=30000); pg.wait_for_timeout(500)
    ok("1.9.117: спецификация загружена — предупреждения нет", "указана спецификация № 77" not in pg.inner_text("#res"))
    R = pg.evaluate("ZH.ST.rows.map(x=>({n:x.it.name,st:x.st,sh:x.shifr,name:x.name,c:x.C.length}))")
    ok("Решетка INBG-1 → «точно», шифр ВС.24.П1-ОВ-01, наименование из спецификации", R[0]["st"] == "ok" and R[0]["sh"] == "ВС.24.П1-ОВ-01" and R[0]["name"].startswith("Решетка вентиляционная"), R[0])
    ok("Клапан — нет в спецификации (красное), шифр пустой", R[1]["st"] == "none" and R[1]["sh"] == "", R[1])
    ok("Решётка РН — два шифра → с 1.9.136 оба вписаны сами, через запятую, не жёлтая; Клапан без шифра — жёлтый", R[2]["st"] == "ok" and R[2]["sh"] == "ВС.24.П1-ОВ-02, ВС.24.П1-ОВ-03" and not pg.evaluate("ZH.isY(ZH.ST.rows[2])") and pg.evaluate("ZH.isY(ZH.ST.rows[1])"), R[2])
    pg.uncheck("[data-ck='2:0']"); pg.wait_for_timeout(200)
    ok("Снята одна → остался ВС.24.П1-ОВ-03", pg.evaluate("ZH.ST.rows[2].shifr") == "ВС.24.П1-ОВ-03")
    pg.check("[data-ck='2:0']"); pg.wait_for_timeout(200)
    ok("Отмечены оба → через запятую, по порядку спецификации (ОВ-02, ОВ-03)", pg.evaluate("ZH.ST.rows[2].shifr") == "ВС.24.П1-ОВ-02, ВС.24.П1-ОВ-03")
    pg.fill("[data-sh='1']", "ВС.РУЧНОЙ-1")
    ok("Шифр вписан вручную", pg.evaluate("ZH.ST.rows[1].shifr") == "ВС.РУЧНОЙ-1")
    pg.check("input[name=nf][value=upd]"); pg.wait_for_timeout(200)
    ok("Опция «как в УПД» — наименование из УПД", pg.evaluate("ZH.ST.rows[0].name") == "Решетка INBG-1 500x150 Z (RAL9010)")
    pg.check("input[name=nf][value=spec]"); pg.wait_for_timeout(200)
    pg.set_input_files("#vkf", [PV]); pg.wait_for_function("!!ZH.ST.vk", timeout=60000); pg.wait_for_timeout(500)
    ok("ЖВК: «Клапан» по этому УПД уже есть → не берём", pg.evaluate("ZH.ST.rows[1].dup&&!ZH.ST.rows[1].on") and "уже есть в ЖВК" in pg.inner_text("#res"))
    ok("1.9.135 ukrštanje: posle dodavanja ЖВК štikliranje Решётке ostaje (ОВ-02, ОВ-03)", pg.evaluate("ZH.ST.rows[2].shifr") == "ВС.24.П1-ОВ-02, ВС.24.П1-ОВ-03")
    pg.check("#onpp"); pg.check("#ooform"); pg.fill("#oon", "Иванова"); pg.dispatch_event("#oon", "change"); pg.wait_for_timeout(200)
    O = pg.evaluate("(()=>{const O=ZH.outRows();return {last:O.last,L:O.lines.map(l=>l.a.map(v=>v instanceof Date?v.toISOString().slice(0,10):v))}})()")
    a = O["L"][0]
    ok("Строка в колонках ЖВК: A №41+1, B, CV шифр (Рабочая документация), 1.9.138: CH кол-во, CG ед., P/Q пусто, V оформил, AB/AC спека, AD/AE/AF УПД",
       len(O["L"]) == 2 and a[0] == 42 and a[CI("B") - 1].startswith("Решетка вентиляционная") and a[CI("CV") - 1] == "ВС.24.П1-ОВ-01" and a[CI("M") - 1] == "" and a[CI("CH") - 1] == 13 and a[CI("CG") - 1] == "шт" and a[CI("P") - 1] == "" and a[CI("Q") - 1] == ""
       and a[CI("V") - 1] == "Иванова" and a[CI("AB") - 1] == "77" and a[CI("AC") - 1] == "2026-11-30" and "ВОЗДУШНЫЕ" in a[CI("AD") - 1] and a[CI("AE") - 1] == NO and a[CI("AF") - 1] == "2026-12-11", O)
    with pg.expect_download() as dl: pg.click("#xl")
    fx = os.path.join(T, "out.xlsx"); dl.value.save_as(fx)
    w = openpyxl.load_workbook(fx); s1 = w["Для ЖВК"]
    ok("Excel для ЖВК (1.9.135: jedan list, red 2 zaglavlja, podaci od 3. reda): CV3 = шифр, AE3 = № УПД, zaglavlje u boji", s1["CV3"].value == "ВС.24.П1-ОВ-01" and str(s1["AE3"].value) == NO and w.sheetnames == ["Для ЖВК"] and s1["CV2"].fill.fgColor.rgb not in (None, "00000000"), (s1["CV3"].value, s1["AE3"].value, w.sheetnames))
    ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    pg.click("#cp"); pg.wait_for_timeout(300)
    clip = pg.evaluate("navigator.clipboard.readText()")
    first = clip.split("\r\n")[0].split("\t")
    ok("📋 Скопировать всё (1.9.138): с A (№ п/п включён) до CV, CH = «13», шифр внутри, дата «11.12.2026»", len(first) == CI("CV") and first[0] == "42" and first[CI("CH") - 1] == "13" and first[CI("CV") - 1] == "ВС.24.П1-ОВ-01" and first[CI("AF") - 1] == "11.12.2026" and len(clip.split("\r\n")) == 2, (len(first), first[:20]))
    ok("1.9.138: одна кнопка вместо двух, подсказка — колонка A", pg.locator("#cp2").count() == 0 and "колонка A" in pg.inner_text("#cpok"), pg.inner_text("#cpok"))
    XS_ = os.path.join(T, "старый.xls"); open(XS_, "wb").write(b"\xd0\xcf\x11\xe0" + b"0" * 600)
    pg.set_input_files("#specf", [XS_]); pg.wait_for_timeout(1000)
    ok("1.9.132: испорченный .xls — понятное сообщение «не прочитался» (настоящий .xls читается сам, см. ui19132)", "старый.xls" in pg.inner_text("#st") and ("не прочитался" in pg.inner_text("#st") or "не нашёл таблицу" in pg.inner_text("#st")) and "Сохранить как" not in pg.inner_text("#st"), pg.inner_text("#st"))
    # ---------- PDF: только с входом в программу ----------
    pg.reload(); pg.wait_for_selector("#updz")
    pg.evaluate("try{localStorage.removeItem('vs_auth')}catch(e){}")
    PF = os.path.join(T, "x.pdf"); open(PF, "wb").write(b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n")
    pg.set_input_files("#updf", [PF]); pg.wait_for_timeout(1500)
    ok("PDF без входа — понятное сообщение «нужен вход»", "нужен вход" in pg.inner_text("#st"), pg.inner_text("#st"))
    pg.evaluate("localStorage.setItem('vs_auth', JSON.stringify({t:'eyJhbGciOiJIUzI1NiJ9.bad.bad'}))")
    pg.set_input_files("#updf", [PF]); pg.wait_for_timeout(2000)
    ok("1.9.117: устаревший вход — сообщение по-русски «нужен вход», без «authorization token»", "нужен вход" in pg.inner_text("#st") and "token" not in pg.inner_text("#st"), pg.inner_text("#st"))
    r = subprocess.run(["curl", "-s", "--noproxy", "*", "-F", "file=@" + PF, B + "/api/vs/zhvk/pdf"], capture_output=True, text=True).stdout
    ok("Ukrštanje сервер: /api/vs/zhvk/pdf без входа — отказ", '"status":401' in r or "401" in r, r[:200])
    TK = api("POST", "/api/collections/users/auth-with-password", {"identity": U, "password": "Passw0rd1234"}).get("token", "")
    tx = os.path.join(T, "a.txt"); open(tx, "w").write("x")
    r = subprocess.run(["curl", "-s", "--noproxy", "*", "-H", "Authorization: " + TK, "-F", "file=@" + tx, B + "/api/vs/zhvk/pdf"], capture_output=True, text=True).stdout
    ok("Ukrštanje сервер: не PDF — «Нужен PDF»", "Нужен PDF" in r, r[:200])
    for sc, role in (("skk", "skk_view"), ("sklad", "viewer")):   # 1.9.119: по ссылке «СКК» / «Склад» чтение PDF не закрыто
        un = "zs%s%s" % (sc, S)
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": "Ссылка " + sc, "role": role, "scope": sc, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
        tk = api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"}).get("token", "")
        r = subprocess.run(["curl", "-s", "--noproxy", "*", "-H", "Authorization: " + tk, "-F", "file=@" + tx, B + "/api/vs/zhvk/pdf"], capture_output=True, text=True).stdout
        ok("1.9.119: вход по ссылке «%s» — чтение PDF доступно (ответ «Нужен PDF», не «только страница»)" % sc, "Нужен PDF" in r, r[:200])
    pg.evaluate("t=>localStorage.setItem('vs_auth', JSON.stringify({t:t}))", TK)
    from reportlab.pdfgen import canvas as _c
    PP = os.path.join(T, "upd_text.pdf"); cv = _c.Canvas(PP); cv.drawString(50, 800, "UPD test"); cv.save()
    pg.set_input_files("#updf", [PP]); pg.wait_for_timeout(6000)
    ok("1.9.117: со входом PDF уходит на сервер (вход обновлён), без «нужен вход»", "нужен вход" not in pg.inner_text("#st") and pg.evaluate("JSON.parse(localStorage.getItem('vs_auth')).t") != TK or "нужен вход" not in pg.inner_text("#st"), pg.inner_text("#st"))
    # ---------- плитка в программе ----------
    pg.evaluate("localStorage.removeItem('vs_auth')"); pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", U); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    ok("Ukrštanje программа: плитка «🧾 УПД → ЖВК» есть (и у роли «просмотр»)", pg.evaluate("typeof QK_ACT!=='undefined'&&!!QK_ACT.zhvk&&QK_ACT.zhvk[4]()"))
    ok("Без ошибок JavaScript", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.116z: {sum(1 for _, c in RES if c)} из {len(RES)}")
