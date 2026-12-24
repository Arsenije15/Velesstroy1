#!/usr/bin/env python3
# VELESSTROY 1.9.125 — «🏷 Наклейки на паллеты»: лист A4, 8 наклеек 105×74 мм (Planet Utility UT101900).
# Krupno № УПД + dobavljač, u QR ceo tekst (УПД, datum, dobavljač, materijali, mesto, komentar) — QR se dekodira (OpenCV).
# Komentar za svaku nalepnicu posebno, «⧉ Ещё одна», «Начать с наклейки №», izbor pozicija u QR, upozorenje za gust QR, štampa (#lblprint, @page A4).
# Ukrštanje: kartica УПД (⬇ Excel radi kao ranije), dodavanje pretragom, kladovщik može, link «Поиск» ne vidi «Наклейки», 27 delova.
import json, os, time, urllib.request, urllib.error, urllib.parse, base64
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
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
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL = user("m125adm", "admin"), user("m125kl", "storekeeper")
ADMID = get("users", 'username = "m125adm"')[0]["id"]
its = [{"name": "Гильза защитная ГЗ-015 М20х1,5", "qty": 2, "unit": "шт"}, {"name": "Манометр ТМ 510Р 0-1,6 МПа", "qty": 1, "unit": "шт"}, {"name": "Терминал КТ-15", "qty": 2, "unit": "шт"}]
U1 = api("POST", "/api/collections/upd_docs/records", {"number": "18" + S, "date": "2026-12-14", "supplier": 'ООО "ТД Энергетические Системы"', "status": "new", "uploaded_by": ADMID, "items": json.dumps(its, ensure_ascii=False)}, SU)
big = [{"name": "Кабель ППГнг(А)-FRHF 5х%d ок(N,PE)-1 барабан %d" % (k, k), "qty": 100 + k, "unit": "м"} for k in range(1, 41)]
U2 = api("POST", "/api/collections/upd_docs/records", {"number": "ЦЗСМ-" + S, "date": "2026-12-11", "supplier": 'ООО "ТД "УНКОМТЕХ"', "status": "new", "uploaded_by": ADMID, "items": json.dumps(big, ensure_ascii=False)}, SU)
ok("Test УПД napravljeni", U1.get("id") and U2.get("id"), (U1, U2))
L = api("POST", "/api/vs/skk/links/create", {"name": "Соня " + S, "mode": "work", "scope": "find"}, ADM)

