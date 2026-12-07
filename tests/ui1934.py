#!/usr/bin/env python3
# VELESSTROY 1.9.34 — «Монтаж»: закупка только расходников/инструмента/непроектного материала; проектный — МПЗ и заявки Велесстроя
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
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
for r in api("GET", "/api/collections/org_settings/records?filter=" + q("key='mz_demo'"), None, SU).get("items", []): api("DELETE", "/api/collections/org_settings/records/" + r["id"], None, SU)
for r in api("GET", "/api/collections/mz_items/records?perPage=500&filter=" + q("demo=true"), None, SU).get("items", []): pass
# данные основного склада: МПЗ и заявки Монтажа
for n, qe in [("Арматура A500C ф12 L=11,7м", 25.3), ("Арматура А500С d16", 9), ("Арматура А500С 120 (не та)", 77), ("Цемент М500 Д0 (50 кг)", 140)]:
    api("POST", "/api/collections/mpz_stock/records", {"import_id": "imp" + S, "name": n, "search_lc": n.lower(), "unit": "т", "qty_end": qe, "warehouse": "Склад Велесстрой", "period": "ноябрь 2026"}, SU)
def req(num, rcp, items):
    r = api("POST", "/api/collections/requests/records", {"number": num, "req_date": "2026-11-10 00:00:00", "object": "ЖК Южный", "recipient": rcp, "status": "open"}, SU)
    for i, (mat, o, iss) in enumerate(items): api("POST", "/api/collections/request_items/records", {"request": r["id"], "sort": i, "material": mat, "unit": "т", "qty_ordered": o, "qty_issued": iss}, SU)
