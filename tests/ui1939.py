#!/usr/bin/env python3
# VELESSTROY 1.9.39 — карта склада: значки КПП, ангар, кран, погрузчик, контейнер, офис
import json, os, urllib.request, urllib.parse, time
os.environ["no_proxy"] = "*"
import openpyxl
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
for col in ["smap_flags", "smap_cfg"]:
    for r in api("GET", f"/api/collections/{col}/records?perPage=500", None, SU).get("items", []): api("DELETE", f"/api/collections/{col}/records/" + r["id"], None, SU)
errs = []
ICONS = [("gate", "Ворота въезд " + S, 600, 650), ("kpp", "КПП-1 " + S, 950, 600), ("hangar", "Ангар № 1 " + S, 700, 400), ("crane", "Кран 50 т " + S, 400, 300), ("fork", "Погрузчик " + S, 1100, 500), ("cont", "Контейнер инструмент " + S, 300, 700), ("office", "Офис склада " + S, 1300, 200)]
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.add_init_script("localStorage.setItem('vs_flag_form','modal')");  # 1.9.52: новый флажок теперь по шагам, здесь проверяется обычная форма
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500)
    fz = pg.evaluate("MAPS.zones.filter(z=>z.t==='fence').length")
    ok(f"Ограждение по периметру по умолчанию ({fz} отрезка)", fz == 4 and pg.evaluate("[...document.querySelectorAll('.mapz')].filter(e=>e.style.background.includes('repeating-linear-gradient')).length") == 4)
    pg.click('[data-md="zones"]'); pg.wait_for_timeout(500); pg.click("#mapfadd"); pg.wait_for_timeout(600)
    ok("«＋ Ограждение» добавляет отрезок, он виден с подписью в режиме «Зоны»", pg.evaluate("MAPS.zones.filter(z=>z.t==='fence').length") == 5 and pg.evaluate("MAPS.dirty"))
    pg.click("#mapzsave"); pg.wait_for_timeout(1500)
    cfg = api("GET", "/api/collections/smap_cfg/records", None, T["kl"])["items"]
    ok("Ограждение сохранено", cfg and sum(1 for z in cfg[0]["zones"] if z["t"] == "fence") == 5)
    pg.click('[data-md="flag"]'); pg.wait_for_timeout(400)
    for k, name, x, y in ICONS:
        box = pg.locator("#mapc").bounding_box()
        pg.mouse.click(box["x"] + box["width"] * x / 1600, box["y"] + box["height"] * y / 1000); pg.wait_for_timeout(700)
        if k == "kpp":
            ok("Форма: «Что ставим» — материал и 7 значков (с воротами)", pg.locator("#modal [data-ic]").count() == 8)
        pg.click(f'#modal [data-ic="{k}"]'); pg.wait_for_timeout(200)
        if k == "kpp":
            ok("Значок: поле количества и цвет флажка скрыты, «Подпись»", not pg.locator("#fq").is_visible() and "Подпись" in pg.locator("#fml").inner_text() and pg.locator("#fn").is_visible())
        pg.fill("#fm", name); pg.click("#mok"); pg.wait_for_timeout(1500)
    F = {f["icon"]: f for f in api("GET", "/api/collections/smap_flags/records?perPage=200&filter=" + q(f"material~'{S}'"), None, T["kl"])["items"]}
    ok("7 значков сохранены с типом и зоной", sorted(F) == sorted(k for k, *_ in ICONS) and all(F[k]["material"] == n for k, n, *_ in ICONS), {k: (v["material"], v["zone"]) for k, v in F.items()})
    ok("Флажок на линии ограждения — зона участка, а не «Ограждение»", not any("Ограждение" in v["zone"] for v in F.values()))
    pg.click('[data-md="view"]'); pg.wait_for_timeout(600)
    ok("На карте — круглые значки с подписью", all(pg.locator(f'[data-fl="{F[k]["id"]}"] svg').count() == 1 and n in pg.locator(f'[data-fl="{F[k]["id"]}"]').inner_text() for k, n, *_ in ICONS))
    t = pg.locator("#main").inner_text()
    ok("Обозначения под картой с количеством", all(x in t for x in ["Ворота в ограждении (1)", "КПП (будка охраны) (1)", "Ангар (1)", "Кран (1)", "Погрузчик (вилочный) (1)", "Контейнер (1)", "Офис / бытовка (1)"]), t[-500:])
    pg.click(f'[data-fl="{F["crane"]["id"]}"]'); pg.wait_for_timeout(700)
    t = pg.locator("#modal").inner_text()
    ok("Значок: карточка «Кран», без «количество не указано»", "Кран 50 т" in t and "Кран" in t and "количество" not in t)
    pg.click("#fed"); pg.wait_for_timeout(600)
    ok("Изменить: тип «Кран» выбран", "p" in (pg.locator('#modal [data-ic="crane"]').get_attribute("class") or ""))
    pg.click('#modal [data-ic=""]'); pg.wait_for_timeout(200)
    ok("Переключить на материал — снова количество", pg.locator("#fq").is_visible())
    pg.click('#modal [data-ic="crane"]'); pg.fill("#fn", "стоит до пятницы"); pg.click("#mok"); pg.wait_for_timeout(1500)
    ok("Примечание у значка сохранилось, тип остался", api("GET", "/api/collections/smap_flags/records/" + F["crane"]["id"], None, T["kl"])["note"] == "стоит до пятницы" and api("GET", "/api/collections/smap_flags/records/" + F["crane"]["id"], None, T["kl"])["icon"] == "crane")
    pg.fill("#mapq", "кран 50"); pg.wait_for_timeout(1200)
    ok("Поиск на карте находит значок", "Найдено флажков: 1" in pg.locator("#main").inner_text())
    pg.fill("#mapq", ""); pg.wait_for_timeout(900)
    with pg.expect_download() as dl: pg.click("#mapxl")
    dl.value.save_as(H + "map39.xlsx"); vals = [[x.value for x in r] for r in openpyxl.load_workbook(H + "map39.xlsx").active.iter_rows()]
    ok("Excel: столбец «Тип» (Кран, КПП…)", vals[3][2] == "Тип" and any(r[2] == "Кран" and r[3] == "Кран 50 т " + S for r in vals))
    pg.goto(B + "/#/find/" + q("погрузчик " + S)); pg.wait_for_timeout(3000)
    ok("Перекрёстно: «Поиск» находит значок на карте", "На карте склада" in pg.locator("#fndr").inner_text())
    ok("Без JS-ошибок", not errs, errs[:3])
    br.close()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
