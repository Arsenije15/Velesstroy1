#!/usr/bin/env python3
# VELESSTROY 1.9.123 — uvoz Operativke formata KV «ОП Марина» (zaglavlje u 2. redu, 51 kolona): РД1 prazan/0 → količina i ed. iz РД2,
# unit_c = «Ед. изм. по контрактации», name_1c = «Наименование в 1С (складское)» (ne «дата внесения потребности в 1С»), object = «Наименование обьекта».
# zhvk: «↻ Обновить страницу» uvek vidljiv. Ukrštanje: «🔎 Поиск по всему» pokazuje tačnu količinu (ne 0); «📝 Заявка по ПИД» uzima naziv iz 1С.
import base64, json, os, time, urllib.request, urllib.error, urllib.parse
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
UN = "m123k"
if not get("users", f'username = "{UN}"'):
    api("POST", "/api/collections/users/records", {"username": UN, "email": UN + "@m.local", "name": UN, "role": "admin", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
H = ['№ п/п', 'PID', 'СВОДНАЯ', '№ накладной и дата о приемке документов', 'Раздел', 'Титул / Подобъект', 'Наименование обьекта', 'Шифр РД', 'Лист чертежа', 'Внутренний заказ первоначальный', 'дата внесения потребности в 1С', 'Внутренний заказ текущий', 'Вид работ', 'Группа', 'Ответственный по закупке', 'Краткая номенклатурная группа по 1С', 'Проектное наименование МТР', 'Наименование поставщика', 'ГОСТ/ТУ', 'RAL', 'Ед. изм. по РД1', 'Количество по РД1', 'Ед. изм. по РД2', 'Количество по РД2', 'Ед. изм. по контрактации', 'Количество контрактации', 'Разница в контрактации', 'Количество отгруженных МТР', 'Количество поставленных МТР', 'Разница в поставке', 'Плановая дата монтажа', 'Плановая дата контрактации', 'Плановая дата отгрузки', 'Плановая дата поставки', 'Прогнозная дата отгрузки', 'Прогнозная дата поставки', 'Примечание ОМТС1', 'Примечание ОМТС2', 'Примечание', 'Информация по сводной', 'ЗОНА ОТВЕТСТВЕННОСТИ', 'Стадия поставки', 'В работу ОМТС', 'Поставщик', 'Номер договора/спецификации/соглашения', 'ТОРГ-12/УПД', 'Фактически выдано', 'Номер заявки по выдаче со склада', 'Получатель', 'Наименование в 1С (складское)', '']
assert len(H) == 51
def R(pid, rd1u, rd1q, rd2u, rd2q, cu, n1c, torg="", sup="", stage=""):
    r = [None] * 51; r[0] = 1; r[1] = pid; r[5] = "Пассажирский терминал"; r[6] = "П1.Геленджик Марина. Этап 3"; r[7] = "ВС.24.П1-ЭЗ-РД-1.1-КЖ1"; r[8] = "л. 16"
    r[10] = "2026-05-01"; r[13] = "ОМП"; r[16] = "Арматура 10А500СЕ " + pid; r[17] = "Арматура А500СЕ 10"; r[20] = rd1u; r[21] = rd1q; r[22] = rd2u; r[23] = rd2q; r[24] = cu; r[25] = 5.741
    r[41] = stage; r[43] = sup; r[45] = torg; r[49] = n1c; return r
P = ["71-" + S + str(i) for i in range(4)]
rows = [["Оперативка КВ"] + [None] * 50, H,
        R(P[0], "т", 3.5, "т", 9.9, "т", "Сталь 10 (склад)", "187099 06.07.2026\n155083 04.06.2026", "Новосталь-Маркет АО", "Поставлено (в полном объеме)"),
        R(P[1], "0", 0, "тн", 5.74111096, "т", "Сталь арматурная 10-А500СЕ", "300039 27.10.2026", "Новосталь-Маркет АО", "Поставлено"),
        R(P[2], None, None, "шт", 12, "шт", None),
        R(P[3], "кг", 7, "кг", 0, "кг", "Проволока вязальная")]
import openpyxl
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "КВ ОП Марина"
for r in rows: ws.append(r)
FP = "/tmp/kv_test_%s.xlsx" % S; wb.save(FP); B64 = base64.b64encode(open(FP, "rb").read()).decode()
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 1000}).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", UN); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    res = pg.evaluate("""async (b)=>{const bin=Uint8Array.from(atob(b),c=>c.charCodeAt(0));const f=new File([bin],'KV_test.xlsx',{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'});try{const r=await importOper(f);return {ok:true,r:JSON.stringify(r).slice(0,300)}}catch(e){return {ok:false,e:String(e)}}}""", B64)
    ok("Uvoz KV tabele prošao", res.get("ok"), res)
    D = {x["pid"]: x for x in get("oper_rows", 'pid ~ "71-%s"' % S)}
    ok("Uvezena 4 reda", len(D) == 4, list(D))
    a, b, c, d = (D.get(x, {}) for x in P)
    ok("РД1 > 0 → ostaje РД1 (3,5 т)", a.get("qty") == 3.5 and a.get("unit") == "т", (a.get("qty"), a.get("unit")))
    ok("РД1 = 0 i ed. «0» → količina i ed. iz РД2 (5,74 тн)", abs((b.get("qty") or 0) - 5.74111096) < 0.001 and b.get("unit") == "тн", (b.get("qty"), b.get("unit")))
    ok("РД1 prazan → РД2 (12 шт)", c.get("qty") == 12 and c.get("unit") == "шт", (c.get("qty"), c.get("unit")))
    ok("РД2 = 0 → ostaje РД1 (7 кг)", d.get("qty") == 7 and d.get("unit") == "кг", (d.get("qty"), d.get("unit")))
    ok("unit_c = «Ед. изм. по контрактации» (т, ne РД2 «тн»)", b.get("unit_c") == "т", b.get("unit_c"))
    ok("name_1c = «Наименование в 1С (складское)», ne datum", b.get("name_1c") == "Сталь арматурная 10-А500СЕ" and not str(a.get("name_1c", "")).startswith("2026"), (a.get("name_1c"), b.get("name_1c")))
    ok("object = «Наименование обьекта» (sa ь)", a.get("object") == "П1.Геленджик Марина. Этап 3", a.get("object"))
    ok("Dobavljač, УПД i stadija", a.get("supplier") == "Новосталь-Маркет АО" and "187099" in a.get("torg", "") and "Поставлено" in a.get("stage", ""), (a.get("supplier"), a.get("torg"), a.get("stage")))
    pg.goto(B + "/#/find/" + q(P[1])); pg.wait_for_timeout(4000); t = pg.inner_text("#fndr")
    for _ in range(3):   # как подсказывает сама программа: «Часть разделов не ответила — нажмите «НАЙТИ» ещё раз» (под нагрузкой ланца)
        if "не ответила" not in t: break
        print("  повтор поиска, не ответили:", pg.evaluate("JSON.stringify(FND.fail||null)")); pg.click("#fndb"); pg.wait_for_timeout(4000); t = pg.inner_text("#fndr")
    ok("Ukrštanje 🔎 Поиск: količina iz РД2 (5,74…), ne 0", P[1] in t and ("5,74" in t or "5.74" in t) and "— 0 " not in t, t[:400])
    ok("Ukrštanje: ПИД u pretrazi je tekst, ne opseg («111-00456», «71-898173»); «25-60» ostaje opseg", pg.evaluate("rngW('111-00456')===null&&rngVals('71-898173')===null&&Array.isArray(rngVals('25-60'))&&rngVals('25-60').length===36"), "")
    pg.evaluate("localStorage.removeItem('vs_pidzay_v1')"); pg.goto(B + "/#/pidzay"); pg.wait_for_selector("[data-pzp='0']", timeout=15000)
    pg.fill("[data-pzp='0']", P[1]); pg.press("[data-pzp='0']", "Enter"); pg.wait_for_timeout(2000); t = pg.inner_text("#pzrows")
    ok("Ukrštanje Заявка по ПИД: naziv iz 1С, ed. «т» (kontrakcija), stadija", "В 1С (складское): Сталь арматурная 10-А500СЕ" in t and "Ед. изм.: т" in t and "Стадия: Поставлено" in t, t[:400])
    # zhvk dugme
    pg.goto(B + "/zhvk.html"); pg.wait_for_selector("#rlb", timeout=15000)
    vis = pg.is_visible("#rlb") and "🗗" in pg.inner_text("#rlb") and pg.evaluate("(()=>{const b=document.getElementById('rlb').getBoundingClientRect(),z=document.getElementById('vkz').getBoundingClientRect();return Math.abs(b.top-z.top)<60&&b.left>=z.left&&!document.getElementById('rlbox')})()")
    ok("zhvk 1.9.124: ikonica 🗗 (osveži) pored 1 · 2 · 3, bez okvira sa tekstom", vis, pg.evaluate("document.getElementById('rlb').getBoundingClientRect().toJSON()"))
    pg.evaluate("window.__mark=1")
    with pg.expect_navigation(): pg.click("#rlb")
    ok("zhvk: klik ponovo učita stranicu", pg.evaluate("typeof window.__mark") == "undefined", "")
    ok("Bez grešaka JavaScript", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.123k: {sum(1 for _, c in RES if c)} из {len(RES)}")
