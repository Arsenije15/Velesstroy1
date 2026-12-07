#!/usr/bin/env python3
# VELESSTROY 1.9.29 — убрать пользователя: без истории — удалить, с историей — отключить и скрыть; вернуть; защита админа
import json, os, urllib.request, urllib.parse, time
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
S = str(int(time.time()))[-5:]
def mk(login, name):
    return api("POST", "/api/collections/users/records", {"username": login, "email": login + "@t.local", "name": name, "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
u1 = mk("empty" + S, "Пустой Тест " + S); u2 = mk("hist" + S, "С историей " + S)
tok2 = api("POST", "/api/collections/users/auth-with-password", {"identity": "hist" + S, "password": "Passw0rd1234"})["token"]
rq = api("POST", "/api/vs/request/create", {"number": "UH-" + S, "object": "Объект", "recipient": "Иванов", "items": [{"material": "Песок", "unit": "т", "qty_ordered": "1"}]}, tok2)
ok("Подготовка: два пользователя, у второго есть заявка", u1.get("id") and u2.get("id") and (rq.get("request") or rq.get("id")), (u1, u2, rq))
ok("Права: кладовщик убрать не может", api("POST", "/api/vs/user/remove", {"id": u1["id"]}, T["kl"]).get("_err") == 403)
me = api("GET", "/api/collections/users/records?filter=" + urllib.parse.quote("username='admin'"), None, T["admin"])["items"][0]
ok("Себя убрать нельзя", api("POST", "/api/vs/user/remove", {"id": me["id"]}, T["admin"]).get("_err") == 400)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    pg = br.new_page(viewport={"width": 1280, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/users"); pg.wait_for_timeout(1500)
    ok("В списке кнопка 🗑 у других, но не у себя", pg.locator(f'[data-urm="{u1["id"]}"]').count() == 1 and pg.locator(f'[data-urm="{me["id"]}"]').count() == 0)
    pg.click(f'[data-urm="{u1["id"]}"]'); pg.wait_for_timeout(2000)
    g = api("GET", "/api/collections/users/records/" + u1["id"], None, SU)
    ok("Без истории — удалён совсем", g.get("_err") == 404 and "Пустой Тест " + S not in pg.locator("#main").inner_text(), g)
    pg.click(f'[data-urm="{u2["id"]}"]'); pg.wait_for_timeout(2000)
    g = api("GET", "/api/collections/users/records/" + u2["id"], None, SU)
    ok("С историей — отключён и скрыт, запись осталась", g.get("active") is False and g.get("hidden") is True and "С историей " + S not in pg.locator("#main table").inner_text(), g)
    ok("Его заявка на месте", api("GET", "/api/collections/requests/records?filter=" + urllib.parse.quote(f"number='UH-{S}'"), None, T["admin"])["totalItems"] == 1)
    ok("Скрытый не может войти", api("POST", "/api/collections/users/auth-with-password", {"identity": "hist" + S, "password": "Passw0rd1234"}).get("_err") in (400, 403))
    pg.check("#ushh"); pg.wait_for_timeout(800)
    ok("«Показать убранных» — виден с пометкой УБРАН", "С историей " + S in pg.locator("#main table").inner_text() and pg.locator(f'[data-uback="{u2["id"]}"]').count() == 1)
    pg.click(f'[data-uback="{u2["id"]}"]'); pg.wait_for_timeout(1500)
    g = api("GET", "/api/collections/users/records/" + u2["id"], None, SU)
    ok("Вернуть — снова в списке, но отключён", g.get("hidden") is False and g.get("active") is False)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    ok("Перекрёстно: заявка убранного пользователя видна в списке заявок", "UH-" + S in pg.locator("#main").inner_text())
    l = api("GET", "/api/collections/activity_log/records?sort=-created&perPage=5&filter=" + urllib.parse.quote("action~'user_'"), None, T["admin"])["items"]
    ok("Журнал: удаление, скрытие и возврат записаны", {x["action"] for x in l} >= {"user_delete", "user_hide", "user_restore"}, [x["action"] for x in l])
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
