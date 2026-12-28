#!/usr/bin/env python3
# VELESSTROY 1.9.138 — «🧾 УПД → ЖВК»: jedna vставка (📋 Скопировать всё) i Excel sa formulama; količina u CH, jedinica u CG.
# Lepljenje se proverava računanjem: redovi se upišu u tabelu sa kolonama kao u ЖВК, LibreOffice izračuna formule (ruska imena funkcija → engleska).
import json, os, time, subprocess, shutil, datetime, urllib.request
import openpyxl
from openpyxl.utils import column_index_from_string as CI
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); S = str(int(time.time()))[-5:]; T = "/tmp/zh138"; shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:900]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]; UN = "k138" + S
api("POST", "/api/collections/users/records", {"username": UN, "email": UN + "@m.local", "name": UN, "role": "admin", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
TK = api("POST", "/api/collections/users/auth-with-password", {"identity": UN, "password": "Passw0rd1234"})["token"]
HEAD = {"A": "№ п/п\n", "B": "Проект", "G": "Особые условия хранения МТР", "P": "колво", "Q": "ед изм", "V": "Соответствие проверил.\nОформил", "AB": "Номер", "AC": "дата", "AD": "Закачик/\nПодрядчик", "AE": "№ М-15", "AF": "дата М-15",
        "AG": "Фактическая дата поступления", "CB": "Дата проведения ВК", "CD": "п/п\nжурнала", "CG": "ед. изм.\nшт. м", "CH": "Объем \nшт,м", "CI": "ед. изм.\nкг. Л", "CJ": "Объем\nкг, л", "CK": "Объеденен.", "CN": "Объем по паспорту", "CO": "ед. изм.", "CS": "УПД", "CV": "Рабочая документация"}
def calc(src):
    subprocess.run(["soffice", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", T + "/out", src], capture_output=True, timeout=180)
    return openpyxl.load_workbook(os.path.join(T, "out", os.path.basename(src)), data_only=True)
def journal(shift=0):
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Отчет"; ws.cell(2, CI("AB") + shift).value = "Спецификация"
    for c, v in HEAD.items(): ws.cell(3, CI(c) + (shift if CI(c) > 40 or c == "AB" else shift)).value = v
    return wb, ws
def paste(tsv, name, col0, row=50, extra=None):   # kao Ctrl+V: prazno briše, «=…» je formula
    wb, ws = journal()
    for i in range(20): ws.cell(row + i, 1).value = str(26812 + i)
    for i, l in enumerate(tsv.split("\r\n")):
        for j, v in enumerate(l.split("\t")):
            if v.startswith("="):
                for a, b in (("ИНДЕКС", "INDEX"), ("СТРОКА", "ROW"), ("ЕСЛИ", "IF"), ("ДЛСТР", "LEN"), ("ТЕКСТ", "TEXT"), (";", ",")): v = v.replace(a, b)
            if v.startswith('"') and v.endswith('"'): v = v[1:-1].replace('""', '"')
            ws.cell(row + i, col0 + j).value = v or None
    if extra: extra(ws, row)
    f = os.path.join(T, name); wb.save(f); return calc(f)["Отчет"]
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); cx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True, permissions=["clipboard-read", "clipboard-write"]); z = cx.new_page(); errs = []; z.on("pageerror", lambda e: errs.append(str(e)))
    z.goto(B + "/zhvk.html"); z.evaluate("t=>{localStorage.setItem('vs_auth',JSON.stringify({t:t}));localStorage.removeItem('vs_zhvk_opt')}", TK); z.reload(); z.wait_for_selector("#updz")
    z.set_input_files("#specf", [FX + "/kr_spec_1338.pdf"]); z.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=180000)
    z.set_input_files("#updf", [FX + "/kr_upd_577.pdf"]); z.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=180000); z.wait_for_timeout(500)
    clip = lambda: (z.click("#cp"), z.wait_for_timeout(300), z.evaluate("navigator.clipboard.readText()"))[2]
    t = z.inner_text("#res"); ok("Jedno dugme «📋 Скопировать всё (7)», nema 1/2; uputstvo: kolona B → Ctrl+V", "Скопировать всё (7)" in t and "2 · Шифры" not in t and "колонку B" in t and "Ctrl+V" in t, t[:500])
    tsv = clip(); L = [l.split("\t") for l in tsv.split("\r\n")]
    ok("Kopija: 7 redova, od B do CV (99 kolona) — № п/п (A) se ne dira", len(L) == 7 and all(len(l) == 99 for l in L), [len(l) for l in L])
    Q = [str(ws) for ws in z.evaluate("ZH.ST.rows.map(x=>x.it.qty)")]
    w = paste(tsv, "paste.xlsx", 2); g = lambda c, r=50: w.cell(r, CI(c)).value
    ok("Posle lepljenja: CK = «količina + jedinica» u svih 7 (278 шт, 47 шт…)", [g("CK", 50 + i) for i in range(7)] == [q + " шт" for q in Q] and "278 шт" in [g("CK", 50 + i) for i in range(7)], [g("CK", 50 + i) for i in range(7)])
    ok("CS = «УПД № 577» u svih 7", all(g("CS", 50 + i) == "УПД № 577" for i in range(7)), g("CS"))
    ok("CH količina, CG jedinica; P i Q prazni", all(str(g("CH", 50 + i)) == Q[i] and g("CG", 50 + i) == "шт" and g("P", 50 + i) is None and g("Q", 50 + i) is None for i in range(7)), (g("CH"), g("CG"), g("P")))
    ok("CV šifra, AE = 577, AB = 1338, G «Нет», BL «Внести фото», A ostaje 26812", all(str(g("CV", 50 + i)).startswith("ВС.24") for i in range(7)) and str(g("AE")) == "577" and str(g("AB")) == "1338" and g("G") == "Нет" and g("BL") == "Внести фото" and g("A") == "26812", (g("CV"), g("AE"), g("AB"), g("G"), g("BL"), g("A")))
    ok("CC = « - datum - № п/п» (za ovaj red, ne za tuđi)", str(g("CC", 52)).endswith(" - 26814") and str(g("CC", 52)).startswith(" - "), g("CC", 52))
    def kg(ws, r): ws.cell(r, CI("CJ")).value = 0.224; ws.cell(r, CI("CI")).value = "т"; ws.cell(r + 1, CI("CH")).value = 99
    w2 = paste(tsv, "paste2.xlsx", 2, 60, kg)
    ok("Formula živa: drugi obim «N шт / 0.224 т», izmenjena količina 99 → «99 шт», drugi red lepljenja (60)", w2.cell(60, CI("CK")).value.replace(",", ".") == Q[0] + " шт / 0.224 т" and w2.cell(61, CI("CK")).value == "99 шт", (w2.cell(60, CI("CK")).value, w2.cell(61, CI("CK")).value))
    # ---------- Excel ----------
    with z.expect_download(timeout=60000) as dl: z.click("#xl")
    fn = T + "/file.xlsx"; dl.value.save_as(fn); f0 = openpyxl.load_workbook(fn).active; fv = openpyxl.load_workbook(fn, data_only=True).active; fc = calc(fn).active
    ok("Excel: formule CK/CS u fajlu, sačuvana vrednost odmah čitljiva (Защищенный просмотр) = izračunata", all(str(f0.cell(r, CI(c)).value).startswith("=") and fv.cell(r, CI(c)).value == fc.cell(r, CI(c)).value for r in range(3, 10) for c in ("CK", "CS")) and fv.cell(3, CI("CK")).value == Q[0] + " шт", (fv.cell(3, CI("CK")).value, fc.cell(3, CI("CK")).value, fc.cell(3, CI("CS")).value))
    ok("Excel: datumi su pravi datumi (AC, AF)", fv["AF3"].value == datetime.datetime(2026, 12, 4) and fv["AC3"].value == datetime.datetime(2026, 8, 20), (fv["AF3"].value, fv["AC3"].value))
    wd = lambda c: f0.column_dimensions[c].width
    px = sum((x * 12 if x < 1 else x * 7 + 5) for x in (f0.column_dimensions[openpyxl.utils.get_column_letter(i)].width or 8.43 for i in range(1, 100)))   # Excel: širina < 1 → 12 px po jedinici
    ok("Excel: prazne kolone uske, šifra počinje na ≤ 1800 px (ranije ≈ 4000)", wd("CV") == 40 and wd("BA") < 1 and px <= 1800, px)
    ok("Excel: uputstvo «B3:CV9», «формулы», «Разрешить редактирование»", all(s in f0["A1"].value for s in ("B3:CV9", "«формулы»", "Разрешить редактирование")), f0["A1"].value)
    same = [str(fc.cell(3 + i, CI(c)).value) == str(w.cell(50 + i, CI(c)).value) for i in range(7) for c in ("B", "CG", "CH", "CK", "CS", "CV", "AE")]
    ok("Ukrštanje: dugme i Excel daju iste vrednosti", all(same), same)
    # ---------- № п/п, pomerene kolone ----------
    z.check("#onpp"); z.wait_for_timeout(300); l = clip().split("\r\n")[0].split("\t"); ok("Ukrštanje sa «№ п/п»: kopira se od A (100 kolona), uputstvo «колонку A»", len(l) == 100 and l[0] == "1" and "колонку A" in z.inner_text("#res"), (len(l), l[0])); z.uncheck("#onpp"); z.wait_for_timeout(200)
    wb, ws = journal(2); ws.cell(4, 3).value = "1"; ws.cell(4, 4).value = "Нечто"; ws.cell(4, CI("AG")).value = "1"; wb.save(T + "/sdvig.xlsx")
    z.set_input_files("#vkf", [T + "/sdvig.xlsx"]); z.wait_for_function("!!ZH.ST.vk&&!ZH.ST.busy", timeout=60000); C = z.evaluate("ZH.ST.vk.cols")
    ok("ЖВК sa pomerenim kolonama (+2): CH→CJ, CG→CI, CK→CM, CS→CU, CC→CE, CV→CX po zaglavlju; «Объем по паспорту» se ne meša", [C[k] + 1 for k in ("qty", "unit", "ck", "cs", "cc", "shifr", "store")] == [CI(x) for x in ("CJ", "CI", "CM", "CU", "CE", "CX", "I")], C)
    RV = os.path.join(FX, "..", "fixtures/velesstroy_fixtures/extra/zhvk_kopija.xlsx")
    if os.path.exists(RV):
        z.set_input_files("#vkf", [RV]); z.wait_for_function("ZH.ST.vk&&/kopija/.test(ZH.ST.vk.file)&&!ZH.ST.busy", timeout=240000); C = z.evaluate("ZH.ST.vk.cols")
        ok("Prava ЖВК (kopija): CH, CG, CK, CS, CC, CV, G po zaglavlju", [C[k] + 1 for k in ("qty", "unit", "ck", "cs", "cc", "shifr", "store", "updNo")] == [CI(x) for x in ("CH", "CG", "CK", "CS", "CC", "CV", "G", "AE")], C)
        ok("Prava ЖВК: kopija i dalje 7 redova od B", [len(l.split("\t")) for l in clip().split("\r\n")] == [99] * 7)
    z.screenshot(path=T + "/ekran.png", full_page=True)
    ok("Bez JS grešaka", not errs, errs[:3]); br.close()
print("\nИТОГ 1.9.138: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
