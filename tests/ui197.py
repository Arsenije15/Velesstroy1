#!/usr/bin/env python3
# VELESSTROY 1.9.7 — конструктор полей в настоящем браузере
import json, os, sys, re, urllib.request
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
import openpyxl
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); C6 = json.load(open("/home/claude/pbtest/ctx196.json")); C7 = json.load(open("/home/claude/pbtest/ctx197.json"))
SHOT = "/home/claude/pbtest/shots"
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code}
T = C["tokens"]
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    def page_for(user, mobile=False):
        ctx = br.new_context(viewport={"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "favicon" not in m.text and "404" not in m.text and "410" not in m.text else None)
        if user:
            pg.goto(B + "/"); pg.fill("#li", user); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500)
        return pg, errs
    # ---- 1. Настройки ----
    pa, ea = page_for("admin")
    pa.goto(B + "/#/users"); pa.wait_for_timeout(1200); pa.click('a[href="#/fields"]'); pa.wait_for_timeout(1500)
    ok("Настройки: страница «Поля форм» с 6 формами", pa.locator("[data-xff2]").count() == 6 and "Свои поля" in pa.locator("#main").inner_text())
    pa.click("#xfadd"); pa.wait_for_timeout(400)
    pa.fill("#xl", "Бригада"); pa.select_option("#xt", "select"); pa.fill("#xo", "Бригада 1\nБригада 2\nБригада 3"); pa.check("#xr"); pa.click("#modal #mok"); pa.wait_for_timeout(1200)
    ok("Настройки: добавлено поле-список «Бригада» (обязательное)", "Бригада" in pa.locator("#main").inner_text() and "Бригада 1 · Бригада 2" in pa.locator("#main").inner_text())
    pa.click('[data-be="object"]'); pa.wait_for_timeout(300); pa.fill("#modal #xl", "Корпус"); pa.click("#modal #mok"); pa.wait_for_timeout(1000)
    pa.click('[data-be="recipient"]'); pa.wait_for_timeout(300); pa.check("#modal #xh"); pa.click("#modal #mok"); pa.wait_for_timeout(1000)
    pa.click('[data-be="number"]'); pa.wait_for_timeout(300)
    ok("Настройки: «№ заявки» нужно программе — галочки «Скрыть» нет", pa.locator("#modal #xh").count() == 0)
    pa.locator("#modal [data-close]").first.click()
    t = pa.locator("#main").inner_text()
    ok("Настройки: встроенное «Объект» → «Корпус», «Получатель» скрыт", "Корпус" in t and "скрыто" in t, t[-400:])
    pa.screenshot(path=SHOT + "/11_fields.png", full_page=True)
    ok("Настройки: ошибок JS нет", not ea, ea)
    # ---- 2. Заявка кладовщика ----
    pk, ek = page_for("kl")
    pk.goto(B + "/#/requests"); pk.wait_for_timeout(1500); pk.click("#rqNew"); pk.wait_for_timeout(1200); pk.click("#tunform"); pk.wait_for_timeout(1500)
    m = pk.locator("#modal")
    ok("Заявка: «Объект» переименован в «Корпус»", m.locator("label.f", has_text="Корпус").count() >= 1)
    ok("Заявка: «Получатель» скрыт", not pk.locator("#rr").is_visible())
    ok("Заявка: своё поле «Бригада *» в шапке и «Класс» в позиции", m.locator('[data-xf="request"] select').count() == 1 and m.locator('[data-row] [data-xf="request_item"] select').count() == 1)
    pk.fill("#rn", "XF-UI"); pk.locator('[data-row] [data-k="material"]').first.fill("Арматура А500 12"); pk.locator('[data-row] [data-k="qty_ordered"]').first.fill("3")
    pk.locator('[data-row] [data-xf="request_item"] select').first.select_option("A500")
    pk.click("#modal #mok"); pk.wait_for_timeout(800)
    ok("Заявка: без обязательной «Бригада» — сообщение и форма не закрылась", pk.locator("#modal").count() == 1 and "Бригада" in (pk.locator(".toast, #toast").all_inner_texts() and " ".join(pk.locator(".toast, #toast").all_inner_texts()) or pk.content()))
    pk.locator('[data-xf="request"] select').select_option("Бригада 2")
    pk.click("#radd"); pk.wait_for_timeout(300)
    ok("Заявка: в новой позиции тоже «Класс»", pk.locator('[data-row]').nth(1).locator('[data-xf="request_item"] select').count() == 1)
    pk.locator("[data-row]").nth(1).locator("[data-del]").click(); pk.wait_for_timeout(200)
    pk.click("#modal #mok"); pk.wait_for_timeout(2500)
    body = pk.locator("#main").inner_text()
    ok("Заявка: сохранена; в карточке «Бригада: Бригада 2» и «Класс: A500»", "Бригада 2" in body and "Класс: A500" in body, body[:400])
    ok("Заявка: блок «Фото накладной» с кнопкой «Добавить»", pk.locator("[data-xff] [data-xfu]").count() == 1)
    pk.set_input_files("[data-xfu]", SHOT + "/5_z_mobile.png"); pk.wait_for_timeout(2500)
    ok("Заявка: фото в своём поле показано", pk.locator("[data-xff] img").count() == 1)
    with pk.expect_download() as dl:
        pk.goto(B + "/#/requests"); pk.wait_for_timeout(1500); pk.click('[data-rs="all"]'); pk.wait_for_timeout(1500); pk.click("#rqx")   # 1.9.22: новые — «на почте»
    dl.value.save_as(SHOT + "/zay197.xlsx")
    wb = openpyxl.load_workbook(SHOT + "/zay197.xlsx")
    h1 = [c.value for c in wb["Заявки"][4]]; h2 = [c.value for c in wb["Позиции"][1]]
    rowx = [r for r in wb["Позиции"].iter_rows(values_only=True) if r[0] == "XF-UI"]
    ok("Excel заявок: колонки своих полей «Бригада» и «Класс» со значениями", "Бригада" in h1 and "Класс" in h2 and rowx and "A500" in rowx[0], (h1[-3:], h2[-3:], rowx[:1]))
    ok("Заявка/Excel: ошибок JS нет", not ek, ek)
    # ---- 3. УПД, акт ----
    ps, es = page_for("skk1")
    ps.goto(B + "/#/upd/" + C["uid"]); ps.wait_for_timeout(1800)
    kv = ps.locator("#main .kv").first.inner_text()
    ok("УПД: в карточке «Дата прихода на склад» = 11.11.2026", re.search(r"Дата прихода на склад\s*11\.11\.2026", kv), kv)
    ps.goto(B + "/#/updedit/" + C["uid"]); ps.wait_for_timeout(2500)
    ok("УПД: в форме поле-дата «Дата прихода на склад»", ps.locator('[data-xf="upd"] input[type="date"]').input_value() == "2026-11-11")
    ps.goto(B + "/#/skkactedit/new"); ps.wait_for_timeout(1500)
    ps.click("#aeadde"); ps.wait_for_timeout(300)
    ok("Акт: в строке своё поле «Температура»", ps.locator('[data-ar] [data-xf="act_row"] input').count() >= 1)
    ok("УПД/акт: ошибок JS нет", not es, es)
    # ---- 4. Подтема в программе ----
    pc, ec = page_for("coord1")
    pc.goto(B + "/#/topic/" + C6["t2"]); pc.wait_for_timeout(1800)
    ok("Тема: у подтемы видно «Срочно: да»", "Срочно: да" in pc.locator("#main").inner_text())
    pc.click("#sbnew"); pc.wait_for_timeout(1200)
    ok("Подтема: в форме галочка «Срочно»", pc.locator('#modal [data-xf="subtopic"] input[type="checkbox"]').count() == 1)
    pc.locator("#modal [data-close]").first.click()
    ok("Подтема: ошибок JS нет", not ec, ec)
    # ---- 5. z.html и s.html ----
    pz, ez = page_for(None, mobile=True)
    pz.goto(B + "/z.html?t=" + C6["nu"]); pz.wait_for_timeout(1500)
    ok("z.html: у подтемы «Срочно: да»", "Срочно: да" in pz.locator("#m").inner_text())
    pz.click("#zsub"); pz.wait_for_timeout(1000)
    ok("z.html: в форме подтемы галочка «Срочно»", pz.locator('#modal input[data-xk]').count() == 1)
    ok("z.html: ошибок JS нет", not ez, ez)
    pb, eb = page_for(None, mobile=True)
    pb.goto(B + "/s.html?t=" + C6["TS"]); pb.wait_for_timeout(1200)
    if pb.locator("#nm").count(): pb.fill("#nm", "Мастер"); pb.click("#nmok"); pb.wait_for_timeout(300)
    ok("s.html: у записи видно «Смена: Ночь»", "Смена: Ночь" in pb.locator("#m").inner_text())
    pb.click("#add"); pb.wait_for_timeout(500)
    ok("s.html: в форме список «Смена» (День / Ночь)", pb.locator("#modal select[data-xk] option").count() == 3)
    pb.fill("#ft", "Погрузчик"); pb.locator("#modal select[data-xk]").select_option("День"); pb.click("#fok"); pb.wait_for_timeout(1800)
    ok("s.html: запись со «Смена: День» сохранена", "Смена: День" in pb.locator("#m").inner_text())
    ok("s.html: ошибок JS нет", not eb, eb)
    br.close()
print("\nИТОГ UI 1.9.7: прошло %d из %d" % (sum(1 for r in RES if r[1]), len(RES)))
sys.exit(0 if all(r[1] for r in RES) else 1)
