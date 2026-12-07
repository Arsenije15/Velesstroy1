#!/usr/bin/env python3
# VELESSTROY 1.9.44 — «Заметки» на сервере + шаг «Заметки» в утреннем обходе
import json, os, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:500]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
S = str(int(time.time()))[-5:]; now = int(time.time() * 1000)
# ---- API ----
ok("Без входа заметки закрыты", api("GET", "/api/vs/zametki").get("_err") == 401)
a = api("POST", "/api/vs/zametki/sync", {"items": [{"id": "a" + S, "text": "Позвонить поставщику " + S, "at": "2026-11-20T05:00:00Z", "u": now}, {"id": "b" + S, "text": "старое", "u": now}]}, T["kl"])
ok("sync сохраняет заметки пользователя", any(x["id"] == "a" + S for x in a.get("items", [])), a)
r = api("POST", "/api/vs/zametki/sync", {"items": [{"id": "a" + S, "text": "СТАРАЯ ВЕРСИЯ", "u": now - 5000}, {"id": "b" + S, "text": "старое", "del": True, "u": now + 10}]}, T["kl"])
it = {x["id"]: x for x in r.get("items", [])}
ok("Побеждает более поздняя правка (старая копия с другого телефона не затирает)", it["a" + S]["text"] == "Позвонить поставщику " + S)
ok("Удалённая заметка помечена и не воскресает", it["b" + S]["del"] is True)
r2 = api("POST", "/api/vs/zametki/sync", {"items": [{"id": "b" + S, "text": "старое", "u": now}]}, T["kl"])
ok("Старая копия удалённой заметки её не возвращает", [x for x in r2["items"] if x["id"] == "b" + S][0]["del"] is True)
ok("Чужие заметки не видны (другой пользователь)", not any(x["id"] == "a" + S for x in api("GET", "/api/vs/zametki", None, T["admin"]).get("items", [])))
ok("Человек по ссылке (СКК) тоже может хранить свои заметки", "items" in api("GET", "/api/vs/zametki", None, T["skk1"]), api("GET", "/api/vs/zametki", None, T["skk1"]))
ok("Через коллекцию напрямую заметки не читаются", api("GET", "/api/collections/zametki/records", None, T["kl"]).get("_err") in (403, 404) or api("GET", "/api/collections/zametki/records", None, T["kl"]).get("items") == [])
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    # телефон 1: браузер — Заметки без входа
    c1 = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True)
    pg = c1.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/zametki/"); pg.wait_for_timeout(1200)
    ok("Заметки без входа: пишет, что только в телефоне", "Только в этом телефоне" in pg.inner_text("#syn"), pg.inner_text("#syn"))
    pg.fill("#tx", "Локальная до входа " + S); pg.click("#ad"); pg.wait_for_timeout(500)
    # вход в программу в том же браузере
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/zametki/"); pg.wait_for_timeout(2500)
    ok("После входа — «Сохранено на сервере»", "Сохранено на сервере" in pg.inner_text("#syn"), pg.inner_text("#syn"))
    ok("Заметки с сервера пришли в телефон", "Позвонить поставщику " + S in pg.inner_text("#ls"))
    ok("Удалённая на сервере в телефоне не показывается", "старое" not in pg.inner_text("#ls"))
    pg.fill("#tx", "Проверить кран " + S); pg.fill("#rmi", "2026-01-01T08:00"); pg.click("#ad"); pg.wait_for_timeout(2800)
    srv = {x["text"]: x for x in api("GET", "/api/vs/zametki", None, T["kl"])["items"]}
    ok("Новая заметка и заметка «до входа» ушли на сервер", ("Проверить кран " + S) in srv and ("Локальная до входа " + S) in srv, list(srv)[:6])
    # удалить в Заметках
    pg.locator(".it", has_text="Локальная до входа " + S).locator("[data-d]").click(); pg.wait_for_timeout(2800)
    srv = {x["text"]: x for x in api("GET", "/api/vs/zametki", None, T["kl"])["items"]}
    ok("Удаление в Заметках доходит до сервера", srv["Локальная до входа " + S].get("del") is True)
    c1.close()
    # телефон 2: «приложение» (своя память, как APK) — утренний обход
    c2 = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True)
    mp = c2.new_page(); mp.on("pageerror", lambda e: errs.append(str(e))); mp.on("dialog", lambda d: d.accept())
    mp.goto(B + "/"); mp.fill("#li", "kl"); mp.fill("#lp", "Passw0rd1234"); mp.click("#lb"); mp.wait_for_timeout(2500)
    mp.goto(B + "/#/home"); mp.wait_for_timeout(1500)
    if mp.locator("#tun").count(): mp.click("#tunx"); mp.wait_for_timeout(400)
    mp.click("#hmMorn"); mp.wait_for_timeout(1500)
    ok("Первый шаг называет заметки", "заметки" in mp.locator("#tun").inner_text())
    for _ in range(8):
        if "Заметки" in mp.locator("#tun h1").inner_text(): break
        mp.click("#tunsk" if mp.locator("#tunsk").count() else "#tunok"); mp.wait_for_timeout(1800)
    t = mp.locator("#tun").inner_text()
    ok("В утреннем обходе шаг «Заметки» с заметками с сервера (другой телефон/приложение)", "Заметки" in mp.locator("#tun h1").inner_text() and "Позвонить поставщику " + S in t and "Проверить кран " + S in t, t[:400])
    ok("Удалённые и чужие не показываются", "Локальная до входа " + S not in t and "старое" not in t)
    ok("Просроченное напоминание отмечено «пора!» и стоит первым", "пора!" in t and t.index("Проверить кран " + S) < t.index("Позвонить поставщику " + S))
    ok("Кнопка «Открыть «Заметки»»", mp.locator("#zmOpen").get_attribute("href") == "/zametki/")
    cb = mp.locator("label", has_text="Позвонить поставщику " + S).locator("[data-zm]"); cb.check(); mp.wait_for_timeout(2000)
    srv = {x["text"]: x for x in api("GET", "/api/vs/zametki", None, T["kl"])["items"]}
    ok("Галочка в обходе → заметка «сделано» на сервере", srv["Позвонить поставщику " + S]["done"] is True)
    mp.click("#tunok"); mp.wait_for_timeout(800)
    ok("«Готово»: сколько не сделано в заметках", "Не сделано в заметках" in mp.locator("#tun").inner_text())
    mp.click("#tunok"); mp.wait_for_timeout(600)
    ok("Туннель закрыт (пересечение: обход до конца)", mp.locator("#tun").count() == 0)
    mp.goto(B + "/zametki/"); mp.wait_for_timeout(2500); mp.click('[data-f="done"]'); mp.wait_for_timeout(300)
    ok("В «Заметках» этого телефона она тоже «Сделано»", "Позвонить поставщику " + S in mp.inner_text("#ls"))
    c2.close(); br.close()
ok("Без ошибок JS", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
