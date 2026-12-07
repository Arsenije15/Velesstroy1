#!/usr/bin/env python3
# VELESSTROY 1.9.50 — на одном флажке несколько разных материалов
import json, os, io, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import requests, openpyxl
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
KL = api("POST", "/api/collections/users/auth-refresh", None, T["kl"])["record"]["id"]
for col in ["smap_flags", "smap_cfg"]:
    for r in api("GET", f"/api/collections/{col}/records?perPage=500", None, SU).get("items", []): api("DELETE", f"/api/collections/{col}/records/" + r["id"], None, SU)
M2 = f"Уголок стальной 63х5 Щ{S}"
api("POST", "/api/collections/mpz_stock/records", {"name": M2, "unit": "т", "qty_end": 3, "warehouse": "Склад", "code": "U" + S, "search_lc": M2.lower()}, SU)
buf = io.BytesIO(); Image.new("RGB", (300, 200), (90, 120, 200)).save(buf, "JPEG"); JPG = buf.getvalue()
f1 = requests.post(B + "/api/collections/smap_flags/records", headers={"Authorization": T["kl"]}, proxies={"http": None},
    data={"x": "0.3", "y": "0.3", "material": f"Труба 108х4 Щ{S}", "qty": "20", "unit": "м", "zone": "Площадка 1", "created_by": KL, "old": "true",
          "items": json.dumps([{"m": f"Швеллер 16П Щ{S}", "q": "12", "u": "шт"}, {"m": "", "q": "1"}, {"m": f"Лист 10 мм Щ{S}", "q": "2", "u": "т"}])},
    files={"photo": ("a.jpg", JPG, "image/jpeg")}).json()
