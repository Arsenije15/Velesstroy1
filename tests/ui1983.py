#!/usr/bin/env python3
# VELESSTROY 1.9.83 — отгрузка по сообщению (машина и водитель из текста) → окно проверки → «🚛 Подготовить отгрузку» (заполнено) или «🚚 Погрузка по шагам»;
# помощник: shipment_from_text, shipments_report; «что отгрузили» за день / неделю — Excel
import json, os, time, threading, base64, urllib.request, urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from openpyxl import load_workbook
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
KL = T["kl"]; AD = T["admin"]
NA, NB = "6" + S, "5" + S
def mk(no, items, handed=True):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Прораб " + no, "handed": handed, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for m, qq, u in items]}, AD)
    rid = r.get("request"); return rid, {x["material"]: x["id"] for x in get("request_items", f"request='{rid}'")}
RA, IA = mk(NA, [("Шпатлевка цементная ОСНОВИТ мешок", 20, "меш"), ("Сетка 4Вр1 100х100 мм", 30, "шт")])
RB, IB = mk(NB, [("Проволока вязальная 1,2 мм", 5, "кг")], handed=False)
ok("Подготовка: заявки " + NA + " и " + NB + " (на почте)", RA and RB)
MSG = f"177 Камаз Дроганов {S}\nЗаявка {NA}: ОСНОВИТ мешок - 20 меш\nСетка 100х100 - 30 шт\nЗаявка {NB}: Проволока - 2 кг"
P = api("POST", "/api/vs/issue/parse", {"text": MSG, "soft": True}, KL)
ok("Сообщение: машина «177 Камаз Дроганов» взята целиком, 3 строки (строка машины — не позиция)", P.get("vehicle") == "177 Камаз Дроганов " + S and P.get("rows") == 3, (P.get("vehicle"), P.get("rows")))
P2 = api("POST", "/api/vs/issue/parse", {"text": f"Камаз А123ВС 93, водитель Иванов\n{NA}: Сетка - 10 шт", "soft": True}, KL)
ok("«Камаз А123ВС 93, водитель Иванов» → машина и водитель отдельно", P2.get("vehicle") == "Камаз А123ВС 93" and P2.get("driver") == "Иванов", (P2.get("vehicle"), P2.get("driver")))
P3 = api("POST", "/api/vs/issue/parse", {"text": f"Заявка {NA}: Сетка 4Вр1 100х100 - 5 шт", "soft": True}, KL)
ok("Перекрёстно 1.9.66: без машины — как раньше (выдача), машины нет", P3.get("rows") == 1 and not P3.get("vehicle"), P3.get("vehicle"))
# --- помощник (мок модели)
PLAN = {}; TOOLRES = []
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, o): b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); msgs = body.get("messages", []); last = msgs[-1]
        user = [m for m in msgs if m["role"] == "user"][-1]["content"]
        if last["role"] == "tool": TOOLRES.append(json.loads(last["content"])); return self._send({"choices": [{"message": {"role": "assistant", "content": "готово"}}]})
        for k, (name, args) in PLAN.items():
            if k in user: return self._send({"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        return self._send({"choices": [{"message": {"role": "assistant", "content": "не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8095), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1g83" + S + "abcde", "key": "AQVN83Key_" + S + "_abcdefghijklmnopqrstu", "base": "http://127.0.0.1:8095/v1"}, AD)
PLAN["napravi otpremu"] = ("shipment_from_text", {"text": f"{NA}: ОСНОВИТ - 20 меш\n{NA}: Сетка - 30 шт", "vehicle": "Манипулятор Е555КХ " + S, "driver": "Петров"})
a1 = api("POST", "/api/vs/ai/ask", {"text": "napravi otpremu iz ove poruke: ..."}, AD)
sa = [x for x in a1.get("actions", []) if x.get("type") == "ship"]
ok("🤖 «napravi otpremu iz ove poruke» → shipment_from_text → окно отгрузки (машина, водитель, 2 строки)", sa and sa[0].get("auto") and sa[0].get("vehicle") == "Манипулятор Е555КХ " + S and sa[0].get("driver") == "Петров" and sa[0]["prop"]["rows"] == 2, a1)
# --- отгрузки сегодня: погрузка из тоннеля + обычная подготовленная
tl = api("POST", "/api/vs/quick/load", {"cid": "r" + S, "groups": [{"vehicle": "Тоннель " + S, "rows": [{"item": IA["Сетка 4Вр1 100х100 мм"], "qty": "3"}]}], "pass": {"yes": True, "head": "Ив", "mol": "ООО", "resp": "Кл"}}, KL)
sp = api("POST", "/api/vs/shipment/create", {"lines": [{"item": IA["Шпатлевка цементная ОСНОВИТ мешок"], "qty": "2"}], "vehicle": "Готовится " + S, "steps": []}, KL)
rp = api("GET", "/api/vs/ship/report?day=today", None, KL)
rv = {r["vehicle"]: r for r in rp.get("rows", [])}
ok("Отчёт «что отгрузили сегодня»: обе машины, погрузка — «в пути, выдача да, пропуск ждёт печати», подготовленная — «готовится, при доставке»",
   ("Тоннель " + S) in rv and ("Готовится " + S) in rv and rv["Тоннель " + S]["status"] == "в пути" and rv["Тоннель " + S]["issued"] == "да" and "ждёт печати" in rv["Тоннель " + S]["pass"] and rv["Готовится " + S]["status"] == "готовится" and rv["Готовится " + S]["issued"] == "при доставке" and rv["Тоннель " + S]["no"] == NA, rp)
ry = api("GET", "/api/vs/ship/report?day=yesterday", None, KL)
ok("…«вчера» — сегодняшних машин нет", not any(S in r["vehicle"] for r in ry.get("rows", [])), ry.get("label"))
PLAN.clear(); PLAN["izveštaj"] = ("shipments_report", {"day": "today"})
a2 = api("POST", "/api/vs/ai/ask", {"text": "daj mi izveštaj po zajavkama koje smo danas slali"}, AD)
tb = (a2.get("tables") or [{}])[0]
ok("🤖 «izveštaj po zajavkama koje smo danas slali» → shipments_report → таблица для Excel", tb.get("kind") == "ships" and any(r["vehicle"] == "Тоннель " + S for r in tb.get("rows", [])), a2)
api("POST", "/api/vs/ai/config", {"off": True}, AD)
# ---------- UI ----------
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1280, "height": 950}, locale="ru-RU", accept_downloads=True).new_page()
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    c = pg.evaluate("""m=>[cmdParse('отгрузка: '+m),cmdParse('отгрузки сегодня'),cmdParse('otprema juče'),cmdParse('отгрузки за неделю'),cmdParse('отгрузки'),cmdParse('napravi otpremu iz ove poruke: 7118: сетка - 5 шт'),cmdParse('Заявка 7112: Геотекстиль-1800м2')]""", MSG)
    ok("Команды: «отгрузка: …» → отгрузка; «отгрузки сегодня / otprema juče / за неделю» → Excel; «отгрузки» без даты — не отчёт; «napravi otpremu iz ove poruke: …»; выдача — по-старому",
       c[0]["kind"] == "ship" and c[1]["kind"] == "shrep" and c[1]["day"] == "today" and c[2]["day"] == "yesterday" and c[3]["days"] == 7 and c[4]["kind"] != "shrep" and c[5]["kind"] == "ship" and not c[5]["text"].startswith("iz") and c[6]["kind"] == "issue", c)
    pg.evaluate(f"cmdRun(cmdParse({json.dumps('отгрузка: ' + MSG, ensure_ascii=False)}))"); pg.wait_for_timeout(1500)
    ok("Окно «🚛 Отгрузка по сообщению»: машина «177 Камаз Дроганов», 3 строки, главная кнопка «ПОДГОТОВИТЬ ОТГРУЗКУ»", "Отгрузка по сообщению" in pg.inner_text("#modal h3") and pg.input_value("#isveh") == "177 Камаз Дроганов " + S and pg.locator("#modal [data-ir]").count() == 3 and "ПОДГОТОВИТЬ ОТГРУЗКУ" in pg.inner_text("#isshp"), pg.inner_text("#modal")[:300])
    pg.click("#isshp"); pg.wait_for_timeout(2000)
    ok("→ «Подготовить отгрузку» уже заполнено: машина и 3 позиции с количеством (20, 30, 2)", pg.input_value("#shv") == "177 Камаз Дроганов " + S and "выбрано 3" in pg.inner_text("#shc") and sorted(pg.evaluate("[...document.querySelectorAll('#shl [data-lq]')].map(x=>x.value)")) == ["2", "20", "30"], (pg.input_value("#shv") if pg.locator("#shv").count() else "", pg.inner_text("#shc") if pg.locator("#shc").count() else ""))
    pg.click("#mok"); pg.wait_for_timeout(2000)
    sh = get("request_shipments", f"vehicle='177 Камаз Дроганов {S}'")
    ok("Сохранено: машина «готовится», 3 позиции; выдача не записана (будет при доставке)", len(sh) == 1 and sh[0]["status"] == "preparing" and len(sh[0]["lines"]) == 3 and one("request_items", IB["Проволока вязальная 1,2 мм"])["qty_issued"] == 0, sh[:1])
    # окно выдачи (не отгрузка) — кнопки отгрузки тоже есть; «Погрузка по шагам» — строки уже на машине
    pg.evaluate(f"issueFromText({json.dumps(f'Заявка {NB}: Проволока - 1 кг', ensure_ascii=False)})"); pg.wait_for_timeout(1500)
    ok("Окно выдачи: «✅ ВЫДАТЬ» главная, рядом «🚛 Подготовить отгрузку» и «🚚 Погрузка по шагам»", "ВЫДАТЬ" in pg.inner_text("#isok") and pg.locator("#isshp").count() == 1 and pg.locator("#istun").count() == 1, "")
    pg.fill("#isveh", "Газель " + S); pg.click("#istun"); pg.wait_for_timeout(1800)
    ok("→ «Погрузка по шагам»: строка уже на машине «Газель», шаг 1", pg.locator("#tun").count() == 1 and pg.locator("[data-tsrx]").count() == 1 and ("Газель " + S) in pg.evaluate("[...document.querySelectorAll('#tsl [data-tsrv]')].map(i=>i.value).join('|')"), pg.inner_text("#tun")[:300] if pg.locator("#tun").count() else "")
    pg.click("#tunok"); pg.wait_for_timeout(800); pg.click("#tpn"); pg.wait_for_timeout(3000)
    ok("Погрузка записана: проволока 1 кг выдана, П на почте → «Принято»", one("request_items", IB["Проволока вязальная 1,2 мм"])["qty_issued"] == 1 and one("requests", RB).get("handed_at"), one("request_items", IB["Проволока вязальная 1,2 мм"])["qty_issued"])
    if pg.locator("#modal button[data-close]").count(): pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # помощник открывает окно отгрузки
    pg.evaluate("p=>aiAct({type:'ship',prop:p,vehicle:'Манипулятор Е555КХ',driver:'Петров'})", P); pg.wait_for_timeout(800)
    ok("🤖 Действие помощника «ship» → окно отгрузки с машиной и водителем", "Отгрузка по сообщению" in pg.inner_text("#modal h3") and pg.input_value("#isveh") == "Манипулятор Е555КХ" and pg.input_value("#isdrv") == "Петров", "")
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # Excel «что отгрузили»
    with pg.expect_download() as dl: pg.evaluate("cmdRun(cmdParse('отгрузки сегодня'))")
    fn = "/tmp/otg83.xlsx"; dl.value.save_as(fn); wb = load_workbook(fn); ws = wb["Отгрузки"]
    hd = [c.value for c in ws[4]]; vs = [r[1].value for r in ws.iter_rows(min_row=5) if r[1].value]
    ok("Excel «Отгрузки за сегодня»: шапка цветная, машины — тоннельная (🚀), подготовленная, «177 Камаз Дроганов», «Газель»",
       ws["A1"].value.startswith("Отгрузки за") and hd[:4] == ["Отправлена", "Машина", "Водитель", "Статус"] and ws["A4"].fill.fgColor.rgb not in (None, "00000000", "FFFFFFFF") and any(("Тоннель " + S) in (v or "") and "🚀" in v for v in vs) and any(("177 Камаз Дроганов " + S) == v for v in vs) and any(("Газель " + S) in (v or "") for v in vs), (hd, vs[-6:]))
    pg.goto(B + "/#/quick"); pg.wait_for_timeout(1500); pg.click("#qkadd"); pg.wait_for_timeout(300)
    ok("«🚀 Быстро» → ＋: плитка «📊 Отгрузки за сегодня — Excel»", pg.locator('[data-qka="shrep"]').count() == 1, "")
    pg.click("#modal [data-close]"); pg.wait_for_timeout(200)
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.83: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
