#!/usr/bin/env python3
# VELESSTROY 1.9.77
# — диаметр: f18 = ф18 = Ø18 = d18 = д18 = «18 мм» = «18-А500С» = «А500С 18» = «арматура 18»; 180 и 1800 — не 18 (помощник: выдача, «где есть», приход; программа: поиск, фильтр заявок)
# — «📊 Excel» под ответом помощника: полная таблица (все строки), цветная
import json, os, time, threading, urllib.request, urllib.parse, datetime, base64, io
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
import openpyxl
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]; TG = "мт" + S; SL = "".join("абвгдежзик"[int(c)] for c in S)
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
KL = T["kl"]; AD = T["admin"]
def mk(no, who, items):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": who, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, KL)
    rid = r.get("request"); return rid, get("request_items", f"request='{rid}'")
def issue(items, name, qty): it = [x for x in items if x["material"] == name]; return api("POST", "/api/vs/request/issue", {"item": it[0]["id"], "qty_issued": str(qty)}, KL) if it else None
GOOD = ["Арматура А500С ф18 " + TG, "Арматура d18 А500С " + TG, "Сталь арматурная 18-А500С " + TG, "Арматура Ø18 " + TG, "Арматура А500С 18 " + TG]
BAD = ["Арматура А500С ф180 " + TG, "Арматура ф1800 " + TG, "Арматура 12 А500С " + TG]
R1, I1 = mk("АР1-" + S, "Арматуркин " + SL, [(GOOD[0], 2, "т"), (BAD[0], 1, "т"), (BAD[2], 3, "т")])
R2, I2 = mk("АР2-" + S, "Арматуркин " + SL, [(GOOD[1], 1.5, "т"), (GOOD[2], 0.5, "т"), (BAD[1], 1, "т")])
R3, I3 = mk("АР3-" + S, "Прутиков " + S, [(GOOD[3], 0.3, "т"), (GOOD[4], 0.2, "т"), ("Труба 18х2 " + TG, 5, "м")])
issue(I1, GOOD[0], 2); issue(I1, BAD[0], 1); issue(I1, BAD[2], 3); issue(I2, GOOD[1], 1); issue(I3, GOOD[3], 0.3); issue(I3, GOOD[4], 0.2)
ok("Данные: 3 заявки, 5 позиций Ø18 разными словами, ф180 / ф1800 / 12 / труба 18х2 — для проверки", R1 and R2 and R3 and len(I1) == 3 and len(I2) == 3 and len(I3) == 3)