ok("API: флажок с 3 материалами, пустые строки отброшены", len(f1.get("items", [])) == 2 and f1["items"][0]["m"].startswith("Швеллер"), f1)
ok("Поиск флажка по второму материалу", f"швеллер 16п щ{S}".lower() in f1.get("search_lc", ""), f1.get("search_lc"))
fs = api("GET", "/api/collections/smap_flags/records?filter=" + q(f"search_lc~'лист 10 мм щ{S}'"), None, T["kl"])["items"]
ok("Фильтр по третьему материалу находит флажок", len(fs) == 1)
rq = api("POST", "/api/vs/request/create", {"number": "МН-" + S, "object": "Корпус 2", "recipient": "Бригада", "items": [{"material": f"швеллер 16П Щ{S} ГОСТ 8240", "qty_ordered": "4", "unit": "шт"}]}, T["kl"])
R1 = rq.get("request") or rq.get("id")
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.add_init_script("localStorage.setItem('vs_flag_form','modal')");  # 1.9.52: новый флажок теперь по шагам, здесь проверяется обычная форма
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # заявка: подходит второй материал флажка
    pg.goto(B + f"/#/request/{R1}"); pg.wait_for_timeout(3500)
    ok("Старый запас: в окне — подошедший материал (швеллер), а не первый", pg.locator("#modal").count() == 1 and f"Швеллер 16П Щ{S}" in pg.inner_text("#modal") and "+ ещё 2 мат." in pg.inner_text("#modal"), pg.inner_text("#modal")[:300] if pg.locator("#modal").count() else "")
    pg.click("#oldok"); pg.wait_for_timeout(300)
    ok("«Где грузить» у позиции — швеллер с этого флажка", f"Швеллер 16П Щ{S}" in pg.inner_text("[data-mfl]"))
    # карта: просмотр
    pg.goto(B + f"/#/map/f={f1['id']}"); pg.wait_for_timeout(2500); pg.click(f'[data-fl="{f1["id"]}"]'); pg.wait_for_timeout(600)
    t = pg.inner_text("#modal")
    ok("Просмотр флажка: «Ещё здесь лежит (2)»", "Ещё здесь лежит (2)" in t and f"Лист 10 мм Щ{S}" in t, t[:300])
    pg.click("#fed"); pg.wait_for_timeout(600)
    ok("Изменение: 2 строки «ещё материал»", pg.locator("#fitl [data-fit]").count() == 2)
    pg.locator("#fitl [data-fitx]").nth(1).click()   # убрать лист
    pg.click("#fita"); pg.wait_for_timeout(200)
    m = pg.locator('#fitl [data-fit]').nth(1).locator('[data-k="m"]'); m.type(f"уголок Щ{S}", delay=30); pg.wait_for_timeout(1200)
    ok("Подсказки МПЗ в строке материала", M2 in pg.evaluate("[...document.querySelectorAll('#fidl option')].map(o=>o.value)"))
    m.fill(M2); m.dispatch_event("input"); pg.wait_for_timeout(300)
    ok("Выбор из МПЗ подставляет ед.", pg.locator('#fitl [data-fit]').nth(1).locator('[data-k="u"]').input_value() == "т")
    pg.locator('#fitl [data-fit]').nth(1).locator('[data-k="q"]').fill("1,5")
    pg.click("#fita"); pg.click("#fita"); pg.wait_for_timeout(100)
    for i, n in enumerate(["Болт М16 " + S, "Гайка М16 " + S]): pg.locator('#fitl [data-fit]').nth(2 + i).locator('[data-k="m"]').fill(n)
    pg.click("#mok"); pg.wait_for_timeout(1500)
    g = api("GET", f"/api/collections/smap_flags/records/{f1['id']}", None, T["kl"])
    ok("Сохранено: швеллер, уголок 1,5 т, болт, гайка (лист убран)", [x["m"] for x in g["items"]] == [f"Швеллер 16П Щ{S}", M2, "Болт М16 " + S, "Гайка М16 " + S] and g["items"][1]["q"] == "1,5" and g["old"] is True, g.get("items"))
    with pg.expect_download() as d: pg.click("#mapxl")
    d.value.save_as(H + "m50.xlsx"); rows = [r for r in openpyxl.load_workbook(H + "m50.xlsx").active.iter_rows(values_only=True)]
    names = [r[3] for r in rows if r and len(r) > 3 and r[3]]   # 1.9.58: первая колонка — № флажка
    ok("Excel: каждый материал флажка — своя строка", all(x in names for x in [f"Труба 108х4 Щ{S}", f"Швеллер 16П Щ{S}", M2, "Гайка М16 " + S]), names[-6:])
    pg.fill("#mapq", "гайка м16 " + S); pg.wait_for_timeout(800)
    on = pg.evaluate(f"getComputedStyle(document.querySelector('[data-fl=\"{f1['id']}\"]')).opacity")
    ok("Поиск на карте по материалу из списка находит флажок", float(on) == 1, on)
    # новый флажок через форму с несколькими материалами
    pg.fill("#mapq", ""); pg.click('[data-md="flag"]'); pg.wait_for_timeout(300)
    pg.evaluate("""(()=>{const c=document.querySelector('#mapc'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width*0.6,clientY:r.top+r.height*0.6}))})()"""); pg.wait_for_timeout(800)
    pg.fill("#fm", "Сетка кладочная " + S); pg.click("#fita"); pg.locator('#fitl [data-k="m"]').first.fill("Проволока вязальная " + S); pg.click("#mok"); pg.wait_for_timeout(1500)
    n2 = api("GET", "/api/collections/smap_flags/records?filter=" + q(f"material='Сетка кладочная {S}'"), None, T["kl"])["items"]
    ok("Новый флажок из формы — с доп. материалом", n2 and n2[0]["items"] == [{"m": "Проволока вязальная " + S, "q": "", "u": ""}], n2[0].get("items") if n2 else None)
    # значок (КПП) не получает материалов
    pg.click('[data-md="flag"]'); pg.wait_for_timeout(300)
    pg.evaluate("""(()=>{const c=document.querySelector('#mapc'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width*0.7,clientY:r.top+r.height*0.2}))})()"""); pg.wait_for_timeout(800)
    pg.click('[data-ic="kpp"]'); pg.wait_for_timeout(200); pg.click("#mok"); pg.wait_for_timeout(1500)
    k = api("GET", "/api/collections/smap_flags/records?filter=" + q("icon='kpp'"), None, T["kl"])["items"]
    ok("Значок (КПП) — без списка материалов", k and k[0]["items"] in ([], None))
    br.close()
ok("Без JS-ошибок", not errs, errs[:3])
for col in ["smap_flags", "smap_cfg"]:
    for r in api("GET", f"/api/collections/{col}/records?perPage=500", None, SU).get("items", []): api("DELETE", f"/api/collections/{col}/records/" + r["id"], None, SU)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
