#!/usr/bin/env python3
# VELESSTROY 1.9.22 — две фазы заявки: «📬 на почте» (не считается) → «✔ Принято» (с этой даты неделя)
import json, os, urllib.request, urllib.parse, datetime
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
KL = T["kl"]
import time as _t; SFX = str(int(_t.time()))[-5:]
m1 = api("POST", "/api/vs/request/create", {"number": "PM-1-" + SFX, "object": "Корпус Л", "recipient": "Иванов", "handed": False, "items": [{"material": "Песок", "unit": "т", "qty_ordered": "5"}]}, KL); M1 = m1.get("request") or m1.get("id")
m2 = api("POST", "/api/vs/request/create", {"number": "PM-2-" + SFX, "object": "Корпус Л", "recipient": "Иванов", "handed": False, "items": [{"material": "Щебень", "unit": "т", "qty_ordered": "3"}]}, KL); M2 = m2.get("request") or m2.get("id")
o1 = api("POST", "/api/vs/request/create", {"number": "PM-3-" + SFX, "object": "Корпус Л", "recipient": "Иванов", "items": [{"material": "Цемент", "unit": "т", "qty_ordered": "1"}]}, KL); O1 = o1.get("request") or o1.get("id")
g = lambda i: api("GET", "/api/collections/requests/records/" + i, None, KL)
ok("Заявка с почты (handed=false) — без даты передачи", M1 and not g(M1).get("handed_at"))
ok("Перекрёстно: старый вызов без поля — сразу в работе (как раньше)", g(O1).get("handed_at"))
ok("Дата передачи в будущем — ошибка", api("POST", "/api/vs/request/handed", {"id": M1, "date": "2030-01-01"}, KL).get("_err") == 400)
ok("Дата передачи раньше появления заявки — ошибка", api("POST", "/api/vs/request/handed", {"id": M1, "date": "2020-01-01"}, KL).get("_err") == 400)
ok("СКК не может нажать «Принято»", api("POST", "/api/vs/request/handed", {"id": M1}, T["skk1"]).get("_err") == 403)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU"); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/home"); pg.wait_for_timeout(1500)   # 1.9.68: вход открывает дашборд, счётчики — на классической главной
    k = pg.locator('.kpi.b[data-go="#/requests"]').inner_text()
    ok("Главная: счётчик открытых без «на почте», рядом «+N на почте»", "на почте" in k, k)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    ok("Вкладка «📬 На почте · N»", "На почте · " in pg.locator(".tabs").inner_text(), pg.locator(".tabs").inner_text())
    ok("В «Открытых» заявок с почты нет, P-3 есть", "PM-1-" + SFX not in pg.locator("#rql").inner_text() and "PM-3-" + SFX in pg.locator("#rql").inner_text())
    pg.locator('[data-rs="mail"]').click(); pg.wait_for_timeout(1500)
    t = pg.locator("#rql").inner_text()
    ok("«На почте»: P-1 и P-2, «на почте, ещё не передали», кнопка «✔ Принято»", "PM-1-" + SFX in t and "PM-2-" + SFX in t and "ещё не передали" in t and pg.locator(f'[data-rqacc="{M1}"]').count() == 1 and pg.locator(f'[data-rqacc="{M2}"]').count() == 1, t[:200])
    pg.locator(f'[data-rqacc="{M2}"]').click(); pg.wait_for_timeout(1800)
    ok("«✔ Принято» из списка — P-2 ушла из «На почте»", "PM-2-" + SFX not in pg.locator("#rql").inner_text() and g(M2).get("handed_at"))
    pg.goto(B + "/#/request/" + M1); pg.wait_for_timeout(1800)
    ok("Заявка: «📬 НА ПОЧТЕ», баннер и «✔ ПРИНЯТО»", "НА ПОЧТЕ" in pg.locator("h1").inner_text() and pg.locator("#rqmb").count() == 1 and pg.locator("#rqhb").count() == 1)
    y = (datetime.date.today() - datetime.timedelta(days=0)).isoformat()
    pg.fill("#rqhd", y); pg.click("#rqhb"); pg.wait_for_timeout(2000)
    tx = pg.locator("#main").inner_text()
    ok("После «Принято»: «Передана на склад …, в работе 0 дн.», статус ОТКРЫТА", "Передана на склад" in tx and "в работе 0 дн." in tx and "ОТКРЫТА" in pg.locator("h1").inner_text(), tx[:300])
    pg.once("dialog", lambda d: d.accept()); pg.click("#rqhu"); pg.wait_for_timeout(1800)
    ok("«вернуть на почту» — снова баннер", pg.locator("#rqmb").count() == 1 and not g(M1).get("handed_at"))
    # неделя — от даты передачи: передали 8 дней назад (дата не раньше создания — правим под администратором)
    su = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
    old = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=8)).strftime("%Y-%m-%d %H:%M:%S.000Z")
    api("PATCH", "/api/collections/requests/records/" + M2, {"handed_at": old}, su)
    pg.goto(B + "/#/requests"); pg.reload(); pg.wait_for_timeout(2500)
    ok("В списке P-2: «в работе 8 дн.» красным", "в работе 8 дн." in pg.locator("#rql").inner_text())
    pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500); pg.click("#ntfb"); pg.wait_for_timeout(600)
    mt = pg.locator("#modal").inner_text()
    ok("🔔 «Заявка № P-2 в работе больше 7 дней (с передачи …)»; P-1 на почте — нет", "PM-2-" + SFX + " в работе больше 7 дней (с передачи" in mt and "PM-1-" + SFX not in mt, mt[:300])
    pg.click("#modal [data-close]")
    # форма новой заявки
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1000); pg.click("#rqNew"); pg.wait_for_timeout(1200); pg.click("#tunform"); pg.wait_for_timeout(1500)
    ok("Форма новой заявки: «Заявку мне уже передали» — по умолчанию снята", pg.locator("#rhd").count() == 1 and not pg.locator("#rhd").is_checked())
    pg.click("#modal [data-close]") if pg.locator("#modal [data-close]").count() else None
    pg.click("#fndh"); pg.wait_for_timeout(400); pg.fill("#fndq", "PM-1-" + SFX); pg.press("#fndq", "Enter"); pg.wait_for_timeout(2500)
    ok("Перекрёстно: 🔎 поиск показывает «📬 НА ПОЧТЕ»", "НА ПОЧТЕ" in (pg.locator('[data-fsec="req"]').inner_text() if pg.locator('[data-fsec="req"]').count() else ""))
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
