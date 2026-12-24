#!/usr/bin/env python3
# VELESSTROY 1.9.131 — «🧾 УПД → ЖВК»: спецификация PDF → список внизу + Excel «как в PDF» (14 колонок, ИТОГО = PDF).
# Фикстуры (pbtest): kr_spec_2915.pdf (28, ИТОГО 661 699,42), kr_spec_1338.pdf (165, ИТОГО 7 923 490,90), kr_upd_016_33549.pdf.
# Ukrštanje: с УПД спецификация по-прежнему даёт шифры, Excel для ЖВК; Excel-спецификация не показывает список PDF.
import os, json, urllib.request, urllib.error, urllib.parse, subprocess, io
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); R_ = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
if not api("GET", "/api/collections/users/records?filter=" + urllib.parse.quote('username="k131"'), None, SU).get("items"):
    api("POST", "/api/collections/users/records", {"username": "k131", "email": "k131@m.local", "name": "K131", "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
TK = api("POST", "/api/collections/users/auth-with-password", {"identity": "k131", "password": "Passw0rd1234"})["token"]
P = lambda n: os.path.join(FX, n)
py = lambda f: json.loads(subprocess.run(["python3", os.path.join(R_, "pb_hooks", "spec_pdf.py"), f], capture_output=True, timeout=600).stdout or "{}")
for f, n, tot in (("kr_spec_2915.pdf", 28, 661699.42), ("kr_spec_1338.pdf", 165, 7923490.90)):
    j = py(P(f)); R = j.get("rows", [])
    ok(f + ": %d poz., ИТОГО iz PDF = zbir «Сумма с НДС»" % n, len(R) == n and j.get("total_pdf") == tot and abs(sum(r["total"] for r in R) - tot) < 0.01, (len(R), j.get("total_pdf")))
    ok(f + ": cena × kol. = suma bez NDS u svakom redu, NDS 22%%, № 1…%d" % n, all(abs(r["price"] * r["qty"] - r["sum"]) <= 1 and r["vat"] == "22%" for r in R) and [r["pos"] for r in R] == [str(i + 1) for i in range(n)])
j = py(P("kr_spec_2915.pdf")); R = j["rows"]
ok("2915: nazivi ne prelaze u susedni red (poz. 2 «Коробка огнестойкая … 4 мм2», poz. 3 «Держатель с защелкой, д.20 мм»)", R[1]["name"].startswith("Коробка огнестойкая") and R[1]["name"].endswith("4 мм2") and R[2]["name"] == "Держатель с защелкой, д.20 мм" and R[1]["name2"].startswith("Коробка ответвительная FS"), (R[1]["name"], R[2]["name"], R[1]["name2"]))
ok("2915 poz. 9: pečat «Передан через Диадок» ne briše red — šifra ВС.24.П0-Э1.2-РД-ХЦ-СС1, naziv sa «изолированный»", R[8]["shifr"] == "ВС.24.П0-Э1.2-РД-ХЦ-СС1" and "изолированный" in R[8]["name"], R[8])
ok("Sve šifre cele (počinju «ВС.24», ne završavaju se «-», bez razmaka)", all(r["shifr"].startswith("ВС.24") and not r["shifr"].endswith("-") and " " not in r["shifr"] for f in ("kr_spec_2915.pdf", "kr_spec_1338.pdf") for r in py(P(f))["rows"]))
j = py(P("kr_spec_1338.pdf")); r0 = j["rows"][0]
ok("1338: u koloni Марка nema «шт 2,00» (jedinica i količina odvojene)", not any(__import__("re").search(r"\b(шт|м|кг)\b", r["mark"]) for r in j["rows"]))
ok("1338 red 1: 7 614,75 · 22% · 1 675,25 · 9 290,00 · 18.09.2026 · самовывоз", (r0["price"], r0["vat_sum"], r0["total"], r0["term1"], r0["term2"]) == (7614.75, 1675.25, 9290.0, "18.09.2026", "самовывоз"), r0)
import openpyxl
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/zhvk.html"); pg.wait_for_selector("#updz"); pg.evaluate("t=>{localStorage.setItem('vs_auth', JSON.stringify({t:t}));localStorage.removeItem('vs_zhvk_opt')}", TK); pg.reload(); pg.wait_for_selector("#updz")
    pg.set_input_files("#specf", [P("kr_spec_2915.pdf")]); pg.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=120000); pg.wait_for_timeout(500)
    t = pg.inner_text("#specres")
    ok("Samo specifikacija PDF: dole spisak (№ 2915, 28 poz., «= ИТОГО в PDF») + žuta traka «добавьте УПД»", "Спецификация № 2915" in t and "28 поз." in t and "= ИТОГО в PDF" in t and "добавьте УПД" in t and pg.locator("#specres tr").count() == 1 + 10 + 1, t[:400])
    pg.click("[data-spt='0']"); pg.wait_for_timeout(300)
    ok("«▼ Показать все» → 28 redova", pg.locator("#specres tr").count() == 1 + 28, pg.locator("#specres tr").count())
    with pg.expect_download(timeout=60000) as dl: pg.click("[data-spx='0']")
    fn = "/tmp/spec131.xlsx"; dl.value.save_as(fn); ok("Excel ime: Спецификация_2915.xlsx", dl.value.suggested_filename == "Спецификация_2915.xlsx", dl.value.suggested_filename); wb = openpyxl.load_workbook(fn); ws = wb.active
    H = [ws.cell(3, c).value for c in range(1, 15)]
    ok("Excel «как в PDF»: 14 kolona istim redom kao PDF (№ поз. … Срок доставки), red brojeva 1–14", H[0] == "№ поз." and H[1] == "Шифр объекта" and H[6] == "Кол-во, всего" and H[11].startswith("Сумма с учетом НДС") and H[13].startswith("Срок доставки") and [ws.cell(4, c).value for c in range(1, 15)] == [str(i) for i in range(1, 15)], H)
    last = ws.max_row
    ok("Excel: 28 redova + ИТОГО 661 699,42 (brojevi, ne tekst)", last == 4 + 28 + 1 and ws.cell(last, 1).value == "ИТОГО" and abs(ws.cell(last, 12).value - 661699.42) < 0.01 and isinstance(ws.cell(5, 8).value, (int, float)), (last, ws.cell(last, 12).value))
    ok("Excel: red 1 šifra ВС.24.П0-Э1.1-РД-ПС-СС1, шт, 8, rok 14.11.2026", (ws.cell(5, 2).value, ws.cell(5, 6).value, ws.cell(5, 7).value, ws.cell(5, 13).value) == ("ВС.24.П0-Э1.1-РД-ПС-СС1", "шт", 8, "14.11.2026"), [ws.cell(5, c).value for c in range(1, 15)])
    # ukrštanje: + УПД → строки ЖВК с шифрами, список спецификации остаётся, жёлтой полосы нет
    pg.set_input_files("#updf", [P("kr_upd_016_33549.pdf")]); pg.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=180000); pg.wait_for_timeout(500)
    R = pg.evaluate("ZH.ST.rows.map(x=>x.shifr)")
    ok("Ukrštanje: + УПД 016/33549 → 7 redova ЖВК, bar 4 sa šifrom iz spec. PDF; spisak ostaje, bez žute trake", len(R) == 7 and sum(1 for x in R if x.startswith("ВС.24")) >= 4 and "Спецификация № 2915" in pg.inner_text("#specres") and "добавьте УПД" not in pg.inner_text("#specres"), R)
    with pg.expect_download(timeout=60000) as dl: pg.click("#xl")
    ok("Ukrštanje: Excel za ЖВК i dalje radi", dl.value.suggested_filename.startswith("Строки_для_ЖВК"), dl.value.suggested_filename)
    pg.click("[data-rs='0']"); pg.wait_for_timeout(500)
    ok("✕ specifikacija → spisak dole nestaje", pg.inner_text("#specres").strip() == "", pg.inner_text("#specres")[:200])
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()
print("\nИТОГ 1.9.131: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
