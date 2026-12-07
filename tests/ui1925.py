#!/usr/bin/env python3
# VELESSTROY 1.9.25 — «Единый сводный отчёт» прихода: загрузка, кто принял УПД, сводка по кладовщикам, УПД без записи в отчёте
import json, os, urllib.request, urllib.parse, time, datetime, collections
os.environ["no_proxy"] = "*"
import openpyxl, warnings; warnings.filterwarnings("ignore")
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
ws = openpyxl.load_workbook(H + "eso.xlsx", data_only=True, read_only=True)["Приход собств"]
DATA = [r for r in list(ws.iter_rows(min_row=6, values_only=True)) if r[12] not in (None, "") and str(r[12]).strip()]
OCT = collections.Counter((r[31] or "").strip() or "—" for r in DATA if isinstance(r[32], datetime.datetime) and datetime.datetime(2024, 10, 1) <= r[32] <= datetime.datetime(2024, 10, 31))
ok("Права: СКК не загружает отчёт", api("POST", "/api/vs/ureg/import", {"rows": [{"number": "1"}], "first": True}, T["skk1"]).get("_err") == 403)
ok("Права: СКК видит отчёт (meta)", "count" in api("GET", "/api/vs/ureg/meta", None, T["skk1"]))
U1 = api("POST", "/api/collections/upd_docs/records", {"number": "АГАG0110-239", "date": "2024-10-01", "supplier": 'ООО "А ГРУПП"', "status": "new"}, SU)
U2 = api("GET", "/api/collections/upd_docs/records?perPage=1&filter=" + urllib.parse.quote("number='6232'"), None, SU)["items"][0]
ok("Подготовка: УПД АГАG0110-239 от 01.10.2024", U1.get("id"), U1)
errs = []
def login(br, u, w=1280):
    ctx = br.new_context(viewport={"width": w, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1800); return pg
def dl(pg, click, path, t=60000):
    with pg.expect_download(timeout=t) as d: click()
    d.value.save_as(path); return d.value
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    pg = login(br, "kl"); pg.goto(B + "/#/home"); pg.wait_for_timeout(1500)   # 1.9.68: вход — дашборд
    ok("Главная: кнопка «📗 Сводный отчёт прихода»", pg.locator('a[href="#/ureg"]').count() >= 1)
    pg.goto(B + "/#/ureg"); pg.wait_for_timeout(1500)
    t0 = time.time(); pg.set_input_files("#urf", H + "eso.xlsx")
    for _ in range(240):
        pg.wait_for_timeout(1000)
        if "В отчёте" in pg.locator("#main .card").first.inner_text() or "не загружен:" in pg.locator("#main").inner_text(): break
    m = api("GET", "/api/vs/ureg/meta", None, T["kl"])
    ok(f"Загрузка настоящего файла: {len(DATA)} строк (за {int(time.time()-t0)} с)", m.get("count") == len(DATA), (m, pg.locator("#urp").inner_text()))
    r = api("GET", "/api/collections/ureg/records?filter=" + urllib.parse.quote("gm_no='ГМ-000001'"), None, T["kl"])["items"]
    r = r[0] if r else {}
    ok("ГМ-000001: УПД АГАG0110-239 от 2024-10-01, принял Иванова Н.В. 2024-10-01, проведено, № 1С 292011, сумма", r.get("number") == "АГАG0110-239" and r.get("doc_date") == "2024-10-01" and r.get("keeper") == "Иванова Н.В." and r.get("recv_date") == "2024-10-01" and r.get("status") == "Проведено в 1С УСО РСБУ" and r.get("doc1c") == "292011" and abs(r.get("amount", 0) - 1629340.89) < 0.01 and r.get("supplier", "").startswith("А ГРУПП"), r)
    pg.fill("#urf1", "2024-10-01"); pg.fill("#urf2", "2024-10-31"); pg.click("#urk"); pg.wait_for_timeout(2000)
    K = api("GET", "/api/vs/ureg/keepers?from=2024-10-01&to=2024-10-31", None, T["kl"])["rows"]
    ok("По кладовщикам за октябрь 2024 = подсчёт по файлу", {k["keeper"]: k["n"] for k in K} == dict(OCT), (K, OCT))
    ok("Таблица кладовщиков на странице", "Иванова Н.В." in pg.locator("#urkl").inner_text())
    pg.locator('[data-urk="Иванова Н.В."]').click(); pg.wait_for_timeout(2000)
    ok("«список» — документы кладовщика", "АГАG0110-239" in pg.locator("#urkd").inner_text())
    dl(pg, lambda: pg.click("#urkx"), H + "urk.xlsx")
    wb = openpyxl.load_workbook(H + "urk.xlsx"); w1 = wb["По кладовщикам"]; w2 = wb["Документы"]
    ok("Excel: лист «По кладовщикам» и «Документы» (строк = приёмок за период)", w1["A4"].value == "Иванова Н.В." and w2.max_row - 1 == sum(OCT.values()), (w1["A4"].value, w2.max_row))
    st = [c for c in w2.iter_rows(min_row=2, values_only=False) if c[9].value == "Проведено в 1С УСО РСБУ"]
    ok("Excel: статус «Проведено» — зелёный", st and st[0][9].fill.fgColor.rgb.endswith("92D050"))
    pg.goto(B + "/#/upd/" + U1["id"]); pg.wait_for_timeout(2500)
    t = pg.locator("#updreg").inner_text()
    ok("УПД в приложении: «Принял кладовщик Иванова Н.В. · 01.10.2024», статус, № 1С", "Иванова Н.В." in t and "01.10.2024" in t and "292011" in t and "Проведено" in t, t)
    pg.goto(B + "/#/upd/" + U2["id"]); pg.wait_for_timeout(2500)
    ok("УПД 6232 (нет в отчёте) — «НЕ НАЙДЕН»", "НЕ НАЙДЕН" in pg.locator("#updreg").inner_text())
    ok("Перекрёстно: блок сертификатов (1.9.24) на месте", pg.locator("#updcert h2").count() == 1)
    pg.goto(B + "/#/ureg"); pg.wait_for_timeout(1500); pg.fill("#urf1", "2026-11-01"); pg.fill("#urf2", "2026-11-30")
    dl(pg, lambda: pg.click("#urmx"), H + "urm.xlsx", 120000)
    w = openpyxl.load_workbook(H + "urm.xlsx")["Нет в отчёте"]
    ok("Excel «УПД из приложения, которых нет в отчёте»: есть 6232", any(r[0] == "6232" for r in w.iter_rows(min_row=4, values_only=True)))
    pg.fill("#urq", "АГАG0110-239"); pg.wait_for_timeout(2000)
    ok("Поиск в отчёте", "ГМ-000001" in pg.locator("#url").inner_text())
    pg.click("#fndh"); pg.wait_for_timeout(400); pg.fill("#fndq", "АГАG0110-239"); pg.press("#fndq", "Enter"); pg.wait_for_timeout(3000)
    ok("Перекрёстно: 🔎 общий поиск — раздел «Сводный отчёт прихода»", pg.locator('[data-fsec="ureg"]').count() == 1 and "Иванова" in pg.locator('[data-fsec="ureg"]').inner_text())
    ps = login(br, "skk1"); ps.goto(B + "/#/upd/" + U1["id"]); ps.wait_for_timeout(2500)
    ok("СКК на УПД тоже видит, кто принял", "Иванова Н.В." in ps.locator("#updreg").inner_text())
    ps.goto(B + "/#/ureg"); ps.wait_for_timeout(1500)
    ok("СКК: отчёт открыт, но без загрузки", ps.locator("#urq").count() == 1 and ps.locator("#urf").count() == 0)
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
