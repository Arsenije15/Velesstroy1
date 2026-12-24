#!/usr/bin/env python3
# VELESSTROY 1.9.133 — (1) «🏷 Наклейки»: «Сколько наклеек» (копии) и плотный QR → ссылка /l.html?k=… (без входа, выключается);
# (2) «📥 Вечерний отчёт»: «📂 Файл» (.txt / Excel); (3) ссылка прямо на «🧾 УПД → ЖВК» (/?k=…#/zhvk);
# (4) ЖВК .xls 30 000 строк открывается быстро (SheetJS dense). Ukrštanje: štampa nalepnica, «Поиск» link, ЖВК dup.
import json, os, time, urllib.request, urllib.error, urllib.parse, tempfile, shutil
import openpyxl
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]; FX = os.environ.get("FX", "/home/claude/pbtest"); T = tempfile.mkdtemp()
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_msg": j.get("message", ""), "_body": t}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    time.sleep(1); return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM = user("m133adm", "admin"); ADMID = get("users", 'username = "m133adm"')[0]["id"]
big = [{"name": "Кабель ППГнг(А)-FRHF 5х%d ок(N,PE)-1 барабан %d" % (k, k), "qty": 100 + k, "unit": "м"} for k in range(1, 41)]
U = api("POST", "/api/collections/upd_docs/records", {"number": "Л-" + S, "date": "2026-12-11", "supplier": 'ООО "ТД "УНКОМТЕХ"', "status": "new", "uploaded_by": ADMID, "items": json.dumps(big, ensure_ascii=False)}, SU)
ok("Test УПД (40 pozicija)", U.get("id"), U)
ok("Ruta linka bez prijave odbija loš token", api("GET", "/api/vs/pub/label/kratak").get("_err") == 404 and api("POST", "/api/vs/labels/link", {"text": "x"}).get("_err") == 401)
import cv2, numpy as np
def decode(pg, sel):
    pg.evaluate("s=>{let b=document.getElementById('qrbig');if(!b){b=document.createElement('div');b.id='qrbig';b.style.cssText='position:fixed;left:0;top:0;width:600px;height:600px;z-index:99999;background:#fff';document.body.appendChild(b)}b.innerHTML=document.querySelector(s).outerHTML;b.firstChild.style.cssText='width:600px;height:600px'}", sel)
    im = cv2.imdecode(np.frombuffer(pg.locator("#qrbig").screenshot(), np.uint8), cv2.IMREAD_GRAYSCALE); d = cv2.QRCodeDetector()
    for f in (1, 0.7, 1.5):
        txt = d.detectAndDecode(cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f != 1 else im)[0]
        if txt: return txt
    pg.evaluate("()=>{const b=document.getElementById('qrbig');if(b)b.remove()}")
    return ""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "m133adm"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.evaluate("()=>localStorage.removeItem('vs_labels_v1')")
    # ---------- 1. наклейки ----------
    pg.goto(B + "/#/upd/" + U["id"]); pg.wait_for_selector("#updlbl", timeout=15000); pg.click("#updlbl"); pg.wait_for_selector("#lblist", timeout=15000)
    pg.wait_for_function("()=>{try{return JSON.parse(localStorage.getItem('vs_labels_v1')).cells[0].link}catch(e){return false}}", timeout=20000); pg.wait_for_timeout(600)
    st = pg.evaluate("()=>JSON.parse(localStorage.getItem('vs_labels_v1'))"); tok = st["cells"][0]["link"]
    ok("Gust QR (40 poz.) → sama napravljena veza (token 20 znakova), na kartici «в QR ссылка» + «открыть» + «Выключить ссылку»", len(tok) == 20 and "в QR ссылка" in pg.inner_text("#lblist") and "Выключить ссылку" in pg.inner_text("#lblist"), pg.inner_text("#lblist")[:500])
    pg.click("#lbprev"); pg.wait_for_timeout(800)
    url = decode(pg, "#lbpv .lbx:not(.lbempty) .lbq svg")
    ok("QR na nalepnici = link /l.html?k=<token> (kratak, lako se čita)", url.endswith("/l.html?k=" + tok), url)
    ok("Na nalepnici mala oznaka «QR → ссылка»", "QR → ссылка" in pg.inner_text("#lbpv"), pg.inner_text("#lbpv")[:300])
    pv = br.new_context().new_page(); pv.goto(B + "/l.html?k=" + tok); pv.wait_for_selector("ol li", timeout=15000)
    t = pv.inner_text("body")
    ok("/l.html bez prijave: УПД №, dobavljač, Материалы (40), барабан 40 — 140 м", ("УПД № Л-" + S) in t and "УНКОМТЕХ" in t and "Материалы (40)" in t and "барабан 40" in t and "140 м" in t, t[:400])
    pg.fill('[data-f="comment"][data-i="0"]', "Паллет 1 · Ангар 3"); pg.press('[data-f="comment"][data-i="0"]', "Tab"); pg.wait_for_timeout(400)
    pg.fill('[data-cp="0"]', "3"); pg.press('[data-cp="0"]', "Tab"); pg.wait_for_timeout(800)
    ok("«Сколько наклеек» = 3 → kartica «№ 1–3», ukupno 3", "№ 1–3" in pg.inner_text("#lblist") and "Наклеек: 3" in pg.inner_text("#main"), pg.inner_text("#main")[:400])
    pg.evaluate("()=>{window.__pr=0;window.print=()=>{window.__pr++}}")
    pg.click("#lbprint"); pg.wait_for_function("()=>window.__pr>0", timeout=20000); pg.wait_for_timeout(300)
    n = pg.evaluate("()=>document.querySelectorAll('#lblprint .lbx:not(.lbempty) .lbq').length")
    ok("Štampa: 3 iste nalepnice na listu", n == 3, n)
    pg.evaluate("()=>{try{window.dispatchEvent(new Event('afterprint'))}catch(e){}}")
    j = api("GET", "/api/vs/pub/label/" + tok)
    ok("Pre štampe tekst veze osvežen (novi komentar «Паллет 1 · Ангар 3») — isti token, isti QR", "Паллет 1 · Ангар 3" in j.get("text", "") and pg.evaluate("()=>JSON.parse(localStorage.getItem('vs_labels_v1')).cells[0].link") == tok, j)
    pg.goto(B + "/#/labels"); pg.wait_for_selector("[data-off='0']", timeout=15000); pg.click("[data-off='0']"); pg.wait_for_timeout(1200)
    pv.reload(); pv.wait_for_timeout(1500)
    ok("«Выключить ссылку» → /l.html «Ссылка выключена на складе»", "выключена" in pv.inner_text("body"), pv.inner_text("body")[:200])
    pg.click("[data-off='0']"); pg.wait_for_timeout(1200); pv.reload(); pv.wait_for_selector("ol li", timeout=15000)
    ok("«Включить ссылку» → opet radi", "Материалы (40)" in pv.inner_text("body"))
    ok("Natpis mreže: «С какого места на листе начать (уже сорванные — серые)»", "С какого места на листе начать" in pg.inner_text("#main") and "серые" in pg.inner_text("#main"))
    lg = get("activity_log", "action='label_link'")
    ok("«История»: «Ссылка наклейки выключена / включена»", any("выключена" in x["summary"] for x in lg) and any("включена" in x["summary"] for x in lg), [x["summary"] for x in lg[-2:]])
    # ---------- 2. вечерний отчёт: «📂 Файл» ----------
    pg.goto(B + "/#/foreign"); pg.wait_for_selector("#erf", state="attached", timeout=20000)
    tx = os.path.join(T, "отчёт.txt"); open(tx, "w", encoding="utf-8").write("7401\t1\tРастворитель Р-4\t20\tл\tПЛ 8\tТрофимов\n7402\t2\tЭмаль ПФ-115\t5\tкг\tАнгар\tСидоров\n")
    pg.set_input_files("#erf", tx); pg.wait_for_timeout(1500)
    ok("Вечерний отчёт «📂 Файл» .txt → tekst u polju + «строк 2» + pregled", "7401\t1\tРастворитель" in pg.input_value("#ert") and "строк 2" in pg.inner_text("#erfs"), (pg.input_value("#ert")[:120], pg.inner_text("#erfs")))
    pg.fill("#ert", "")
    wb = openpyxl.Workbook(); ws = wb.active; ws.append(["№ заявки", "поз.", "материал", "выдано", "ед.", "откуда", "кто выдал"]); ws.append([7501, 1, "Грунт ГФ-021", 12, "кг", "Ангар 1", "Петров"]); ws.append([7502, 3, "Анкер М10", 40, "шт", "ПЛ 2", "Петров"])
    xx = os.path.join(T, "отчёт.xlsx"); wb.save(xx)
    pg.set_input_files("#erf", xx); pg.wait_for_function("()=>/строк/.test(document.getElementById('erfs').textContent)", timeout=20000)
    v = pg.input_value("#ert")
    ok("Вечерний отчёт «📂 Файл» Excel → redovi kroz Tab (7501…Грунт ГФ-021…12)", "7501\t1\tГрунт ГФ-021\t12" in v and "7502\t3\tАнкер М10\t40" in v, v[:300])
    pg.wait_for_timeout(1500)
    ok("Ukrštanje: posle fajla pregled odmah radi (#erp nije prazan)", pg.inner_text("#erp").strip() != "", pg.inner_text("#erp")[:200])
    # ---------- 3. ссылка прямо на «УПД → ЖВК» ----------
    L = api("POST", "/api/vs/skk/links/create", {"name": "Кристина " + S, "mode": "work", "scope": "skk"}, ADM)
    ok("Link СКК napravljen", L.get("token"), L)
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500)
    k2 = br.new_context(viewport={"width": 1300, "height": 900}); z = k2.new_page(); z.goto(B + "/?k=" + L["token"] + "#/zhvk"); z.wait_for_url("**/zhvk.html", timeout=20000); z.wait_for_selector("#updz")
    ok("/?k=…#/zhvk → odmah «🧾 УПД → ЖВК», bez lozinke", z.url.endswith("/zhvk.html"))
    z.set_input_files("#specf", [os.path.join(FX, "kr_spec_2915.pdf")]); z.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=120000)
    ok("Ukrštanje: preko tog linka PDF se čita (prijava važi)", z.evaluate("ZH.ST.specs[0].rows.length") == 28, z.inner_text("#st")[:200])
    # ---------- 4. ЖВК .xls 30 000 строк ----------
    bigx = os.path.join(FX, "zhvk_big30k.xls")
    if os.path.exists(bigx):
        t0 = time.time(); z.set_input_files("#vkf", [bigx]); z.wait_for_function("ZH.ST.vk&&!ZH.ST.busy", timeout=180000); dt = time.time() - t0
        ok("ЖВК .xls 30 000 redova: otvoren za < 20 s (bez «Сохранить как»)", dt < 20 and "строк 30000" in z.inner_text("#vkn"), (round(dt, 1), z.inner_text("#vkn")))
    else: ok("ЖВК .xls 30 000 — fikstura zhvk_big30k.xls postoji", False, bigx)
    # links modal: dugme «Прямо на «УПД → ЖВК»»
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500)
    html = pg.evaluate("()=>fetch('/').then(r=>r.text())")
    ok("U «🔗 Ссылка» dugme «📋 Прямо на «🧾 УПД → ЖВК»» za СКК/Склад", "Прямо на «🧾 УПД → ЖВК»" in html and "#/zhvk" in html)
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()
shutil.rmtree(T, ignore_errors=True)
print("\nИТОГ 1.9.133: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
