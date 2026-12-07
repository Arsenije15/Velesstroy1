#!/usr/bin/env python3
# VELESSTROY 1.9.82 — «📷 Выдача по снимку»: окно проверки — ✕ строки, «＋ строка», «＋ Заявка» (номер вручную), поиск позиции по словам,
# исправленный текст «на снимке» → подбор заново; «✍ как рукопись» (Yandex handwritten) и причина, если Yandex не прочитал; текст снимка — исправить и разобрать;
# единицы не пересчитать → количество пустое в красной рамке
import json, os, io, time, uuid, base64, threading, urllib.request, urllib.parse, requests
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
def one(col, id_): return api("GET", f"/api/collections/{col}/records/{id_}", None, SU)
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
KL = T["kl"]; AD = T["admin"]
NA, NB = "8" + S, "9" + S
def mk(no, items):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Прораб " + no, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for m, qq, u in items]}, AD)
    rid = r.get("request"); return rid, {x["material"]: x["id"] for x in get("request_items", f"request='{rid}'")}
RA, IA = mk(NA, [("Арматура А500С 12 мм", 1.5, "т"), ("Сетка кладочная 50х50 ВР-1", 100, "шт"), ("Сетка сварная 100х100 4 мм", 40, "шт")])
RB, IB = mk(NB, [("Песок строительный мытый", 10, "м3")])
ok("Подготовка: заявки " + NA + " (арматура в т, 2 сетки) и " + NB + " (песок)", RA and RB and len(IA) == 3)
TXT = f"Заявка {NA}: Арматура 12 - 21 шт\nСетка кладочная 50х50 - 30 шт\nЗаявка 77{S[-4:]}: Песок - 2 м3"
P = api("POST", "/api/vs/issue/parse", {"text": TXT, "soft": True}, KL)
G = P.get("groups", [])
ar = G[0]["rows"][0] if G else {}
ok("Разбор: 2 заявки (вторая не найдена), 3 строки", len(G) == 2 and G[0]["req"] and not G[1]["req"] and P.get("rows") == 3, P)
ok("Арматура «21 шт» при заявке в «т» — не пересчитать: количество пустое, причина", ar.get("item") == IA["Арматура А500С 12 мм"] and ar.get("qty") is None and "21 шт" in ar.get("unitbad", "") and "т" in ar.get("unitbad", ""), ar)
ok("Сетка кладочная 30 шт — как раньше", G[0]["rows"][1]["qty"] == 30 and G[0]["rows"][1]["item"] == IA["Сетка кладочная 50х50 ВР-1"], G[0]["rows"][1])
P0 = api("POST", "/api/vs/issue/parse", {"text": "привет, как дела", "soft": True}, KL)
P1 = api("POST", "/api/vs/issue/parse", {"text": "привет, как дела"}, KL)
ok("Строк нет: окно всё равно открывается (с причиной); без soft — по-старому ошибка", P0.get("rows") == 0 and P0.get("reason") and P1.get("_err") == 400, (P0, P1))
gq = api("POST", "/api/vs/issue/req", {"no": NB}, KL); gx = api("POST", "/api/vs/issue/req", {"no": "55" + S}, KL)
ok("«＋ Заявка» по номеру: заявка и её позиции; нет такой — понятная ошибка", gq.get("req", {}).get("id") == RB and len(gq.get("items", [])) == 1 and gx.get("_err") == 404, (gq, gx))
r1 = api("POST", "/api/vs/issue/row", {"request": RA, "text": "сетка сварная 100х100 - 12 шт"}, KL)
r2 = api("POST", "/api/vs/issue/row", {"request": RA, "text": "арматура 12 мм - 300 кг"}, KL)
r3 = api("POST", "/api/vs/issue/row", {"request": RA, "text": "сетка кладочная"}, KL)
ok("Исправили строку «на снимке» → подбор заново: сварная 12 шт; арматура 300 кг → 0,3 т; без количества — подсказка", r1.get("item") == IA["Сетка сварная 100х100 4 мм"] and r1.get("qty") == 12 and r2.get("qty") == 0.3 and "300 кг" in r2.get("conv", "") and r3.get("item") == IA["Сетка кладочная 50х50 ВР-1"] and r3.get("qty") is None and any("количества" in w for w in r3.get("warn", [])), (r1, r2, r3))
# --- Yandex (мок): печатная модель не нашла «Заявка …» → рукописная; «как рукопись»; 403 → причина
CALLS = []; MODE = {"m": "ok"}
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, o): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body.get("model"))
        if MODE["m"] == "403": return self._send(403, {"error": "forbidden"})
        if body.get("model") == "handwritten": return self._send(200, {"result": {"textAnnotation": {"fullText": f"Заявка {NA}: Сетка кладочная 50х50 - 20 шт"}}})
        return self._send(200, {"result": {"textAnnotation": {"fullText": "неразборчиво 12.12"}}})
