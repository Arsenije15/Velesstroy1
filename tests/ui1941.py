#!/usr/bin/env python3
# VELESSTROY 1.9.41 — игра «Прихлопни кладовщика» на сервере программы, фото лиц
import json, os, time
os.environ["no_proxy"] = "*"
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:500]), flush=True)
Image.new("RGB", (3000, 4000), (200, 140, 100)).save(H + "g41_big.jpg", quality=80)
Image.new("RGB", (300, 300), (20, 90, 200)).save(H + "Petrovich.png")
open(H + "g41_bad.jpg", "wb").write(b"not an image")
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    for mobile in (False, True):
        c = br.new_context(viewport={"width": 390, "height": 800} if mobile else {"width": 1280, "height": 900}, locale="ru-RU", is_mobile=mobile, has_touch=mobile)
        pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
        tag = "телефон" if mobile else "ПК"
        pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
        pg.goto(B + "/#/tools"); pg.wait_for_timeout(1200)
        ok(f"[{tag}] кнопка игры в «Инструменты»", pg.locator("#tlGame").count() == 1)
        ok(f"[{tag}] калькулятор на месте (пересечение)", pg.locator("#calcbox").count() == 1)
        pg.click("#tlGame"); pg.wait_for_timeout(1200)
        ok(f"[{tag}] игра открывается с сервера", pg.url.endswith("/game.html") and "кладовщика" in pg.title(), pg.url)
        pg.click("#bFaces2"); pg.wait_for_timeout(300)
        with pg.expect_file_chooser() as fc:
            pg.click("label.up")
        fc.value.set_files([H + "g41_big.jpg", H + "Petrovich.png"]); pg.wait_for_timeout(2500)
        ok(f"[{tag}] нажатие «＋ Фото» открывает выбор файла и 2 лица добавлены", pg.locator("#faces .face").count() == 2, pg.locator("#faces .face").count())
        ok(f"[{tag}] имя из имени файла", pg.locator('#faces [data-nm="1"]').input_value() == "Petrovich")
        pg.set_input_files("#ff", H + "g41_bad.jpg"); pg.wait_for_timeout(1500)
        ok(f"[{tag}] плохой файл — сообщение, лица не потеряны", "Не получилось" in pg.inner_text("#fnote") and pg.locator("#faces .face").count() == 2, pg.inner_text("#fnote"))
        pg.reload(); pg.wait_for_timeout(1000); pg.click("#bFaces2"); pg.wait_for_timeout(300)
        ok(f"[{tag}] после перезагрузки лица сохранены", pg.locator("#faces .face").count() == 2)
        pg.click("#bFacesOk"); pg.wait_for_timeout(200); pg.click("#bGo")
        seen = False
        for _ in range(40):
            pg.wait_for_timeout(250)
            if pg.locator("#field img").count(): seen = True; break
        ok(f"[{tag}] в игре вылезают головы с фото", seen)
        pg.click('header a[href="/"]'); pg.wait_for_timeout(2000)
        ok(f"[{tag}] «← В программу» возвращает в программу", pg.locator("#main").count() == 1)
        c.close()
    br.close()
ok("без ошибок JS", not errs, errs)
f = sum(1 for _, x in RES if not x); print(f"ИТОГ: {len(RES)-f} passed, {f} failed")
