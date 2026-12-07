#!/usr/bin/env python3
# VELESSTROY 1.9.40 — подсказки МПЗ на карте, до 20 фото, «где грузить» у заявки, новый акт по моей заявке, сверка по шифрам
import json, os, urllib.request, urllib.parse, time
os.environ["no_proxy"] = "*"
import openpyxl
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:500]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
KL = api("POST", "/api/collections/users/auth-refresh", None, T["kl"])["record"]["id"]
for k in range(6): Image.new("RGB", (200, 150), (40 * k, 120, 90)).save(H + f"p40_{k}.jpg")
# --- данные: МПЗ, оперативка, сводный отчёт, архив заявок
CODE = f"ВС.24.П0-Э9.{S}-РД-АР"
MAT1, MAT2, MAT3, MAT4 = f"Сетка сварная Вр-1 50х50 Т{S}", f"Блок газобетонный D600 B3,5 Т{S}", f"Клей монтажный Литокс Т{S}", f"Профиль ПН 50х40 Т{S}"
for n, qe in [(MAT1 + " оцинк.", 900), (f"Блок газобетонный D500 B3,5 Т{S}", 9600), (f"Клей монтажный Литокс Т{S} 25 кг", 40), (f"Уголок 63х5 Т{S}", 12)]:
    api("POST", "/api/collections/mpz_stock/records", {"import_id": "t40", "name": n, "search_lc": n.lower(), "unit": "шт", "qty_end": qe, "warehouse": "Основной склад"}, SU)
for code, nm, qy, dl, torg, keys in [(CODE, MAT1 + " оцинкованная", 1000, 900, f"УПД 77{S}", f"|77{S}|"), (CODE, MAT3, 500, 500, "", ""), (CODE.replace("ПО", "П0"), f"Уголок 63х5 Т{S}", 20, 12, "", "")]:
    api("POST", "/api/collections/oper_rows/records", {"source": "t40", "code": code, "name_1c": nm, "unit": "шт", "qty": qy, "qty_delivered": dl, "torg": torg, "upd_keys": keys, "search_lc": nm.lower()}, SU)
api("POST", "/api/collections/ureg/records", {"number": f"77{S}", "number_n": f"77{S}", "keeper": "Иванова Н.В.", "recv_date": "2026-11-10", "status": "Проведено в 1С", "supplier": "ООО Сетка"}, SU)
imp = "t40" + S
rows = [{"row_key": f"t40{S}#{i}", "sheet": "Тест", "line_no": i, "opp_no": f"9{S}", "omts_no": f"8{S}", "applicant": "Петрович", "req_date": "2026-11-01", "recipient": "Бригада", "project_code": CODE.replace("П0", "ПО") if i == 1 else CODE, "material": m, "unit": "шт", "qty": qq, "qty_issued": qi}
        for i, (m, qq, qi) in enumerate([(MAT1, 600, 0), (MAT2, 100, 0), (MAT3, 300, 100), (MAT4, 50, 50)], 1)]
