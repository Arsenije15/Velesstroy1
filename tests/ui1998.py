#!/usr/bin/env python3
# VELESSTROY 1.9.98 — «⚡ Быстро закрыть»: несколько заявок подряд, одно окно на заявку (выдано / заказано, фото подписанной, «Закрыть и дальше»).
# Вход: поле в «Заявках», «Поиск по всему» («закрой заявку 7221»), команда, плитка «🚀 Быстро», помощник («zatvori 7015 i 7020»).
import json, os, io, time, threading, urllib.request, urllib.error, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def one(col, i): return api("GET", f"/api/collections/{col}/records/{i}", None, SU)
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL = user("q98adm", "admin"), user("q98kl", "storekeeper")
def mk(no, items, issue):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Петров " + S, "handed": True,
        "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, KL)
    rid = r.get("request"); its = sorted(get("request_items", f"request='{rid}'"), key=lambda x: x["sort"])
    for it, qv in zip(its, issue):
        if qv: api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": str(qv)}, KL)
    return rid
A, Bn, C, D, E = ("81" + S, "82" + S, "83" + S, "84" + S, "85" + S)
RA = mk(A, [("Арматура А500С d12", 1.5, "т"), ("Сетка кладочная 50х50", 120, "м2")], [1.5, 120])
RB = mk(Bn, [("Проволока вязальная", 25, "кг"), ("Дюбель 8х60", 100, "шт")], [20, 100])
RC = mk(C, [("Цемент М500", 10, "меш")], [10])
RD = mk(D, [("Песок речной", 3, "т")], [3])
RE = mk(E, [("Щебень", 5, "т")], [5])
ok("Podešavanje: 5 zahteva (A, D, E sve izdato; B 20 od 25 kg; C bez fotografije)", all([RA, RB, RC, RD, RE]))
from PIL import Image
im = io.BytesIO(); Image.new("RGB", (900, 1200), (230, 230, 230)).save(im, "JPEG"); open("/tmp/q98.jpg", "wb").write(im.getvalue())