# ---------- мок модели ----------
CALLS = []; TOOLRES = []; PLAN = {}
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, o): b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body)
        msgs = body.get("messages", []); last = msgs[-1]; user = [m for m in msgs if m["role"] == "user"][-1]["content"]
        if last["role"] == "tool": TOOLRES.append(json.loads(last["content"])); return self._send({"choices": [{"message": {"role": "assistant", "content": "готово"}}]})
        for k, (name, args) in PLAN.items():
            if k in user: return self._send({"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        return self._send({"choices": [{"message": {"role": "assistant", "content": "не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8097), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1g77" + S + "abcde", "key": "AQVN77Key_" + S + "_abcdefghijklmnopqrstu", "base": "http://127.0.0.1:8097/v1"}, AD)
def ask(txt, tool, args):
    PLAN.clear(); PLAN["вызови " + tool] = (tool, args); n = len(TOOLRES)
    a = api("POST", "/api/vs/ai/ask", {"text": "вызови " + tool + ": " + txt}, AD); return a, (TOOLRES[-1] if len(TOOLRES) > n else {})
def mats(r): return sorted(m.split(" — ")[0] for g in r.get("requests", []) for m in g.get("issued_materials", []))

# ================= 1) выдача: material_issues =================
a1, r1 = ask("вся арматура ф18 по всем заявкам", "material_issues", {"query": "арматура ф18 " + TG})
ok("«арматура ф18»: 3 заявки, позиций 5 — ф18, d18, 18-А500С, Ø18, А500С 18", r1.get("requests_total") == 3 and r1.get("positions_total") == 5, (r1.get("requests_total"), r1.get("positions_total")))
ok("…ф180, ф1800, «12 А500С», «труба 18х2» — не попали", not any(b in json.dumps(r1, ensure_ascii=False) for b in ("ф180 ", "ф1800 ", "12 А500С " + TG, "Труба 18х2")), mats(r1))
ok("Ответ модели знает: «Ø18 мм — ф18 = f18 = Ø18 = d18 = д18 … 180, 1800 — не берутся» (поле diameter)", "ф18 = f18 = Ø18 = d18 = д18" in r1.get("diameter", "") and "180, 1800" in r1.get("diameter", ""), r1.get("diameter"))
ok("Выдано по единицам: 3,5 т (2 + 1 + 0,3 + 0,2), заказано 4,5 т", any(x["unit"] == "т" and abs(x["issued"] - 3.5) < 1e-6 and abs(x["ordered"] - 4.5) < 1e-6 for x in r1.get("totals", [])), r1.get("totals"))
t1 = (a1.get("tables") or [{}])[0]
ok("В ответе — таблица для Excel: kind=issues, 5 строк (все, не 40 заявок), заголовок с запросом", t1.get("kind") == "issues" and t1.get("count") == 5 and len(t1.get("rows", [])) == 5 and "арматура ф18" in t1.get("title", ""), {k: t1.get(k) for k in ("kind", "count", "title")})
ok("Строка таблицы: № заявки, дата, статус, объект, заявитель, материал, ед., заказано, выдано", all(k in (t1.get("rows") or [{}])[0] for k in ("no", "date", "status", "object", "applicant", "material", "unit", "ordered", "issued")))
for qv in ["арматура f18", "арматура Ø18", "арматура d18", "арматура д18", "арматура 18 мм", "арматура 18", "арматура диаметром 18"]:
    _, rv = ask(qv, "material_issues", {"query": qv + " " + TG})
    ok(f"«{qv}» — те же 5 позиций", rv.get("positions_total") == 5, (rv.get("positions_total"), rv.get("error"), mats(rv)))
_, r180 = ask("арматура 180", "material_issues", {"query": "арматура ф180 " + TG})
ok("«арматура ф180» — только ф180 (1 позиция), 18 и 1800 не попали", r180.get("positions_total") == 1 and "ф180 " in json.dumps(r180, ensure_ascii=False), mats(r180))
_, r12 = ask("арматура 12", "material_issues", {"query": "арматура ф12 " + TG})
ok("«арматура ф12» — «Арматура 12 А500С» (1)", r12.get("positions_total") == 1, mats(r12))
_, rall = ask("вся арматура", "material_issues", {"query": "арматура " + TG})
ok("Перекрёстно: без диаметра — вся арматура (8 позиций), как раньше", rall.get("positions_total") == 8 and not rall.get("diameter"), rall.get("positions_total"))
_, rp = ask("ф18 без слова арматура", "material_issues", {"query": "ф18 " + TG})
ok("Только «ф18» (без «арматура») — тоже 5", rp.get("positions_total") == 5, rp.get("positions_total"))
# ================= 2) «где есть»: search_material =================
api("POST", "/api/collections/mpz_stock/records", {"name": "Арматура d18 А500С " + TG, "unit": "т", "qty_end": 7, "warehouse": "Основной", "period": "2026-12", "search_lc": ("арматура d18 а500с " + TG).lower()}, SU)
api("POST", "/api/collections/mpz_stock/records", {"name": "Арматура ф180 " + TG, "unit": "т", "qty_end": 9, "warehouse": "Основной", "period": "2026-12", "search_lc": ("арматура ф180 " + TG).lower()}, SU)
a2, r2 = ask("где есть арматура ф18", "search_material", {"query": "арматура ф18 " + TG})
op = r2.get("open_requests", []); mz = r2.get("mpz", [])
ok("search_material «арматура ф18»: открытые заявки — 5 позиций Ø18, без ф180/ф1800", len(op) == 5 and not any("ф180" in x["material"] for x in op), [x["material"] for x in op])
ok("…МПЗ: «Арматура d18 А500С» есть, «ф180» — нет", [x["name"] for x in mz] == ["Арматура d18 А500С " + TG], [x["name"] for x in mz])
t2 = (a2.get("tables") or [{}])[0]
ok("Таблица «Где есть»: kind=search, строки с «Где» (МПЗ, открытая заявка)", t2.get("kind") == "search" and any(x["where"].startswith("МПЗ") for x in t2.get("rows", [])) and any(x["where"].startswith("Открытая заявка") for x in t2.get("rows", [])), t2.get("rows", [])[:3])
# ================= 3) приход =================
mkU = lambda no, items: api("POST", "/api/collections/upd_docs/records", {"number": no, "supplier": "ООО Арм " + S, "status": "new", "date": "2026-11-20", "items": items}, SU)
u1 = mkU("А77-" + S, [{"name": "Арматура А500С ф18 " + TG, "qty": 4, "unit": "т"}, {"name": "Арматура А500С ф180 " + TG, "qty": 2, "unit": "т"}, {"name": "Сталь арматурная 18-А500С " + TG, "qty": 1, "unit": "т"}])
a3, r3 = ask("сколько пришло арматуры ф18", "material_arrivals", {"query": "арматура ф18 " + TG, "days": 30})
ok("material_arrivals «арматура ф18»: 2 строки, 5 т (ф18 + 18-А500С), ф180 — нет", r3.get("count") == 2 and any(abs(x["qty"] - 5) < 1e-6 for x in r3.get("totals", [])) and "ф180" not in json.dumps(r3, ensure_ascii=False), (r3.get("count"), r3.get("totals"), u1.get("_err")))
t3 = (a3.get("tables") or [{}])[0]
ok("Таблица прихода: kind=arrivals, 2 строки", t3.get("kind") == "arrivals" and t3.get("count") == 2, t3.get("count"))
ar = api("GET", "/api/vs/arrivals?q=" + q("арматура ф18 " + TG) + "&days=30", None, KL)
ok("Экран «Приход» (без помощника): ф18 — те же 2 строки, служебного _all нет", ar.get("count") == 2 and "_all" not in ar and ar.get("diameter"), {k: ar.get(k) for k in ("count", "diameter")})
# ================= 4) заявки человека =================
a4, r4 = ask("что получил Арматуркин", "person_requests", {"name": "Арматуркин " + SL, "only_received": False})
t4 = (a4.get("tables") or [{}])[0]
ok("Заявки человека: таблица kind=person — выданные позиции его заявок (АР1, АР2)", t4.get("kind") == "person" and {"АР1-" + S, "АР2-" + S} <= set(x["no"] for x in t4.get("rows", [])) and ("АР3-" + S) not in set(x["no"] for x in t4.get("rows", [])) and t4.get("count", 0) >= 4, t4.get("rows", [])[:2])
ok("Перекрёстно: под обычным вопросом без таблицы (справочник) — кнопки нет", not (ask("как закрыть заявку", "app_help", {"topic": "закрыть заявку"})[0].get("tables")))

# ================= 5) UI =================
errs = []
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", accept_downloads=True); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    W = pg.evaluate("""()=>[wmatch('арматура ф18','Арматура d18 А500С'),wmatch('ф18','Арматура ф180'),wmatch('Ø18','Сталь арматурная 18-А500С'),wmatch('d18','Арматура ф1800'),wmatch('арматура 18мм','Арматура А500С 18'),wmatch('f18','Арматура 12 А500С')]""")
    ok("Поиск в программе: «арматура ф18» находит d18, «Ø18» — 18-А500С, «18мм» — А500С 18; ф180, ф1800, 12 — нет", W == [True, False, True, False, True, False], W)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    if pg.locator("#rqm").count():
        pg.fill("#rqq", ""); pg.fill("#rqm", "арматура ф18 " + TG); pg.click("#rqb"); pg.wait_for_timeout(2500)
        lt = pg.locator("#rql").inner_text()
        ok("Заявки → фильтр по материалу «арматура ф18»: АР1, АР2, АР3 (Ø18 записан по-разному)", all(("АР%d-" % k + S) in lt for k in (1, 2, 3)), lt[:300])
        pg.fill("#rqm", "арматура ф1800 " + TG); pg.click("#rqb"); pg.wait_for_timeout(2500); lt2 = pg.locator("#rql").inner_text()
        ok("…«арматура ф1800» — только АР2 (там ф1800), АР1/АР3 — нет", ("АР2-" + S) in lt2 and ("АР1-" + S) not in lt2 and ("АР3-" + S) not in lt2, lt2[:300])
        pg.fill("#rqm", ""); pg.click("#rqb"); pg.wait_for_timeout(800)
    else:
        ok("Фильтр по материалу на странице заявок есть", False, "нет #rqm")
    # помощник → «📊 Excel»
    PLAN.clear(); PLAN["вызови material_issues"] = ("material_issues", {"query": "арматура ф18 " + TG})
    pg.evaluate("cmdOpen('')"); pg.wait_for_timeout(400); pg.fill("#cmdki", "вызови material_issues: вся арматура ф18"); pg.keyboard.press("Enter"); pg.wait_for_timeout(3500)
    bx = pg.locator("#cmdkc [data-aix]")
    ok("Под ответом помощника — кнопка «📊 Excel: Выдача по заявкам … · 5 стр.»", bx.count() == 1 and "Excel" in bx.inner_text() and "5 стр." in bx.inner_text(), bx.inner_text() if bx.count() else pg.locator("#cmdkc").inner_text()[:300])
    if bx.count():
        with pg.expect_download() as dl: bx.click()
        fp = "/tmp/u77.xlsx"; dl.value.save_as(fp); fn = dl.value.suggested_filename
        wb = openpyxl.load_workbook(fp); ws = wb.active
        hdr = [ws.cell(4, c).value for c in range(1, 15)]
        rows_ = [[ws.cell(r, c).value for c in range(1, 15)] for r in range(5, 10)]
        ok("Excel: файл Vydacha_…xlsx, лист «Выдача по заявкам», заголовок с запросом, строка про Ø18", fn.startswith("Vydacha_") and ws.title == "Выдача по заявкам" and "арматура ф18" in str(ws["A1"].value) and "ф18 = f18" in str(ws["A3"].value), (fn, ws.title, ws["A1"].value, ws["A3"].value))
        ok("Excel: шапка — № заявки, Дата, Статус, Закрыта, Объект, Заявитель, Материал, Шифр РД, Ед., Заказано, Выдано, Не выдано, Дата выдачи, Где лежало", hdr == ["№ заявки", "Дата заявки", "Статус", "Закрыта", "Объект", "Заявитель", "Материал", "Шифр РД", "Ед.", "Заказано", "Выдано", "Не выдано", "Дата выдачи", "Где лежало"], hdr)
        ok("Excel: 5 строк — все Ø18, ф180 / ф1800 нет", sorted(r[6] for r in rows_) == sorted(GOOD) and ws.cell(10, 7).value in (None, ""), [r[6] for r in rows_])
        def fill(r, c): f = ws.cell(r, c).fill; return (f.fgColor.rgb or "")[-6:] if f and f.fill_type == "solid" else ""
        rr = {ws.cell(r, 7).value: r for r in range(5, 10)}
        ok("Excel: цвет — выдано полностью зелёным, не выдано (0) красным, «не выдано» 0,5 т оранжевым; шапка тёмная", fill(rr[GOOD[0]], 11) == "DCFCE7" and fill(rr[GOOD[2]], 11) == "FEE2E2" and ws.cell(rr[GOOD[2]], 12).value == 0.5 and fill(rr[GOOD[2]], 12) == "FFEDD5" and fill(4, 1) == "1C2430",
           (fill(rr[GOOD[0]], 11), fill(rr[GOOD[2]], 11), ws.cell(rr[GOOD[2]], 12).value, fill(rr[GOOD[2]], 12), fill(4, 1)))
        ok("Excel: частично выдано (1 из 1,5 т) — жёлтым; статус «открыта» — голубым", fill(rr[GOOD[1]], 11) == "FEF3C7" and fill(rr[GOOD[1]], 3) == "DBEAFE", (fill(rr[GOOD[1]], 11), fill(rr[GOOD[1]], 3)))
        tv = [[ws.cell(r, c).value for c in (1, 2, 3)] for r in range(11, 14)]
        ok("Excel: итог по единицам — т · 4,5 · 3,5; закреплена шапка, фильтр", any(x == ["т", 4.5, 3.5] for x in tv) and ws.freeze_panes == "A5" and ws.auto_filter.ref and ws.auto_filter.ref.startswith("A4:N"), (tv, ws.freeze_panes, ws.auto_filter.ref))
    pg.click("#cmdkx")
    # перекрёстно с 1.9.76: «пакет на печать» в 01:30 МСК — заявка, закрытая в 01:00 МСК (22:00 UTC вчера), отмечена как «закрыта сегодня»
    RN, _ = mk("НЧ-" + S, "Ночной " + SL, [("Гвозди " + TG, 1, "кг")])
    ADM = json.loads(base64.urlsafe_b64decode(AD.split(".")[1] + "==="))["id"]
    api("PATCH", f"/api/collections/requests/records/{RN}", {"status": "closed", "closed_at": "2026-12-01 22:00:00.000Z", "closed_by": ADM}, SU)
    cn = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", timezone_id="Europe/Moscow"); pn = cn.new_page(); pn.on("pageerror", lambda e: errs.append(str(e)))
    pn.clock.install(time=datetime.datetime(2026, 12, 1, 22, 30, tzinfo=datetime.timezone.utc))
    pn.goto(B + "/"); pn.fill("#li", "admin"); pn.fill("#lp", "Passw0rd1234"); pn.click("#lb"); pn.wait_for_timeout(2500)
    if pn.locator("#tun").count() and pn.locator("#tunx").count(): pn.click("#tunx"); pn.wait_for_timeout(300)
    pn.goto(B + "/#/requests"); pn.wait_for_timeout(1800); pn.click('[data-rs="closed"]'); pn.wait_for_timeout(1500); pn.click("#rqpack"); pn.wait_for_timeout(1500)
    ckn = pn.locator(f'#modal [data-pk="{RN}"]')
    ok("01:30 МСК: «🖨 Пакет на печать» — заявка, закрытая в 01:00 МСК, отмечена как закрытая сегодня", ckn.count() == 1 and ckn.is_checked(), ckn.count())
    cn.close()
    br.close()
api("POST", "/api/vs/ai/config", {"off": True}, AD); srv.shutdown()
g = api("GET", "/api/vs/ai/docs/guide", None, AD).get("text", "")
ok("Справочник: диаметр (ф18 = f18 = Ø18 …) и «📊 Excel» под ответом помощника", "ф18 = f18 = Ø18 = d18 = д18" in g and "📊 Excel" in g)
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.77: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