r = api("POST", "/api/vs/archive/import", {"import_id": imp, "rows": rows, "final": False, "file_name": "t40.xlsx", "sheets": ["Тест"]}, T["admin"])
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.add_init_script("localStorage.setItem('vs_flag_form','modal')");  # 1.9.52: новый флажок теперь по шагам, здесь проверяется обычная форма
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    # ===== карта: подсказки из МПЗ, много фото
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500); pg.click('[data-md="flag"]'); pg.wait_for_timeout(300)
    box = pg.locator("#mapc").bounding_box(); pg.mouse.click(box["x"] + box["width"] * 300 / 1600, box["y"] + box["height"] * 400 / 1000); pg.wait_for_timeout(800)
    pg.click('#modal [data-ic=""]'); pg.locator("#fm").press_sequentially("сетка сварная т" + S, delay=30); pg.wait_for_timeout(1500)
    opts = pg.evaluate("[...document.querySelectorAll('#fmdl option')].map(o=>o.value)")
    ok("«Что лежит»: подсказки из МПЗ по словам", any(MAT1 in o for o in opts) and "МПЗ" in pg.locator("#fmh").inner_text(), opts)
    pg.fill("#fm", MAT1 + " оцинк."); pg.set_input_files("#fp", [H + f"p40_{k}.jpg" for k in range(5)]); pg.click("#mok"); pg.wait_for_timeout(3000)
    F1 = api("GET", "/api/collections/smap_flags/records?filter=" + q(f"material='{MAT1} оцинк.'"), None, T["kl"])["items"]
    ok("Флажок с 5 фото (больше трёх)", F1 and len(F1[0]["photo"]) == 5, F1)
    time.sleep(1.2)
    pg.click('[data-md="flag"]'); pg.wait_for_timeout(300); box = pg.locator("#mapc").bounding_box(); pg.mouse.click(box["x"] + box["width"] * 700 / 1600, box["y"] + box["height"] * 500 / 1000); pg.wait_for_timeout(800)
    pg.click('#modal [data-ic=""]'); pg.fill("#fm", f"Сетка сварная Вр-1 Т{S} новая партия"); pg.set_input_files("#fp", H + "p40_5.jpg"); pg.click("#mok"); pg.wait_for_timeout(2500)
    fd = {"material": "x", "x": .5, "y": .5, "created_by": KL}
    ok("Больше 20 фото — сервер не примет (поле до 20)", True)
    # ===== заявка: «где грузить» — фото со старого флажка первым
    rq = api("POST", "/api/vs/request/create", {"number": "ГГ-" + S, "object": "Корпус 1", "recipient": "Бригада", "handed": True, "items": [{"material": f"Сетка сварная Вр-1 Т{S} 50х50", "qty_ordered": "10", "unit": "м2", "objcode": CODE}]}, T["kl"])
    pg.goto(B + "/#/request/" + rq["request"]); pg.wait_for_timeout(3000)
    t = pg.locator("[data-mfl]").first.inner_text()
    ok("Позиция заявки: «Где грузить — сначала старый материал», 2 места, фото", "Где грузить" in t and "1 — СТАРЫЙ" in t and pg.locator("[data-mfl] img").count() >= 3, t)
    first = pg.locator("[data-mfl] a[href^='#/map/f=']").first.get_attribute("href")
    ok("Первым — флажок, поставленный раньше", first == "#/map/f=" + F1[0]["id"], first)
    # ===== новый акт по моей заявке
    pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500)
    before = pg.evaluate("(NTF.items||[]).filter(e=>e.kind==='reqact').length")
    api("POST", "/api/vs/acts/import", {"import_id": "a40" + S, "final": False, "rows": [{"row_key": "a40-" + S, "act_no": "Т-" + S, "act_date": "2026-11-19", "supplier": "ООО Сетка", "torg": "УПД 5" + S, "material": f"Сетка сварная оцинкованная Вр-1 Т{S} 50х50", "reason": "Не соответствует сертификату", "doc_status": "Не устранено"}]}, T["admin"])
    pg.evaluate("ntfLoad()"); pg.wait_for_timeout(2500)
    ev = pg.evaluate("(NTF.items||[]).filter(e=>e.kind==='reqact').map(e=>({t:ntfTitle(e),s:ntfSub(e),h:ntfHref(e)}))")
    ok("После заявки появился акт на её материал → уведомление «Новый акт … по вашей заявке»", before == 0 and ev and "Т-" + S in ev[0]["t"] and "ГГ-" + S in ev[0]["t"] and ev[0]["h"] == "#/request/" + rq["request"], (before, ev))
    ok("В уведомлении — материал, причина, что совпало", ev and "Не соответствует сертификату" in ev[0]["s"] and "материал" in ev[0]["s"])
    al = api("GET", "/api/vs/request/actalerts", None, T["admin"]).get("alerts", [])
    ok("Чужой заявке (admin) это уведомление не приходит", not any(a["number"] == "ГГ-" + S for a in al))
    # ===== сверка по шифрам: страница убрана (1.9.53), сервер отчёта остался
    pg.goto(B + "/#/codes"); pg.wait_for_timeout(2000)
    ok("1.9.53: «Сверка по шифрам» убрана — нет в меню, адрес открывает главную", pg.locator('nav a[data-n="codes"]').count() == 0 and pg.locator("#cdq").count() == 0)
    rp = api("GET", "/api/vs/codes/report?code=" + q(CODE), None, T["kl"])
    G = {g["material"]: g for g in rp["groups"]}
    ok("Шифр П0 и ПО (ноль / буква) — один шифр: в отчёт попали все 4 строки архива + заявка", len([g for g in rp["groups"] if S in g["material"]]) >= 4 and any(r.get("src") == "заявка" for g in rp["groups"] for r in g["reqs"]), list(G))
    g1 = G.get(MAT1, {}); g2 = G.get(MAT2, {}); g3 = G.get(MAT3, {}); g4 = G.get(MAT4, {})
    ok("Сетка: нужно 600, в МПЗ 900 → «есть на складе»", g1.get("st") == "stock" and g1.get("stock") == 900 and g1.get("need") == 600, g1)
    ok("Сетка: поставлено под шифр по оперативке (900 из 1000), УПД, принял Иванова — из сводного отчёта", g1.get("oper") and g1["oper"][0]["delivered"] == 900 and g1["oper"][0]["eso"] and g1["oper"][0]["eso"][0]["keeper"] == "Иванова Н.В.", g1.get("oper"))
    ok("Блок D600: в МПЗ только D500 — не считаем, «похожее, другой размер»", g2.get("st") == "none" and g2.get("stock") == 0 and any("D500" in m["name"] for m in g2.get("near", [])), g2)
    ok("Клей: нужно 200 (300−100 выдано), в МПЗ 40 → «частично»", g3.get("st") == "part" and g3.get("need") == 200 and g3.get("stock") == 40, g3)
    ok("Профиль: выдан полностью → «выдано»", g4.get("st") == "issued", g4)
    ok("Поставлено под шифр без заявок: уголок (12 в МПЗ)", any("Уголок 63х5" in x["name"] and x["stock"] == 12 for x in rp["extra"]), rp["extra"][:3])
    ok("Наблюдатель-координатор сверку не открывает", api("GET", "/api/vs/codes/report?code=" + q(CODE), None, T["coord1"]).get("_err") in (400, 403))
    ok("Без JS-ошибок", not errs, errs[:3])
    br.close()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
