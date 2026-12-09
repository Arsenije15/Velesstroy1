#!/usr/bin/env python3
# VELESSTROY 1.9.100 — 💤 «Спящие функции»: spisak na serveru, menja se u aplikaciji; uspavano je sivo sa 💤, klik → «Разбудить»;
# osnova i linkovi ne spavaju nikad; ukrštanje: osnova radi dok sve spava, link-odeljak (scope) ne vidi spavanje, «Незакрытое» spava tiho.
import json, os, time, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role, scope=""):
    if not get("users", f'username = "{un}"'):
        d = {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}
        if scope: d["scope"] = scope
        api("POST", "/api/collections/users/records", d, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL = user("s100adm", "admin"), user("s100kl", "storekeeper")

# --- server ---
i0 = api("GET", "/api/vs/sleep?hits=1", None, ADM)
keys = [f["k"] for f in i0.get("fn", [])]
ok("Spisak funkcija: 20, sa naslovom i značkom", len(keys) == 20 and all(f.get("t") and f.get("i") for f in i0["fn"]), i0)
LOCK = ["requests", "request", "receive", "receipt", "find", "quick", "dash", "home", "skk", "upd", "inbox", "foreign", "leftovers", "zreg", "mpz", "users", "tools", "backup", "omts", "fstock", "ureg"]
routes = sum([f.get("r", []) for f in i0["fn"]], [])
ok("Osnova nije u spisku (zajavke, prijem, pretraga, Быстро, dashboard, СКК, linkovi, kopija…)", not any(r in routes for r in LOCK) and not any(k in keys for k in ["requests", "receive", "find", "quick", "dash", "mail", "pass"]), routes)
ok("Brojač otvaranja za 30 dana je u odgovoru", isinstance(i0.get("hits"), dict) and "map" in i0["hits"], i0.get("hits"))
d = api("POST", "/api/vs/sleep", {"all": "default"}, ADM)
ok("«Как по умолчанию»: spava 17, budni Незакрытое / Дневник / Текст из файла", len(d.get("sleep", [])) == 17 and not {"holes", "diary", "totext"} & set(d["sleep"]), d)
ok("Ne može da se uspava nepoznato (npr. «requests»)", api("POST", "/api/vs/sleep", {"key": "requests", "sleep": True}, ADM).get("_err") == 400)
w = api("POST", "/api/vs/sleep", {"key": "map", "sleep": False}, KL)
ok("Kladovщik budi jednu funkciju (bez blokade)", "map" not in w.get("sleep", ["map"]) and len(w["sleep"]) == 16, w)
lg = get("activity_log", 'action = "sleep_set"')
ok("Upis u istoriju: «💤 «Карта склада» — разбужена»", any("Карта склада" in (x.get("summary") or "") and "разбужена" in (x.get("summary") or "") for x in lg), [x.get("summary") for x in lg][-3:])

# --- UI ---
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "s100kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500)
    ok("UI: «Инструменты» ima dugme «💤 Функции»", pg.is_visible("#tlSleep"))
    ok("UI: Kalkulator spava → kartica «спит» + «Разбудить», nema kalkulatora", pg.is_visible("#slpbox") and not pg.query_selector("#calcbox"))
    ok("UI: tab «Калькулятор» je siv (klasa slp)", "slp" in (pg.get_attribute('[data-tt="calc"]', "class") or ""))
    pg.click("#tlSleep"); pg.wait_for_timeout(2000); t = pg.inner_text("#slpl")
    ok("UI: ekran «💤 Функции» — Основа / Не спят / Спят + brojač", "Основа" in t and "Не спят (4)" in t and "Спят (16)" in t and "открывали за 30 дн." in t, t[:400])
    # uspavaj kartu ponovo sa ekrana
    pg.click('[data-sk="map"] [data-sw]'); pg.wait_for_timeout(2000)
    ok("UI: «💤 Усыпить» na ekranu → «Карта склада» spava na serveru", "map" in api("GET", "/api/vs/sleep", None, ADM).get("sleep", []))
    ok("UI: lista osvežena — «Спят (17)»", "Спят (17)" in pg.inner_text("#slpl"), pg.inner_text("#slpl")[:200])
    # menu: spava → sivo
    ok("UI: u meniju «Карта склада» je siva sa 💤", "slp" in (pg.get_attribute('nav a[data-n="map"]', "class") or "") if pg.query_selector('nav a[data-n="map"]') else True)
    # direktan ulaz u uspavani deo → prozor, ekran ostaje prethodni
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.evaluate("location.hash='#/map'"); pg.wait_for_timeout(1200)
    ok("UI: otvaranje spavajućeg dela → prozor «💤 … спит» sa «Разбудить»", pg.is_visible("#slpw") and "спит" in pg.inner_text("#modal"), pg.inner_text("body")[:200])
    ok("UI: adresa vraćena na zajavke (bez praznog ekrana)", pg.evaluate("location.hash") == "#/requests", pg.evaluate("location.hash"))
    pg.click("[data-close]"); pg.wait_for_timeout(400)
    ok("UI: «Отмена» — i dalje spava", "map" in api("GET", "/api/vs/sleep", None, ADM).get("sleep", []))
    pg.evaluate("location.hash='#/map'"); pg.wait_for_timeout(1200); pg.click("#slpw"); pg.wait_for_timeout(2500)
    ok("UI: «Разбудить» → budi i odmah otvara kartu", pg.evaluate("location.hash") == "#/map" and "map" not in api("GET", "/api/vs/sleep", None, ADM).get("sleep", []), pg.evaluate("location.hash"))
    # sve spava → osnova radi (ukrštanje)
    api("POST", "/api/vs/sleep", {"all": "default"}, ADM)
    for k in ["holes", "diary", "totext"]: api("POST", "/api/vs/sleep", {"key": k, "sleep": True}, ADM)
    ok("Sve što može da spava — spava (20)", len(api("GET", "/api/vs/sleep", None, ADM).get("sleep", [])) == 20)
    pg.goto(B + "/"); pg.wait_for_timeout(3500); bad = []
    for r in ["requests", "find", "quick", "receive", "dash", "skk", "inbox", "leftovers", "foreign"]:
        pg.goto(B + "/#/" + r); pg.wait_for_timeout(1600)
        if pg.query_selector("#slpw") or pg.evaluate("location.hash").split("/")[1] != r: bad.append(r); pg.keyboard.press("Escape")
    ok("Ukrštanje: dok sve spava, osnova se otvara bez prozora (zajavke, pretraga, Быстро, prijem, dashboard, СКК, fascikle, невыданное, чужие)", not bad, bad)
    ok("Ukrštanje: 🧠 spava → nema dugmeta u gornjoj traci", not pg.query_selector("#diab"))
    pg.goto(B + "/#/dash"); pg.wait_for_timeout(2500)
    ok("Ukrštanje: 🕳 spava → nema kartice na dashboardu i nema 🔔 reda", not (pg.query_selector("#dholes") and pg.inner_text("#dholes").strip()) and pg.evaluate("holesOk()") is False)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlTxt"); pg.wait_for_timeout(800)
    ok("UI: «📝 Текст из файла» spava → prozor «Разбудить», ne otvara alat", pg.is_visible("#slpw") and not pg.query_selector("#txf"))
    pg.click("[data-close]"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/sleep"); pg.wait_for_timeout(2000); pg.click("#slpall"); pg.wait_for_timeout(2500)
    ok("UI: «☀ Разбудить всё» → ništa ne spava", api("GET", "/api/vs/sleep", None, ADM).get("sleep") == [] and "Спят (0)" in pg.inner_text("#slpl"))
    pg.goto(B + "/#/map"); pg.wait_for_timeout(1500)
    ok("UI: posle buđenja karta se otvara normalno", not pg.query_selector("#slpw") and pg.evaluate("location.hash") == "#/map")
    ok("UI: bez JS grešaka", not errs, errs[:3])
    ctx.close()
    # telefon 360 px: «Выход» i dalje vidljiv sa 💤 dugmetom
    api("POST", "/api/vs/sleep", {"all": "default"}, ADM)
    c3 = br.new_context(viewport={"width": 360, "height": 740}); m = c3.new_page()
    m.goto(B + "/"); m.fill("#li", "s100kl"); m.fill("#lp", "Passw0rd1234"); m.click("#lb"); m.wait_for_timeout(3000)
    bb = m.query_selector("#lo").bounding_box() if m.query_selector("#lo") else None
    ok("Telefon 360 px: «Выход» u ekranu", bb is not None and bb["x"] + bb["width"] <= 361, bb)
    c3.close()
    # link-odeljak (scope): spavanje ga se ne tiče
    LNK = user("s100lnk", "storekeeper", "sklad")
    c2 = br.new_context(viewport={"width": 1280, "height": 900}); l = c2.new_page()
    l.goto(B + "/"); l.fill("#li", "s100lnk"); l.fill("#lp", "Passw0rd1234"); l.click("#lb"); l.wait_for_timeout(3000)
    l.goto(B + "/#/skk"); l.wait_for_timeout(1500)
    ok("Ukrštanje: korisnik linka «Склад» otvara svoj deo bez 💤 prozora dok sve spava", not l.query_selector("#slpw") and l.evaluate("location.hash").startswith("#/skk") and l.evaluate("slpOn()") is False)
    ok("Link-korisnik ne menja spavanje (403)", api("POST", "/api/vs/sleep", {"all": "wake"}, LNK).get("_err") in (403, 400))
    c2.close(); br.close()
api("POST", "/api/vs/sleep", {"all": "wake"}, ADM)   # za ostale testove posle ovog
print("\nИТОГ 1.9.100: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
