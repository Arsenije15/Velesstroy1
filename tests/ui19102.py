#!/usr/bin/env python3
# VELESSTROY 1.9.102 — (1) tuđe zajavke (kolega) odvojeno: kartica «🤝 Чужие», van glavne liste, brojača, dashboarda, Долг, Невыданное, Незакрытое, Excel;
# (2) PDF zajavke: kolona «по номенклатуре Поставщика» → Материал, № = 4 cifre, dobavljač iznad prvog reda; (3) МПЗ: tent sa artiklom dobavljača → 🟡;
# (4) zatvaranje: foto utovara/zatvaranja se računa, bez slike — upozorenje, ne zabrana; (5) kartica zajavke vuče samo svoje flažice.
import json, os, io, time, subprocess, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
from PIL import Image
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
R = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("r102kl", "storekeeper"); ADM = user("r102adm", "admin"); KLID = get("users", 'username = "r102kl"')[0]["id"]
def mk(no, items, keeper=""):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "Корпус Ч" + S, "recipient": "Петров", "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for m, qq, u in items]}, KL)
    rid = r.get("request")
    if keeper: api("PATCH", "/api/collections/requests/records/" + rid, {"keeper": keeper}, SU)
    return rid
buf = io.BytesIO(); Image.new("RGB", (200, 140), (40, 120, 200)).save(buf, "JPEG"); open("/tmp/r102.jpg", "wb").write(buf.getvalue())

# ---------- (1) tuđe ----------
OWN = mk("91" + S[-2:] + "1", [("Свой материал Ч" + S, 5, "шт")]); FGN = mk("91" + S[-2:] + "2", [("Чужой материал Ч" + S, 3, "шт")], "Тихон В.")
NO_OWN, NO_FGN = "91" + S[-2:] + "1", "91" + S[-2:] + "2"
# obe sve izdate → «Незакрытое: всё выдано, не закрыта» treba samo za svoju
for rid in (OWN, FGN):
    for it in get("request_items", f"request='{rid}'"): api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": str(it["qty_ordered"])}, KL)
