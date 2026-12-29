#!/usr/bin/env python3
# VELESSTROY 1.9.134 — «📌 Мой день»: «＋ В мой день» на карточке заявки, доска «где я» (сама), перенос незавершённых «со вчера»,
# «📓 Отправить в дневник» (work_log), Excel. Ukrštanje: «🔍 Сверка дня» ловит запись, доска только своя, viewer не видит плитку.
import json, os, time, io, urllib.request, urllib.error, urllib.parse, datetime
import requests as RQ, openpyxl
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    time.sleep(1); return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"], get("users", f'username = "{un}"')[0]["id"]
UN = "m134a" + S; ADM, ADMID = user(UN, "admin"); KL2, KL2ID = user("m134k" + S, "storekeeper"); VW, VWID = user("m134v" + S, "viewer")
def req(no, keeper="", status="open"): return api("POST", "/api/collections/requests/records", {"number": no, "number_norm": no, "status": status, "object": "Корпус 1", "recipient": "Монтаж " + no, "created_by": ADMID, "keeper": keeper}, SU)
def item(r, o, d): api("POST", "/api/collections/request_items/records", {"request": r["id"], "material": "Труба 57", "qty_ordered": o, "qty_issued": d, "unit": "шт"}, SU)
N1, N2, N3 = "81" + S[-3:] + "1", "81" + S[-3:] + "2", "81" + S[-3:] + "3"
R1 = req(N1); item(R1, 10, 10); item(R1, 5, 5); api("POST", "/api/collections/passes/records", {"request": R1["id"], "request_no": N1, "status": "confirmed"}, SU)
RQ.post(B + "/api/collections/request_files/records", headers={"Authorization": SU}, proxies={"http": None}, data={"request": R1["id"], "kind": "general", "uploaded_by": ADMID}, files={"file": ("a.jpg", b"\xff\xd8\xff\xe0" + b"0" * 200, "image/jpeg")})
R2 = req(N2); item(R2, 10, 10); item(R2, 4, 0); item(R2, 3, 1)
R3 = req(N3, keeper="Сидоров", status="closed"); item(R3, 2, 2)
ok("Test zajavke napravljene", all(x.get("id") for x in (R1, R2, R3)), (R1, R2, R3))
# perenos: juče su na tabli bile R1 (gotova) i R2 (nije)
MSK = datetime.datetime.utcnow() + datetime.timedelta(hours=3); T0 = MSK.strftime("%Y-%m-%d"); Y = (MSK - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
api("POST", "/api/collections/my_day/records", {"user": ADMID, "day": Y, "items": json.dumps([{"id": R1["id"], "from": Y}, {"id": R2["id"], "from": Y}])}, SU)
d = api("GET", "/api/vs/myday", None, ADM)
ok("Novi dan: nezavršena R2 prenesena «со вчера», gotova R1 nije", d.get("day") == T0 and [x["no"] for x in d.get("items", [])] == [N2] and d["items"][0]["carried"] is True, d)
ok("R2 «где я»: выдано 1 из 3 (+1 частично) · нет пропуска, ⏳", d["items"][0]["label"] == "выдано 1 из 3 · нет пропуска" and d["items"][0]["full"] == 1 and d["items"][0]["part"] == 1 and not d["items"][0]["done"], d["items"][0])
ok("Prava: viewer ne može (403), link bez prijave ne može (401)", api("GET", "/api/vs/myday", None, VW).get("_err") == 403 and api("GET", "/api/vs/myday").get("_err") == 401)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", UN); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    for R in (R1, R3):
        pg.goto(B + "/#/request/" + R["id"]); pg.wait_for_function("n=>document.getElementById('rqmd')&&document.getElementById('main').innerText.includes(n)", arg=R["number"], timeout=15000);   # 1.9.140: sačekati NOVU karticu — test je ponekad kliknuo dugme prethodne i skinuo je sa table
        pg.wait_for_function("()=>/В мой день|В моём дне/.test(document.getElementById('rqmd').textContent)", timeout=10000)
        pg.click("#rqmd"); pg.wait_for_function("()=>document.getElementById('rqmd').textContent.includes('В моём дне')", timeout=10000)
    ok("Kartica zajavke: «＋ В мой день» → «✓ В моём дне» (svoja i tuđa)", True)
    pg.goto(B + "/#/request/" + R2["id"]); pg.wait_for_function("()=>{const b=document.getElementById('rqmd');return b&&b.textContent.includes('В моём дне')}", timeout=10000)
    ok("Prenesena R2 na kartici već piše «✓ В моём дне»", True)
    pg.goto(B + "/#/myday"); pg.wait_for_selector("#mdt", timeout=15000); t = pg.inner_text("#main")
    ok("Tabla: 3 zajavke, ✅ 2 gotove (R1 sva izdata + propusk; R3 tuđa zatvorena), ⏳ 1", "✅ 2" in t and "⏳ 1" in t and all(n in t for n in (N1, N2, N3)), t[:600])
    ok("«Где я»: R1 «выдано полностью · пропуск · фото», R3 «чужая · Сидоров» «закрыта», R2 «со вчера»", "выдано полностью · пропуск · фото" in t and "чужая · Сидоров" in t and "закрыта" in t and "со вчера" in t, t[:800])
    tx = pg.input_value("#mdtx")
    ok("Tekst za dnevnik: «📌 Мой день», sve 3 zajavke sa statusom", tx.startswith("📌 Мой день") and all(("№ " + n) in tx for n in (N1, N2, N3)) and "выдано 1 из 3" in tx, tx)
    with pg.expect_download(timeout=20000) as dl: pg.click("#mdxl")
    fn = "/tmp/md134.xlsx"; dl.value.save_as(fn); ws = openpyxl.load_workbook(fn).active
    ok("Excel: naslov + 3 reda, kolona Статус готово/в работе", ws.max_row == 5 and "Мой день" in str(ws["A1"].value) and sorted(ws.cell(r, 10).value for r in (3, 4, 5)) == ["в работе", "готово", "готово"], [[c.value for c in r] for r in ws.iter_rows()])
    pg.fill("#mdtx", tx + "\nДоп.: машина пришла в 15:00"); pg.click("#mdsend"); pg.wait_for_timeout(1500)
    w = get("work_log", f'by = "{ADMID}"')
    ok("«📓 Отправить в дневник» → work_log upis sa dopunom, oznaka «уже отправлено»", len(w) == 1 and "Доп.: машина" in w[0]["text"] and ("№ " + N1) in w[0]["text"] and "уже отправлено" in pg.inner_text("#main"), (w, pg.inner_text("#main")[-300:]))
    T1 = (MSK + datetime.timedelta(days=1)).strftime("%Y-%m-%d"); ch = api("GET", "/api/vs/diary/check?from=" + q(Y + " 00:00:00") + "&to=" + q(T1 + " 23:59:59"), None, ADM)
    nos = [r.get("no") for r in ch.get("reqs", [])]
    ok("Ukrštanje: «🔍 Сверка дня» vidi zajavke iz upisa «Мой день»", N1 in nos and N2 in nos, ch if isinstance(ch, dict) else ch)
    pg.click(f"[data-rm='{R3['id']}']"); pg.wait_for_timeout(1200)
    ok("✕ skida zajavku sa table", N3 not in pg.inner_text("#mdt") and len(api("GET", "/api/vs/myday", None, ADM)["items"]) == 2)
    pg.goto(B + "/#/dash"); pg.wait_for_timeout(1500)
    ok("Plitka / meni «📌 Мой день» postoji", "Мой день" in pg.inner_text("body"))
    ok("Bez JS grešaka", not errs, errs[:3])
    # telefonska aplikacija (VSApp): «Мой день» u donjem meniju i otvara se (ne vraća na «Заявки»)
    ap = br.new_context(viewport={"width": 400, "height": 850}, user_agent="Mozilla/5.0 (Linux; Android 12) VSApp/1.0").new_page()
    ap.goto(B + "/"); ap.wait_for_selector("#li", timeout=15000); ap.fill("#li", UN); ap.fill("#lp", "Passw0rd1234"); ap.click("#lb"); ap.wait_for_timeout(2500)
    ap.goto(B + "/#/myday"); ap.wait_for_timeout(2500)
    ok("Ukrštanje: telefonska aplikacija — «Мой день» u meniju i otvara se", "#/myday" in ap.url and ap.query_selector("#mdt") is not None and "Мой день" in " ".join(ap.locator("nav.bottom a").all_inner_texts()), ap.url)
    br.close()
d2 = api("GET", "/api/vs/myday", None, KL2)
ok("Tabla je samo njegova: drugi kladovщik vidi praznu", d2.get("items") == [], d2)
print("\nИТОГ 1.9.134: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
