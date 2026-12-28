#!/usr/bin/env python3
# VELESSTROY 1.9.132 — «🧾 УПД → ЖВК»: (1) товар, который в спецификации стоит несколькими строками с разными шифрами,
# получает все шифры в одну ячейку через запятую (как в ЖВК) + список строк спецификации с поз./шифром/кол-вом;
# (2) старый .xls (УПД, спецификация, ЖВК) читается сам, без «Сохранить как». SheetJS грузится только для .xls.
# Фикстуры (pbtest): kr_upd_577.pdf + kr_spec_1338.pdf (HL 21 Капельная воронка — 5 строк, 4 шифра), kr_upd_590.xls/.xlsx, kr_upd_138.xls/.xlsx,
# kr_spec_2915_excel.xls (Excel «как в PDF» из 1.9.131, пересохранён в .xls).
import os, json, time, tempfile, urllib.request, urllib.error, urllib.parse, subprocess, shutil
import openpyxl
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); T = tempfile.mkdtemp()
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
if not api("GET", "/api/collections/users/records?filter=" + urllib.parse.quote('username="k132"'), None, SU).get("items"):
    api("POST", "/api/collections/users/records", {"username": "k132", "email": "k132@m.local", "name": "K132", "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
time.sleep(2); TK = api("POST", "/api/collections/users/auth-with-password", {"identity": "k132", "password": "Passw0rd1234"})["token"]
P = lambda n: os.path.join(FX, n)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); cx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True, permissions=["clipboard-read", "clipboard-write"]); pg = cx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    js = []; pg.on("request", lambda r: js.append(r.url) if "xlsx.full.min.js" in r.url else None)
    def fresh():
        pg.goto(B + "/zhvk.html"); pg.wait_for_selector("#updz"); pg.evaluate("t=>{localStorage.setItem('vs_auth', JSON.stringify({t:t}));localStorage.removeItem('vs_zhvk_opt')}", TK); pg.reload(); pg.wait_for_selector("#updz")
    fresh()
    # ---------- 1. несколько шифров ----------
    pg.set_input_files("#specf", [P("kr_spec_1338.pdf")]); pg.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=180000)
    pg.set_input_files("#updf", [P("kr_upd_577.pdf")]); pg.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=180000); pg.wait_for_timeout(500)
    R = pg.evaluate("ZH.ST.rows.map(x=>({n:x.it.name,st:x.st,pk:x.pick,sh:x.shifr,o:x.opts.map(o=>o.shifr),chk:x.chk.slice()}))")
    v = next((r for r in R if "Капельная воронка" in r["n"]), {}); i = next(k for k, r in enumerate(R) if "Капельная воронка" in r["n"])
    A = ["ВС.24.П0-Э1.3-РД-А1-ВК", "ВС.24.П0-Э1.3-РД-А2-ВК", "ВС.24.П0-Э1.3-РД-А3-ВК", "ВС.24.П0-Э1.3-РД-КПП1-ВК"]
    ok("HL 21 Капельная воронка: «точно», 4 šifre redom kao u spec. (А2 jednom), 1.9.136: sve štiklirane same, šifra kroz zarez, nije žuto", v.get("st") == "ok" and v.get("o") == A and v.get("chk") == A and v.get("sh") == ", ".join(A) and not pg.evaluate(f"ZH.isY(ZH.ST.rows[{i}])"), v)
    t = pg.inner_text("#res")
    ok("Ispod reda štikliranje: «Шифры вписаны все» + А1 · 173 шт (поз. 79) + А2 · 160 шт (поз. 91, 93)", "Шифры вписаны все" in t and "173 шт (поз. 79)" in t and "160 шт (поз. 91, 93)" in t, t[:900])
    pg.uncheck(f"[data-ck='{i}:0']"); pg.uncheck(f"[data-ck='{i}:3']"); pg.wait_for_timeout(300)
    ok("Skinute А1 i КПП1 → u ćeliji «А2, А3» redom kao u spec.", pg.evaluate(f"ZH.ST.rows[{i}].shifr") == A[1] + ", " + A[2] and not pg.evaluate(f"ZH.isY(ZH.ST.rows[{i}])"))
    pg.uncheck(f"[data-ck='{i}:2']"); pg.wait_for_timeout(300)
    ok("Skidanje štikle → samo А2", pg.evaluate(f"ZH.ST.rows[{i}].shifr") == A[1])
    pg.check(f"[data-ck='{i}:2']"); pg.wait_for_timeout(300)
    pg.click("#cp"); pg.wait_for_timeout(300); c2 = [l.split("\t")[-1] for l in pg.evaluate("navigator.clipboard.readText()").split("\r\n")]
    ok("Ukrštanje: «📋 Скопировать всё» — red voronke tačno А2, А3", (A[1] + ", " + A[2]) in c2, c2)
    with pg.expect_download(timeout=60000) as dl: pg.click("#xl")
    fn = os.path.join(T, "zh.xlsx"); dl.value.save_as(fn); ws = openpyxl.load_workbook(fn).worksheets[0]
    ok("Ukrštanje: Excel za ЖВК — ćelija CV tačno «А2, А3»", any(c.value == A[1] + ", " + A[2] for row in ws.iter_rows() for c in row))
    ok("Ostali redovi sa više šifri: sve šifre upisane same", all(r["sh"] == ", ".join(r["o"]) for k, r in enumerate(R) if len(r["o"]) > 1 and k != i), R)
    fresh()
    pg.set_input_files("#specf", [P("kr_spec_2915.pdf")]); pg.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=180000)
    pg.set_input_files("#updf", [P("kr_upd_016_33549.pdf")]); pg.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=180000); pg.wait_for_timeout(500)
    R2 = pg.evaluate("ZH.ST.rows.map(x=>({n:x.it.name,pk:x.pick,sh:x.shifr,m:x.opts.length>1?x.opts.length:0}))")
    ok("Ukrštanje: УПД 016/33549 ↔ 2915 — redovi sa jednom šifrom kao ranije, bar 4 šifre", sum(1 for r in R2 if r["sh"].startswith("ВС.24")) + sum(1 for r in R2 if r["m"]) >= 4 and all("," not in r["sh"] for r in R2 if not r["m"]), R2)
    ok("SheetJS se NE učitava kad nema .xls", not js, js)
    # ---------- 2. .xls ----------
    fresh()
    pg.set_input_files("#updf", [P("kr_upd_138.xlsx")]); pg.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=60000)
    A = pg.evaluate("ZH.ST.docs.map(d=>({no:d.no,n:d.items.length,f:d.items.map(i=>i.name+'|'+i.qty)}))")
    fresh()
    pg.set_input_files("#updf", [P("kr_upd_138.xls"), P("kr_upd_590.xls")]); pg.wait_for_function("ZH.ST.docs.length===2&&!ZH.ST.busy", timeout=120000)
    X = pg.evaluate("ZH.ST.docs.map(d=>({no:d.no,n:d.items.length,f:d.items.map(i=>i.name+'|'+i.qty)}))")
    ok("УПД .xls čita se sam (bez «Сохранить как»), isto kao .xlsx", X[0] == A[0] and X[0]["n"] == 16 and X[1]["no"] == "590" and "Сохранить как" not in pg.inner_text("#st"), (A, X, pg.inner_text("#st")[:300]))
    ok("SheetJS učitan jednom, sa našeg servera (/lib/xlsx.full.min.js)", len(js) == 1 and js[0].startswith(B), js)
    no590 = X[0]["no"]; nm = pg.evaluate("ZH.ST.docs[0].items[0].name")
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Отчет"; ws["AB2"] = "Спецификация"; ws["AD2"] = "Поступление "
    for c, val in {"A": "№ п/п\n", "B": "Проект", "M": "шифр объекта", "P": "колво", "Q": "ед изм", "AB": "Номер", "AC": "дата", "AD": "Закачик/ Подрядчик", "AE": "№ М-15", "AF": "дата М-15", "CV": "Рабочая документация"}.items(): ws[c + "3"] = val
    ws["A4"] = 77; ws["B4"] = nm; ws["AE4"] = no590
    vx = os.path.join(T, "ЖВК.xlsx"); wb.save(vx); subprocess.run(["soffice", "--headless", "--convert-to", "xls", "--outdir", T, vx], capture_output=True, timeout=180)
    pg.set_input_files("#vkf", [os.path.join(T, "ЖВК.xls")]); pg.wait_for_function("ZH.ST.vk&&!ZH.ST.busy", timeout=60000); pg.wait_for_timeout(500)
    ok("ЖВК .xls: čita se, već upisan red УПД 138 prepoznat («уже в ЖВК»)", pg.evaluate("ZH.ST.rows.filter(x=>x.dup).length") == 1, (no590, nm, pg.inner_text("#st")[:300]))
    pg.set_input_files("#specf", [P("kr_spec_2915_excel.xls")]); pg.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=60000)
    sp = pg.evaluate("ZH.ST.specs[0]")
    ok("Specifikacija .xls (Excel «как в PDF» sačuvan kao .xls): 28 redova, šifra reda 1", len(sp["rows"]) == 28 and sp["rows"][0]["shifr"] == "ВС.24.П0-Э1.1-РД-ПС-СС1", (len(sp["rows"]), sp["rows"][0] if sp["rows"] else None, pg.inner_text("#st")[:300]))
    bad = os.path.join(T, "плохой.xls"); open(bad, "wb").write(b"\xd0\xcf\x11\xe0" + b"0" * 600)
    pg.set_input_files("#specf", [bad]); pg.wait_for_timeout(1500)
    ok("Pokvaren .xls → jasna poruka, stranica radi dalje", ("не прочитался" in pg.inner_text("#st") or "не нашёл таблицу" in pg.inner_text("#st")) and pg.evaluate("ZH.ST.specs.length") == 1, pg.inner_text("#st")[:300])
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()
shutil.rmtree(T, ignore_errors=True)
print("\nИТОГ 1.9.132: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