api("POST", "/api/vs/holes/run", {}, ADM)
hz = api("GET", "/api/vs/holes", None, ADM); ht = json.dumps(hz, ensure_ascii=False)
ok("🕳 Незакрытое: svoja «всё выдано» je tu, tuđa nije", NO_OWN in ht and NO_FGN not in ht, ht[:300])
# leftover za tuđu → Невыданное ne pokazuje
api("POST", "/api/collections/leftovers/records", {"request": FGN, "number": NO_FGN, "object": "Корпус Ч" + S, "material": "Чужой остаток Ч" + S, "qty": 2, "unit": "шт", "status": "open"}, SU)
api("POST", "/api/collections/leftovers/records", {"request": OWN, "number": NO_OWN, "object": "Корпус Ч" + S, "material": "Свой остаток Ч" + S, "qty": 2, "unit": "шт", "status": "open"}, SU)

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True); pg = ctx.new_page(); errs = []; reqs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("request", lambda r: reqs.append(r.url)); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "r102kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2500)
    pg.fill("#rqq", "Ч" + S) if pg.query_selector("#rqq") else None
    pg.click('[data-rs="all"]'); pg.wait_for_timeout(1500); pg.fill("#rqq", "Корпус Ч" + S); pg.click("#rqb"); pg.wait_for_timeout(2000); t = pg.inner_text("#main")
    ok("Lista «Все»: svoja tu, tuđa NE", NO_OWN in t and NO_FGN not in t, t[:400])
    ok("Kartica «🤝 Чужие» postoji, nema starog checkboxa", pg.query_selector('[data-rs="fgn"]') is not None and not pg.query_selector("#rqfg"))
    pg.click('[data-rs="fgn"]'); pg.wait_for_timeout(2000); t = pg.inner_text("#main")
    ok("«🤝 Чужие»: samo tuđa", NO_FGN in t and NO_OWN not in t, t[:400])
    pg.click('[data-rs="all"]'); pg.wait_for_timeout(1200); pg.fill("#rqq", NO_FGN); pg.click("#rqb"); pg.wait_for_timeout(2000); t = pg.inner_text("#main")
    ok("Pretraga po broju tuđe zajavke je nalazi i u «Все»", NO_FGN in t, t[:300])
    # Excel izvoz liste (svoje, bez tuđih)
    pg.fill("#rqq", "Корпус Ч" + S); pg.click("#rqb"); pg.wait_for_timeout(1500)
    with pg.expect_download(timeout=30000) as dl: pg.click("#rqx")
    pth = "/tmp/r102.xlsx"; dl.value.save_as(pth)
    import openpyxl; wb = openpyxl.load_workbook(pth); xt = " ".join(str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value is not None)
    ok("Ukrštanje: Excel izvoz — svoja tu, tuđa ne", NO_OWN in xt and NO_FGN not in xt, xt[:300])
    pg.goto(B + "/#/leftovers"); pg.wait_for_timeout(2500); t = pg.inner_text("#main")
    ok("Ukrštanje: «Невыданное» — svoj ostatak tu, tuđi ne", ("Свой остаток Ч" + S) in t and ("Чужой остаток Ч" + S) not in t, t[:300])
    # Долг: zatvori obe bez potpisa → u «Долг» samo svoja
    for rid in (OWN, FGN): api("PATCH", "/api/collections/requests/records/" + rid, {"status": "closed", "closed_at": "2026-12-11 10:00:00.000Z", "signed_all": False}, SU)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2500); pg.click('[data-rs="debt"]'); pg.wait_for_timeout(1500); pg.fill("#rqq", "Корпус Ч" + S); pg.click("#rqb"); pg.wait_for_timeout(1800); t = pg.inner_text("#main")
    ok("Ukrštanje: «Долг (подписи)» — samo svoja", NO_OWN in t and NO_FGN not in t, t[:300])
    dbt = pg.evaluate("(S.data.debt||[]).map(r=>r.number)")
    ok("Brojač «Долг» (dashboard) ne broji tuđu", NO_OWN in dbt and NO_FGN not in dbt, dbt)

    # ---------- (4) zatvaranje: foto utovara/zatvaranja se računa, bez slike — upozorenje ----------
    C1 = mk("92" + S[-2:] + "1", [("Пленка Ф" + S, 10, "м2")])
    it1 = get("request_items", f"request='{C1}'")[0]; api("POST", "/api/vs/request/issue", {"item": it1["id"], "qty_issued": "10"}, KL)
    import requests as RQ
    RQ.post(B + "/api/collections/request_files/records", headers={"Authorization": SU}, proxies={"http": None}, data={"request": C1, "kind": "close", "uploaded_by": KLID}, files=[("file", ("c.jpg", open("/tmp/r102.jpg", "rb").read(), "image/jpeg"))])
    C2 = mk("92" + S[-2:] + "2", [("Пленка Б" + S, 10, "м2")])
    it2 = get("request_items", f"request='{C2}'")[0]; api("POST", "/api/vs/request/issue", {"item": it2["id"], "qty_issued": "10"}, KL)
    def open_close(rid):
        pg.goto(B + "/#/request/" + rid); pg.wait_for_timeout(2500)
        b = pg.query_selector("#rqclose"); b.click(); pg.wait_for_timeout(1200)
        for _ in range(8):
            if pg.query_selector("[data-tqi]"): return True
            if not pg.query_selector("#tunok"): return False
            pg.click("#tunok"); pg.wait_for_timeout(600)
        return bool(pg.query_selector("[data-tqi]"))
    ok("Tunel zatvaranja otvoren do koraka pozicije (C1)", open_close(C1))
    t = pg.inner_text("#tun") if pg.query_selector("#tun") else ""
    ok("C1 (1 pozicija + foto «Закрытие»): «уже есть 1», nema zvezdice", "уже есть 1" in t, t[:300])
    pg.check("[data-tok]"); pg.click("#tunok"); pg.wait_for_timeout(800); t = pg.inner_text("#tun") if pg.query_selector("#tun") else ""
    ok("C1: prolazi dalje bez poruke o fotografiji", "Нет фото этой позиции" not in t and "Нужно фото" not in t, t[:300])
    (pg.click("#tun >> text=Выйти"), pg.wait_for_timeout(500), pg.query_selector("#tun") and pg.evaluate("document.querySelector('#tun').remove()")) if pg.query_selector("#tun") else None
    ok("Tunel zatvaranja otvoren do koraka pozicije (C2)", open_close(C2))
    pg.check("[data-tok]"); pg.click("#tunok"); pg.wait_for_timeout(800); t = pg.inner_text("body")
    ok("C2 bez slike: upozorenje «Нет фото… ещё раз», ne zabrana", "Нет фото этой позиции" in t and "ещё раз" in t, t[:300])
    pg.click("#tunok"); pg.wait_for_timeout(800); t = pg.inner_text("#tun") if pg.query_selector("#tun") else ""
    ok("C2: drugi klik — dalje bez slike", "Позиция 1 из 1" not in t, t[:200])
    (pg.click("#tun >> text=Выйти"), pg.wait_for_timeout(500), pg.query_selector("#tun") and pg.evaluate("document.querySelector('#tun').remove()")) if pg.query_selector("#tun") else None

    # ---------- (5) kartica zajavke — samo svoje flažice ----------
    for i in range(3): api("POST", "/api/collections/smap_flags/records", {"x": "0.1", "y": "0.1", "material": "Посторонний флажок " + str(i) + " Ф" + S, "zone": "Зона " + str(i), "created_by": KLID, "search_lc": ("посторонний флажок " + str(i) + " ф" + S).lower()}, KL)
    api("POST", "/api/collections/smap_flags/records", {"x": "0.2", "y": "0.2", "material": "Плёнка Карта" + S, "zone": "Ряд К", "created_by": KLID, "search_lc": ("пленка карта" + S).lower()}, KL)
    K1 = mk("93" + S[-2:] + "1", [("Пленка Карта" + S, 4, "м2")])
    reqs.clear(); pg.goto(B + "/#/request/" + K1); pg.wait_for_timeout(3500)
    fl = [u for u in reqs if "/collections/smap_flags/records" in u]
    ok("Kartica zajavke: flažice se traže sa filterom (ne sve)", fl and all("filter=" in u and len(urllib.parse.parse_qs(urllib.parse.urlparse(u).query).get("filter", [""])[0]) > 3 for u in fl), fl[:2])
    t = pg.inner_text("#main")
    ok("Kartica zajavke: «📍 Где грузить» pokazuje svoju flažicu (Ряд К), ne tuđe", "Ряд К" in t and "Зона 1" not in t, t[:200])
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()

