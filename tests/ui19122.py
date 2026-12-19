#!/usr/bin/env python3
# VELESSTROY 1.9.122 — «📝 Заявка по ПИД» как настоящая заявка 7487: стандартные заголовки колонок, «Наименование в 1С» (name_1c),
# ед. изм. из unit_c / unit (не «0») и в колонке 10 «Выдано фактически · ед.», несколько УПД в одной ячейке — каждый с новой строки,
# дата только «оформления» (дата заявки пустая), дата договора 07.10.2024. Ukrštanje: обычная печать заявки — дата заявки на месте.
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
UN = "m122adm"
if not get("users", f'username = "{UN}"'):
    api("POST", "/api/collections/users/records", {"username": UN, "email": UN + "@m.local", "name": UN, "role": "admin", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
PID, PID2 = "111-0" + S, "13-0" + S
api("POST", "/api/collections/oper_rows/records", {"pid": PID, "line_no": 1, "name_proj": "Арматура 10А500СЕ", "name_1c": "Арматура А500СЕ ф10 (склад)", "name_supp": "Арматура А500СЕ 10", "unit": "0", "unit_c": "т", "code": "ВС.24.П1-ЭЗ-РД-1.1-КЖ1",
    "supplier": "Новосталь-Маркет АО", "torg": "187099 06.07.2026 155083 04.06.2026 300039 27.10.2026", "torg_date": ""}, SU)
api("POST", "/api/collections/oper_rows/records", {"pid": PID2, "line_no": 2, "name_proj": "Праймер битумный", "name_1c": "", "name_supp": "Праймер Технониколь №01", "unit": "кг", "unit_c": "", "code": "ВС.24.П0-31.3", "supplier": "СТД Петрович", "torg": "109432877", "torg_date": "2026-09-14"}, SU)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 1000}).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", UN); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.evaluate("localStorage.removeItem('vs_pidzay_v1')"); pg.goto(B + "/#/pidzay"); pg.wait_for_selector("[data-pzp]", timeout=15000)
    pg.fill("[data-pzp='0']", PID); pg.press("[data-pzp='0']", "Enter"); pg.wait_for_timeout(2000); pg.fill("[data-pzq='0']", "50")
    t = pg.inner_text("#pzrows")
    ok("Экран: ед. изм. «т» (unit_c), а не «0»", "Ед. изм.: т" in t, t[:400])
    pg.click("#pzadd"); pg.wait_for_timeout(1200); pg.fill("[data-pzp='1']", PID2); pg.press("[data-pzp='1']", "Enter"); pg.wait_for_timeout(2000); pg.fill("[data-pzq='1']", "320")
    pg.click("#pzpdf"); pg.wait_for_selector("#prt", timeout=10000); pt = pg.inner_text("#prt")
    ok("PDF: стандартные заголовки (РИД / Проектное наименование / Наименование в 1С)", "РИД/ номер заявки на закупку" in pt and "Проектное наименование МТР" in pt and "Наименование в 1С (складское)" in pt and "в соответствии с номенклатурой" not in pt, pt[:600])
    cells = pg.evaluate("[...document.querySelectorAll('#prt .pf-t tbody tr')].map(tr=>[...tr.children].map(td=>td.innerText.trim()))")
    r1, r2 = (cells + [[], []])[:2]
    ok("Строка 1: проектное и 1С-наименование в своих колонках", len(r1) == 14 and r1[2] == "Арматура 10А500СЕ" and r1[3] == "Арматура А500СЕ ф10 (склад)", r1)
    ok("Строка 1: ед. изм. «т» (колонка 4) и в «Выдано фактически · ед.» (колонка 10)", len(r1) == 14 and r1[5] == "т" and r1[11] == "т", r1)
    ok("Строка 1: три УПД — каждый с новой строки (№ + дата)", len(r1) == 14 and r1[8].split("\n") == ["187099 06.07.2026", "155083 04.06.2026", "300039 27.10.2026"], r1[8:10] if len(r1) > 9 else r1)
    ok("Строка 2: нет name_1c → наименование поставщика; ед. «кг»; УПД с датой", len(r2) == 14 and r2[3] == "Праймер Технониколь №01" and r2[5] == "кг" and r2[11] == "кг" and r2[8] == "109432877 14.09.2026", r2)
    ok("Код подобъекта из оперативки", len(r1) == 14 and r1[4] == "ВС.24.П1-ЭЗ-РД-1.1-КЖ1", r1)
    ttl = pg.evaluate("[...document.querySelectorAll('#prt .pf-title .pf-v')].map(x=>x.innerText.trim())")
    ok("Дата заявки пустая, номер пустой (дата — только «оформления»)", ttl == ["", ""], ttl)
    ok("Дата оформления и договор от 07.10.2024", pg.evaluate("[...document.querySelectorAll('#prt .pf-ln .pf-v')].some(x=>/\\d{2}\\.\\d{2}\\.\\d{4}/.test(x.innerText))") and "07.10.2024" in pt, "")
    ok("Строки подписей внизу есть, но пустые (без имён)", all(x in pt for x in ["ПТО/ ООТ и ПБ", "ОМТС", "ПРИНЯТО В РАБОТУ", "Учетчик склада", "Начальник склада", "Ответственный за выдачу ТМЦ", "Отпустил", "Получил"]) and pg.evaluate("[...document.querySelectorAll('#prt .pf-foot .pf-v')].every(x=>!x.innerText.trim())") and "Сформировано в системе" not in pt, "")
    pg.evaluate("document.getElementById('prt').remove()")
    pg.evaluate("printRequest({number:'7487',req_date:'2026-12-17',tmc_kind:'проектные'},[{rd:'1',material:'Брус',supply_doc:'УТ-1 от 01.01.2026',qty_ordered:1}])"); pg.wait_for_selector("#prt")
    ttl = pg.evaluate("[...document.querySelectorAll('#prt .pf-title .pf-v')].map(x=>x.innerText.trim())")
    ok("Ukrštanje: обычная печать — номер и дата заявки на месте, «№ от дата» разделены", ttl == ["7487", "17.12.2026"] and "ПРИНЯТО В РАБОТУ" in pg.inner_text("#prt"), ttl)
    ok("Без ошибок JavaScript", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.122: {sum(1 for _, c in RES if c)} из {len(RES)}")
