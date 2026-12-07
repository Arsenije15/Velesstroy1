#!/usr/bin/env python3
# VELESSTROY 1.9.42 — «Сказка о Чернославе Лысом»
import os
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:300]), flush=True)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU", is_mobile=True, has_touch=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/skazka.html"); pg.wait_for_timeout(800)
    ok("сказка открывается по ссылке без входа", "Чернослав" in pg.title() and pg.locator(".mat").count() == 5)
    ok("у каждого материала поставщик и УПД", all("УПД" in pg.locator(".mat .meta").nth(i).inner_text() for i in range(5)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1000)
    ok("кнопка сказки и игры в «Инструменты»", pg.locator("#tlTale").count() == 1 and pg.locator("#tlGame").count() == 1)
    pg.click("#tlTale"); pg.wait_for_timeout(1000)
    ok("сказка открывается из программы", pg.url.endswith("/skazka.html"))
    pg.locator(".mat .btn").first.click(); pg.wait_for_timeout(2500)
    ok("«Нашёл!» ведёт на карту склада (пересечение)", "#/map" in pg.url and pg.locator("#mapc").count() == 1, pg.url)
    pg.goto(B + "/skazka.html"); pg.click("a.mock"); pg.wait_for_timeout(1500)
    ok("«← В программу» возвращает", pg.locator("#main").count() == 1)
    br.close()
ok("без ошибок JS", not errs, errs)
f = sum(1 for _, x in RES if not x); print(f"ИТОГ: {len(RES)-f} passed, {f} failed")
