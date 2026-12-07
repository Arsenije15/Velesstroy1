#!/usr/bin/env python3
# VELESSTROY 1.9.16 — откуда и чем брали материал; подсказка в новой заявке; место выгрузки прихода
import json, os, urllib.request, urllib.parse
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
MAT = "Арматура А500С d12 ГОСТ 34028"
ra = api("POST", "/api/vs/request/create", {"number": "PA-1", "object": "Корпус А", "recipient": "Иванов", "items": [{"material": MAT, "unit": "т", "qty_ordered": "2"}]}, T["kl"]); RA = ra.get("request") or ra.get("id")
upd = api("GET", "/api/collections/upd_docs/records/" + C["uid"], None, T["admin"]); UM = upd["items"][5].get("spec_name") or upd["items"][5]["name"]
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    pg = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/request/" + RA); pg.wait_for_timeout(2000)
    ok("Позиция заявки: кнопка «📍 Откуда взяли и чем»", pg.locator("[data-pick]").count() == 1)
    pg.locator("[data-pick]").first.click(); pg.wait_for_timeout(500)
    pg.fill("#pkp", "Площадка 3, ряд Б"); pg.fill("#pkt", "КМУ 949"); pg.click("#modal #mok"); pg.wait_for_timeout(1500)
    it = api("GET", "/api/collections/request_items/records?filter=" + urllib.parse.quote(f'request="{RA}"'), None, T["admin"])["items"][0]
    ok("Сохранено: откуда «Площадка 3, ряд Б», чем «КМУ 949», кто и когда", it["pick_place"] == "Площадка 3, ряд Б" and it["pick_tool"] == "КМУ 949" and it["pick_by_name"] and it["pick_at"], it)
    ok("У позиции видно «📍 Взяли: Площадка 3, ряд Б · чем: КМУ 949»", "Взяли: Площадка 3, ряд Б" in pg.locator("#main").inner_text() and "КМУ 949" in pg.locator("#main").inner_text())
    # ---- место выгрузки прихода ----
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500); pg.locator('[data-skt="in"]').click(); pg.wait_for_timeout(2000)
    ok("Новый приход: «📍 Место выгрузки не указано» и кнопка «Указать»", pg.locator(f'[data-unl="{C["uid"]}"]').count() == 1 and "Место выгрузки не указано" in pg.locator(f'[data-pri="{C["uid"]}"]').inner_text())
    pg.locator(f'[data-unl="{C["uid"]}"]').click(); pg.wait_for_timeout(500); pg.fill("#ulp", "Ангар 1, у ворот"); pg.click("#modal #mok"); pg.wait_for_timeout(2000)
    ok("Новый приход: «📍 Место выгрузки: Ангар 1, у ворот»", "Место выгрузки: Ангар 1, у ворот" in pg.locator(f'[data-pri="{C["uid"]}"]').inner_text())
    u2 = api("GET", "/api/collections/upd_docs/records/" + C["uid"], None, T["admin"])
    ok("Сохранено в УПД (кто, когда); позиции УПД не тронуты", u2["unload_place"] == "Ангар 1, у ворот" and u2["unload_by_name"] and len(u2["items"]) == len(upd["items"]))
    # ---- новая заявка с той же позицией → подсказка ----
    rb = api("POST", "/api/vs/request/create", {"number": "PB-2", "object": "Корпус Б", "recipient": "Петров", "items": [{"material": MAT, "unit": "т", "qty_ordered": "1"}, {"material": UM, "unit": "шт", "qty_ordered": "3"}, {"material": "Песок речной мытый", "unit": "т", "qty_ordered": "5"}]}, T["kl"]); RB = rb.get("request") or rb.get("id")
    pg.goto(B + "/#/request/" + RB); pg.wait_for_timeout(3000)
    t = pg.locator("#main").inner_text()
    ok("Новая заявка: уведомление «📍 По 2 поз. есть место из прошлых заявок / прихода»", "По 2 поз. есть место" in pg.locator("body").inner_text(), pg.locator("#toast").inner_text() if pg.locator("#toast").count() else "")
    ok("У позиции арматуры: «🕘 В прошлый раз брали: Площадка 3, ряд Б, чем: КМУ 949 (заявка № PA-1)»", "В прошлый раз брали: Площадка 3, ряд Б" in t and "PA-1" in t, t[:600])
    ok("У позиции из УПД 6232: «📦 Выгружали: Ангар 1, у ворот (УПД № 6232)»", "Выгружали: Ангар 1, у ворот" in t and "6232" in t)
    ok("У нового материала (песок) подсказки нет", pg.locator("[data-phn]").nth(2).inner_text().strip() == "")
    pg.locator("[data-pick]").first.click(); pg.wait_for_timeout(500)
    ok("Окно «Откуда и чем» уже заполнено прошлым (можно поправить)", pg.locator("#pkp").input_value() == "Площадка 3, ряд Б" and pg.locator("#pkt").input_value() == "КМУ 949")
    pg.locator("#modal [data-close]").first.click(); pg.wait_for_timeout(300)
    # ---- форма новой заявки ----
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.click("#rqNew"); pg.wait_for_timeout(1200); pg.click("#tunform"); pg.wait_for_timeout(1500)
    pg.locator('#modal [data-k="material"]').first.fill(MAT); pg.wait_for_timeout(2500)
    ok("Форма новой заявки: при вводе материала — «В прошлый раз брали …»", "В прошлый раз брали" in pg.locator("#modal [data-mhint]").first.inner_text())
    pg.locator("#modal [data-close]").first.click()
    # перекрёстно: журнал
    lg = api("GET", "/api/collections/activity_log/records?sort=-created&perPage=5&filter=" + urllib.parse.quote('action="request_pick"||action="upd_unload"'), None, T["admin"])["items"]
    ok("Перекрёстно: «откуда/чем» и «место выгрузки» записаны в историю", {x["action"] for x in lg} == {"request_pick", "upd_unload"}, [x["action"] for x in lg])
    ok("Без ошибок JS", not errs, errs)
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
