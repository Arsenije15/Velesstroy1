#!/usr/bin/env python3
# VELESSTROY 1.9.58 — у флажка свой номер; в заявке «взято с флажка №»; выдача по заявке сама уменьшает количество на флажке
import json, os, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import requests, openpyxl
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
KL = api("POST", "/api/collections/users/auth-refresh", None, T["kl"])["record"]["id"]
def get(col, flt, extra=""): return api("GET", f"/api/collections/{col}/records?perPage=500{extra}&filter=" + q(flt), None, SU).get("items", [])
def fl(i): return api("GET", "/api/collections/smap_flags/records/" + i, None, SU)
def mkflag(mat, qty, unit, items=None, x=0.3):
    return requests.post(B + "/api/collections/smap_flags/records", headers={"Authorization": T["kl"]}, proxies={"http": None},
        data={"x": str(x), "y": "0.4", "zone": "Площадка 58", "material": mat, "qty": qty, "unit": unit, "items": json.dumps(items or [], ensure_ascii=False), "created_by": KL}).json()
F1 = mkflag(f"Швеллер 20П Ф{S}", "100", "шт", [{"m": f"Уголок 75х6 Ф{S}", "q": "40", "u": "шт"}])
F2 = mkflag(f"Арматура А500 ф12 Ф{S}", "2,5", "т", x=0.35)
ok("Новый флажок получает номер, следующий получает +1", F1.get("no", 0) > 0 and F2.get("no") == F1.get("no") + 1, (F1.get("no"), F2.get("no")))
ok("Номер флажка — в поиске («№N»)", f"№{F1['no']}" in F1.get("search_lc", ""), F1.get("search_lc", "")[:80])
u = requests.patch(B + "/api/collections/smap_flags/records/" + F1["id"], headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"no": "999", "note": "у ворот"}).json()
ok("Номер при изменении флажка не меняется", u.get("no") == F1["no"] and u.get("note") == "у ворот", u.get("no"))
old = get("smap_flags", "no = 0 || no = null")
ok("У всех старых флажков тоже есть номера", not old, len(old))
R = api("POST", "/api/vs/request/create", {"number": "ФЛ-" + S, "object": "Корпус 58", "recipient": "Бригада 3", "items": [{"material": f"Уголок 75х6 Ф{S}", "qty_ordered": "30", "unit": "шт"}, {"material": f"Арматура ф12 Ф{S}", "qty_ordered": "1", "unit": "т"}]}, T["kl"])
RID = R["request"]; I = get("request_items", f"request='{RID}'", "&sort=sort")
api("POST", "/api/vs/request/issue", {"item": I[0]["id"], "qty_issued": "10"}, T["kl"])
ok("Нет такого флажка — понятный отказ", "нет на карте" in api("POST", "/api/vs/item/flag", {"item": I[0]["id"], "no": "99999"}, T["kl"]).get("_body", ""))
j = api("POST", "/api/vs/item/flag", {"item": I[0]["id"], "no": F1["no"], "mat": f"Уголок 75х6 Ф{S}", "apply": True}, T["kl"])
ok("Привязка к флажку: уже выданные 10 сняты с уголка (40 → 30), швеллер не тронут", j.get("applied") == 10 and fl(F1["id"])["items"][0]["q"] == "30" and fl(F1["id"])["qty"] == "100", (j, fl(F1["id"])["items"]))
api("POST", "/api/vs/request/issue", {"item": I[0]["id"], "qty_issued": "25"}, T["kl"])
ok("Дальше выдача сама снимает с флажка (+15 → осталось 15)", fl(F1["id"])["items"][0]["q"] == "15", fl(F1["id"])["items"])
api("POST", "/api/vs/request/issue", {"item": I[0]["id"], "qty_issued": "22"}, T["kl"])
ok("Уменьшили выданное — вернулось на флажок (18)", fl(F1["id"])["items"][0]["q"] == "18", fl(F1["id"])["items"])
tk = get("smap_takes", f"flag='{F1['id']}'", "&sort=created")
ok("История флажка: −10, −15, возврат +3, заявка №, было/стало", [t["qty"] for t in tk] == [10, 15, -3] and tk[0]["number"] == "ФЛ-" + S and tk[0]["before"] == "40" and tk[-1]["after"] == "18", [(t["qty"], t["before"], t["after"]) for t in tk])
# второй материал — без выбора, по названию; десятичные
api("POST", "/api/vs/item/flag", {"item": I[1]["id"], "no": F2["no"]}, T["kl"])
api("POST", "/api/vs/request/issue", {"item": I[1]["id"], "qty_issued": "0,8"}, T["kl"])
ok("Флажок с одним материалом: 2,5 т − 0,8 = 1,7 т", fl(F2["id"])["qty"] == "1,7", fl(F2["id"])["qty"])
# пересечение: удаление доставленной отгрузки возвращает выданное → и на флажок
sh = api("POST", "/api/vs/shipment/create", {"vehicle": "КАМАЗ Ф" + S, "lines": [{"item": I[0]["id"], "qty": "4"}]}, T["kl"])["shipment"]
import io; from PIL import Image; b_ = io.BytesIO(); Image.new("RGB", (60, 40), (9, 9, 9)).save(b_, "JPEG")
requests.post(B + "/api/collections/request_files/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"request": RID, "kind": "shipment", "shipment": sh, "uploaded_by": KL}, files={"file": ("s.jpg", b_.getvalue(), "image/jpeg")})
api("POST", "/api/vs/request/shipment/action", {"shipment": sh, "action": "send"}, T["kl"])
api("POST", "/api/vs/request/shipment/action", {"shipment": sh, "action": "deliver", "issue": [{"item": I[0]["id"], "qty": 4}]}, T["kl"])
ok("Пересечение: доставка по отгрузке тоже снимает с флажка (18 → 14)", fl(F1["id"])["items"][0]["q"] == "14", fl(F1["id"])["items"])
api("POST", "/api/vs/shipment/delete", {"shipment": sh, "reason": "тест 58"}, T["boss"])
ok("Пересечение: удаление доставленной отгрузки вернуло на флажок (18)", fl(F1["id"])["items"][0]["q"] == "18", fl(F1["id"])["items"])
ok("Просмотр (coord) привязывать не может", api("POST", "/api/vs/item/flag", {"item": I[0]["id"], "no": F1["no"]}, T["coord1"]).get("_err") in (401, 403))
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True, accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    R2 = api("POST", "/api/vs/request/create", {"number": "ФЛ2-" + S, "object": "Корпус 58", "recipient": "Бригада 4", "items": [{"material": f"Швеллер 20П Ф{S}", "qty_ordered": "12", "unit": "шт"}]}, T["kl"])["request"]
    I2 = get("request_items", f"request='{R2}'")[0]
    api("POST", "/api/vs/request/issue", {"item": I2["id"], "qty_issued": "5"}, T["kl"])
    pg.goto(B + f"/#/request/{R2}"); pg.wait_for_timeout(2500)
    if pg.locator("#oldok").count(): pg.click("#oldok"); pg.wait_for_timeout(300)
    ok("В позиции заявки кнопка «🚩 Взято с флажка №…»", pg.locator(f'[data-iflb="{I2["id"]}"]').count() == 1)
    ok("«Где грузить» показывает номер флажка", f"№ {F1['no']}" in pg.inner_text(f'[data-mfl="{I2["id"]}"]'), pg.inner_text(f'[data-mfl="{I2["id"]}"]')[:200])
    pg.click(f'[data-iflb="{I2["id"]}"]'); pg.wait_for_timeout(500); pg.fill("#iflno", str(F1["no"])); pg.wait_for_timeout(1200)
    ok("Ввели номер — видны материалы флажка, выбран похожий (швеллер)", pg.locator('#iflm input[name="iflr"]').count() == 2 and pg.locator('#iflm input[name="iflr"]').nth(0).is_checked(), pg.inner_text("#iflm"))
    ok("Предлагает снять уже выданное (5 шт)", pg.locator("#iflap").is_checked() and "5 шт" in pg.inner_text("#modal"))
    pg.click("#mok"); pg.wait_for_timeout(2500)
    ok("Сохранено: швеллер на флажке 100 → 95", fl(F1["id"])["qty"] == "95", fl(F1["id"])["qty"])
    ok("В позиции: «Взято с флажка № …, осталось 95 шт»", f"№ {F1['no']}" in pg.inner_text("#main") and "осталось 95 шт" in pg.inner_text("#main"), pg.inner_text(f'[data-ifl="{I2["id"]}"]'))
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500)
    ok("На карте флажок с номером", (pg.locator(f'[data-fl="{F1["id"]}"] text').text_content() or "").strip() == str(F1["no"]))
    pg.evaluate(f"mapFlagView('{F1['id']}')"); pg.wait_for_timeout(1200); t = pg.inner_text("#modal")
    ok("Окно флажка: № и «Взято по заявкам» — было, взято, осталось, № заявок", f"№ {F1['no']}" in t and "Взято по заявкам" in t and "ФЛ-" + S in t and "ФЛ2-" + S in t and "осталось 18" in t and "осталось 95" in t, t[:600])
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    with pg.expect_download() as d: pg.evaluate("document.querySelector('#mapxl').click()")
    d.value.save_as(H + "m58.xlsx"); rows = [r for r in openpyxl.load_workbook(H + "m58.xlsx").active.iter_rows(values_only=True)]
    ok("Excel карты: колонка «№ флажка»", rows[3][0] == "№ флажка" and any(r[0] == F1["no"] and r[3] == f"Швеллер 20П Ф{S}" for r in rows), rows[3][:4])
    br.close()
ok("Без JS-ошибок", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
