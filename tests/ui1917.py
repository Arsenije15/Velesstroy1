#!/usr/bin/env python3
# VELESSTROY 1.9.17 — общий поиск 🔎 по всему (заявки, отгрузки, УПД, акты, оперативка, МПЗ…)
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
rq = api("POST", "/api/vs/request/create", {"number": "G-17", "object": "Корпус Ж", "recipient": "Сидоров", "items": [{"material": "Кабель ВВГнг(А)-LS 3х2,5", "unit": "м", "qty_ordered": "150"}, {"material": "Гофротруба ПНД 20", "unit": "м", "qty_ordered": "50"}]}, T["kl"])
RID = rq.get("request") or rq.get("id")
its = api("GET", "/api/collections/request_items/records?sort=sort&filter=" + urllib.parse.quote(f'request="{RID}"'), None, T["admin"])["items"]
sh = api("POST", "/api/vs/shipment/create", {"request": "", "lines": [{"item": its[0]["id"], "qty": "100"}], "steps": ["Погрузка"], "vehicle": "МАН 418", "driver": "Рустам"}, T["kl"])
def login(pg, u):
    pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
def find(pg, q):
    pg.fill("#fndq", q); pg.press("#fndq", "Enter"); pg.wait_for_timeout(600)
    pg.wait_for_function("()=>{const b=document.querySelector('#fndr');return b&&!b.innerText.includes('Ищу')}", timeout=20000); pg.wait_for_timeout(300)
def sec(pg, k):
    l = pg.locator(f'[data-fsec="{k}"]'); return l.inner_text() if l.count() else ""
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    pg = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    login(pg, "kl")
    ok("В шапке есть кнопка 🔎", pg.locator("#fndh").count() == 1)
    pg.click("#fndh"); pg.wait_for_timeout(800)
    ok("🔎 открывает «Поиск по всему»", "#/find" in pg.url and pg.locator("#fndq").count() == 1)
    find(pg, "3х2,5 кабель")
    ok("Слова в обратном порядке: «3х2,5 кабель» → заявка G-17", "G-17" in sec(pg, "req") and "Кабель ВВГнг" in sec(pg, "req"), sec(pg, "req"))
    ok("Та же позиция → отгрузка (МАН 418, Рустам, 100 м)", "МАН 418" in sec(pg, "ship") and "Рустам" in sec(pg, "ship") and "100" in sec(pg, "ship"), sec(pg, "ship"))
    ok("Найденные слова подсвечены", pg.locator("#fndr mark").count() > 0)
    find(pg, "рустам ман")
    ok("Машина и водитель маленькими буквами «рустам ман» → отгрузка", "МАН 418" in sec(pg, "ship"), sec(pg, "ship"))
    find(pg, "418")
    ok("Число целым: «418» → отгрузка МАН 418", "МАН 418" in sec(pg, "ship"))
    find(pg, "41")
    ok("Число целым: «41» не находит МАН 418", "МАН 418" not in pg.locator("#fndr").inner_text())
    find(pg, "G-17 гофротруба")
    ok("Номер заявки + материал: «G-17 гофротруба» → только эта позиция", "Гофротруба" in sec(pg, "req") and "Кабель" not in sec(pg, "req"), sec(pg, "req"))
    find(pg, "6232")
    ok("«6232» → УПД № 6232", "УПД № 6232" in sec(pg, "upd"), pg.locator("#fndr").inner_text()[:300])
    find(pg, "159 фланец")
    ok("«159 фланец» → оперативка F159", "F159" in sec(pg, "oper"), pg.locator("#fndr").inner_text()[:300])
    find(pg, "57х3,5 труба")
    ok("«57х3,5 труба» → заявка L-1 и невыданное", "L-1" in sec(pg, "req") and "Труба" in sec(pg, "lft"), pg.locator("#fndr").inner_text()[:400])
    ok("Ссылка на результат сохраняет запрос в адресе", "/find/" in pg.url)
    n = pg.locator("[data-ftab]").count(); pg.locator('[data-ftab="lft"]').click(); pg.wait_for_timeout(400)
    ok("Вкладка «Невыданное» показывает только этот раздел", n >= 3 and pg.locator("[data-fsec]").count() == 1 and pg.locator('[data-fsec="lft"]').count() == 1, n)
    pg.locator('[data-ftab="all"]').click(); pg.wait_for_timeout(300)
    pg.locator('[data-fsec="req"] a.it').first.click(); pg.wait_for_timeout(2000)
    ok("Клик по заявке открывает заявку", "#/request/" in pg.url and "L-1" in pg.locator("#main").inner_text())
    pg.click("#fndh"); pg.wait_for_timeout(1500)
    ok("Назад в 🔎 — запрос и результаты на месте", pg.locator("#fndq").input_value() == "57х3,5 труба" and "L-1" in sec(pg, "req"))
    find(pg, "фланец 159"); pg.locator('[data-fsec="oper"] a.it').first.click(); pg.wait_for_timeout(2500)
    ok("Перекрёстно: из поиска в «Оперативку» с тем же запросом", "#/oper" in pg.url and "F159" in pg.locator("#main").inner_text())
    pg.goto(B + "/#/find"); pg.wait_for_timeout(1000)
    pg.fill("#fndq", "незаконченный ввод")
    api("POST", "/api/vs/request/create", {"number": "RT-1", "object": "X", "recipient": "Y", "items": [{"material": "Песок", "unit": "т", "qty_ordered": "1"}]}, T["admin"]); pg.wait_for_timeout(2500)
    ok("Изменения в базе во время ввода не стирают поле поиска", pg.locator("#fndq").input_value() == "незаконченный ввод")
    m = br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU").new_page(); m.on("pageerror", lambda e: errs.append(str(e)))
    login(m, "kl"); ok("На телефоне кнопка 🔎 видна", m.locator("#fndh").is_visible())
    m.click("#fndh"); m.wait_for_timeout(600); find(m, "кабель 3х2,5"); ok("На телефоне поиск работает", "G-17" in sec(m, "req"))
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU").new_page(); login(c, "coord1")
    ok("Участнику согласований 🔎 не показывается", c.locator("#fndh").count() == 0)
    s = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU").new_page(); s.on("pageerror", lambda e: errs.append(str(e))); login(s, "skk1")
    ok("СКК: 🔎 есть, УПД находится", s.locator("#fndh").count() == 1 and (s.click("#fndh") or s.wait_for_timeout(600) or find(s, "6232") or "УПД № 6232" in sec(s, "upd")))
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