# ---------- lažni AI (Yandex) za pomoćnika ----------
TOOLRES = []; PLAN = {}
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, o): b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); msgs = body.get("messages", []); last = msgs[-1]
        user_ = [m for m in msgs if m["role"] == "user"][-1]["content"]
        if last["role"] == "tool": TOOLRES.append(json.loads(last["content"])); return self._send({"choices": [{"message": {"role": "assistant", "content": "готово"}}]})
        if "Перепиши запрос" in (msgs[0].get("content") or ""): return self._send({"choices": [{"message": {"role": "assistant", "content": "?"}}]})
        for k, (name, args) in PLAN.items():
            if k in user_: return self._send({"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        return self._send({"choices": [{"message": {"role": "assistant", "content": "не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8096), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1g98" + S + "abcde", "key": "AQVN98Key_" + S + "_abcdefghijklmnopqrstu", "base": "http://127.0.0.1:8096/v1"}, ADM)
PLAN["zatvori dve"] = ("close_request", {"number": D + ", " + E})
a = api("POST", "/api/vs/ai/ask", {"text": "zatvori dve: " + D + " i " + E}, ADM)
qa = [x for x in a.get("actions", []) if x.get("type") == "quick_close"]
ok("Pomoćnik «zatvori 84… i 85…» → dugme «⚡ Быстро закрыть» sa oba broja", qa and qa[0].get("nos") == [D, E], a)
PLAN["zatvori jednu"] = ("close_request", {"number": A})
a = api("POST", "/api/vs/ai/ask", {"text": "zatvori jednu " + A}, ADM)
ok("Pomoćnik za jedan broj: i «⚡ Быстро закрыть» i staro «✅ по шагам»", any(x.get("type") == "quick_close" for x in a.get("actions", [])) and any(x.get("type") == "close_req" for x in a.get("actions", [])), a.get("actions"))

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "q98kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    c = pg.evaluate("[cmdParse('закрой заявку 7221'), cmdParse('zatvori 7015 i 7020'), cmdParse('закрытые заявки'), cmdParse('пропуск 7015')].map(x=>x&&x.kind+':'+(x.nos||[]).join(','))")
    ok("Komanda: «закрой заявку 7221» i «zatvori 7015 i 7020» → brzo zatvaranje; «закрытые заявки» i «пропуск» — kao ranije", c[0] == "qclose:7221" and c[1] == "qclose:7015,7020" and not c[2].startswith("qclose") and c[3].startswith("pass"), c)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2500)
    ok("«Заявки»: polje «⚡ Закрыть» i dugme", pg.is_visible("#rqqc") and pg.is_visible("#rqqcb"))
    pg.fill("#rqqc", f"{A}, {Bn}, {C}, 99999{S}, {A}"); pg.click("#rqqcb"); pg.wait_for_selector("#qcok", timeout=20000); pg.wait_for_timeout(500)
    t = pg.inner_text("#modal")
    ok("Prozor 1 od 3 (duplikat brojeva se ne ponavlja): № A, sve izdato, «нужно фото», «Закрыть и дальше → № B»", f"Закрыть № {A}" in t and "1 из 4" in t and "Всё выдано полностью" in t and "нужно фото" in t and f"дальше → № {Bn}" in t, t[:400])
    pg.click("#qcok"); pg.wait_for_timeout(800)
    ok("Bez fotografije: upozorenje (1.9.102 — ne zabrana), zahtev ostaje otvoren posle prvog klika", "Нет фото подписанной заявки" in pg.inner_text("#qcer") and one("requests", RA)["status"] == "open")
    pg.set_input_files("#qcph", "/tmp/q98.jpg"); pg.wait_for_timeout(800); pg.click("#qcok"); pg.wait_for_timeout(2500)
    ok("Sa fotografijom: A zatvoren, fotografija «close» sačuvana", one("requests", RA)["status"] == "closed" and len(get("request_files", f"request='{RA}' && kind='close'")) == 1)
    pg.wait_for_selector("#qcok", timeout=20000); t = pg.inner_text("#modal")
    ok("Prozor 2: B — žuto «не выдано 5», «закрыть так»", f"Закрыть № {Bn}" in t and "не выдано 5" in t and "закрыть так" in t, t[:500])
    pg.set_input_files("#qcph", "/tmp/q98.jpg"); pg.wait_for_timeout(800); pg.click("#qcok"); pg.wait_for_timeout(800)
    ok("Nije štiklirano «закрыть так» → upozorenje, B ostaje otvoren", "закрыть так" in pg.inner_text("#qcer") and one("requests", RB)["status"] == "open")
    pg.check("#qcso"); pg.check("#qclo"); pg.click("#qcok"); pg.wait_for_timeout(2500)
    rb = one("requests", RB); lo = get("leftovers", f"request='{RB}'")
    ok("B zatvoren «так», komentar, neizdato 5 kg → «Невыданное по заявкам»", rb["status"] == "closed" and "не полностью" in rb.get("close_comment", "") and len(lo) == 1 and lo[0]["qty"] == 5, (rb.get("status"), rb.get("close_comment"), lo))
    pg.wait_for_selector("#qcsk", timeout=20000); pg.click("#qcsk"); pg.wait_for_timeout(1500)
    t = pg.inner_text("#modal")
    ok("Kraj: zatvoreno A, B; preskočeno C (пропущена), 99999 (не найдена); dugme «📦 Ном. №»", "итог" in t and A in t and Bn in t and f"№ {C} — пропущена" in t and "не найдена" in t and pg.is_visible("#qcni"), t[:500])
    ok("C ostaje otvoren (nema fotografije — preskočen)", one("requests", RC)["status"] == "open")
    ok("ukrštanje dnevnik: «Заявка № … закрыта» za A i B", sum(1 for x in get("activity_log", 'action = "request_close"') if (A in x["summary"] or Bn in x["summary"])) == 2, "")
    pg.click("#qcni"); pg.wait_for_timeout(2000)
    ok("ukrštanje 1.9.93: «📦 Ном. № и откуда взято» za zatvoreni A", "Ном. № и откуда взято" in pg.inner_text("#modal"), pg.inner_text("#modal")[:200])
    pg.evaluate("closeModal()")
    # «Поиск по всему»: «закрой заявку D»
    pg.goto(B + "/#/find"); pg.wait_for_timeout(1500); pg.fill("#fndq", "закрой заявку " + D); pg.wait_for_timeout(1200)
    ok("Pretraga: dok kucaš — podsetnik «Enter — быстро закрыть», bez «Ничего не найдено»", "быстро закрыть" in pg.inner_text("#fndr") and "Ничего не найдено" not in pg.inner_text("#main"), pg.inner_text("#fndr")[:200])
    pg.press("#fndq", "Enter"); pg.wait_for_selector("#qcok", timeout=20000)
    ok("Pretraga Enter → prozor «⚡ Закрыть № D»", f"Закрыть № {D}" in pg.inner_text("#modal"))
    pg.set_input_files("#qcph", "/tmp/q98.jpg"); pg.wait_for_timeout(800); pg.click("#qcok"); pg.wait_for_timeout(2500)
    ok("D zatvoren iz pretrage", one("requests", RD)["status"] == "closed")
    pg.evaluate("closeModal()")
    # link «#/find/закрой заявку E» (kao na slici) — odmah prozor
    pg.goto(B + "/#/find/" + q("закрой заявку " + E)); pg.wait_for_selector("#qcok", timeout=20000)
    ok("Link «#/find/закрой заявку …» (kao na Arsinoj slici) → odmah prozor, ne pretraga", f"Закрыть № {E}" in pg.inner_text("#modal"))
    pg.click("#qcsk"); pg.wait_for_timeout(1200); pg.evaluate("closeModal()")
    # već zatvoren
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2000); pg.fill("#rqqc", A); pg.click("#rqqcb"); pg.wait_for_timeout(2500)
    ok("Već zatvoren zahtev → odmah u itogu «уже закрыта»", "уже закрыта" in pg.inner_text("#modal"), pg.inner_text("#modal")[:300])
    pg.evaluate("closeModal()")
    ok("Pločica «⚡ Быстро закрыть заявки» postoji na «🚀 Быстро»", pg.evaluate("!!QK_ACT.qclose && QK_DEF.includes('qclose')"))
    ok("UI: bez grešaka JavaScript", not errs, errs)
    br.close()
srv.shutdown()
print("\nИТОГ 1.9.98: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
