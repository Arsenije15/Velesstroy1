#!/usr/bin/env python3
# VELESSTROY 1.9.55 — новая приёмка читает УПД, как новая заявка: несколько фото (или PDF) → номер, поставщик, материалы, количество,
# проверка по «Всего к оплате»; без блокировок; напоминание про фото груза и место выгрузки. Фото — настоящий УПД Миloша (перевёрнутые, под углом).
import json, os, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, extra=""): return api("GET", f"/api/collections/{col}/records?perPage=200{extra}&filter=" + q(flt), None, SU).get("items", [])
for r in get("receipts", "upd_number='9209'"): api("DELETE", "/api/collections/receipts/records/" + r["id"], None, SU)
for r in get("upd_docs", "number='9209'"): api("DELETE", "/api/collections/upd_docs/records/" + r["id"], None, SU)
BOSS = T["boss"]
RULE = None   # 1.9.56: правило «разрешено» не нужно — по шагам без согласования
if not get("fstock", "id!=''"): api("POST", "/api/vs/fstock/init", {"from": "", "confirm": True, "note": "тест 1.9.55"}, BOSS)   # учёт с пустого списка тоже включается
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1200); pg.click("#rcTun"); pg.wait_for_timeout(800)
    pg.set_input_files("#tuuf", [H + "u55a.jpg", H + "u55b.jpg"]); pg.wait_for_timeout(400)
    ok("Два фото УПД → кнопка «📖 ПРОЧИТАТЬ УПД (2 файла)»", "ПРОЧИТАТЬ УПД (2" in pg.inner_text("#turb"), pg.inner_text("#turb"))
    pg.click("#turgo"); t0 = time.time()
    while time.time() - t0 < 400 and "Прочитано" not in pg.inner_text("#turc") and "Не получилось" not in pg.inner_text("#turs"): pg.wait_for_timeout(3000)
    card = pg.inner_text("#turc").replace("\u00a0", " ").replace("\u202f", " "); print("чтение:", round(time.time() - t0), "с")
    ok("Прочитан номер УПД 9209 (подставлен в поле)", pg.input_value("#tu") == "9209", pg.input_value("#tu"))
    ok("Прочитан поставщик ТЕХНОСОНУС и дата 20.11.2026", "ТЕХНОСОНУС" in card and "20.11.2026" in card, card[:300])
    ED = pg.evaluate("matEdRead(document.querySelector('#turm'))")   # 1.9.59: строки — в редакторе «Материалы по УПД»
    ok("Все 6 строк: материал и количество (950 шт … 274 упак) — в редакторе", len(ED) == 6 and "Герметик" in ED[0]["name"] and [x["qty"] for x in ED] == [950, 6336, 1992, 15000, 274, 274] and ED[4]["unit"] == "упак" and sum("Саморезы" in x["name"] for x in ED) == 2, ED)
    # исправить прочитанное в редакторе: кол-во первой строки и + строка вручную
    pg.locator("#turm [data-mq]").nth(0).fill("951"); pg.click("#turm [data-madd]"); pg.wait_for_timeout(200)
    pg.locator("#turm [data-mn]").nth(6).fill("Поддон деревянный"); pg.locator("#turm [data-mq]").nth(6).fill("3"); pg.locator("#turm [data-mu]").nth(6).fill("шт")
    ok("Проверка по «Всего к оплате»: сумма строк сошлась 3 247 475,23 ₽", "✔ Сумма строк" in card and "3 247 475,23" in card.replace(" ", " ").replace(" ", " "), card[-400:])
    pg.click("#tunok"); pg.wait_for_timeout(800)
    ok("Шаг «Поставщик»: подставлен прочитанный поставщик", "ТЕХНОСОНУС" in pg.input_value("#ts"), pg.input_value("#ts"))
    pg.fill("#tv", "КАМАЗ Т555ТТ 93"); pg.click("#tunok"); pg.wait_for_timeout(3500)
    R = get("receipts", "upd_number='9209'")
    ok("Приёмка создана по УПД 9209", len(R) == 1, R)
    r = R[0] if R else {}
    UI = r.get("upd_items") or []
    ok("1.9.56/59: материалы — в самой приёмке (6 прочитанных, 1-я исправлена на 951, + 1 вручную), «7 поз. по УПД»", r.get("qty_doc") == "7 поз. по УПД" and len(UI) == 7 and UI[0]["qty"] == 951 and UI[6]["name"] == "Поддон деревянный" and UI[1]["qty"] == 6336 and UI[4]["unit"] == "упак" and r.get("upd_date") == "2026-11-20", (r.get("qty_doc"), UI[:2]))
    ok("1.9.56: список УПД СКК не тронут (УПД 9209 там нет, черновик чтения удалён)", not get("upd_docs", "number='9209'") and not get("upd_docs", f"file~'upd_foto' && created>='{r.get('created','')[:19]}'"))
    ok("1.9.56: приёмка по шагам — без согласования (в работе, запросов нет)", r.get("status") == "in_progress" and not get("approvals", f"receipt='{r.get('id')}'"), r.get("status"))
    at = get("attachments", f"receipt='{r.get('id')}'")
    ok("Фото УПД приложены к приёмке как документ (2)", sorted(a["kind"] for a in at) == ["document", "document"], [a["kind"] for a in at])
    mv = get("fstock_moves", f"src='receipt' && ref='{r.get('id')}'")
    ok("Пересечение: приход по прочитанному УПД попал в «Фактический остаток» (7 движений +)", len(mv) == 7 and all(m["delta"] > 0 for m in mv), len(mv))
    api("POST", "/api/collections/upd_docs/records", {"status": "new", "number": "9209", "supplier": r.get("supplier"), "items": [{"name": "Герметик виброакустический", "qty": 950, "unit": "шт"}]}, SU)
    ok("Пересечение: СКК потом вносит тот же УПД — приход второй раз не считается", not get("fstock_moves", "src='upd' && ref_no~'9209'"))
    # дальше без фото груза и без места — не блокирует, а напоминает
    for _ in range(8):
        if pg.locator("#tun").count() == 0 or "Завершить приёмку" in pg.locator("#tun h1").inner_text(): break
        if pg.locator("[data-tci]").count():
            for k in range(pg.locator("[data-tci]").count()): pg.locator("[data-tci]").nth(k).check()
        if pg.locator("#tunsk").count() and ("Фото груза" in pg.locator("#tun h1").inner_text() or "Где выгрузили" in pg.locator("#tun h1").inner_text()): pg.click("#tunsk")
        else: pg.click("#tunok")
        pg.wait_for_timeout(1500)
    t = pg.inner_text("#tun") if pg.locator("#tun").count() else ""
    ok("Итог: напоминание «нет фото груза и не отмечено место выгрузки»", pg.locator("#turem").count() == 1 and "нет фото груза" in t and "не отмечено место выгрузки" in t, t[:400])
    pg.click("#tunok"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/receipt/" + r.get("id", "x")); pg.wait_for_timeout(2000)
    ok("Карточка приёмки: «📄 Материалы по УПД» — 6 строк", "Материалы по УПД" in pg.inner_text("#main") and pg.locator("#main table.tbl tr").count() >= 8, pg.inner_text("#main")[:200])
    ok("Приёмку можно завершить и без них (не блокирует)", api("GET", "/api/collections/receipts/records/" + r.get("id", "x"), None, SU).get("status") == "completed" and pg.locator("#tun").count() == 0, api("GET", "/api/collections/receipts/records/" + r.get("id", "x"), None, SU).get("status"))
    # без документа и без номера — тоже не останавливает
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1500)
    if pg.locator("#tun").count(): pg.screenshot(path=H + "s55.png"); print("TUN OPEN:", pg.inner_text("#tun")[:300])
    pg.click("#rcTun"); pg.wait_for_timeout(800)
    pg.click("#tunok"); pg.wait_for_timeout(700)
    ok("Без файла и номера — «Дальше» пускает", pg.locator("#ts").count() == 1)
    pg.fill("#ts", "ООО Без Номера 55"); pg.click("#tunok"); pg.wait_for_timeout(3000)
    R2 = get("receipts", "supplier='ООО Без Номера 55'")
    ok("Приёмка без номера создана как «б/н …»", R2 and R2[0]["upd_number"].startswith("б/н"), R2[:1])
    br.close()
if RULE: api("PATCH", "/api/collections/rules/records/" + RULE, {"active": False}, SU)
ok("Без JS-ошибок", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