# ---------- (2) PDF zajavke ----------
pdf = "/home/claude/pbtest/z7431.pdf"
if os.path.exists(pdf):
    o = json.loads(subprocess.run(["python3", R + "/pb_hooks/ocr_zayavka.py", pdf], capture_output=True, text=True, timeout=300).stdout or "{}")
    its = o.get("items", []); m = [i.get("material") for i in its]
    ok("PDF 7431: № заявки = 7431 (4 cifre, ne «485»)", o.get("header", {}).get("number") == "7431", o.get("header"))
    ok("PDF 7431: Материал iz kolone «по номенклатуре Поставщика»", m == ["Праймер битумный ТЕХНОНИКОЛЬ №01, ведро 20л", "Техноэласт Барьер БО, 10м2", "Сетка сварная 100х4 3х2 ГОСТ 23279-2012"], m)
    ok("PDF 7431: projektni naziv ostaje kao drugi (alt)", its and its[0].get("alt", "").startswith("Праймер битумный (Кравченко"), its[:1])
    ok("PDF 7431: dobavljač «СтройАльянс» u sve 3 pozicije, УПД netaknuti", [i.get("supplier") for i in its] == ["СтройАльянс"] * 3 and [i.get("supply_doc") for i in its] == ["УТ-2089 от 18.06.2026", "УТ-1394 от 04.05.2026", "УТ-2651 от 23.07.2026"], [(i.get("supplier"), i.get("supply_doc")) for i in its])
else: print("SKIP PDF 7431 — nema fajla (FIXTURES.txt)")

# ---------- (3) МПЗ: tent ----------
def mpz(name, code): api("POST", "/api/collections/mpz_stock/records", {"name": name, "code": code, "unit": "шт", "qty_end": 3, "warehouse": "Склад", "search_lc": (name + " " + code).lower().replace("ё", "е")}, SU)
mpz("Тент ПВХ 8х10 м 630 г/м2 с люверсами Т" + S, "TN8-" + S); mpz("Тент ПВХ 10х10 м 630 г/м2 с люверсами Т" + S, "TN10-" + S)
TQ = mk("94" + S[-2:] + "1", [("Тент полог 8х10 м, 630 г/м2, влагостойкой, синий ПК ЭЛИТТЕНТ 8x10PVC630DBL (код 27281208) Т" + S, 2, "шт")])
cd = api("GET", "/api/vs/mpz/codes/" + TQ, None, KL).get("items", [])
c0 = cd[0] if cd else {}
ok("МПЗ: tent sa artiklom dobavljača → 🟡 «выберите», prvi predlog TN8 (8х10), ne TN10", c0.get("state") == "multi" and c0.get("cands") and c0["cands"][0]["code"] == "TN8-" + S and all(c["code"] != "TN10-" + S for c in c0["cands"]), c0)
print("\nИТОГ 1.9.102: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
