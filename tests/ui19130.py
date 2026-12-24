#!/usr/bin/env python3
# VELESSTROY 1.9.130 — «🧾 УПД → ЖВК» (Kristina): спецификация в PDF (spec_pdf.py) и УПД PDF с «Итого по листу» (ocr_upd.py).
# Фикстуры (pbtest): kr_upd_016_33549.pdf (Электротехнологии, 3 стр., «Итого по листу»), kr_upd_577.pdf (КОРПОРАЦИЯ ТЕХНОЛОГИЙ, спец. 1338),
# kr_spec_2915.pdf (28 поз.), kr_spec_1338.pdf (12 стр., 165 поз.). Ukrštanje: спецификация в зоне «УПД», Excel ЖВК, приёмка (ocr_upd) без изменений.
import os, json, time, urllib.request, urllib.error, urllib.parse, subprocess
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); R_ = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
if not api("GET", "/api/collections/users/records?filter=" + urllib.parse.quote('username="k130"'), None, SU).get("items"):
    api("POST", "/api/collections/users/records", {"username": "k130", "email": "k130@m.local", "name": "K130", "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
TK = api("POST", "/api/collections/users/auth-with-password", {"identity": "k130", "password": "Passw0rd1234"})["token"]
P = lambda n: os.path.join(FX, n)
# 1) сервер: читатели
def py(script, f):
    return json.loads(subprocess.run(["python3", os.path.join(R_, "pb_hooks", script), f], capture_output=True, timeout=600).stdout or "{}")
u = py("ocr_upd.py", P("kr_upd_016_33549.pdf"))
ok("УПД 016/33549: 7 pozicija, «Итого по листу» nije pozicija, zbir = «Всего к оплате»", len(u.get("items", [])) == 7 and u["check"]["sum_ok"] is True and u["check"]["total_sum"] == 146576.36, u.get("check"))
u2 = py("ocr_upd.py", P("kr_upd_577.pdf"))
ok("Ukrštanje: УПД 577 čita se kao ranije (7 poz., zbir ok)", len(u2.get("items", [])) == 7 and u2["check"]["sum_ok"] is True, u2.get("check"))
s1 = py("spec_pdf.py", P("kr_spec_2915.pdf"))
ok("Specifikacija 2915 (PDF): 28 redova, sve sa jed. i količinom", s1.get("no") == "2915" and s1.get("date") == "2026-11-09" and len(s1.get("rows", [])) == 28 and all(r["unit"] and r["qty"] is not None for r in s1["rows"]), (s1.get("no"), len(s1.get("rows", []))))
ok("2915 red 1: šifra ВС.24.П0-Э1.1-РД-ПС-СС1, 8 шт", s1["rows"][0]["shifr"] == "ВС.24.П0-Э1.1-РД-ПС-СС1" and s1["rows"][0]["qty"] == 8 and s1["rows"][0]["unit"] == "шт", s1["rows"][0])
ok("2915 red 11: упак 1 (druga strana pomerena)", s1["rows"][10]["unit"] == "упак" and s1["rows"][10]["qty"] == 1, s1["rows"][10])
s2 = py("spec_pdf.py", P("kr_spec_1338.pdf"))
ok("Specifikacija 1338 (12 str.): 165 redova, šifre ВС.24…", s2.get("no") == "1338" and len(s2.get("rows", [])) == 165 and all(r["shifr"].startswith("ВС.24") for r in s2["rows"]), (s2.get("no"), len(s2.get("rows", []))))
# 2) страница
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 1000}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/zhvk.html"); pg.wait_for_selector("#updz"); pg.evaluate("t=>{localStorage.setItem('vs_auth', JSON.stringify({t:t}));localStorage.removeItem('vs_zhvk_opt')}", TK); pg.reload(); pg.wait_for_selector("#updz")
    pg.set_input_files("#updf", [P("kr_upd_016_33549.pdf"), P("kr_upd_577.pdf"), P("kr_spec_1338.pdf")])
    pg.wait_for_function("ZH.ST.docs.length===2&&ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=180000); pg.wait_for_timeout(500)
    D = pg.evaluate("ZH.ST.docs.map(d=>({no:d.no,n:d.items.length,w:d.warn,spec:d.specNo}))")
    ok("Zona «УПД»: 2 УПД pročitana, 016/33549 bez upozorenja o zbiru", len(D) == 2 and any(d["no"] == "016/33549" and d["n"] == 7 and not d["w"] for d in D), D)
    ok("Specifikacija PDF ubačena u zonu «УПД» → sama prešla u «2 · Спецификация» (sa porukom)", pg.evaluate("ZH.ST.specs[0].no") == "1338" and "это спецификация" in pg.inner_text("#st"), pg.inner_text("#st")[:300])
    pg.set_input_files("#specf", [P("kr_spec_2915.pdf")]); pg.wait_for_function("ZH.ST.specs.length===2&&!ZH.ST.busy", timeout=120000); pg.wait_for_timeout(800)
    ok("Zona «2 · Спецификация» prima PDF (2915, 28 poz.)", pg.evaluate("ZH.ST.specs.map(s=>s.no+':'+s.rows.length)") == ["1338:165", "2915:28"], pg.evaluate("ZH.ST.specs.map(s=>s.no+':'+s.rows.length)"))
    R = pg.evaluate("ZH.ST.rows.map(x=>({u:x.d.no,n:x.it.name,st:x.st,sh:x.shifr}))")
    r577 = [r for r in R if r["u"] == "577"]
    ok("УПД 577 ↔ spec. 1338: svih 7 nađeno u specifikaciji (ok ili izbor), nijedan crven", len(r577) == 7 and all(r["st"] in ("ok", "pick") for r in r577) and sum(1 for r in r577 if r["st"] == "ok") >= 4, r577)
    r016 = [r for r in R if r["u"] == "016/33549"]
    ok("УПД 016/33549 ↔ spec. 2915: bar 4 od 7 sa šifrom", sum(1 for r in r016 if r["sh"].startswith("ВС.24")) >= 4, r016)
    with pg.expect_download(timeout=60000) as dl: pg.click("#xl")
    ok("Ukrštanje: Excel za ЖВК se pravi", dl.value.suggested_filename.endswith(".xlsx"), dl.value.suggested_filename)
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()
print("\nИТОГ 1.9.130: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
