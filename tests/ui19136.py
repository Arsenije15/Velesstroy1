#!/usr/bin/env python3
# VELESSTROY 1.9.136 — (1) «🏷 Сверь этикетку»: похожие из МПЗ / оперативки и чем отличаются, ответ сохраняется, без блокады;
# (2) «🧠 Мои грабли»: памятка один раз → подсказка в каждой заявке с этим материалом, только своя, правится в программе;
# (3) «🧾 УПД → ЖВК»: всё подставляется само (шифры все, похожий материал взят) — ничего не нажимая: Excel → вставить.
import json, os, time, urllib.request, urllib.error, urllib.parse
import openpyxl
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:900]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(n, role="storekeeper", **k):
    api("POST", "/api/collections/users/records", {"username": n, "email": n + "@m.local", "name": n, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234", **k}, SU)
def login(n):
    for _ in range(8):
        t = api("POST", "/api/collections/users/auth-with-password", {"identity": n, "password": "Passw0rd1234"}).get("token")
        if t: return t
        time.sleep(3)
U, V, W = "e136" + S, "f136" + S, "g136" + S
user(U, "admin"); user(V); user(W, "viewer"); time.sleep(1); TK, TV, TW = login(U), login(V), login(W); UID = get("users", f'username="{U}"')[0]["id"]
made = []
def mk(col, d): r = api("POST", f"/api/collections/{col}/records", d, SU); made.append((col, r.get("id"))); return r
def mpz(n, qn): return mk("mpz_stock", {"import_id": "t136", "name": n, "unit": "м2", "qty_end": qn, "warehouse": "Основной", "search_lc": n.lower()})
def oper(n, sup, dl=5): return mk("oper_rows", {"source": "t136", "name_supp": n, "supplier": sup, "qty_delivered": dl, "search_lc": (n + " " + sup).lower()})
mpz("Геотекстиль Typar 500 г/м2", 300); mpz("Геотекстиль Technonicol 500 г/м²", 900); mpz("Геотекстиль ТехноНИКОЛЬ 300 г/м2", 50); mpz("Геотекстиль Пустой 500", 0)
mpz("Швеллерок стальной 57х4", 10); mpz("Швеллерок стальной 219х8", 10); mpz("Уникалит ремонтный Супер 25", 7)
oper("Геотекстиль Дорнит 500", "ООО Дорнит"); oper("Геотекстиль Непривезённый 500", "ООО Нет", 0); oper("Паронитик ПОН-Б 2", "ООО Альфа"); oper("Паронитик ПОН-Б 2", "ООО Бета")
no = "94" + S
r = mk("requests", {"number": no, "number_norm": no, "status": "open", "object": "Корпус 1", "recipient": "Монтаж", "created_by": UID, "handed_at": "2026-12-26 08:00:00.000Z"})
IT = {}
for i, (k, m) in enumerate((("geo", "Геотекстиль ТЕХНОНИКОЛЬ 500 г/м2"), ("shv", "Швеллерок стальной 57х3,5"), ("par", "Паронитик ПОН-Б 2"), ("uni", "Уникалит ремонтный"), ("one", "Редкостник особый 77"))):
    IT[k] = api("POST", "/api/collections/request_items/records", {"request": r["id"], "material": m, "qty_ordered": 10, "qty_issued": 0, "unit": "м2", "sort": i}, SU)["id"]
D = api("GET", "/api/vs/label?request=" + r["id"], None, TK).get("items", {}); g = D.get(IT["geo"], {}); nm = [s["name"] for s in g.get("sim", [])]
ok("Геотекстиль ТЕХНОНИКОЛЬ 500: Typar 500 iz МПЗ je «похожий», razlika = typar ↔ технониколь", any(s["name"].startswith("Геотекстиль Typar") and s["b"] == ["typar"] and s["a"] == ["технониколь"] and s["q"] == 300 for s in g.get("sim", [])), g)
ok("«Technonicol» = «ТЕХНОНИКОЛЬ» — isti materijal, nije lažna uzbuna", not any("Technonicol" in n for n in nm), nm)
ok("Druga gustina (300) se pokazuje; bez ostatka i neisporučeno se ne pokazuje; Оперативка (Дорнит) da", any("300" in n for n in nm) and not any("Пустой" in n or "Непривез" in n for n in nm) and any("Дорнит" in n for n in nm), nm)
s = [x["name"] for x in D[IT["shv"]]["sim"]]
ok("57х3,5: upozorava na 57х4, ali ne na 219х8 (očigledno drugo)", s == ["Швеллерок стальной 57х4"], s)
ok("Isti naziv od dva dobavljača (Оперативка) → oba imena i upozorenje", sorted(D[IT["par"]]["sups"]) == ["ООО Альфа", "ООО Бета"] and D[IT["par"]]["warn"], D[IT["par"]])
ok("Materijal bez sličnih → nema upozorenja (samo podsetnik)", not D[IT["one"]]["warn"], D[IT["one"]])
ok("Uloga «просмотр» i bez prijave — odbijeno", api("GET", "/api/vs/label?request=" + r["id"], None, TW).get("_err") == 403 and api("GET", "/api/vs/label?request=" + r["id"]).get("_err") == 401)
# ---------- грабли ----------
k = api("POST", "/api/vs/rakes", {"match": "геотекстиль 500", "note": "только Технониколь " + S}, TK)
rk = lambda t: api("GET", "/api/vs/rakes", None, t).get("items", [])
ok("Грабли: vidi samo svoj vlasnik; drugi ne može da menja ni briše", len(rk(TK)) == 1 and rk(TV) == [] and api("POST", "/api/vs/rakes", {"id": k["id"], "match": "x1", "note": "y"}, TV).get("_err") == 404 and api("POST", "/api/vs/rakes/del", {"id": k["id"]}, TV).get("_err") == 404)
D = api("GET", "/api/vs/label?request=" + r["id"], None, TK)["items"]
ok("Грабли se pojavljuju samo kod геотекстиля 500 (ne kod ostalih, ne kod kolege)", len(D[IT["geo"]]["rakes"]) == 1 and not any(D[IT[x]]["rakes"] for x in ("shv", "par", "uni", "one")) and not api("GET", "/api/vs/label?request=" + r["id"], None, TV)["items"][IT["geo"]]["rakes"])
api("POST", "/api/vs/myday/toggle", {"id": r["id"]}, TK)
from playwright.sync_api import sync_playwright
def enter(pg, u):
    pg.goto(B + "/"); pg.wait_for_selector("#li"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 420, "height": 900}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    enter(pg, U); pg.goto(B + "/#/request/" + r["id"]); pg.wait_for_selector(f"[data-etk='{IT['geo']}'] .etkw", timeout=15000); pg.wait_for_function("document.querySelectorAll('[data-etkb]').length===5", timeout=15000)
    t = pg.inner_text(f"[data-etk='{IT['geo']}']")
    ok("Kartica zajavke: žuto «Есть похожий», Typar istaknut, 🧠 грабли, dugme kod SVAKE pozicije", "не перепутайте" in t and "Typar" in t and "только Технониколь" in t and pg.locator("[data-etkb]").count() == 5 and pg.locator(f"[data-etk='{IT['geo']}'] mark").first.inner_text().lower() == "typar", t)
    pg.locator(f"[data-etk='{IT['geo']}']").scroll_into_view_if_needed(); pg.screenshot(path="/tmp/e136_card.png")
    pg.click(f"[data-etkb='{IT['geo']}']"); pg.wait_for_selector("#etkm"); pg.wait_for_timeout(300); pg.screenshot(path="/tmp/e136_ask.png")
    pg.locator("#etkm [data-eo]", has_text="Typar").click(); pg.wait_for_selector("#etkrs")
    ok("Izabran Typar → «на этикетке другое», može da se zapamti kao грабли", "на этикетке другое" in pg.inner_text("#etkres") and "Typar" in pg.input_value("#etkrn"))
    pg.click("#etkrs"); pg.wait_for_selector("#etkm", state="detached", timeout=8000)
    ok("Odgovor sačuvan (bad) + nova grablja + zapis u istoriji zajavke", get("label_checks", f'item="{IT["geo"]}"')[0]["answer"] == "bad" and len(rk(TK)) == 2 and any("на этикетке другое" in x["summary"] for x in get("activity_log", f'action="label_check" && entity_id="{r["id"]}"')))
    pg.click(f"[data-etkb='{IT['uni']}']"); pg.wait_for_selector("#etkm"); pg.locator("#etkm [data-eo]", has_text="Супер").click(); pg.wait_for_timeout(700)
    ok("Naziv odgovara, ali etiketa ima dodatak koji u zajavci ne piše → «уточните», ne «другое»", "в заявке не указано" in pg.inner_text("#etkres") and get("label_checks", f'item="{IT["uni"]}"')[0]["answer"] == "ok", pg.inner_text("#etkres"))
    pg.click("#etkm [data-ex]"); pg.click(f"[data-etkb='{IT['shv']}']"); pg.locator("#etkm [data-eo='same']").click(); pg.wait_for_timeout(700)
    ok("«То же, что в заявке» → ✅ na kartici", "✅ Этикетка сверена" in pg.inner_text(f"[data-etk='{IT['shv']}']"))
    x = api("POST", "/api/vs/request/issue", {"item": IT["geo"], "qty_issued": "3"}, TK)
    ok("Bez blokade: izdavanje prolazi i kad je na etiketi drugo", x.get("qty_issued") == 3, x)
    # Мой день
    pg.goto(B + "/#/myday"); pg.wait_for_selector("#mdt"); pg.wait_for_selector("#rkm"); t = pg.inner_text("#mdt")
    ok("Ukrštanje «Мой день»: ispod materijala «⛔ на этикетке другое: 1»", "на этикетке другое: 1" in t and "Геотекстиль" in t, t[:500])
    pg.fill("#rkm", "редкостник"); pg.fill("#rkn", "смотри ящик " + S); pg.click("#rka"); pg.wait_for_function("document.querySelectorAll('[data-rk]').length===3")
    rid = next(z["id"] for z in rk(TK) if z["match"] == "редкостник"); pg.fill(f"[data-rk='{rid}'] [data-n]", "исправлено " + S); pg.click(f"[data-rk='{rid}'] [data-s]"); pg.wait_for_timeout(600)
    ok("Грабли: dodavanje i ispravka u samoj aplikaciji (dno «Мой день»)", any(z["note"] == "исправлено " + S for z in rk(TK)))
    pg.fill("#rkn", "печатаю…"); pg.fill("#mdtx", "мой текст"); api("PATCH", f"/api/collections/request_items/records/{IT['one']}", {"qty_issued": 1}, SU); pg.evaluate("vMyDay()"); pg.wait_for_timeout(1200)
    ok("Tabla se sama osveži dok kucam — tekst (грабли i дневник) ostaje", pg.input_value("#rkn") == "печатаю…" and pg.input_value("#mdtx") == "мой текст", (pg.input_value("#rkn"), pg.input_value("#mdtx")))
    pg.fill("#rkn", ""); pg.on("dialog", lambda d: d.accept()); pg.click(f"[data-rk='{rid}'] [data-d]"); pg.wait_for_function("document.querySelectorAll('[data-rk]').length===2"); ok("Грабли: brisanje", len(rk(TK)) == 2)
    pg.locator("#mdrk").scroll_into_view_if_needed(); pg.screenshot(path="/tmp/e136_my.png", full_page=True)
    # Погрузка по шагам
    pg.evaluate("tunShip()"); pg.wait_for_selector("#tsn"); pg.fill("#tsn", no); pg.click("#tsnb"); pg.wait_for_selector(f"[data-tsi='{IT['one']}']"); pg.click(f"[data-tsi='{IT['par']}']") if not pg.locator(f"#tsetk[data-item='{IT['par']}']").count() else None
    pg.wait_for_selector("#tsetk .etkw", timeout=8000); pg.locator("#tsetk").scroll_into_view_if_needed(); pg.screenshot(path="/tmp/e136_tun.png"); t = pg.inner_text("#tsetk")
    ok("Утовар: kod izabrane pozicije upozorenje (dva dobavljača)", "ООО Альфа" in t and "ООО Бета" in t, t)
    pg.click("#tsetk [data-etkb]"); pg.wait_for_selector("#etkm"); ok("Prozor etikete je iznad utovara (može da se klikne)", pg.evaluate("(()=>{const b=document.querySelector('#etkm [data-eo=later]').getBoundingClientRect();const e=document.elementFromPoint(b.x+20,b.y+10);return !!e.closest('#etkm')})()"))
    pg.locator("#etkm [data-eo='later']").click(); pg.wait_for_timeout(600)
    pg.click("#tsadd"); pg.wait_for_selector(f"[data-etkm='{IT['par']}'] a")
    ok("«На машине»: red pokazuje «не сверена — отложено», a dugme ПОДТВЕРДИТЬ radi (ništa ne blokira)", "отложено" in pg.inner_text(f"[data-etkm='{IT['par']}']"), pg.inner_text("#tsl"))
    # materijal promenjen posle provere → proveriti ponovo
    api("PATCH", f"/api/collections/request_items/records/{IT['shv']}", {"material": "Швеллерок стальной 57х4"}, SU)
    ok("Materijal u zajavci promenjen → stara provera više ne važi", api("GET", "/api/vs/label?items=" + IT["shv"], None, TK)["items"][IT["shv"]]["chk"] is None)
    ok("Bez JS grešaka (заявка, Мой день, погрузка)", not errs, errs[:3])
    # ---------- УПД → ЖВК: ни одного нажатия, кроме «⬇ Excel» ----------
    cx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True, permissions=["clipboard-read", "clipboard-write"]); z = cx.new_page(); e2 = []; z.on("pageerror", lambda e: e2.append(str(e)))
    z.goto(B + "/zhvk.html"); z.evaluate("t=>{localStorage.setItem('vs_auth',JSON.stringify({t:t}));localStorage.removeItem('vs_zhvk_opt')}", TK); z.reload(); z.wait_for_selector("#updz")
    z.set_input_files("#updf", [FX + "/kr_upd_577.pdf"]); z.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=180000)
    z.set_input_files("#specf", [FX + "/kr_spec_1338.pdf"]); z.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=180000); z.wait_for_timeout(500)
    R = z.evaluate("ZH.ST.rows.map(x=>({n:x.it.name,nm:x.name,sh:x.shifr,o:x.opts.length,y:ZH.isY(x)}))")
    ok("ЖВК (УПД pa spec.): svih 7 redova ima šifre SAMO, nijedan žut", len(R) == 7 and all(x["sh"].startswith("ВС.24") and not x["y"] and x["sh"].count(",") == x["o"] - 1 for x in R), R)
    h = next(x for x in R if x["n"].startswith("HL 9/7 ")); ok("ЖВК: HL 9/7 → baš «HL 9/7», ne «HL 9/7/8»; oznaka «похожий — проверьте»", "9/7 " in h["nm"] and "9/7/8" not in h["nm"] and "похожий — проверьте" in z.inner_text("#res"), h)
    with z.expect_download(timeout=60000) as dl: z.click("#xl")
    dl.value.save_as("/tmp/zh136.xlsx"); ws = openpyxl.load_workbook("/tmp/zh136.xlsx").active
    ok("ЖВК Excel bez ijednog klika: naziv i šifra (CV) u svih 7 redova", all(ws.cell(i, 2).value and str(ws.cell(i, 100).value or "").startswith("ВС.24") for i in range(3, 10)) and ws.max_column == 100, [ws.cell(i, 100).value for i in range(3, 10)])
    z.click("#cp"); z.wait_for_timeout(300); ok("Ukrštanje: «📋 Скопировать всё» — šifre = isto što i u Excelu", [l.split("\t")[-1] for l in z.evaluate("navigator.clipboard.readText()").split("\r\n")] == [ws.cell(i, 100).value for i in range(3, 10)])
    z.uncheck("[data-ck='0:0']"); z.set_input_files("#updf", [FX + "/kr_upd_016_33549.pdf"]); z.wait_for_function("ZH.ST.docs.length===2&&!ZH.ST.busy", timeout=180000); z.wait_for_timeout(500)
    ok("ЖВК: skinuta šifra ostaje skinuta kad se doda još jedan УПД", z.evaluate("ZH.ST.rows.find(x=>x.it.name.includes('Капельная воронка')).chk.length") == 3)
    ok("Bez JS grešaka (ЖВК)", not e2, e2[:3])
    br.close()
for c, i in reversed(made): api("DELETE", f"/api/collections/{c}/records/{i}", None, SU)
print("\nИТОГ 1.9.136: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
