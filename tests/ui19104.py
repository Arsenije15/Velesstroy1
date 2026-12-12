#!/usr/bin/env python3
# VELESSTROY 1.9.104 — чужие заявки: «Только завести, без выдачи»; свои номера не дублируются; 🔎 выдача по номеру (как пропуск);
# таблица в старом окне → подсказка; лимит 500 → 2000; почта «Чужие» = «чужая» (корень). Ukrštanje: žurnal, čist Excel, «🚀 Быстро».
import json, os, time, zipfile, subprocess, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
R = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, s="created"): return api("GET", f"/api/collections/{col}/records?perPage=500&sort={s}&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("r104kl", "storekeeper"); VW = user("r104vw", "viewer")
P = "94" + S[-2:]; NOWN, NA, NB = P + "1", P + "2", P + "3"
# svoja zajavka sa istim brojem kao jedna iz paste-a
own = api("POST", "/api/vs/request/create", {"number": NOWN, "object": "Свой объект Т" + S, "recipient": "Петров", "handed": True, "items": [{"material": "Свой материал Т" + S, "qty_ordered": "5", "unit": "шт"}]}, KL)
T = "\n".join([f"{NA}\tКабель ВВГнг 3х1,5 Т{S}\t200\tм\tЭнергострой — Пантелеев",
               f"{NA}\tКабель ВВГнг 3х10 Т{S}\t38\tм\tЭнергострой — Пантелеев",
               f"{NB}\tКран шаровой DN15 Т{S}\t12\tшт\tДёмка",
               f"{NB}\tКран шаровой DN15 Т{S}\t6\tшт\tДёмка",
               f"{NOWN}\tСвой материал Т{S}\t5\tшт\tПетров"])
pv = api("POST", "/api/vs/foreign/quick/preview", {"text": T, "only": True}, VW)
ok("Только завести — просмотр: 4 строки, 2 новые заявки, своя в списке «own»", pv.get("ok") == 4 and pv.get("newReq") == 2 and pv.get("own") == [NOWN] and pv.get("only"), pv)
ok("Своя строка помечена own, не ошибка", any(r.get("own") and not r.get("err") for r in pv.get("rows", [])), pv.get("rows"))
w = api("POST", "/api/vs/foreign/quick", {"text": T, "only": True}, KL)
ok("Только завести — записано: 2 заявки, 3 позиции (DN15 сложен), свои пропущены", w.get("made") == {"req": 2, "item": 3} and w.get("own") == [NOWN] and w.get("rows") == [], w)
RA = get("requests", f"number='{NA}'"); RB = get("requests", f"number='{NB}'")
IB = get("request_items", f"request='{RB[0]['id']}'") if RB else []
ok("Новые заявки чужие, keeper «не указан» (не выдуман)", len(RA) == 1 and len(RB) == 1 and RA[0]["keeper"] == "не указан", (RA, RB))
ok("Позиции: заказано 12+6=18, выдано 0", len(IB) == 1 and IB[0]["qty_ordered"] == 18 and IB[0]["qty_issued"] == 0, IB)
ok("Журнал выдачи пуст для этих заявок (без выдачи)", not get("foreign_issues", f"number~'{P}'"))
ownR = get("requests", f"number='{NOWN}'"); ownI = get("request_items", f"request='{ownR[0]['id']}'")
ok("Своя заявка не задвоена и не тронута", len(ownR) == 1 and ownR[0]["keeper"] == "" and len(ownI) == 1 and ownI[0]["qty_issued"] == 0, (ownR, ownI))
w2 = api("POST", "/api/vs/foreign/quick", {"text": T, "only": True}, KL)
ok("Повторно «завести» то же — ничего нового (уже были 4)", w2.get("made") == {"req": 0, "item": 0} and w2.get("have") == 4, w2)
# выдача с режимом выдачи — своя тоже пропускается
w3 = api("POST", "/api/vs/foreign/quick", {"text": f"{NOWN}\tСвой материал Т{S}\t1\tшт\tПетров", "keeper": "Х"}, KL)
ok("С выдачей: строка своей заявки пропущена, свою не трогает", not w3.get("_err") and w3.get("own") == [NOWN] and get("request_items", f"request='{ownR[0]['id']}'")[0]["qty_issued"] == 0, w3)
# 🔎 по номеру
g = api("GET", "/api/vs/foreign/byno?no=" + q(NB), None, VW)
ok("🔎 по номеру: заявка и позиции (заказ/выдано/осталось)", g.get("request", {}).get("number") == NB and len(g.get("items", [])) == 1 and g["items"][0]["left"] == 18, g)
ok("🔎 своя заявка → понятный ответ", "ваша заявка" in api("GET", "/api/vs/foreign/byno?no=" + NOWN, None, KL).get("_body", ""))
ok("🔎 неизвестный № → «не найдена»", api("GET", "/api/vs/foreign/byno?no=999999", None, KL).get("_err") == 404)
ga = api("GET", "/api/vs/foreign/byno?no=" + NA, None, KL); IA = ga.get("items", [])
iss = api("POST", "/api/vs/foreign/byno", {"request": ga["request"]["id"], "keeper": "Каримов Т" + S, "date": "2026-12-12", "items": [{"item": IA[0]["id"], "qty": "150"}, {"item": IA[1]["id"], "qty": "40"}]}, KL)
ok("🔎 запись: 2 позиции, вторая больше заказа — записана (не запрет)", len(iss.get("rows", [])) == 2 and iss["rows"][1]["over"], iss)
FI = get("foreign_issues", f"number='{NA}'")
ok("Журнал: 2 записи, кладовщик, дата, позиции", len(FI) == 2 and all(x["keeper"] == "Каримов Т" + S and x["date"].startswith("2026-12-12") for x in FI), FI)
ga2 = api("GET", "/api/vs/foreign/byno?no=" + NA, None, KL)
ok("После записи: выдано 150, осталось 50", ga2["items"][0]["issued"] == 150 and ga2["items"][0]["left"] == 50, ga2)
ok("🔎 наблюдатель не пишет", api("POST", "/api/vs/foreign/byno", {"request": ga["request"]["id"], "items": [{"item": IA[0]["id"], "qty": "1"}]}, VW).get("_err") in (401, 403))
ok("🔎 пусто → понятная ошибка", "хотя бы у одной" in api("POST", "/api/vs/foreign/byno", {"request": ga["request"]["id"], "items": []}, KL).get("_body", ""))
# лимит
big = "\n".join(f"{P}9\tМатериал {i} Т{S}\t1\tшт\tX" for i in range(600))
pb = api("POST", "/api/vs/foreign/quick/preview", {"text": big, "only": True}, KL)
ok("600 строк: все в работе (раньше молча 500)", pb.get("ok") == 600 and not pb.get("cut"), {k: pb.get(k) for k in ("ok", "bad", "cut")})
# pošta: koren reči
node = subprocess.run(["node", "-e", f"globalThis.__hooks='{R}/pb_hooks';const W=require('{R}/pb_hooks/lib1995.js');const c={{wz:'заявка',wu:'упд',wf:'чужая'}};console.log([W.kindBySubj(c,'Чужие 7168'),W.kindBySubj(c,'чужих заявок'),W.kindBySubj(c,'Заявка 7015'),W.kindBySubj(c,'УПД 123')].join(','))"], capture_output=True, text=True)
ok("✉ «Чужие» и «чужих» = чужая; заявка/УПД как раньше", node.stdout.strip() == "fgn,fgn,zay,upd", node.stdout + node.stderr[:300])

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "r104kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    ok("«🚀 Быстро»: плитка «🔎 Выдача по чужой заявке» в стандартных", pg.evaluate("QK_DEF.includes('fgnum') && !!QK_ACT.fgnum"))
    pg.goto(B + "/#/foreign"); pg.wait_for_timeout(3000)
    ok("Экран: 🔎 Выдача по номеру первой карточкой", pg.query_selector("#fbcard") is not None and pg.evaluate("document.querySelector('#fbcard').compareDocumentPosition(document.querySelector('#fqcard'))&4"))
    ok("«Только завести» включено по умолчанию, поля «Кто выдал» скрыты, кнопка «ЗАВЕСТИ»", pg.is_checked("#fqonly") and not pg.is_visible("#fqk") and "ЗАВЕСТИ" in pg.inner_text("#fqok"))
    pg.fill("#fbn", NB); pg.press("#fbn", "Enter"); pg.wait_for_timeout(2000); t = pg.inner_text("#fbr")
    ok("🔎 Enter: позиция, заказ 18, осталось 18", ("Кран шаровой DN15 Т" + S) in t and "осталось 18" in t, t[:300])
    pg.fill("#fbk", "Ахмедов Т" + S); pg.fill("[data-fbq]", "20"); pg.wait_for_timeout(300)
    ok("Больше остатка — предупреждение, кнопка «(1 поз.)»", "Больше, чем осталось" in pg.inner_text("#fbw") and "1 поз." in pg.inner_text("#fbok"))
    pg.click("#fbok"); pg.wait_for_timeout(2500); t = pg.inner_text("#fbr")
    ok("После записи: выдано 20, «всё выдано», поле пустое", "выдано 20" in t and "всё выдано" in t and pg.input_value("[data-fbq]") == "", t[:300])
    ok("Журнал на экране показывает выдачу", ("Ахмедов Т" + S) in pg.inner_text("#fgl"))
    pg.fill("#fgt", f"{NA}\tКабель\t1\tм\tX"); pg.wait_for_timeout(1200)
    ok("Старое окно: таблица → подсказка «⚡ Быстрый ввод»", "Быстрый ввод" in pg.inner_text("#fgp") and pg.query_selector("#fgmv") is not None, pg.inner_text("#fgp"))
    pg.click("#fgmv"); pg.wait_for_timeout(1500)
    ok("➜ Перенести: текст в быстром вводе, старое окно пустое", NA in pg.input_value("#fqt") and pg.input_value("#fgt") == "")
    pg.fill("#fqt", f"{NOWN}\tСвой\t1\tшт\tX"); pg.wait_for_timeout(1500)
    ok("Быстрый ввод: своя заявка — «🔵 уже есть как ваши… дублей не будет»", "дублей не будет" in pg.inner_text("#fqp"), pg.inner_text("#fqp")[:300])
    pg.click("[data-fbo]") if pg.query_selector("[data-fbo]") else None; pg.wait_for_timeout(1500)
    ok("Открытые чужие: кнопка «🔎 Выдать» заполняет номер", pg.query_selector("[data-fbo]") is not None and pg.input_value("#fbn") != "")
    with pg.expect_download() as d: pg.click("#fgx")
    ss = zipfile.ZipFile(d.value.path()); xs = ss.read("xl/sharedStrings.xml").decode() if "xl/sharedStrings.xml" in ss.namelist() else ss.read("xl/worksheets/sheet1.xml").decode()
    ok("Ukrštanje: čist Excel sadrži izdavanja po broju (Каримов, Ахмедов)", ("Каримов Т" + S) in xs and ("Ахмедов Т" + S) in xs)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2500); pg.click('[data-rs="all"]'); pg.wait_for_timeout(1200); pg.fill("#rqq", "Свой объект Т" + S); pg.click("#rqb"); pg.wait_for_timeout(2000); t = pg.inner_text("#main")
    ok("Ukrštanje: u «Все» svoja je tu, zavedene tuđe nisu", NOWN in t and NA not in t and NB not in t, t[:300])
    pg.click('[data-rs="fgn"]'); pg.wait_for_timeout(1500); pg.fill("#rqq", ""); pg.click("#rqb"); pg.wait_for_timeout(2000); t = pg.inner_text("#main")
    ok("Ukrštanje: u «🤝 Чужие» su zavedene tuđe", NA in t and NB in t, t[:300])
    ok("Bez JS grešaka", not errs, errs)
    br.close()
print(f"\nИТОГ 1.9.104: {sum(1 for _, c in RES if c)} из {len(RES)}")
