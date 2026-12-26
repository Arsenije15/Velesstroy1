#!/usr/bin/env python3
# VELESSTROY 1.9.101 — podela programa: delovi van osnove u pb_public/m/*.js, učitavaju se tek kad se otvore;
# uspavano se ne preuzima uopšte. Ukrštanje: spavanje + buđenje, Монтаж (link-uloga), kalkulator u «Инструменты», 🧠 iz gornje trake.
import json, os, time, re, gzip, urllib.request, urllib.error, urllib.parse, glob
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
R = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role, scope=""):
    if not get("users", f'username = "{un}"'):
        d = {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}
        if scope: d["scope"] = scope
        api("POST", "/api/collections/users/records", d, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM = user("m101adm", "admin"); user("m101kl", "storekeeper")

# --- fajlovi ---
html = open(R + "/pb_public/index.html", encoding="utf-8").read()
mods = sorted(os.path.basename(f)[:-3] for f in glob.glob(R + "/pb_public/m/*.js"))
ok("index.html manji od 1,2 MB (bio 1,5 MB)", len(html.encode()) < 1200000, len(html.encode()))
ok("31 dela u pb_public/m/ (1.9.110: + chat, 1.9.114: + updday, 1.9.120: + pidzay, 1.9.124: + feedback, 1.9.125: + labels, 1.9.128: + fgx, 1.9.134: + myday, 1.9.136: + etk, 1.9.137: + fold)", len(mods) == 31, mods)
stubs = re.findall(r'function (\w+)\(\)\{return modRun\.call\(this,"(\w+)","\w+",arguments\)\}', html)
ok("Zamene (stub) postoje i svaka pokazuje na postojeći deo", len(stubs) > 30 and all(m in mods for _, m in stubs), [x for x in stubs if x[1] not in mods][:5])
miss = [(n, m) for n, m in stubs if not re.search(r'(?m)^(async )?function ' + n + r'\(', open(R + "/pb_public/m/" + m + ".js", encoding="utf-8").read())]
ok("Svaka zamena ima pravu funkciju u svom delu", not miss, miss[:5])
r = urllib.request.urlopen(urllib.request.Request(B + "/m/map.js", headers={"Accept-Encoding": "gzip"}))
ok("Server: /m/map.js — gzip + «no-cache» (telefon pita «da li se promenio», 304)", r.headers.get("Content-Encoding") == "gzip" and r.headers.get("Cache-Control") == "no-cache", dict(r.headers))
body = gzip.decompress(r.read()).decode()
lm = r.headers.get("Last-Modified")
try:
    r2 = urllib.request.urlopen(urllib.request.Request(B + "/m/map.js", headers={"If-Modified-Since": lm})); c2 = r2.status
except urllib.error.HTTPError as e: c2 = e.code
ok("Ponovno otvaranje: 304 (fajl se ne preuzima ponovo)", c2 == 304, c2)

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1280, "height": 900}); pg = ctx.new_page(); errs = []; got = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("request", lambda rq: got.append(rq.url))
    pg.goto(B + "/"); pg.fill("#li", "m101kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2000)
    ok("Otvaranje + zajavke: ne preuzima se nijedan deo iz /m/", not [u for u in got if "/m/" in u], [u for u in got if "/m/" in u])
    got.clear(); pg.goto(B + "/#/map"); pg.wait_for_timeout(3000)
    ok("«Карта склада» → preuzet samo map.js, karta nacrtana", [u.split("/m/")[1] for u in got if "/m/" in u] == ["map.js"] and pg.query_selector("#mapw, #mapc, #main h1") is not None, [u for u in got if "/m/" in u])
    got.clear(); pg.goto(B + "/#/requests"); pg.wait_for_timeout(800); pg.goto(B + "/#/map"); pg.wait_for_timeout(1500)
    ok("Drugi put na karti — ništa se ne preuzima ponovo", not [u for u in got if "/m/" in u], [u for u in got if "/m/" in u])
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(2000)
    ok("«Инструменты»: kalkulator iz calc.js radi (polja na ekranu)", pg.query_selector("#calcbox") is not None and pg.query_selector("#calcbox input, #calcbox select") is not None)
    pg.goto(B + "/#/tools/lang"); pg.wait_for_timeout(2000)
    ok("«Переводчик» iz lang.js", pg.query_selector("#langbox") is not None and len(pg.inner_text("#langbox")) > 20)
    pg.click("#diab"); pg.wait_for_timeout(1500)
    ok("🧠 u gornjoj traci → prozor dnevnika (diary.js)", pg.query_selector("#modal #dit") is not None)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    # svaki deo se učitava bez greške i zamenjuje sve svoje zamene
    bad = pg.evaluate("""async (ks)=>{const out=[];for(const k of ks){try{await modNeed(k)}catch(e){out.push(k+': '+e.message)}}return out}""", mods)
    ok("Svih 31 dela se učitavaju bez greške", not bad and not errs, (bad, errs[:3]))
    left = pg.evaluate("""(ns)=>ns.filter(n=>!window[n]||window[n].__stub)""", [n for n, _ in stubs])
    ok("Posle učitavanja nijedna zamena nije ostala (sve funkcije prave)", not left, left[:5])
    for k in ["topics", "pult", "stask", "walk", "aged", "history", "resources", "uchet", "report", "tables", "rules", "fields", "bc", "aidocs", "holes", "diary"]:
        pass
    shots = []
    for r_ in ["topics", "pult", "stask", "walk", "aged", "history", "resources", "uchet", "report", "tables", "holes", "diary"]:
        pg.goto(B + "/#/" + r_); pg.wait_for_timeout(1300)
        if pg.query_selector("#slpw") or not pg.inner_text("#main").strip(): shots.append(r_)
    ok("Ukrštanje: 12 delova se otvaraju (ekran nije prazan)", not shots, shots)
    ok("Bez JS grešaka", not errs, errs[:3])
    ctx.close()
    # spavanje: uspavano se ne preuzima ni posle klika dok se ne probudi
    api("POST", "/api/vs/sleep", {"key": "walk", "sleep": True}, ADM)
    c2 = br.new_context(viewport={"width": 1280, "height": 900}); g = c2.new_page(); got2 = []; g.on("request", lambda rq: got2.append(rq.url))
    g.goto(B + "/"); g.fill("#li", "m101kl"); g.fill("#lp", "Passw0rd1234"); g.click("#lb"); g.wait_for_timeout(3000)
    g.evaluate("location.hash='#/walk'"); g.wait_for_timeout(1200)
    ok("Ukrštanje: «Обход» spava → prozor «Разбудить», walk.js NIJE preuzet", g.is_visible("#slpw") and not [u for u in got2 if "/m/walk.js" in u])
    g.click("#slpw"); g.wait_for_timeout(2500)
    ok("«Разбудить» → walk.js preuzet i «Обход» otvoren", [u for u in got2 if "/m/walk.js" in u] and g.evaluate("location.hash") == "#/walk" and g.inner_text("#main").strip() != "")
    c2.close()
    # Монтаж (link-uloga) — ceo njegov deo je u mz.js
    user("m101mz", "storekeeper", "mz")
    c3 = br.new_context(viewport={"width": 390, "height": 800}); z = c3.new_page(); e3 = []; z.on("pageerror", lambda e: e3.append(str(e)))
    z.goto(B + "/"); z.fill("#li", "m101mz"); z.fill("#lp", "Passw0rd1234"); z.click("#lb"); z.wait_for_timeout(4000)
    ok("Ukrštanje: korisnik «Монтаж» — ekran «Склад» iz mz.js", z.evaluate("location.hash").startswith("#/mz") and len(z.inner_text("#main").strip()) > 10 and not e3, (z.evaluate("location.hash"), e3[:2]))
    z.goto(B + "/#/mzlang"); z.wait_for_timeout(2500)
    ok("«Монтаж» → «Переводчик» (mz.js + lang.js zajedno)", z.query_selector("#langbox") is not None and len(z.inner_text("#langbox")) > 20)
    c3.close(); br.close()
api("POST", "/api/vs/sleep", {"all": "wake"}, ADM)
print("\nИТОГ 1.9.101: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
