#!/usr/bin/env python3
# VELESSTROY 1.9.8 — работа без интернета (заявки, отгрузка, фото груза) в настоящем браузере
import json, os, io, urllib.request
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
# заявка для теста
rq = api("POST", "/api/vs/request/create", {"number": "OFF-77", "object": "Корпус Оффлайн", "recipient": "Петров", "items": [
    {"material": "Фланец стальной 159 ГОСТ 33259", "unit": "шт", "qty_ordered": "10"}, {"material": "Труба 57х3", "unit": "м", "qty_ordered": "100"}]}, T["kl"])
if "_err" in rq:  # другой путь создания в этой версии
    rq = api("POST", "/api/vs/requests/create", {"number": "OFF-77", "object": "Корпус Оффлайн", "recipient": "Петров", "items": [
        {"material": "Фланец стальной 159 ГОСТ 33259", "unit": "шт", "qty_ordered": "10"}, {"material": "Труба 57х3", "unit": "м", "qty_ordered": "100"}]}, T["kl"])
ok("Подготовка: заявка OFF-77 создана", "_err" not in rq, rq)
img = io.BytesIO(); Image.new("RGB", (800, 600), (120, 90, 40)).save(img, "JPEG"); open("/tmp/gruz.jpg", "wb").write(img.getvalue())
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    ctx = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(6000)
    snap = pg.evaluate("""()=>new Promise(r=>{const o=indexedDB.open("vs_offline",1);o.onsuccess=()=>{const g=o.result.transaction("kv").objectStore("kv").get("data");g.onsuccess=()=>r(g.result?{n:g.result.requests.length,i:g.result.items.length}:null)}})""")
    ok("При связи: копия заявок сохранена в телефоне", snap and snap["n"] >= 1 and snap["i"] >= 2, snap)
    sw = pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>!!(r&&r.active))")
    ok("При связи: страница сохранена для запуска без интернета", sw)
    # ---- без сети: перезапуск программы ----
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_timeout(3000)
    t = pg.locator("#main").inner_text()
    ok("Без сети: программа открылась, режим «Без интернета»", "Без интернета" in t and "Заявки" in t, [t[:300], errs, pg.locator("body").inner_text()[:300]])
    ok("Без сети: OFF-77 в списке", "OFF-77" in t)
    pg.fill("#ofq", "159 фланец"); pg.click("#ofb"); pg.wait_for_timeout(300)
    t = pg.locator("#main").inner_text()
    ok("Без сети: поиск «159 фланец» (слова в любом порядке) находит OFF-77", "OFF-77" in t and "Заявки (" in t, t[:400])
    pg.fill("#ofq", "нетакогоматериала"); pg.click("#ofb"); pg.wait_for_timeout(300)
    ok("Без сети: несуществующее — «Ничего не найдено»", "Ничего не найдено" in pg.locator("#main").inner_text())
    pg.fill("#ofq", "OFF-77"); pg.click("#ofb"); pg.wait_for_timeout(300)
    pg.locator("a.it", has_text="OFF-77").first.click(); pg.wait_for_timeout(500)
    t = pg.locator("#main").inner_text()
    ok("Без сети: карточка заявки с позициями", "Заявка № OFF-77" in t and "Фланец стальной 159" in t and "осталось" in t, t[:400])
    pg.click("#ofsh"); pg.wait_for_timeout(500)
    ok("Без сети: форма отгрузки, позиции заявки уже выбраны", pg.locator("#modal [data-li]:checked").count() == 2)
    pg.click("#modal #mok"); pg.wait_for_timeout(400)
    ok("Без сети: без машины — не сохраняет", pg.locator("#modal").count() == 1)
    pg.fill("#ofv", "КАМАЗ А777АА 93"); pg.fill("#ofd", "Иванов")
    pg.locator("#modal [data-lq]").first.fill("4")
    pg.set_input_files("#ofph", "/tmp/gruz.jpg"); pg.wait_for_timeout(800)
    pg.set_input_files("#ofpg", "/tmp/gruz.jpg"); pg.wait_for_timeout(800)
    ok("Без сети: 2 фото груза видны в форме", pg.locator("#ofpv img").count() == 2)
    pg.click("#modal #mok"); pg.wait_for_timeout(800)
    t = pg.locator("#main").inner_text()
    ok("Без сети: отгрузка в очереди", pg.locator("#modal").count() == 0 and "В ОЧЕРЕДИ" in t, t[:400])
    ok("Без сети: кнопка очереди «1 в очереди»", "1 в очереди" in pg.locator("#offq").inner_text())
    # перезапуск без сети — очередь не теряется
    pg.reload(); pg.wait_for_timeout(2500)
    ok("Без сети: после перезапуска очередь сохранилась", "1 в очереди" in pg.locator("#offq").inner_text())
    pg.goto(B + "/#/upd"); pg.wait_for_timeout(500)
    ok("Без сети: другие разделы недоступны — возврат к заявкам", "#/requests" in pg.url)
    # ---- сеть появилась ----
    ctx.set_offline(False)
    pg.evaluate("offTry()"); pg.wait_for_timeout(5000)
    ok("Связь: очередь отправлена и пуста", not pg.locator("#offq").is_visible(), pg.locator("#offq").inner_text() if pg.locator("#offq").count() else "")
    sh = api("GET", "/api/collections/request_shipments/records?filter=" + urllib.parse.quote('vehicle="КАМАЗ А777АА 93"'), None, T["admin"])
    ok("Связь: на сервере ровно одна отгрузка с client_id", sh.get("totalItems") == 1 and sh["items"][0].get("client_id"), sh)
    s0 = sh["items"][0] if sh.get("items") else {}
    ln = s0.get("lines") or []
    ok("Связь: в отгрузке 2 позиции, фланец 4 шт", len(ln) == 2 and any(float(l["qty"]) == 4 for l in ln), ln)
    fl = api("GET", "/api/collections/request_files/records?filter=" + urllib.parse.quote(f'shipment="{s0.get("id")}"&&kind="shipment"'), None, T["admin"])
    ok("Связь: 2 фото груза привязаны к отгрузке", fl.get("totalItems") == 2, fl)
    t = pg.locator("#main").inner_text()
    ok("Связь: обычный режим вернулся (нет баннера «Без интернета»)", "Без интернета" not in t, t[:200])
    # повторная отправка той же очереди не создаёт дубль (сервер)
    d = api("POST", "/api/vs/shipment/create", {"request": "", "lines": [{"item": ln[0]["item"], "qty": "1"}], "steps": ["Погрузка"], "vehicle": "X", "client_id": s0.get("client_id")}, T["kl"])
    ok("Сервер: повтор с тем же client_id — без дубля", d.get("duplicate") and d.get("shipment") == s0.get("id"), d)
    # фото к уже существующей отгрузке без сети
    ctx.set_offline(True); pg.reload(); pg.wait_for_timeout(2500)
    inp = pg.locator(f'[data-ofp="{s0.get("id")}"]')
    ok("Без сети: у отгрузки кнопка «📷 Фото груза»", inp.count() == 1)
    if inp.count():
        inp.set_input_files("/tmp/gruz.jpg"); pg.wait_for_timeout(1000)
    ok("Без сети: фото к отгрузке в очереди", "1 в очереди" in pg.locator("#offq").inner_text())
    ctx.set_offline(False); pg.evaluate("offTry()"); pg.wait_for_timeout(4000)
    fl = api("GET", "/api/collections/request_files/records?filter=" + urllib.parse.quote(f'shipment="{s0.get("id")}"&&kind="shipment"'), None, T["admin"])
    ok("Связь: третье фото дошло", fl.get("totalItems") == 3, fl.get("totalItems"))
    # перекрёстно: обычный экран заявки показывает отгрузку
    pg.goto(B + "/#/request/" + s0.get("request", "")); pg.wait_for_timeout(2000)
    ok("Перекрёстно: обычная карточка заявки показывает отгрузку КАМАЗ", "А777АА" in pg.locator("#main").inner_text())
    ok("Без ошибок JS", not errs, errs)
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
