#!/usr/bin/env python3
# VELESSTROY 1.9.123 — «📝 Заявка по ПИД», «Не проектные»: материал ищется по названию (слова в любом порядке) в «Отчёте по заявкам
# на закупку», лист «НЕ ПРОЕКТ» (oper_rows без ПИД); СИЗ и проектные строки не попадают. В PDF: № заявки на закупку в колонке «РИД»,
# наименование по заявке / поставщика, ед. изм. (и в колонке 10), поставщик, ТН — каждая с новой строки (одна дата — к каждой).
# Ukrštanje: «Проектные» по ПИД работают как раньше; переключение вида сохраняется после перезагрузки; по ссылке «Поиск» — тоже работает.
import json, os, time, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
UN = "m123adm"
if not get("users", f'username = "{UN}"'):
    api("POST", "/api/collections/users/records", {"username": UN, "email": UN + "@m.local", "name": UN, "role": "admin", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
ADM = api("POST", "/api/collections/users/auth-with-password", {"identity": UN, "password": "Passw0rd1234"})["token"]
W = "сипх" + S   # уникальное слово
def row(o): o.setdefault("pid", ""); o["search_lc"] = " ".join(str(o.get(k, "")) for k in ["name_proj", "name_supp", "supplier", "torg", "order_no"]).lower(); return api("POST", "/api/collections/oper_rows/records", o, SU)
row({"sheet": "НЕ ПРОЕКТ", "line_no": 10, "order_no": "103139", "name_proj": f"Провод СИП-2А 4х120-1 {W}", "name_supp": "Провод СИП-4 4х120-0,6/1", "unit": "м", "code": "прочие материалы", "supplier": "Элком-электро", "torg": "2749\n2751", "torg_date": "2024-10-28", "stage": "поставлено"})
row({"sheet": "НЕ ПРОЕКТ", "line_no": 11, "order_no": "103140", "name_proj": f"Провод СИП-2А 4х70 {W}", "name_supp": "Провод СИП-2 4х70", "unit": "м", "code": "прочие материалы", "supplier": "Элком-электро", "torg": "", "torg_date": "", "stage": "законтрактовано"})
row({"sheet": "СИЗ", "line_no": 12, "order_no": "103766", "name_proj": f"Перчатки {W} провод", "name_supp": "Перчатки", "unit": "пар", "supplier": "ТЕХНОАВИА"})
row({"sheet": "Оперативка", "pid": "999-" + S, "line_no": 13, "name_proj": f"Провод проектный {W}", "name_supp": "x", "unit": "м", "supplier": "Y"})
# ПИД: строка-план без поставщика и наименования в 1С идёт первой, потом две поставки (решение 19.12: «нет поставщика и УПД» — брался план)
PP = "153-0" + S
row({"sheet": "Оперативка", "pid": PP, "line_no": 20, "name_proj": "Клемма винтовая 2,5 мм кв. (земля) JXB-2,5/35", "name_supp": "", "name_1c": "", "unit": "шт", "code": "ВС.24.П1-Э1.4-РД-В2-МОК2.АГН", "supplier": "", "torg": ""})
row({"sheet": "Оперативка", "pid": PP, "line_no": 21, "name_proj": "", "name_1c": "Клемма JXB 2,5/35 зелёно-жёлтая", "unit": "", "supplier": "ЭТМ", "torg": "4411", "torg_date": "2026-11-02"})
row({"sheet": "Оперативка", "pid": PP, "line_no": 22, "name_proj": "", "name_1c": "Клемма JXB 2,5/35 зелёно-жёлтая", "unit": "", "supplier": "ЭТМ", "torg": "4590", "torg_date": "2026-11-20"})
j = api("GET", "/api/collections/oper_rows/records?perPage=50&filter=" + q(f'pid="" && sheet~"НЕ ПРОЕКТ" && search_lc~"{W}"'), None, ADM)
ok("API: в «НЕ ПРОЕКТ» находятся 2 строки (СИЗ и проектная — нет)", len(j.get("items", [])) == 2, j)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 1000}).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", UN); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.evaluate("localStorage.removeItem('vs_pidzay_v1')"); pg.goto(B + "/#/pidzay"); pg.wait_for_selector("#pzk", timeout=15000)
    ok("По умолчанию «Проектные» — поле ПИД", pg.input_value("#pzk") == "проектные" and pg.locator("[data-pzp='0']").count() == 1, pg.input_value("#pzk"))
    pg.select_option("#pzk", "непроектные"); pg.wait_for_selector("[data-pzn='0']", timeout=10000)
    ok("«Не проектные» — поле «Материал (название)»", pg.locator("[data-pzn='0']").count() == 1 and pg.locator("[data-pzp]").count() == 0, "")
    pg.fill("[data-pzn='0']", f"{W} 4х120 провод"); pg.press("[data-pzn='0']", "Enter"); pg.wait_for_timeout(2000); t = pg.inner_text("#pzrows")
    ok("Поиск по словам в любом порядке: найдена 1 позиция (4х120), СИЗ и проектные — нет", "Найдено: 1" in t and "Элком-электро" in t and "Перчатки" not in t and "проектный" not in t, t[:500])
    pg.fill("[data-pzn='0']", W); pg.press("[data-pzn='0']", "Enter"); pg.wait_for_timeout(2000); t = pg.inner_text("#pzrows")
    ok("По одному слову — 2 позиции на выбор", "Найдено: 2" in t, t[:300])
    pg.click("[data-pzc='0'][value='%d']" % (0 if "4х120" in pg.inner_text("label:has([data-pzc='0'][value='0'])") else 1)); pg.wait_for_timeout(1500)
    t = pg.inner_text("#pzrows")
    ok("Выбрано: заявка на закупку № 103139, ед. «м», ТН с датами", "выбрано из «НЕ ПРОЕКТ»" in t and "103139" in t and "Ед. изм.: м" in t and "2749 28.10.2024" in t, t[:500])
    pg.fill("[data-pzq='0']", "500")
    pg.reload(); pg.wait_for_selector("#pzk", timeout=15000); pg.wait_for_timeout(1500)
    ok("После перезагрузки: вид «Не проектные» и выбранный материал сохранены", pg.input_value("#pzk") == "непроектные" and "103139" in pg.inner_text("#pzrows") and pg.input_value("[data-pzq='0']") == "500", "")
    pg.click("#pzpdf"); pg.wait_for_selector("#prt", timeout=10000)
    cells = pg.evaluate("[...document.querySelectorAll('#prt .pf-t tbody tr')].map(tr=>[...tr.children].map(td=>td.innerText.trim()))"); r1 = (cells + [[]])[0]
    ok("PDF: № заявки на закупку в колонке «РИД», наименования, ед. «м» (и в колонке 10), кол-во 500", len(r1) == 14 and r1[1] == "103139" and r1[2].startswith("Провод СИП-2А 4х120-1") and r1[3] == "Провод СИП-4 4х120-0,6/1" and r1[5] == "м" and r1[11] == "м" and r1[6] == "500", r1)
    ok("PDF: поставщик и ТН — каждая с новой строки, дата к каждой", len(r1) == 14 and r1[7] == "Элком-электро" and r1[8].split("\n") == ["2749 28.10.2024", "2751 28.10.2024"], r1[7:9] if len(r1) > 8 else r1)
    ok("PDF: «непроектные» выбраны, строки подписей пустые", pg.evaluate("document.querySelector('#prt u')&&document.querySelector('#prt u').textContent==='непроектные'") and "ПРИНЯТО В РАБОТУ" in pg.inner_text("#prt"), "")
    pg.evaluate("document.getElementById('prt').remove()")
    pg.select_option("#pzk", "проектные"); pg.wait_for_selector("[data-pzp='0']", timeout=10000)
    ok("Ukrštanje: обратно «Проектные» — снова поле ПИД", pg.locator("[data-pzp='0']").count() == 1, "")
    pg.click("#pzclr") if False else None
    pg.evaluate("localStorage.removeItem('vs_pidzay_v1')"); pg.goto(B + "/#/find"); pg.wait_for_timeout(500); pg.goto(B + "/#/pidzay"); pg.wait_for_selector("[data-pzp='0']", timeout=15000)
    pg.fill("[data-pzp='0']", PP); pg.press("[data-pzp='0']", "Enter"); pg.wait_for_timeout(2000); t = pg.inner_text("#pzrows")
    ok("ПИД с планом и 2 поставками: наименования собраны из всех строк, «все поставки» выбрано", "В 1С (складское): Клемма JXB 2,5/35" in t and "Поставок по этому ПИД: 2" in t and pg.is_checked("[data-pzs='0'][value='-1']"), t[:500])
    pg.fill("[data-pzq='0']", "20"); pg.click("#pzpdf"); pg.wait_for_selector("#prt", timeout=10000)
    r1 = (pg.evaluate("[...document.querySelectorAll('#prt .pf-t tbody tr')].map(tr=>[...tr.children].map(td=>td.innerText.trim()))") + [[]])[0]
    ok("PDF: поставщик ЭТМ (один раз), оба УПД с датами, 1С-наименование, шт, код", len(r1) == 14 and r1[7] == "ЭТМ" and r1[8].split("\n") == ["4411 02.11.2026", "4590 20.11.2026"] and r1[3] == "Клемма JXB 2,5/35 зелёно-жёлтая" and r1[5] == "шт" and r1[4] == "ВС.24.П1-Э1.4-РД-В2-МОК2.АГН", r1)
    pg.evaluate("document.getElementById('prt').remove()")
    pg.click("[data-pzs='0'][value='1']"); pg.wait_for_timeout(1500); pg.click("#pzpdf"); pg.wait_for_selector("#prt", timeout=10000)
    r1 = (pg.evaluate("[...document.querySelectorAll('#prt .pf-t tbody tr')].map(tr=>[...tr.children].map(td=>td.innerText.trim()))") + [[]])[0]
    ok("Выбрана одна поставка — в PDF только её УПД", len(r1) == 14 and r1[8] == "4590 20.11.2026", r1[7:9] if len(r1) > 8 else r1)
    pg.evaluate("document.getElementById('prt').remove()")
    ok("Без ошибок JavaScript", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.123: {sum(1 for _, c in RES if c)} из {len(RES)}")
