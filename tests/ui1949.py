#!/usr/bin/env python3
# VELESSTROY 1.9.49 — пропуск вручную из МПЗ; «🕰 Старый запас» + напоминание при открытии заявки; ручной фильтр сверки по шифрам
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
MAT = f"Кабель ВВГнг-LS 3х2,5 Ю{S}"
ok("МПЗ: строка для подсказки", api("POST", "/api/collections/mpz_stock/records", {"name": MAT, "unit": "м", "qty_end": 150, "warehouse": "Склад", "code": "K" + S, "search_lc": MAT.lower()}, SU).get("id"))
# старый запас с фото (флажок)
buf = io.BytesIO(); Image.new("RGB", (300, 200), (200, 120, 40)).save(buf, "JPEG"); JPG = buf.getvalue()
fl = requests.post(B + "/api/collections/smap_flags/records", headers={"Authorization": T["kl"]}, data={"x": "0.4", "y": "0.4", "material": MAT, "zone": "Ангар 2", "old": "true", "created_by": KL, "qty": "80", "unit": "м", "note": "под тентом"},
                   files={"photo": ("old.jpg", JPG, "image/jpeg")}, proxies={"http": None}).json()
ok("Флажок «старый запас» с фото", fl.get("old") is True and fl.get("photo"), fl)
nf = requests.post(B + "/api/collections/smap_flags/records", headers={"Authorization": T["kl"]}, data={"x": "0.5", "y": "0.5", "material": MAT + " новый", "zone": "Ангар 3", "created_by": KL}, proxies={"http": None}).json()
rq = api("POST", "/api/vs/request/create", {"number": "СЗ-" + S, "object": "Корпус 1", "recipient": "Бригада", "items": [{"material": f"кабель ВВГнг 3х2,5 Ю{S}", "qty_ordered": "50", "unit": "м"}]}, T["kl"])
R1 = rq.get("request") or rq.get("id")
rq2 = api("POST", "/api/vs/request/create", {"number": "НЗ-" + S, "object": "Корпус 1", "recipient": "Бригада", "items": [{"material": "Песок речной мытый " + S, "qty_ordered": "5", "unit": "т"}]}, T["kl"])
R2 = rq2.get("request") or rq2.get("id")
# сверка: шифр с тремя материалами
P = "СВ" + S + ".01-КЖ"
rows = [{"row_key": f"g49-{S}-{i}", "sheet": "Т", "line_no": i, "omts_no": f"{i}", "project_code": P, "material": m, "unit": u, "qty": 5, "qty_issued": 0} for i, (m, u) in enumerate([("Труба стальная 159х6 " + S, "м"), ("Песок строительный " + S, "т"), ("Арматура А500С ф12 " + S, "т")])]
api("POST", "/api/vs/archive/import", {"import_id": "i49" + S, "rows": rows, "final": True, "file_name": "t49.xlsx", "sheets": ["Т"]}, T["admin"])
L = api("GET", "/api/vs/codes/list", None, T["kl"]).get("codes", [])
ok("Список шифров (без загрузки всей оперативки): новый шифр с 3 строками архива", any(c["code"] == P and c["req"] == 3 for c in L), [c for c in L if S in c["code"]])
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.add_init_script("localStorage.setItem('vs_flag_form','modal')");  # 1.9.52: новый флажок теперь по шагам, здесь проверяется обычная форма
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # ---- 1. пропуск вручную из МПЗ ----
    pg.goto(B + "/#/mpz"); pg.wait_for_timeout(1500)
    ok("МПЗ: кнопка «🛡 Пропуск вручную»", pg.locator("#mpzpass").count() == 1)
    pg.click("#mpzpass"); pg.wait_for_timeout(600)
    n0 = pg.locator('#prb [data-k="n"]').first
    ok("Пропуск: пустая форма, одна строка", "Материальный пропуск" in pg.inner_text("#modal") and pg.locator("#prb tr").count() == 1 and n0.input_value() == "")
    n0.type(f"ввгнг Ю{S}", delay=30); pg.wait_for_timeout(1200)
    opts = pg.evaluate("[...document.querySelectorAll('#pdl option')].map(o=>o.value)")
    ok("Подсказки из МПЗ при наборе", MAT in opts, opts)
    n0.fill(MAT); n0.dispatch_event("input"); pg.wait_for_timeout(400)
    ok("Выбор из МПЗ подставляет единицу", pg.locator('#prb [data-k="q"]').first.input_value().startswith("м"), pg.locator('#prb [data-k="q"]').first.input_value())
    pg.locator('#prb [data-k="q"]').first.fill("м 40")
    pg.click("#pra"); pg.wait_for_timeout(300); pg.locator('#prb [data-k="n"]').nth(1).fill("Лом ручной (вписан вручную)")
    pg.fill("#pn", "П-" + S); pg.click("#mok"); pg.wait_for_timeout(1000)
    t = pg.inner_text("body")
    ok("Печатная форма: строка из МПЗ и строка вручную", MAT in t and "Лом ручной (вписан вручную)" in t and "П-" + S in t, t[-600:])
    pg.click("#pfX"); pg.wait_for_timeout(300)   # закрыть печатную форму
    # ---- 2. старый запас ----
    pg.goto(B + f"/#/request/{R1}"); pg.wait_for_timeout(3500)
    ok("Открытие заявки → окно «Сначала берите старые запасы» с фото", pg.locator("#modal").count() == 1 and "старые запасы" in pg.inner_text("#modal") and pg.locator("#modal img").count() >= 1 and "Ангар 2" in pg.inner_text("#modal"), pg.inner_text("body")[:300])
    ok("Новый (не старый) флажок в окне не показывается", MAT + " новый" not in pg.inner_text("#modal"))
    pg.click("#oldok"); pg.wait_for_timeout(300)
    ok("В карточке — жёлтая строка-напоминание", "Сначала — старые запасы" in pg.inner_text("#oldrem"))
    ok("У позиции «Где грузить»: старый запас первым (пересечение с 1.9.40)", "СТАРЫЙ ЗАПАС" in pg.inner_text(f'[data-mfl]'), pg.inner_text("[data-mfl]")[:200])
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(800); pg.goto(B + f"/#/request/{R1}"); pg.wait_for_timeout(3000)
    ok("Каждое открытие — снова окно", pg.locator("#modal").count() == 1 and "старые запасы" in pg.inner_text("#modal"))
    pg.click("#oldok"); pg.wait_for_timeout(200)
    pg.goto(B + f"/#/request/{R2}"); pg.wait_for_timeout(3000)
    ok("Заявка без старых запасов: окна нет, строка-напоминание есть", pg.locator("#modal").count() == 0 and "Сначала — старые запасы" in pg.inner_text("#oldrem") and "не отмечено" in pg.inner_text("#oldrem"))
    pg.click('#oldrem a[href="#/map/old"]'); pg.wait_for_timeout(2500)
    ok("«Все старые запасы» → карта только со старыми", pg.evaluate("MAPS.oldOnly") is True and "acc" in (pg.get_attribute("#mapold", "class") or ""))
    op = pg.evaluate(f"[getComputedStyle(document.querySelector('[data-fl=\"{fl['id']}\"]')).opacity, getComputedStyle(document.querySelector('[data-fl=\"{nf['id']}\"]')).opacity]")
    ok("На карте: старый виден, новый приглушён", float(op[0]) == 1 and float(op[1]) < 0.5, op)
    with pg.expect_download() as d: pg.click("#mapxl")
    d.value.save_as(H + "m49.xlsx"); tx = " ".join(str(v) for r in openpyxl.load_workbook(H + "m49.xlsx").active.iter_rows(values_only=True) for v in r if v)
    ok("Excel карты: «🕰 Старый запас», только старые", "🕰 Старый запас" in tx and MAT + " новый" not in tx)
    pg.click("#mapold"); pg.wait_for_timeout(800)
    # флажок через форму с галочкой
    pg.click('[data-md="flag"]'); pg.wait_for_timeout(300)
    pg.evaluate("""(()=>{const c=document.querySelector('#mapc'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width*0.3,clientY:r.top+r.height*0.3}))})()"""); pg.wait_for_timeout(800)
    ok("Форма флажка: галочка «🕰 Старый запас»", pg.locator("#fold").count() == 1)
    pg.fill("#fm", "Труба старая " + S); pg.check("#fold"); pg.click("#mok"); pg.wait_for_timeout(1500)
    r = api("GET", "/api/collections/smap_flags/records?filter=" + q(f"material='Труба старая {S}'"), None, T["kl"])["items"]
    ok("Галочка сохраняется", r and r[0]["old"] is True)
    pg.goto(B + "/#/codes"); pg.wait_for_timeout(2000)
    ok("1.9.53: «Сверка по шифрам» убрана — нет в меню, адрес открывает главную", pg.locator('nav a[data-n="codes"]').count() == 0 and pg.locator("#cdq").count() == 0)
    br.close()
ok("Без JS-ошибок", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
