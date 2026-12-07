#!/usr/bin/env python3
# VELESSTROY 1.9.10 — шифр из спецификации в уже составленный акт; ссылка на «Склад / СКК» (только эта страница)
import json, os, urllib.request
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
# ---- 1. спецификация после акта ----
u = api("GET", "/api/collections/upd_docs/records/" + C["uid"], None, T["admin"])
its = u["items"]; n0 = its[0].get("spec_name") or its[0]["name"]; n1 = its[1].get("spec_name") or its[1]["name"]
a = api("POST", "/api/vs/skk/act/save", {"number": "SP-1", "date": "2026-11-12", "supplier": u["supplier"], "upds": [C["uid"]], "upd_line": "УПД " + u["number"],
        "rows": [{"material": n0, "volume": "2 шт", "upd": u["number"], "issue": "Нет паспорта"}, {"material": n1, "volume": "9 шт", "upd": u["number"], "issue": "Нет паспорта", "code": "РУЧНОЙ-ШИФР"}]}, T["skk1"])
ok("Акт без шифра составлен", a.get("id"), a)
spec = [{"no": str(i + 1), "objcode": "ВС.TEST-" + str(i + 1), "name": x["name"], "unit": "шт", "qty": x["qty"]} for i, x in enumerate(its[:5])]
r = api("POST", "/api/vs/upd/spec", {"upds": [C["uid"]], "rows": spec, "file_name": "spec.xlsx"}, T["skk1"])
ok("Спецификация загружена после акта — ответ сообщает, что акт обновлён", r.get("upds") and r["upds"][0].get("acts") == 1, r)
act = api("GET", "/api/collections/skk_acts/records/" + a.get("id", "x"), None, T["admin"])
ok("Акт: пустой шифр заполнен из спецификации", act["rows"][0]["code"] == "ВС.TEST-1", act["rows"][0])
ok("Акт: шифр, вписанный вручную, не тронут", act["rows"][1]["code"] == "РУЧНОЙ-ШИФР", act["rows"][1])
# ---- 2. ссылки ----
ok("Ссылка: кладовщик создать не может", api("POST", "/api/vs/skk/links/create", {"name": "Кто-то", "mode": "view"}, T["kl"]).get("_err") == 403)
ok("Ссылка: без имени — ошибка", api("POST", "/api/vs/skk/links/create", {"name": "", "mode": "view"}, T["skk1"]).get("_err") == 400)
lv = api("POST", "/api/vs/skk/links/create", {"name": "Иванов Технадзор", "mode": "view"}, T["skk1"])
lw = api("POST", "/api/vs/skk/links/create", {"name": "Петров Подрядчик", "mode": "work"}, T["admin"])
ok("Ссылка: СКК и админ создали (просмотр / работа)", lv.get("token") and lw.get("token"), (lv, lw))
pv = api("POST", "/api/vs/pub/skk/" + lv["token"]); pw = api("POST", "/api/vs/pub/skk/" + lw["token"])
ok("Ссылка: вход без пароля, роль просмотр / СКК, scope=skk", pv.get("record", {}).get("role") == "skk_view" and pw.get("record", {}).get("role") == "skk" and pv["record"].get("scope") == "skk", (pv.get("record"), pw.get("record")))
TV, TW = pv["token"], pw["token"]
ok("Ссылка: УПД видны", "items" in api("GET", "/api/collections/upd_docs/records?perPage=1", None, TV))
ok("Ссылка: «Задачи и согласования» закрыты (темы)", api("GET", "/api/collections/topics/records", None, TV).get("_err") == 403)
ok("Ссылка: «Задачи и согласования» закрыты (API тем)", api("GET", "/api/vs/directory", None, TW).get("_err") in (403, 404))
ok("Ссылка «просмотр»: акт составить нельзя", api("POST", "/api/vs/skk/act/save", {"number": "LV-1", "date": "2026-11-12", "supplier": u["supplier"], "upds": [], "rows": [{"material": "x", "issue": "y"}]}, TV).get("_err") == 403)
aw = api("POST", "/api/vs/skk/act/save", {"number": "LW-1", "date": "2026-11-12", "supplier": u["supplier"], "upds": [], "upd_line": "x", "rows": [{"material": "Отвод", "issue": "Ржавчина"}]}, TW)
ok("Ссылка «работа»: акт составлен", aw.get("id"), aw)
ok("Ссылка: себе права поменять нельзя", api("PATCH", "/api/collections/users/records/" + pv["record"]["id"], {"role": "admin", "scope": ""}, TV).get("_err") in (403, 404))
ok("Ссылка: заявки и ресурсы закрыты", api("GET", "/api/collections/requests/records", None, TV).get("_err") in (403, None) and not api("GET", "/api/collections/requests/records", None, TV).get("items"))
L = api("GET", "/api/vs/skk/links", None, T["admin"])
ok("Список ссылок: 2, счётчик открытий", len(L["links"]) == 2 and all(x["views"] == 1 for x in L["links"]), L)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU"); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/?k=" + lv["token"] + "#/skk"); pg.wait_for_timeout(2500)
    ok("UI ссылка: открылась «Склад / СКК», адрес без токена", "Склад / СКК" in pg.locator("#main").inner_text() and "k=" not in pg.url, pg.url)
    nav = pg.locator("nav.top").inner_text()
    ok("UI ссылка: в меню только «Склад / СКК»", "ЗАДАЧИ" not in nav.upper() and "ЗАЯВКИ" not in nav.upper() and len(pg.locator("nav.top a").all()) == 1, nav)
    ok("UI ссылка: кнопки выдачи ссылок нет", pg.locator("#skkln").count() == 0)
    for h in ["#/topics", "#/home", "#/requests", "#/users"]:
        pg.goto(B + "/" + h); pg.wait_for_timeout(800)
    ok("UI ссылка: другие разделы → обратно на «Склад / СКК»", pg.url.endswith("#/skk"), pg.url)
    pg.goto(B + "/#/skkact/" + a["id"]); pg.wait_for_timeout(1500)
    ok("UI ссылка: акт открывается (перекрёстно со СКК)", "SP-1" in pg.locator("#main").inner_text())
    pg.click("#actpr"); pg.wait_for_timeout(700)
    ok("UI печать: шифр из спецификации и «2 шт.» в старом акте", "ВС.TEST-1" in pg.locator("#prt table.ap-t").inner_text() and "2 шт." in pg.locator("#prt table.ap-t").inner_text())
    pg.click("#pfX")
    # админ: кнопка и окно ссылок
    pa = br.new_context(viewport={"width": 1280, "height": 900}).new_page(); pa.on("pageerror", lambda e: errs.append(str(e)))
    pa.goto(B + "/"); pa.fill("#li", "admin"); pa.fill("#lp", "Passw0rd1234"); pa.click("#lb"); pa.wait_for_timeout(1500)
    pa.goto(B + "/#/skk"); pa.wait_for_timeout(1500); pa.click("#skkln"); pa.wait_for_timeout(800)
    ok("UI админ: окно ссылок, видно 2 выданные", "Выданные ссылки (2)" in pa.locator("#modal").inner_text())
    pa.fill("#skn", "Сидоров ОГИ"); pa.click("#skc"); pa.wait_for_timeout(1200)
    ok("UI админ: создал третью ссылку", "Выданные ссылки (3)" in pa.locator("#modal").inner_text())
    pa.on("dialog", lambda d: d.accept())
    pa.locator(f'[data-skoff="{lv["id"]}"]').click(); pa.wait_for_timeout(1200)
    ok("UI админ: ссылка отключена", "Выданные ссылки (2)" in pa.locator("#modal").inner_text())
    ok("Отключённая ссылка не открывается (410)", api("POST", "/api/vs/pub/skk/" + lv["token"]).get("_err") == 410)
    ok("Отключённая ссылка: прежний вход тоже не работает", api("GET", "/api/collections/upd_docs/records?perPage=1", None, TV).get("_err") in (401, 403) or not api("GET", "/api/collections/upd_docs/records?perPage=1", None, TV).get("items"))
    pg.goto(B + "/?k=" + lv["token"]); pg.wait_for_timeout(1500)
    ok("UI: отключённая ссылка — понятное сообщение", "Ссылка отключена" in pg.locator("body").inner_text())
    ok("Без ошибок JS", not errs, errs)
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
