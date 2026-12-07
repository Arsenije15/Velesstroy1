#!/usr/bin/env python3
# VELESSTROY 1.9.35 — карта склада (зоны, спутник, флажки, поиск), калькулятор металлопроката, переводчик (+ у Монтажа)
import json, os, urllib.request, urllib.parse, time
os.environ["no_proxy"] = "*"
import openpyxl
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
for r in api("GET", "/api/collections/smap_cfg/records", None, SU).get("items", []): api("DELETE", "/api/collections/smap_cfg/records/" + r["id"], None, SU)
Image.new("RGB", (1600, 1000), (90, 120, 80)).save(H + "sat35.jpg")
MAT = "Кабель ВВГнг 3х2,5 " + S
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True); c.grant_permissions(["clipboard-read", "clipboard-write"], origin=B)
    pg = c.new_page(); pg.add_init_script("localStorage.setItem('vs_flag_form','modal')");  # 1.9.52: новый флажок теперь по шагам, здесь проверяется обычная форма
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    nav = pg.locator("nav a").all_inner_texts()
    ok("Меню: «Карта склада» и «Инструменты»", any("КАРТА СКЛАДА" in x.upper() for x in nav) and any("ИНСТРУМЕНТЫ" in x.upper() for x in nav), nav)
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500)
    zs = pg.locator(".mapz").count()
    ok(f"Карта: участки, как обведено на снимке ({zs} зон), снимок со спутника под схемой", zs == 11 and "Участок 1" in pg.locator("#mapc").inner_text() and pg.locator('#mapc img[src="/img/sklad_sat.jpg"]').count() == 1)
    # флажок
    pg.click('[data-md="flag"]'); pg.wait_for_timeout(500)
    box = pg.locator("#mapc").bounding_box()
    # «Участок 1»: x36..255 → точка (205,580)
    pg.mouse.click(box["x"] + box["width"] * 205 / 1600, box["y"] + box["height"] * 580 / 1000); pg.wait_for_timeout(800)
    ok("Нажатие на карту → форма флажка, зона определилась сама", "Участок 1" in pg.locator("#modal").inner_text())
    pg.fill("#fm", MAT); pg.fill("#fq", "3"); pg.fill("#fu", "бар."); pg.fill("#fn", "2-й ряд"); pg.check('input[name="fc"][value="blue"]')
    pg.set_input_files("#fp", H + "sat35.jpg"); pg.click("#mok"); pg.wait_for_timeout(2000)
    fl = api("GET", "/api/collections/smap_flags/records?filter=" + q(f"material='{MAT}'"), None, T["kl"])["items"]
    ok("Флажок сохранён: координаты, зона, цвет, фото, кто поставил", fl and fl[0]["zone"] == "Участок 1" and fl[0]["color"] == "blue" and len(fl[0]["photo"]) == 1 and 0.1 < fl[0]["x"] < 0.15, fl)
    F = fl[0]
    ok("Поиск по флажку на сервере (search_lc)", "3х2,5" in F["search_lc"] and "кабель" in F["search_lc"])
    # поиск на карте
    pg.click('[data-md="view"]'); pg.wait_for_timeout(400)
    pg.fill("#mapq", "ввгнг " + S); pg.wait_for_timeout(1200)
    t = pg.locator("#main").inner_text()
    ok("Поиск на карте: найден, подпись у флажка, список «Показать»", "Найдено флажков: 1" in t and pg.locator(f'[data-show="{F["id"]}"]').count() == 1)
    pg.click(f'[data-fl="{F["id"]}"]'); pg.wait_for_timeout(1200)
    t = pg.locator("#modal").inner_text()
    ok("Флажок: что, сколько, где, фото, кто поставил", MAT in t and "3 бар." in t and "Участок 1" in t and "2-й ряд" in t and pg.locator("#modal img").count() == 1)
    # переместить
    pg.click("#fmv"); pg.wait_for_timeout(600)
    box = pg.locator("#mapc").bounding_box()
    pg.mouse.click(box["x"] + box["width"] * 300 / 1600, box["y"] + box["height"] * 400 / 1000); pg.wait_for_timeout(1500)
    F2 = api("GET", "/api/collections/smap_flags/records/" + F["id"], None, T["kl"])
    ok("Переместить флажок → новая зона «Утеплитель ТехноНИКОЛЬ»", F2["zone"] == "Участок 2", F2)
    # перекрёстно: общий поиск
    pg.goto(B + "/#/find/" + q("кабель " + S)); pg.wait_for_timeout(3500)
    t = pg.locator("#fndr").inner_text()
    ok("Перекрёстно: «Поиск по всему» показывает раздел «На карте склада»", "На карте склада" in t and MAT in t, t[:400])
    pg.locator(f'a[href="#/map/f={F["id"]}"]').first.click(); pg.wait_for_timeout(2500)
    ok("Из поиска — сразу на карту к флажку (подпись видна)", "#/map/f=" in pg.url and MAT in pg.locator("#mapc").inner_text())
    # зоны: переименовать, переместить, сохранить
    pg.click('[data-md="zones"]'); pg.wait_for_timeout(600)
    zi = pg.evaluate("MAPS.zones.findIndex(z=>z.n.startsWith('Участок 2'))")
    pg.click(f'[data-zn="{zi}"]'); pg.wait_for_timeout(400); pg.fill("#zn", "Участок 2 (кабель)"); pg.click("#mok"); pg.wait_for_timeout(500)
    z = pg.locator(f'[data-zi="{zi}"]').bounding_box()
    pg.mouse.move(z["x"] + z["width"] / 2, z["y"] + z["height"] - 30); pg.mouse.down(); pg.mouse.move(z["x"] + z["width"] / 2, z["y"] + z["height"] - 10, steps=5); pg.mouse.up(); pg.wait_for_timeout(500)
    ok("Зоны: переименовать и сдвинуть — «не сохранено» подсвечено", pg.evaluate("MAPS.dirty") and pg.locator("#mapzundo").count() == 1)
    pg.click("#mapzsave"); pg.wait_for_timeout(2000)
    cfg = api("GET", "/api/collections/smap_cfg/records", None, T["kl"])["items"]
    ok("Зоны сохранены на сервере", cfg and any(x["n"] == "Участок 2 (кабель)" for x in cfg[0]["zones"]))
    ok("Флажки пересчитаны по новой зоне", api("GET", "/api/collections/smap_flags/records/" + F["id"], None, T["kl"])["zone"] == "Участок 2 (кабель)")
    pg.set_input_files("#mapbg", H + "sat35.jpg"); pg.wait_for_timeout(3000)
    cfg = api("GET", "/api/collections/smap_cfg/records", None, T["kl"])["items"][0]
    ok("Свой снимок загружен вместо скриншота, схема поверх полупрозрачная", cfg["bg"] and pg.locator('#mapc img[alt^="Спутниковый"]').count() == 1 and pg.locator('#mapc img[src="/img/sklad_sat.jpg"]').count() == 0 and pg.locator("#mapop").count() == 1)
    pg.click('[data-md="view"]'); pg.wait_for_timeout(500); pg.click("#mapsat"); pg.wait_for_timeout(500)
    ok("Кнопка «Спутник» — включить/выключить снимок", pg.locator('#mapc img[alt^="Спутниковый"]').count() == 0)
    pg.fill("#mapq", ""); pg.wait_for_timeout(900)
    with pg.expect_download() as dl: pg.click("#mapxl")
    dl.value.save_as(H + "map35.xlsx"); ws = openpyxl.load_workbook(H + "map35.xlsx").active
    vals = [[x.value for x in r] for r in ws.iter_rows()]
    ok("Excel «что где лежит»: зона, материал, кол-во, цветная шапка", any(r[3] == MAT and r[4] == "3" and r[2] == "Материал" for r in vals) and any(r[1] == "Участок 2 (кабель)" for r in vals) and ws.cell(4, 1).fill.fgColor.rgb not in (None, "00000000"))
    # права
    ok("СКК видит карту, но ставить флажки не может", api("POST", "/api/collections/smap_flags/records", {"material": "x", "x": .5, "y": .5}, T["skk1"]).get("_err") in (400, 403))
    ok("Наблюдатель-координатор не может ставить флажки", api("POST", "/api/collections/smap_flags/records", {"material": "x", "x": .5, "y": .5}, T["coord1"]).get("_err") in (400, 403))
    ok("Флажок вне карты — сервер не принимает", api("POST", "/api/collections/smap_flags/records", {"material": "x", "x": 1.5, "y": .5, "created_by": api("POST", "/api/collections/users/auth-refresh", None, T["kl"]).get("record", {}).get("id", "")}, T["kl"]).get("_err") == 400)
    ok("Вторую карту создать нельзя", api("POST", "/api/collections/smap_cfg/records", {"zones": []}, T["kl"]).get("_err") == 400)
    # убрать флажок
    pg.click(f'[data-fl="{F["id"]}"]'); pg.wait_for_timeout(800); pg.click("#fdel"); pg.wait_for_timeout(1500)
    ok("Убрать флажок", api("GET", "/api/collections/smap_flags/records/" + F["id"], None, T["kl"]).get("_err") == 404)
    # калькулятор
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500)
    pg.fill("#clen", "11,7"); pg.fill("#cpcs", "100"); pg.wait_for_timeout(300)
    t = pg.locator("#cres").inner_text()
    ok("Арматура Ø12: 0,888 кг/м; 100 шт × 11,7 м = 1038,96 кг", "0,888" in t and "1 039" in t.replace("\xa0", " ") and "1,039" in t, t)
    pg.click("#cadd"); pg.click('[data-ck="tr"]'); pg.wait_for_timeout(300)
    pg.fill('[data-cv="D"]', "159"); pg.fill('[data-cv="s"]', "6"); pg.click('[data-cm="m"]'); pg.fill("#cpcs", "12"); pg.wait_for_timeout(300)
    t = pg.locator("#cres").inner_text()
    ok("Труба 159×6: ≈22,64 кг/м, 12 м ≈ 271,7 кг", "22,639" in t and "271,7" in t, t)
    pg.click("#cadd"); pg.click('[data-ck="prof"]'); pg.fill('[data-cv="a"]', "40"); pg.fill('[data-cv="b"]', "20"); pg.fill('[data-cv="s"]', "2"); pg.click('[data-cm="t"]'); pg.fill("#cton", "1"); pg.fill("#clen", "6"); pg.wait_for_timeout(300)
    t = pg.locator("#cres").inner_text()
    ok("Профиль 40×20×2: 1,76 кг/м; 1 т ≈ 568 м ≈ 95 шт по 6 м", "1,758" in t and "568" in t and "95" in t, t)
    pg.click('[data-ck="dvt"]'); pg.select_option('[data-cv="n"]', "20"); pg.click('[data-cm="pcs"]'); pg.fill("#clen", "12"); pg.fill("#cpcs", "2"); pg.wait_for_timeout(300)
    ok("Двутавр 20 (ГОСТ 8239): 21 кг/м, 2 × 12 м = 504 кг", "504" in pg.locator("#cres").inner_text())
    pg.click("#cadd"); pg.click('[data-ck="list"]'); pg.fill('[data-cv="t"]', "10"); pg.fill('[data-cv="w"]', "1500"); pg.fill('[data-cv="l"]', "6000"); pg.fill("#cpcs", "3"); pg.wait_for_timeout(300)
    ok("Лист 10×1500×6000: 706,5 кг/лист, 3 листа = 2119,5 кг", "706,5" in pg.locator("#cres").inner_text() and "2 119,5" in pg.locator("#cres").inner_text().replace("\xa0", " "))
    pg.click("#cadd"); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.click("#cxl")
    dl.value.save_as(H + "calc35.xlsx"); ws = openpyxl.load_workbook(H + "calc35.xlsx").active
    vals = [[x.value for x in r] for r in ws.iter_rows()]
    ok("Список расчёта → Excel с итогом", len(CALC := [r for r in vals[4:] if isinstance(r[0], int)]) == 4 and vals[-1][1] == "ИТОГО" and abs(vals[-1][4] - (1038.96 + 271.68 + 504 + 2119.5)) < 0.5, vals)
    # переводчик
    pg.click('[data-tt="lang"]'); pg.wait_for_timeout(1200)
    t = pg.locator("#langbox").inner_text()
    ok("Переводчик: 5 языков, фразы по разделам", all(x in t for x in ["Узбекский", "Таджикский", "Киргизский", "Сербский", "Английский"]) and "Assalomu alaykum!" in t and "Безопасность" in t)
    pg.click('[data-ll="tg"]'); pg.fill("#lq", "каск"); pg.wait_for_timeout(900)
    t = pg.locator("#lres").inner_text()
    ok("Таджикский + поиск «каск» → «Каскаро пӯшед.»", "Каскаро пӯшед." in t)
    pg.locator("[data-big]").first.click(); pg.wait_for_timeout(300)
    ok("«Показать крупно» на весь экран", pg.locator("#langbig").is_visible() and "Каскаро" in pg.locator("#langbig").inner_text())
    pg.click("#langbig"); pg.click('[data-ld="x"]'); pg.click('[data-lt="gl"]'); pg.fill("#lq", "болға"); pg.wait_for_timeout(900)
    t = pg.locator("#lres").inner_text()
    ok("Обратно: «Болға» → «Молоток» (по-русски крупно)", "Молоток" in t.split("\n")[0])
    pg.fill("#lq", ""); pg.wait_for_timeout(600); pg.fill("#lfree", "Принесите две каски")
    pg.evaluate("window.open=u=>{window.__u=u}"); pg.click("#lgo"); u = pg.evaluate("window.__u||''")
    ok("Своя фраза → Яндекс Переводчик с нужными языками", "translate.yandex.ru" in u and "target_lang=ru" in u and "source_lang=tg" in u, u)
    # телефон
    m = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", user_agent="Mozilla/5.0 (Linux; Android 13) Mobile")
    mp = m.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(B + "/"); mp.fill("#li", "kl"); mp.fill("#lp", "Passw0rd1234"); mp.click("#lb"); mp.wait_for_timeout(2000)
    mp.goto(B + "/#/map"); mp.wait_for_timeout(2500)
    ok("Телефон: карта прокручивается внутри рамки, страница не шире экрана", mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2") and mp.evaluate("document.querySelector('#mapw').scrollWidth>document.querySelector('#mapw').clientWidth"))
    mp.goto(B + "/#/tools/lang"); mp.wait_for_timeout(1500)
    ok("Телефон: переводчик без вылезания", mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"))
    m.close()
    # Монтаж: переводчик
    lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Владица35 " + S}, T["admin"])
    p2 = c.new_page(); p2.on("pageerror", lambda e: errs.append(str(e))); p2.on("dialog", lambda d: d.accept())
    p2.goto(B + "/?k=" + lk["token"] + "#/mzlang"); p2.wait_for_timeout(4000)
    nav = [x.strip() for x in p2.locator("nav.top a").all_inner_texts()]
    ok("Монтаж: «Переводчик» в меню и открывается", "ПЕРЕВОДЧИК" in nav and "Assalomu" in p2.locator("#langbox").inner_text(), nav)
    p2.goto(B + "/#/map"); p2.wait_for_timeout(1500)
    ok("Монтаж: карты основного склада не видит", "#/mz" in p2.url and p2.locator("#mapc").count() == 0)
    ok("Без JS-ошибок", not errs, errs[:3])
    br.close()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
