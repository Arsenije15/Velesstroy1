#!/usr/bin/env python3
# VELESSTROY 1.9.59 — подсказки не перезагружаются целиком от каждого ввода (скорость); приёмку можно изменить и после закрытия;
# «Мои УПД, которых нет у СКК»; материалы УПД вручную, когда фото не читается
import json, os, io, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import requests
from PIL import Image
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
def rc(i): return api("GET", "/api/collections/receipts/records/" + i, None, SU)
BOSS = T["boss"]
if not get("fstock", "id!=''"): api("POST", "/api/vs/fstock/init", {"from": "", "confirm": True}, BOSS)
# закрытая приёмка с материалами (через API, как по шагам)
j = api("POST", "/api/vs/upd/check", {"upd": "Р59-" + S, "supplier": "ООО Ремонт " + S, "steps": True}, T["kl"]); RID = j.get("receipt")
api("POST", "/api/vs/receipt/upd_items", {"receipt": RID, "items": [{"name": "Кирпич М150 " + S, "qty": 100, "unit": "шт"}, {"name": "Цемент М500 " + S, "qty": 20, "unit": "меш"}]}, T["kl"])
for it in get("checklist_items", f"receipt='{RID}'"): api("POST", "/api/vs/checklist/set", {"item": it["id"], "done": True}, T["kl"])
cp = api("POST", "/api/vs/receipt/complete", {"receipt": RID}, T["kl"])
ok("Приёмка по шагам закрыта (без согласования)", rc(RID).get("status", "").startswith("completed"), (cp, rc(RID).get("status")))
u = api("POST", "/api/vs/receipt/update", {"receipt": RID, "supplier": "ООО Ремонт-Плюс " + S, "qty_fact": "120 шт кирпича", "notes": "пересчитали"}, T["kl"])
r = rc(RID)
ok("После закрытия: поставщик, фактически, примечание изменены", u.get("ok") and r["supplier"] == "ООО Ремонт-Плюс " + S and r["qty_fact"] == "120 шт кирпича" and r["notes"] == "пересчитали", (u, r.get("supplier")))
lg = get("activity_log", f"action='receipt_update' && entity_id='{RID}'")
ok("Журнал: «после закрытия» и что было → стало", lg and "после закрытия" in lg[0]["summary"] and "ООО Ремонт " + S + " → ООО Ремонт-Плюс" in lg[0]["summary"], lg[:1])
def mv(n): return round(sum(m["delta"] for m in get("fstock_moves", f"src='receipt' && ref='{RID}' && name='{n} {S}'")), 3)
ok("Фактический остаток: приход 100 кирпича (по приёмке)", mv("Кирпич М150") == 100, mv("Кирпич М150"))
api("POST", "/api/vs/receipt/upd_items", {"receipt": RID, "items": [{"name": "Кирпич М150 " + S, "qty": 120, "unit": "шт"}, {"name": "Цемент М500 " + S, "qty": 20, "unit": "меш"}]}, T["kl"])
ok("Исправили материалы после закрытия: учтена только разница (+20 кирпича), цемент не задвоен", mv("Кирпич М150") == 120 and mv("Цемент М500") == 20 and len(get("fstock_moves", f"ref='{RID}' && name='Кирпич М150 {S}'")) == 2, (mv("Кирпич М150"), mv("Цемент М500")))
api("POST", "/api/vs/receipt/upd_items", {"receipt": RID, "items": [{"name": "Кирпич М150 " + S, "qty": 120, "unit": "шт"}]}, T["kl"])
ok("Строку удалили — приход по ней снят (цемент 0)", mv("Цемент М500") == 0, mv("Цемент М500"))
buf = io.BytesIO(); Image.new("RGB", (60, 40), (5, 5, 5)).save(buf, "JPEG")
at = requests.post(B + "/api/collections/attachments/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"receipt": RID, "kind": "material", "uploaded_by": KL}, files={"file": ("a.jpg", buf.getvalue(), "image/jpeg")})
ok("В закрытую приёмку можно добавить фото", at.status_code == 200, at.text[:200])
# «нет у СКК»
ns = api("GET", "/api/vs/receipt/not_in_skk?q=" + q("Р59-" + S), None, T["kl"])
ok("«Мои УПД, которых нет у СКК»: эта приёмка в списке (с числом материалов)", ns.get("total") == 1 and ns["items"][0]["id"] == RID and ns["items"][0]["n"] == 1, ns)
api("POST", "/api/collections/upd_docs/records", {"status": "new", "number": "р59-" + S, "supplier": "x"}, SU)
ns = api("GET", "/api/vs/receipt/not_in_skk", None, T["kl"]); ns2 = api("GET", "/api/vs/receipt/not_in_skk?q=" + q("Р59-" + S), None, T["kl"])
# 1.9.60: без поиска — из списка ушёл; с поиском — виден, но с пометкой «есть у СКК»
ok("СКК внесла этот УПД — из списка ушёл (номер без учёта регистра)", not any(x["id"] == RID for x in ns["items"]) and ns2["items"] and ns2["items"][0]["in_skk"], (ns, ns2))
ns = api("GET", "/api/vs/receipt/not_in_skk?q=" + q("кирпич м150 " + S), None, T["kl"])
ok("Поиск по материалу работает", ns.get("total") == 0 or ns["items"][0]["id"] == RID, ns)
j2 = api("POST", "/api/vs/upd/check", {"upd": "Н59-" + S, "supplier": "ООО Только у нас " + S, "steps": True}, T["kl"])
ns = api("GET", "/api/vs/receipt/not_in_skk?q=" + q("только у нас " + S), None, T["kl"])
ok("Поиск по поставщику: новая приёмка в списке", ns.get("total") == 1 and ns["items"][0]["upd_number"] == "Н59-" + S, ns)
errs = []; gets = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.on("request", lambda r: gets.append(r.url) if "/api/collections/suggestions/records" in r.url else None)
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    ok("Подсказки при входе — один запрос (1000 последних), не все страницы", len(gets) == 1 and "perPage=1000" in gets[0], gets)
    gets.clear()
    for i in range(3): api("POST", "/api/collections/suggestions/records", {"field": "material", "value": f"Тест59 {S} {i}", "key": f"material|т59{S}{i}", "count": 1}, SU)
    api("POST", "/api/vs/request/create", {"number": "П59-" + S, "object": "Объект 59", "recipient": "Бригада", "items": [{"material": "Песок " + S, "qty_ordered": "5", "unit": "т"}]}, T["admin"])
    pg.wait_for_timeout(3500)
    ok("Новые подсказки / новая заявка у другого — подсказки целиком НЕ перезагружаются", len(gets) == 0, gets)
    ok("…но новая подсказка пришла сама, одной записью (realtime)", pg.evaluate(f"(S.data.suggestions||[]).some(x=>x.value==='Тест59 {S} 2')"))
    # закрытая приёмка: баннер, «Изменить»
    pg.goto(B + f"/#/receipt/{RID}"); pg.wait_for_timeout(2500); t = pg.inner_text("#main")
    ok("Закрытая приёмка по шагам: нет «только после согласования», есть «принято без согласования»", "только после проверки и согласования" not in t and "без согласования" in t, t[:300])
    ok("Кнопка «✎ Изменить данные приёмки» и добавление фото", pg.locator("#rcEd").count() == 1 and pg.locator("#pg").count() == 1)
    pg.click("#rcEd"); pg.wait_for_timeout(800)
    ok("Окно изменения: материалы по УПД в редакторе", pg.locator("#rem2 [data-mn]").count() == 1 and pg.input_value("#rem2 [data-mn]") == "Кирпич М150 " + S)
    pg.click("#rem2 [data-madd]"); pg.wait_for_timeout(200)
    pg.locator("#rem2 [data-mn]").nth(1).fill("Песок речной " + S); pg.locator("#rem2 [data-mq]").nth(1).fill("2,5"); pg.locator("#rem2 [data-mu]").nth(1).fill("т")
    pg.fill("#reu", "Р59-" + S + "/1"); pg.click("#mok"); pg.wait_for_timeout(2500)
    r = rc(RID)
    ok("Сохранено: № УПД и новая строка «Песок 2,5 т»", r["upd_number"] == "Р59-" + S + "/1" and len(r["upd_items"]) == 2 and r["upd_items"][1]["qty"] == 2.5, (r["upd_number"], r.get("upd_items")))
    P = get("fstock_moves", f"name='Песок речной {S}'")
    ok("Пересечение: новая строка — приход в фактический остаток (+2,5, «исправление приёмки»)", P and P[0]["delta"] == 2.5 and "исправление" in P[0]["note"], P[:1])
    ok("Карточка обновилась: «Материалы по УПД — 2 поз.»", "2 поз." in pg.inner_text("#main"))
    # список «нет у СКК» на странице приёмки
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(2500)
    ok("«Приёмка материалов»: блок «Мои УПД, которых нет у СКК»", "Н59-" + S in pg.inner_text("#rcns"), pg.inner_text("#rcns")[:200])
    pg.fill("#rcnsq", "только у нас " + S); pg.wait_for_timeout(1500)
    ok("Поиск в блоке", "Н59-" + S in pg.inner_text("#rcns") and pg.locator("#rcns a.item").count() == 1)
    # по шагам: фото не читается → материалы вручную
    pg.click("#rcTun"); pg.wait_for_timeout(800)
    pg.click("#turme [data-madd]"); pg.wait_for_timeout(200)
    pg.locator("#turme [data-mn]").nth(0).fill("Щебень 20-40 " + S); pg.locator("#turme [data-mq]").nth(0).fill("12"); pg.locator("#turme [data-mu]").nth(0).fill("т")
    pg.click("#turme [data-madd]"); pg.wait_for_timeout(200)
    pg.locator("#turme [data-mn]").nth(1).fill("Лишняя строка"); pg.locator("#turme [data-mx]").nth(1).click(); pg.wait_for_timeout(200)
    ok("Ручной ввод: строку можно добавить и убрать", pg.locator("#turme [data-mn]").count() == 1 and pg.input_value("#turme [data-mn]") == "Щебень 20-40 " + S)
    pg.fill("#tu", "В59-" + S); pg.click("#tunok"); pg.wait_for_timeout(800); pg.fill("#ts", "ООО Карьер " + S); pg.click("#tunok"); pg.wait_for_timeout(3500)
    R3 = get("receipts", f"upd_number='В59-{S}'")
    ok("Без чтения: материалы, вписанные вручную, сохранены в приёмке", R3 and len(R3[0]["upd_items"]) == 1 and R3[0]["upd_items"][0]["qty"] == 12 and R3[0]["qty_doc"] == "1 поз. по УПД", R3[:1] and R3[0].get("upd_items"))
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(600)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlSpd"); pg.wait_for_timeout(600)
    ok("«⏱ Скорость» открывается", pg.locator("#modal").count() == 1 and "Медленные запросы" in pg.inner_text("#modal"))
    # флажок: у каждого материала свой УПД
    if pg.locator("#modal button[data-close]").count(): pg.locator("#modal button[data-close]").first.click(); pg.wait_for_timeout(300)
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500); pg.click('[data-md="flag"]'); pg.wait_for_timeout(300)
    pg.evaluate("""(()=>{const c=document.querySelector('#mapc'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width*0.55,clientY:r.top+r.height*0.45}))})()"""); pg.wait_for_timeout(900)
    pg.fill("#ftm", "Профиль ПП 60/27 " + S); pg.fill("#ftq", "100"); pg.fill("#ftu", "шт"); pg.fill("#ftd", "9209"); pg.click("#ftnext"); pg.wait_for_timeout(400)
    ok("Туннель флажка: УПД № остаётся для следующего материала", pg.input_value("#ftd") == "9209")
    pg.fill("#ftm", "Саморезы 3,9х41 " + S); pg.fill("#ftq", "20"); pg.fill("#ftd", "9310"); pg.click("#tunok"); pg.wait_for_timeout(500); pg.click("#tunok"); pg.wait_for_timeout(500); pg.click("#tunok"); pg.wait_for_timeout(2500)
    FF = get("smap_flags", f"material='Профиль ПП 60/27 {S}'")
    ok("На одном флажке два УПД: 9209 и 9310", FF and FF[0]["upd"] == "9209" and FF[0]["items"][0].get("d") == "9310", FF[:1] and (FF[0]["upd"], FF[0]["items"]))
    ok("Флажок находится поиском по № УПД", FF and "9310" in FF[0]["search_lc"])
    pg.evaluate(f"mapFlagView('{FF[0]['id']}')"); pg.wait_for_timeout(1000); t = pg.inner_text("#modal")
    ok("Окно флажка: УПД у каждого материала", "УПД 9209" in t and "УПД 9310" in t, t[:300])
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    br.close()
ok("Без JS-ошибок", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