srv = HTTPServer(("127.0.0.1", 8094), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1gis" + S + "abcde", "key": "AQVNisKey_" + S + "_abcdefghijklmnopqrstu", "base": "http://127.0.0.1:8094/v1", "ocr_base": "http://127.0.0.1:8094"}, AD)
def jpg():
    im = Image.new("RGB", (900, 500), "white"); d = ImageDraw.Draw(im); d.text((20, 20), "zayavka", fill="black"); b = io.BytesIO(); im.save(b, "JPEG"); return b.getvalue()
def upl(): return requests.post(B + "/api/collections/request_ocr/records", headers={"Authorization": KL}, proxies={"http": None}, data={"uploaded_by": uid(KL)}, files={"file": ("hand.jpg", jpg(), "image/jpeg")}).json()
CALLS.clear(); Ph = api("POST", "/api/vs/issue/parse", {"upload": upl()["id"], "soft": True}, KL)
ok("Снимок: печатная модель не нашла «Заявка …» → сама прочитала рукописной (Yandex handwritten), 1 строка", CALLS[:2] == ["page", "handwritten"] and Ph.get("src") == "yandex" and "handwritten" in Ph.get("info", {}).get("model", []) and Ph.get("rows") == 1, (CALLS, Ph.get("src"), Ph.get("rows"), Ph.get("info")))
UP = upl()["id"]; CALLS.clear(); Pk = api("POST", "/api/vs/issue/parse", {"upload": UP, "hand": True, "soft": True}, KL)
ok("«✍ Прочитать как рукопись» — сначала рукописная модель", CALLS and CALLS[0] == "handwritten" and Pk.get("rows") == 1 and Pk.get("upload") == UP, (CALLS, Pk.get("rows")))
MODE["m"] = "403"; Pf = api("POST", "/api/vs/issue/parse", {"upload": upl()["id"], "soft": True}, KL)
ok("Yandex отказал (403) → читает сервер, а в окне — причина: «нужна роль ai.vision.user»", Pf.get("src") == "tesseract" and "ai.vision.user" in Pf.get("info", {}).get("yandex", "") and "ai.vision.user" in (Pf.get("reason") or "") + Pf.get("info", {}).get("yandex", ""), (Pf.get("src"), Pf.get("info"), Pf.get("reason")))
MODE["m"] = "ok"
# ---------- UI ----------
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1280, "height": 950}, locale="ru-RU").new_page()
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.evaluate(f"issueFromText({json.dumps(TXT, ensure_ascii=False)})"); pg.wait_for_timeout(1500)
    ok("Окно: 2 заявки, 3 строки; у ненайденной — поле «правильный № заявки»", pg.locator("#modal [data-ig]").count() == 2 and pg.locator("#modal [data-ir]").count() == 3 and pg.locator('#modal [data-ign="1"]').count() == 1, pg.inner_text("#modal")[:300])
    a0 = pg.locator('#modal [data-ir="0:0"]')
    ok("Арматура: количество пустое в красной рамке, «единицы не пересчитать: в тексте 21 шт, в заявке — т»", pg.input_value('#modal [data-ir="0:0"] [data-k="qty"]') == "" and "solid" in pg.evaluate("document.querySelector('#modal [data-ir=\"0:0\"] [data-k=\"qty\"]').style.border") and "единицы не пересчитать" in a0.inner_text(), a0.inner_text())
    pg.fill('#modal [data-ir="0:0"] [data-k="qty"]', "0,5")
    # исправили текст строки 2 → подбор заново
    pg.fill('#modal [data-ir="0:1"] [data-k="text"]', "Сетка кладочная 50х50 - 25 шт"); pg.press('#modal [data-ir="0:1"] [data-k="text"]', "Enter"); pg.wait_for_timeout(1200)
    ok("Исправил «на снимке» → количество подобралось заново (25)", pg.input_value('#modal [data-ir="0:1"] [data-k="qty"]') == "25", pg.input_value('#modal [data-ir="0:1"] [data-k="qty"]'))
    # «＋ строка» + поиск позиции по словам
    pg.click('#modal [data-igr="0"]'); pg.wait_for_timeout(300)
    pg.click('#modal [data-ir="0:2"] [data-k="itq"]'); pg.fill('#modal [data-ir="0:2"] [data-k="itq"]', "100х100 сварная"); pg.wait_for_timeout(300)
    dd = pg.inner_text('#modal [data-ir="0:2"] [data-k="dd"]')
    ok("«＋ строка» → поиск позиции по словам в любом порядке: «100х100 сварная» → только «Сетка сварная»", "Сетка сварная" in dd and "кладочная" not in dd, dd)
    pg.locator('#modal [data-ir="0:2"] [data-k="dd"] [data-ddv]:not([data-ddv=""])').first.dispatch_event("mousedown"); pg.wait_for_timeout(300)
    ok("Выбрал → позиция и количество = остаток (40)", pg.input_value('#modal [data-ir="0:2"] [data-k="itq"]').startswith("Сетка сварная") and pg.input_value('#modal [data-ir="0:2"] [data-k="qty"]') == "40", (pg.input_value('#modal [data-ir="0:2"] [data-k="itq"]'), pg.input_value('#modal [data-ir="0:2"] [data-k="qty"]')))
    # ✕ строка
    pg.click('#modal [data-igr="0"]'); pg.wait_for_timeout(200); n0 = pg.locator("#modal [data-ir]").count()
    pg.click('#modal [data-ir="0:3"] [data-k="del"]'); pg.wait_for_timeout(200)
    ok("✕ убирает строку", pg.locator("#modal [data-ir]").count() == n0 - 1, (n0, pg.locator("#modal [data-ir]").count()))
    # ненайденная заявка → правильный номер → найдено и строка подобрана
    pg.fill('#modal [data-ign="1"]', NB); pg.click('#modal [data-igf="1"]'); pg.wait_for_timeout(1500)
    ok("Не найдена → вписал № " + NB + " → «Найти»: заявка найдена, «Песок - 2 м3» подобран (2)", ("№ " + NB) in pg.inner_text('#modal [data-ig="1"]') and pg.input_value('#modal [data-ir="1:0"] [data-k="qty"]') == "2", pg.inner_text('#modal [data-ig="1"]')[:300])
    # «＋ Заявка» вручную
    pg.fill("#isnno", NB); pg.click("#isnadd"); pg.wait_for_timeout(1000)
    ok("«＋ Заявка» с той же заявкой — добавилась строка в неё (не вторая карточка)", pg.locator("#modal [data-ig]").count() == 2 and pg.locator('#modal [data-ig="1"] [data-ir]').count() == 2, pg.locator("#modal [data-ig]").count())
    pg.click('#modal [data-ir="1:1"] [data-k="del"]'); pg.wait_for_timeout(200)
    pg.click("#isok"); pg.wait_for_timeout(2500)
    it = {x["id"]: x["qty_issued"] for x in get("request_items", f"request='{RA}' || request='{RB}'")}
    ok("«Выдать»: арматура 0,5 т, кладочная 25, сварная 40, песок 2", [it[IA["Арматура А500С 12 мм"]], it[IA["Сетка кладочная 50х50 ВР-1"]], it[IA["Сетка сварная 100х100 4 мм"]], it[IB["Песок строительный мытый"]]] == [0.5, 25, 40, 2], it)
    ok("…итог: «✅ Выдано» по двум заявкам", "Выдано" in pg.inner_text("#modal") and pg.inner_text("#modal").count("Заявка №") == 2, pg.inner_text("#modal")[:300])
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # строк нет → текст: исправить и разобрать заново
    pg.evaluate("issueFromText('бла-бла без заявки')"); pg.wait_for_timeout(1200)
    ok("Строк нет: окно с причиной и открытым полем текста", pg.locator("#istd[open]").count() == 1 and "Не нашёл строк" in pg.inner_text("#iswarn") and pg.locator("#modal [data-ir]").count() == 0, pg.inner_text("#modal")[:300])
    pg.fill("#istxt", f"Заявка {NA}: Сетка кладочная 50х50 - 5 шт"); pg.click("#isre"); pg.wait_for_timeout(1500)
    ok("Исправил текст → «Разобрать заново» → строка появилась (5 шт)", pg.locator("#modal [data-ir]").count() == 1 and pg.input_value('#modal [data-ir="0:0"] [data-k="qty"]') == "5", pg.inner_text("#modal")[:300])
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # снимок: рукопись и причина
    MODE["m"] = "403"
    with open("/tmp/hand82.jpg", "wb") as f: f.write(jpg())
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2000); pg.set_input_files("#rqIssF", "/tmp/hand82.jpg")
    t0 = time.time()
    while time.time() - t0 < 60 and not pg.locator("#isok").count(): pg.wait_for_timeout(500)
    ok("Снимок, Yandex отказал: в окне «Yandex не прочитал: … ai.vision.user», поле текста открыто, кнопка «✍ Прочитать как рукопись»", "ai.vision.user" in pg.inner_text("#issrc") and pg.locator("#istd[open]").count() == 1 and pg.locator("#ishand").count() == 1, pg.inner_text("#modal")[:400] if pg.locator("#modal").count() else "нет окна")
    MODE["m"] = "ok"; CALLS.clear(); pg.click("#ishand"); t0 = time.time()
    while time.time() - t0 < 60 and not pg.locator("#modal [data-ir]").count(): pg.wait_for_timeout(500)
    ok("«✍ Прочитать как рукопись» → Yandex (рукописный), строка «Сетка кладочная 20 шт»", CALLS and CALLS[0] == "handwritten" and pg.locator("#modal [data-ir]").count() == 1 and pg.input_value('#modal [data-ir="0:0"] [data-k="qty"]') == "20" and "рукописный" in pg.inner_text("#issrc"), (CALLS, pg.inner_text("#issrc")))
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    pm = br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU", is_mobile=True, has_touch=True).new_page(); pm.on("pageerror", lambda e: errs.append(str(e)))
    pm.goto(B + "/"); pm.fill("#li", "kl"); pm.fill("#lp", "Passw0rd1234"); pm.click("#lb"); pm.wait_for_timeout(2500)
    if pm.locator("#tun").count() and pm.locator("#tunx").count(): pm.click("#tunx")
    pm.evaluate(f"issueFromText({json.dumps(TXT, ensure_ascii=False)})"); pm.wait_for_timeout(1500)
    ok("Телефон: окно без горизонтальной прокрутки", pm.evaluate("document.documentElement.scrollWidth<=innerWidth+1") and pm.locator("#modal [data-ir]").count() == 3, pm.evaluate("document.documentElement.scrollWidth"))
    br.close()
api("POST", "/api/vs/ai/config", {"off": True}, AD)
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.82: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