import cv2, numpy as np
def decode(pg, sel):
    # svg копируем в большой блок 600×600 (как фото телефоном вблизи) — в окне теста наклейка мелкая
    pg.evaluate("s=>{let b=document.getElementById('qrbig');if(!b){b=document.createElement('div');b.id='qrbig';b.style.cssText='position:fixed;left:0;top:0;width:600px;height:600px;z-index:99999;background:#fff';document.body.appendChild(b)}b.innerHTML=document.querySelector(s).outerHTML;b.firstChild.style.cssText='width:600px;height:600px'}", sel)
    png = pg.locator("#qrbig").screenshot()
    im = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE); d = cv2.QRCodeDetector()
    for f in (1, 0.7, 1.5):
        x = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f != 1 else im
        txt = d.detectAndDecode(x)[0]
        if txt: return txt
    return ""

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "m125adm"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.evaluate("()=>localStorage.removeItem('vs_labels_v1')")
    pg.goto(B + "/#/upd/" + U1["id"]); pg.wait_for_selector("#updlbl", timeout=15000)
    ok("Kartica УПД: dugme «🏷 Наклейка»", "Наклейка" in pg.inner_text("#updlbl"))
    with pg.expect_download(timeout=20000) as dl: pg.click("#updxl")
    ok("Ukrštanje: «⬇ Excel» u kartici УПД radi kao ranije", dl.value.suggested_filename.endswith(".xlsx"), dl.value.suggested_filename)
    pg.click("#updlbl"); pg.wait_for_selector("#lblist", timeout=15000); pg.wait_for_timeout(800)
    ok("Otvara «🏷 Наклейки на паллеты» sa tim УПД", "#/labels" in pg.url and ("18" + S) in pg.inner_text("#lblist"), pg.inner_text("#main")[:300])
    pg.fill('[data-f="comment"][data-i="0"]', "Паллет 1 из 2 · Ангар 1/2"); pg.fill('[data-f="place"][data-i="0"]', "Ангар 1/2"); pg.press('[data-f="place"][data-i="0"]', "Tab"); pg.wait_for_timeout(500)
    pg.click('[data-dup="0"]'); pg.wait_for_timeout(500)
    pg.fill('[data-f="comment"][data-i="1"]', "Паллет 2 из 2 · не кантовать"); pg.press('[data-f="comment"][data-i="1"]', "Tab"); pg.wait_for_timeout(500)
    st = pg.evaluate("()=>JSON.parse(localStorage.getItem('vs_labels_v1'))")
    ok("«⧉ Ещё одна» + svaka nalepnica svoj komentar", len(st["cells"]) == 2 and st["cells"][0]["comment"].startswith("Паллет 1") and st["cells"][1]["comment"].startswith("Паллет 2"), st)
    # pretraga — drugi УПД
    pg.fill("#lbq", "ЦЗСМ-" + S); pg.wait_for_selector("[data-add]", timeout=10000); pg.click("[data-add]"); pg.wait_for_timeout(1200)
    st = pg.evaluate("()=>JSON.parse(localStorage.getItem('vs_labels_v1'))")
    ok("Dodavanje УПД pretragom (broj)", len(st["cells"]) == 3 and st["cells"][2]["no"] == "ЦЗСМ-" + S, [c["no"] for c in st["cells"]])
    t = pg.inner_text("#lblist")
    ok("Gust QR (40 pozicija) → upozorenje / od 1.9.133 link, ne zabrana", ("QR плотный" in t or "в QR ссылка" in t) and pg.query_selector("#lbprint") is not None, t[-400:])
    # ostavi samo 3 pozicije na paleti
    pg.evaluate("""()=>{const d=document.querySelectorAll('[data-i="2"] details')[0]||document.querySelectorAll('#lblist details')[2];d.open=true}""")
    pg.click('[data-all="2:0"]'); pg.wait_for_timeout(200)
    for k in range(3): pg.check(f'[data-it="2:{k}"]')
    ok("Lista pozicija ostaje otvorena dok se štiklira", pg.evaluate("()=>document.querySelectorAll('#lblist details')[2].open"))
    pg.wait_for_timeout(600)
    ok("Izbor pozicija za QR (3 od 40) → bez upozorenja", "позиций 3 из 40" in pg.inner_text("#lblist") and "QR плотный" not in pg.inner_text("#lblist"), pg.inner_text("#lblist")[-300:])
    # start pozicija 3
    pg.click('[data-st="3"]'); pg.wait_for_timeout(600)
    ok("«Начать с наклейки №3» — brojevi 3,4,5", all(f"№ {n}" in pg.inner_text("#lblist") for n in (3, 4, 5)), pg.inner_text("#lblist")[:200])
    pg.click("#lbprev"); pg.wait_for_timeout(800)
    cells = pg.evaluate("()=>[...document.querySelectorAll('#lbpv .lbx')].map(x=>({e:x.classList.contains('lbempty'),t:x.innerText,top:x.style.top,left:x.style.left}))")
    ok("Pregled: 8 mesta, prva 2 prazna, pa 3 nalepnice", len(cells) == 8 and cells[0]["e"] and cells[1]["e"] and not cells[2]["e"] and not cells[4]["e"] and cells[5]["e"], cells)
    ok("Raspored 2×4 (105×74 mm): №3 levo 74 mm, №4 desno 74 mm, №5 levo 148 mm", cells[2]["left"] == "0mm" and cells[2]["top"] == "74mm" and cells[3]["left"] == "105mm" and cells[4]["top"] == "148mm", cells[2:5])
    ok("Na nalepnici krupno № УПД + dobavljač + komentar", ("18" + S) in cells[2]["t"] and "Энергетические" in cells[2]["t"] and "Паллет 1 из 2" in cells[2]["t"] and "не кантовать" in cells[3]["t"], cells[2]["t"])
    # QR dekodiranje (uvećan pregled)
    pg.evaluate("()=>{const w=document.querySelector('#lbpv>div');w.style.transform='none'}"); pg.wait_for_timeout(400)
    q1 = decode(pg, "#lbpv .lbx:nth-child(3) .lbq svg")
    ok("QR se čita kamerom: УПД, datum, dobavljač, sve pozicije, mesto, komentar", ("УПД № 18" + S) in q1 and "14.12.2026" in q1 and "Энергетические" in q1 and "Манометр" in q1 and "Терминал" in q1 and "Место: Ангар 1/2" in q1 and "Паллет 1 из 2" in q1, q1)
    q2 = decode(pg, "#lbpv .lbx:nth-child(4) .lbq svg")
    ok("QR druge nalepnice ima svoj komentar", "не кантовать" in q2 and "Паллет 1" not in q2, q2)
    q3 = decode(pg, "#lbpv .lbx:nth-child(5) .lbq svg")
    ok("QR trećeg (izabrane 3 pozicije)", "барабан 3" in q3 and "барабан 4" not in q3 and "ЦЗСМ-" + S in q3, q3[:200])
    pg.evaluate("()=>document.getElementById('qrbig').remove()")
    # štampa
    pg.evaluate("()=>{window.__pr=0;window.print=()=>{window.__pr++};window.confirm=()=>false}")
    pg.click("#lbprint"); pg.wait_for_timeout(600)
    pr = pg.evaluate("()=>({n:window.__pr,sh:document.querySelectorAll('#lblprint .lbsheet').length,lb:document.querySelectorAll('#lblprint .lbx:not(.lbempty)').length,css:((document.getElementById('lblcss')||{}).textContent||'')+((document.getElementById('lblpage')||{}).textContent||''),cls:document.body.classList.contains('lblpr')})")
    ok("«🖨 Печать»: 1 list, @page A4 bez polja, print pozvan", pr["n"] == 1 and pr["sh"] == 1 and "size:A4;margin:0" in pr["css"] and "105mm" in pr["css"] and pr["cls"], {k: v for k, v in pr.items() if k != "css"})
    pg.emulate_media(media="print"); vis = pg.evaluate("()=>[getComputedStyle(document.getElementById('lblprint')).display,getComputedStyle(document.querySelector('#app')).display]"); pg.emulate_media(media="screen")
    ok("Pri štampi se vide samo nalepnice (ostatak aplikacije sakriven)", vis[0] == "block" and vis[1] == "none", vis)
    pg.evaluate("()=>window.dispatchEvent(new Event('afterprint'))"); pg.wait_for_timeout(200)
    aft = pg.evaluate("()=>({c:document.body.classList.contains('lblpr'),p:!!document.getElementById('lblpage')})")
    ok("Posle štampe pravila za nalepnice se gase", not aft["c"] and not aft["p"], aft)
    # ukrštanje (greška 1.9.125): posle «Наклейки» štampa drugih stranica NIJE prazna
    pg.goto(B + "/#/upd/" + U1["id"]); pg.wait_for_selector("#updlbl", timeout=15000)
    pg.emulate_media(media="print"); vis2 = pg.evaluate("()=>[getComputedStyle(document.querySelector('#app')).display,document.querySelector('#main').innerText.length]"); pg.emulate_media(media="screen")
    ok("Ukrštanje: posle «Наклейки» štampa kartice УПД / zajavke nije prazna", vis2[0] != "none" and vis2[1] > 50, vis2)
    pg.goto(B + "/#/labels"); pg.wait_for_selector("#lblist", timeout=15000); pg.evaluate("()=>{window.print=()=>{window.__pr++};window.confirm=()=>false}")
    # 9 nalepnica → 2 lista
    pg.click('[data-st="1"]'); pg.wait_for_timeout(300)
    for _ in range(6): pg.click('[data-dup="0"]'); pg.wait_for_timeout(250)
    pg.click("#lbprint"); pg.wait_for_timeout(500)
    ok("9 nalepnica → 2 lista A4", pg.evaluate("()=>document.querySelectorAll('#lblprint .lbsheet').length") == 2)
    pg.reload(); pg.wait_for_selector("#lblist", timeout=15000); pg.wait_for_timeout(600)
    ok("Lista ostaje posle osvežavanja (u ovom pregledaču)", pg.inner_text("#lblist").count("УПД №") == 9)
    ok("Bez JS grešaka", not errs, errs[:3])
    # kladovщik
    pg2 = br.new_context(viewport={"width": 420, "height": 900}).new_page()
    pg2.goto(B + "/"); pg2.wait_for_selector("#li", timeout=15000); pg2.fill("#li", "m125kl"); pg2.fill("#lp", "Passw0rd1234"); pg2.click("#lb"); pg2.wait_for_timeout(2500)
    pg2.goto(B + "/#/upd/" + U1["id"]); pg2.wait_for_selector("#updlbl", timeout=15000); pg2.click("#updlbl"); pg2.wait_for_selector("#lblist", timeout=15000)
    ok("Kladovщik (telefon): pravi nalepnicu", ("18" + S) in pg2.inner_text("#lblist"))
    # link «Поиск»
    pg3 = br.new_context().new_page(); e3 = []; pg3.on("pageerror", lambda e: e3.append(str(e)))
    pg3.goto(B + "/?k=" + L["token"]); pg3.wait_for_timeout(3000)
    pg3.goto(B + "/#/labels"); pg3.wait_for_timeout(3000)
    ok("Ukrštanje: link «Поиск» ne otvara «Наклейки»", "#/labels" not in pg3.url or pg3.query_selector("#lblist") is None, pg3.url)
    br.close()
R = os.environ.get("R", "/home/claude/vs_snap")
mods = sorted(f[:-3] for f in os.listdir(R + "/pb_public/m") if f.endswith(".js"))
ok("Delovi u pb_public/m (+ labels; 1.9.128: + fgx)", len(mods) >= 27 and "labels" in mods, mods)
html = open(R + "/pb_public/index.html", encoding="utf-8").read()
ok("index.html i dalje manji od 1,2 MB", len(html.encode()) < 1200000, len(html.encode()))
g = open(R + "/pb_hooks/ai_guide.md", encoding="utf-8").read()
ok("Priručnik pomoćnika: «Наклейки»", "Наклейки на паллеты" in g)
print("\nИТОГ 1.9.125: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