req("М-" + S, "ООО «Велесстрой Монтаж»", [("Арматура A500C d12", 10, 6), ("Арматура А500С d16", 4, 4)])
req("М2-" + S, "участок монтажа, Велесстрой Монтаж", [("арматуры А500С ф 12 мм", 3, 0)])
req("Ч-" + S, "ООО «СтройМонолит»", [("Арматура А500С d12", 50, 50)])
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Владица34 " + S}, T["admin"])
lv = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "view", "name": "Просмотр34 " + S}, T["admin"])
TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]; TV = api("POST", "/api/vs/pub/skk/" + lv["token"], {})["token"]
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    c.add_init_script("window.AudioContext=function(){const n=()=>({connect(){},start(){},stop(){},type:'',frequency:{value:0},gain:{setValueAtTime(){},exponentialRampToValueAtTime(){}}});return {currentTime:0,destination:{},createOscillator:n,createGain:n,resume(){}}};")
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/?k=" + lk["token"] + "#/mz"); pg.wait_for_timeout(5000)
    G = lambda f: api("GET", "/api/collections/mz_items/records?perPage=500&filter=" + q(f), None, TM).get("items", [])
    a12 = G("demo=true&&name='Арматура А500С'&&size='d12'")[0]; sand = G("demo=true&&name='Песок строительный'")[0]; film = G("demo=true&&name='Плёнка укрывная'")
    pd = api("GET", "/api/collections/mz_docs/records?filter=" + q("demo=true&&kind='purchase'"), None, TM)["items"]
    secs = {}
    for l in pd[0]["lines"]:
        it = api("GET", "/api/collections/mz_items/records/" + l["item"], None, TM); secs[it["section"]] = secs.get(it["section"], 0) + 1
    ok("Пример: заявка на закупку — только расходники, инструмент, непроектный материал", pd and set(secs) <= {"cons", "tool", "mat"} and all(api("GET", "/api/collections/mz_items/records/" + l["item"], None, TM)["section"] != "mat" or api("GET", "/api/collections/mz_items/records/" + l["item"], None, TM)["nonproj"] for l in pd[0]["lines"]), secs)
    ok("Пример: непроектный материал (плёнка, доска) отмечен", film and film[0]["nonproj"] and not sand["nonproj"])
    r = api("POST", "/api/vs/mz/purchase", {"basis": "x", "lines": [{"item": a12["id"], "name": "Арматура А500С", "qty": 5}]}, TM)
    ok("Арматуру в заявку на закупку не пропускает сервер (с объяснением)", r.get("_err") == 400 and "проектный" in r.get("_body", ""), r)
    r = api("POST", "/api/vs/mz/purchase", {"basis": "x", "lines": [{"item": sand["id"], "name": "Песок", "qty": 5}]}, TM)
    ok("Проектный материал (песок) — тоже нет", r.get("_err") == 400)
    pg.click("#mzpur"); pg.wait_for_timeout(1200)
    opts = pg.evaluate("[...document.querySelectorAll('#pldl option')].map(o=>o.value)")
    ok("Форма закупки: в подсказках нет арматуры, лесов, проектного материала, СИЗ", opts and not any(("Арматура" in o or "Щит опалубки" in o or "Песок" in o or "Цемент" in o) for o in opts) and any("Электроды" in o for o in opts) and any("Плёнка" in o for o in opts), opts[:5])
    ok("Форма закупки: пояснение, что закупается", "только расходники, инструмент и непроектный материал" in pg.locator("#modal").inner_text())
    pg.click("#plow"); pg.wait_for_timeout(500)
    names = pg.evaluate("[...document.querySelectorAll('[data-pn]')].map(i=>i.value)")
    ok("«Всё, что ниже минимума» — без арматуры и проектного материала", names and not any(n.startswith("Арматура") or n in ("Цемент М500", "Песок строительный", "Щебень") for n in names), names)
    pg.evaluate("closeModal()")
    # снабжение проектного материала
    pg.goto(B + "/#/mzitem/" + a12["id"]); pg.wait_for_timeout(2500)
    t = pg.locator("#mzsup").inner_text(); sup = api("GET", "/api/vs/mz/supply/" + a12["id"], None, TM)
    ok("Карточка арматуры d12: «Снабжение от Велесстроя» — остаток МПЗ (с A500C латиницей, ф12)", "Снабжение от Велесстроя" in t and ("%g" % sup["mpz_qty"]).replace(".", ",") in t and any(m["qty"] == 25.3 for m in sup["mpz"]), (t, sup["mpz_qty"]))
    ok("Заявки Монтажа: заказано 13, выдано 6, не выдано 7 (d16 и чужой получатель не считаются)", "13" in t and "Выдано Монтажу\n6" in t and "не выдано: 7" in t and "Ч-" + S not in t, t)
    ok("Сервер: МПЗ без «120» и без d16, 2 строки заявок Монтажа", not any("120" in m["name"] or "16" in m["name"] for m in sup["mpz"]) and len(sup["req"]) == 2 and sup["ordered"] == 13 and sup["issued"] == 6, sup)
    with pg.expect_download() as dl: pg.click("#supx")
    dl.value.save_as(H + "mz34s.xlsx"); wb = openpyxl.load_workbook(H + "mz34s.xlsx")
    ok("Excel снабжения: листы «По заявкам» и «МПЗ», цвет выдано/не выдано", wb.sheetnames == ["По заявкам", "МПЗ"] and wb["По заявкам"].max_row == 6 and 25.3 in [r[4] for r in wb["МПЗ"].iter_rows(min_row=4, values_only=True)])
    cem = G("demo=true&&name='Цемент М500'")[0]
    ok("Цемент («мешок 50 кг») находится в МПЗ: 140", api("GET", "/api/vs/mz/supply/" + cem["id"], None, TM)["mpz_qty"] == 140)
    el = G("demo=true&&name~'Электроды'")[0]
    pg.goto(B + "/#/mzitem/" + el["id"]); pg.wait_for_timeout(1500)
    ok("Расходники: блока снабжения нет (закупаются сами)", pg.locator("#mzsup").count() == 0)
    ok("Просмотр видит снабжение; кладовщик основного склада — нет", "mpz" in api("GET", "/api/vs/mz/supply/" + a12["id"], None, TV) and api("GET", "/api/vs/mz/supply/" + a12["id"], None, T["kl"]).get("_err") == 403)
    # непроектный материал — отметка в карточке
    pg.goto(B + "/#/mzitem/" + sand["id"]); pg.wait_for_timeout(1500); pg.click("#mzed"); pg.wait_for_timeout(500)
    ok("Материал: в форме есть «Непроектный материал»", pg.locator("#minp").is_visible())
    pg.check("#minp"); pg.click("#mok"); pg.wait_for_timeout(1800)
    ok("Отметил песок непроектным → можно заказывать", api("GET", "/api/collections/mz_items/records/" + sand["id"], None, TM)["nonproj"] and api("POST", "/api/vs/mz/purchase", {"basis": "y" + S, "lines": [{"item": sand["id"], "name": "Песок", "qty": 5}]}, TM).get("number", "").startswith("ЗЗ-"))
    ok("…и блок снабжения у него пропал", pg.locator("#mzsup").count() == 0)
    pg.goto(B + "/#/mzitem/" + el["id"]); pg.wait_for_timeout(1200); pg.click("#mzed"); pg.wait_for_timeout(400)
    ok("Расходники: отметки «непроектный» нет", not pg.locator("#minp").is_visible())
    pg.select_option("#mis", "mat"); pg.wait_for_timeout(200)
    ok("Смена раздела на «Материал» — отметка появляется", pg.locator("#minp").is_visible())
    pg.evaluate("closeModal()")
    ok("Просмотр: отметку менять нельзя", api("PATCH", "/api/collections/mz_items/records/" + sand["id"], {"nonproj": False}, TV).get("_err") in (400, 403, 404))
    # перекрёстно: загрузка таблицы сохраняет отметку, убирает пример
    r = api("POST", "/api/vs/mz/import", {"section": "mat", "rows": [{"name": "Плёнка укрывная " + S, "unit": "рул", "qty": 3}]}, TM)
    x = G(f"name='Плёнка укрывная {S}'")
    ok("Перекрёстно: импорт — новая позиция материала по умолчанию проектная, пример убран", r.get("demo_cleared") and x and not x[0]["nonproj"])
    api("PATCH", "/api/collections/mz_items/records/" + x[0]["id"], {"nonproj": True}, TM)
    api("POST", "/api/vs/mz/import", {"section": "mat", "rows": [{"name": "Плёнка укрывная " + S, "qty": 7}]}, TM)
    x = G(f"name='Плёнка укрывная {S}'")[0]
    ok("Повторная загрузка не сбрасывает «непроектный», остаток 7", x["nonproj"] and x["qty"] == 7)
    s2 = api("POST", "/api/collections/mz_items/records", {"section": "siz", "name": "Каска " + S, "unit": "шт", "created_by": api("GET", "/api/collections/users/records?filter=" + q(f"name='Владица34 {S}'"), None, SU)["items"][0]["id"]}, TM)
    pg.goto(B + "/#/mzitem/" + s2["id"]); pg.wait_for_timeout(2000)
    ok("СИЗ: тоже «Снабжение от Велесстроя», а в закупку не пускает", pg.locator("#mzsup").count() == 1 and api("POST", "/api/vs/mz/purchase", {"lines": [{"item": s2["id"], "name": "Каска", "qty": 1}]}, TM).get("_err") == 400)
    m = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", user_agent="Mozilla/5.0 (Linux; Android 13) Mobile")
    mp = m.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(B + "/?k=" + lk["token"] + "#/mz"); mp.wait_for_timeout(3000); mp.click("#mzpur"); mp.wait_for_timeout(1200); mp.click("#plow"); mp.wait_for_timeout(500)
    ok("Телефон: строки заявки помещаются по ширине", mp.evaluate("(()=>{const b=document.querySelector('#modal .box');return b.scrollWidth<=b.clientWidth+2})()"))
    m.close()
    ok("Без JS-ошибок", not errs, errs[:3])
    br.close()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
