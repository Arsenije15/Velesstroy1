#!/usr/bin/env python3
# VELESSTROY 1.9.43 — игра «Чернослав против ведьмы Накладной»
import os
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = os.environ.get("VB", "http://127.0.0.1:8099"); RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:300]), flush=True)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU", is_mobile=True, has_touch=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/vedma.html"); pg.wait_for_timeout(600)
    ok("игра открывается по ссылке без входа", "ведьмы" in pg.title())
    pg.click("#bGo"); pg.wait_for_timeout(300)
    fb = pg.locator("#field").bounding_box()
    def at(x, y): pg.mouse.click(fb["x"] + fb["width"] * x / 100, fb["y"] + fb["height"] * y / 100)
    at(50, 20); pg.wait_for_timeout(300)
    ok("без находки стрелять нечем", pg.inner_text("#ammo") == "0" and "найди материал" in pg.inner_text("#tip"))
    st = pg.evaluate("__vd()")
    i = pg.evaluate("(()=>{const o=[...document.querySelectorAll('.obj')];return o.findIndex((b,i)=>true)})()")
    # открыть все ящики — 5 материалов
    for k in range(8):
        pg.locator(".obj").nth(k).click(force=True); pg.wait_for_timeout(120)
    ok("нашёл материал → +3 вспышки за каждый", int(pg.inner_text("#ammo")) == 3 * int(pg.inner_text("#found")) and int(pg.inner_text("#found")) >= 1, (pg.inner_text("#ammo"), pg.inner_text("#found")))
    hp0 = pg.evaluate("__vd().hp"); hits = 0
    for _ in range(int(pg.inner_text("#ammo"))):
        g = pg.evaluate("[__vd().wx,__vd().wy]"); at(g[0], g[1]); pg.wait_for_timeout(330)
    hp1 = pg.evaluate("__vd().hp")
    ok("вспышка попадает в ведьму, полоска здоровья падает", hp1 < hp0, (hp0, hp1))
    ok("вспышки тратятся", pg.inner_text("#ammo") == "0" or not pg.locator("#end").is_hidden())
    pg.evaluate("__vd().time=0.01"); pg.wait_for_timeout(400)
    ok("конец игры показывается", not pg.locator("#end").is_hidden() and pg.inner_text("#endT") != "")
    pg.click("text=К сказке"); pg.wait_for_timeout(800)
    ok("из игры — в сказку", pg.url.endswith("/skazka.html"))
    ok("рассказчик-квадрат «САНЯ» и глава про детство в Темрюке", pg.locator(".narr svg").count() == 1 and "Темрюке" in pg.inner_text("body") and pg.locator(".kids").count() == 1)
    ok("в тексте не написано, кто рассказывает", "Квадрат" not in pg.inner_text("body") and "Саня" not in pg.inner_text("body").replace("САНЯ", ""))
    ok("в сказке кнопка «Сразиться с ведьмой»", pg.locator('a[href="/vedma.html"]').count() >= 1)
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1000)
    ok("кнопка игры с ведьмой в «Инструменты» (рядом с калькулятором)", pg.locator("#tlVedma").count() == 1 and pg.locator("#calcbox").count() == 1)
    pg.click("#tlVedma"); pg.wait_for_timeout(800); ok("открывается из программы", pg.url.endswith("/vedma.html"))
    br.close()
ok("без ошибок JS", not errs, errs)
f = sum(1 for _, x in RES if not x); print(f"ИТОГ: {len(RES)-f} passed, {f} failed")
