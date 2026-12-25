#!/usr/bin/env python3
# VELESSTROY 1.9.135 — «🧾 УПД → ЖВК»: (1) несколько шифров — она сама отмечает (по умолчанию ничего, жёлтое, без блокады);
# (2) «выберите материал» — радио из кандидатов, до выбора наименование как в УПД; (3) Excel для ЖВК одной вставкой:
# один лист, A1 — как вставить, строка 2 — заголовки, с 3-й — данные, ничего правее CV, пустые ячейки без <c>.
# (4) «📌 Мой день»: материалы и количество мелко под № заявки. Фикстуры: kr_upd_577.pdf + kr_spec_1338.pdf.
import json, os, time, zipfile, re, urllib.request, urllib.error, urllib.parse
import openpyxl
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
UN = "k135" + S
api("POST", "/api/collections/users/records", {"username": UN, "email": UN + "@m.local", "name": UN, "role": "admin", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
time.sleep(2); TK = api("POST", "/api/collections/users/auth-with-password", {"identity": UN, "password": "Passw0rd1234"})["token"]; UID = get("users", f'username="{UN}"')[0]["id"]
P = lambda n: os.path.join(FX, n)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); cx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True); pg = cx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/zhvk.html"); pg.wait_for_selector("#updz"); pg.evaluate("t=>{localStorage.setItem('vs_auth', JSON.stringify({t:t}));localStorage.removeItem('vs_zhvk_opt')}", TK); pg.reload(); pg.wait_for_selector("#updz")
    pg.set_input_files("#specf", [P("kr_spec_1338.pdf")]); pg.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=180000)
    pg.set_input_files("#updf", [P("kr_upd_577.pdf")]); pg.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=180000); pg.wait_for_timeout(500)
    R = pg.evaluate("ZH.ST.rows.map(x=>({n:x.it.name,st:x.st,pk:x.pick,sh:x.shifr,nm:x.name,c:x.C.length,o:x.opts.length}))")
    k = next((i for i, r in enumerate(R) if r["n"].startswith("HL 9/7 ")), -1)
    ok("HL 9/7: «выберите материал» — naziv kao u УПД (ne prazan), šifra prazna, žuto, radio sa kandidatima", k >= 0 and R[k]["st"] == "pick" and R[k]["nm"] == R[k]["n"] and R[k]["sh"] == "" and pg.evaluate(f"ZH.isY(ZH.ST.rows[{k}])") and pg.locator(f"[data-mt^='{k}:']").count() == R[k]["c"] and "Какой это материал по спецификации?" in pg.inner_text("#res"), R[k] if k >= 0 else R)
    names = pg.evaluate(f"ZH.ST.rows[{k}].C.map(c=>c.r.name)"); j = next((i for i, n in enumerate(names) if "9/7" in n and "9/7/8" not in n), 0)
    pg.check(f"[data-mt='{k}:{j}']"); pg.wait_for_timeout(400)
    x = pg.evaluate(f"(()=>{{const x=ZH.ST.rows[{k}];return {{nm:x.name,sh:x.shifr,o:x.opts.map(o=>o.shifr),y:ZH.isY(x)}}}})()")
    ok("Izbor materijala → naziv iz specifikacije; više šifri → štikliranje (prazno, žuto), jedna → sama", x["nm"] == names[j] and ((len(x["o"]) > 1 and x["sh"] == "" and x["y"]) or (len(x["o"]) == 1 and x["sh"] == x["o"][0] and not x["y"])), (names[j], x))
    if len(x["o"]) > 1:
        pg.check(f"[data-ck='{k}:0']"); pg.wait_for_timeout(300)
        ok("Štiklirana prva šifra izabranog materijala → u ćeliji", pg.evaluate(f"ZH.ST.rows[{k}].shifr") == x["o"][0])
    else: ok("Jedna šifra — štiklirana sama", True)
    pg.fill(f"[data-sh='{k}']", "ВС.РУЧНОЙ-9"); pg.wait_for_timeout(200)
    ok("Šifra upisana ručno ima prednost", pg.evaluate(f"ZH.ST.rows[{k}].shifr") == "ВС.РУЧНОЙ-9")
    v = next(i for i, r in enumerate(R) if "Капельная воронка" in r["n"])
    ok("Bez blokade: neštiklirani redovi i dalje idu u kopiranje (broj na dugmetu = svi uključeni)", f"({len(R)})" in pg.inner_text("#cp"), pg.inner_text("#cp"))
    with pg.expect_download(timeout=60000) as dl: pg.click("#xl")
    fn = "/tmp/zh135.xlsx"; dl.value.save_as(fn)
    ok("Excel: ime «Строки_для_ЖВК_DD-MM-YYYY.xlsx»", re.match(r"Строки_для_ЖВК_\d\d-\d\d-\d{4}\.xlsx$", dl.value.suggested_filename), dl.value.suggested_filename)
    wb = openpyxl.load_workbook(fn); ws = wb.active
    ok("Excel: SAMO jedan list «Для ЖВК»", wb.sheetnames == ["Для ЖВК"], wb.sheetnames)
    a1 = str(ws["A1"].value or "")
    ok("A1 = uputstvo: Ctrl+C → kolona A → Ctrl+Alt+V → «значения» + «пропускать пустые ячейки», šifra u CV", all(t in a1 for t in ("с 3-й", "Ctrl+Alt+V", "значения", "пропускать пустые ячейки", "колонке CV")), a1)
    ok("Red 2 = zaglavlja; CV2 = «Рабочая документация (шифр)»; B2 naziv", ws["CV2"].value == "Рабочая документация (шифр)" and ws["B2"].value, (ws["B2"].value, ws["CV2"].value))
    ok("Ništa desno od CV (poslednja kolona = CV)", ws.max_column == 100, ws.max_column)
    ok("Podaci od 3. reda: 7 redova, red sa ručnom šifrom ima CV", ws.max_row == 9 and any(ws.cell(r, 100).value == "ВС.РУЧНОЙ-9" for r in range(3, 10)), ws.max_row)
    xml = zipfile.ZipFile(fn).read("xl/worksheets/sheet1.xml").decode()
    bad = []
    for m in re.finditer(r'<row r="(\d+)"[^>]*>(.*?)</row>', xml, re.S):
        if int(m.group(1)) < 3: continue
        for c in re.finditer(r"<c ([^>]*?)(/>|>(.*?)</c>)", m.group(2), re.S):
            if c.group(2) == "/>" or not re.search(r"<v>|<t", c.group(3) or ""): bad.append(c.group(1))
    ok("Prazne ćelije u redovima podataka zaista prazne (nema <c> bez vrednosti) — «пропускать пустые» čuva formule ЖВК", not bad, bad[:5])
    yrow = next(r for r in range(3, 10) if "Капельная воронка" in str(ws.cell(r, 2).value or "") or "воронка" in str(ws.cell(r, 2).value or "").lower())
    ok("Žuti red (voronka bez štikle): popunjene ćelije žute, CV prazna", ws.cell(yrow, 2).fill.fgColor.rgb in ("FFFEF3C7",) and ws.cell(yrow, 100).value is None, (ws.cell(yrow, 2).fill.fgColor.rgb, ws.cell(yrow, 100).value))
    ok("Tekst ispod dugmadi: «Или «⬇ Excel для ЖВК» — всё одной вставкой»", "всё одной вставкой" in pg.inner_text("#res"))
    ok("Bez JS grešaka (ЖВК)", not errs, errs[:3])
    # ---------- «📌 Мой день»: materijal i količina ----------
    no = "93" + S
    r = api("POST", "/api/collections/requests/records", {"number": no, "number_norm": no, "status": "open", "object": "Корпус 1", "recipient": "Монтаж", "created_by": UID}, SU)
    for m, o, d in (("Труба 57", 10, 4), ("Отвод 90° 57", 6, 0)): api("POST", "/api/collections/request_items/records", {"request": r["id"], "material": m, "qty_ordered": o, "qty_issued": d, "unit": "шт"}, SU)
    api("POST", "/api/vs/myday/toggle", {"id": r["id"]}, TK)
    d = api("GET", "/api/vs/myday", None, TK); it = next(x for x in d["items"] if x["no"] == no)
    ok("Мой день API: materijali sa količinom", [(m["m"], m["q"], m["d"]) for m in it["mat"]] == [("Труба 57", 10, 4), ("Отвод 90° 57", 6, 0)], it.get("mat"))
    mp = br.new_context(viewport={"width": 1300, "height": 900}).new_page(); mp.goto(B + "/"); mp.wait_for_selector("#li"); mp.fill("#li", UN); mp.fill("#lp", "Passw0rd1234"); mp.click("#lb"); mp.wait_for_timeout(2500)
    mp.goto(B + "/#/myday"); mp.wait_for_selector("#mdt", timeout=15000); t = mp.inner_text("#mdt")
    ok("Мой день: ispod broja sitno «Труба 57 — 4 из 10 шт» i «Отвод 90° 57 — 6 шт»", "Труба 57 — 4 из 10 шт" in t and "Отвод 90° 57 — 6 шт" in t, t[:400])
    br.close()
print("\nИТОГ 1.9.135: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
