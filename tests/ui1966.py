#!/usr/bin/env python3
# VELESSTROY 1.9.66 — (1) выдача по снимку / тексту: «Заявка 7112: Геотекстиль500-1800м2 …» → проверка → «Выдать», снимок к заявкам;
# (2) СКК: УПД + спецификация → «Информация о необходимости входного контроля ТМЦ» (Excel по образцу);
# (3) приёмка: УПД + спецификация — позиции из спецификации
import json, os, time, glob, base64, threading, io, urllib.request, urllib.parse, requests, openpyxl
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
SHOT = glob.glob("/mnt/user-data/uploads/09671399-*.jpg")[0]; SPEC = glob.glob("/mnt/user-data/uploads/084ed8cd-*.xlsx")[0]
KL = T["kl"]; ADM = uid(T["admin"])
# --- заявки как на снимке
for no in ("7112", "7144", "7156"):
    for x in get("requests", f"number='{no}'"): api("DELETE", f"/api/collections/requests/records/{x['id']}", None, SU)
def mk(no, items):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Прораб " + no, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for m, qq, u in items]}, T["admin"])
    rid = r.get("request"); return rid, {x["material"]: x["id"] for x in get("request_items", f"request='{rid}'")}
R1, I1 = mk("7112", [("Геотекстиль иглопробивной 500 г/м2", 1800, "м2"), ("Мембрана ПВХ Logicroof V-RP 2,0 мм", 1000, "м2"), ("Мембрана ПВХ Logicroof V-RP 1,5 мм", 774, "м2"), ("Плёнка пароизоляционная Технониколь", 4, "рул"), ("Грунтовка битумная", 5, "шт")])
R2, I2 = mk("7144", [("Труба профильная 40х40х2 ГОСТ 30245", 0.5, "т")])
R3, I3 = mk("7156", [("Пена монтажная Kronbuild Standart 750 мл", 50, "шт")])
ok("Подготовка: заявки 7112, 7144, 7156", R1 and R2 and R3)
def upl(path, tok=KL):
    return requests.post(B + "/api/collections/request_ocr/records", headers={"Authorization": tok}, proxies={"http": None}, data={"uploaded_by": uid(tok)}, files={"file": ("shot.jpg", open(path, "rb"), "image/jpeg")}).json()
P = api("POST", "/api/vs/issue/parse", {"upload": upl(SHOT)["id"]}, KL)
G = {g["no"]: g for g in P.get("groups", [])}; print("снимок:", P.get("src"), P.get("ms"), "мс")
ok("Снимок прочитан: три заявки 7112, 7144, 7156 (на снимке «7156:» без слова «Заявка»)", set(G) == {"7112", "7144", "7156"} and all(G[n]["req"] for n in G), (list(G), P.get("_body")))
def row(no, text): return [r for r in G[no]["rows"] if text in r["text"]][0]
g1 = G.get("7112", {"rows": []})
ok("7112: 4 строки, каждая — на свою позицию (мембрана 2 мм ≠ 1,5 мм)", len(g1["rows"]) == 4 and row("7112", "Геотекс")["item"] == I1["Геотекстиль иглопробивной 500 г/м2"] and row("7112", "2мм")["item"] == I1["Мембрана ПВХ Logicroof V-RP 2,0 мм"] and row("7112", "1,5мм")["item"] == I1["Мембрана ПВХ Logicroof V-RP 1,5 мм"] and row("7112", "технониколь")["item"] == I1["Плёнка пароизоляционная Технониколь"], g1["rows"])
ok("Количества: мембраны 645 и 774 м2, плёнка 4 рул", row("7112", "2мм")["qty"] == 645 and row("7112", "1,5мм")["qty"] == 774 and row("7112", "технониколь")["qty"] == 4)
gq = row("7112", "Геотекс")
ok("Геотекстиль: перечёркнутый ноль «1800» прочитан неуверенно → по остатку заявки 1800, с пометкой", gq["qty"] == 1800 and (gq["fixed"] or any("неуверенно" in w for w in gq["warn"])), gq)
ok("Труба: «(21 шт) 294 кг» → 0,294 т (в единице заявки), с пометкой пересчёта", G["7144"]["rows"][0]["item"] == I2["Труба профильная 40х40х2 ГОСТ 30245"] and abs(G["7144"]["rows"][0]["qty"] - 0.294) < 1e-9 and "294 кг" in G["7144"]["rows"][0]["conv"], G["7144"]["rows"])
ok("Пена: 50 шт (на снимке «50шт» шрифтом мессенджера)", G["7156"]["rows"][0]["qty"] == 50 and G["7156"]["rows"][0]["item"] == I3["Пена монтажная Kronbuild Standart 750 мл"], G["7156"]["rows"])
ok("Ещё ничего не выдано (только предложение)", all(x["qty_issued"] == 0 for x in get("request_items", f"request='{R1}' || request='{R2}' || request='{R3}'")))
# --- текст (вставлен в одну строку — переносы потерялись) и «skini sa zajavke …»
TXT = "Заявка 7112: Геотекстиль500-1800м2 Мембрана ПВХ 2мм-645м2 Мембрана ПВХ 1,5мм-774м2  Плёнка пароизоляционная технониколь-4 рулона Заявка 7144: труба 40х40х2-(21 шт) 294 кг 7156:Пена монтажная kronbuild standart-50шт"
PT = api("POST", "/api/vs/issue/parse", {"text": TXT}, KL)
ok("Текст в одну строку: 6 строк, 1800 м2 без поправок", PT.get("rows") == 6 and PT["src"] == "text" and [r for r in PT["groups"][0]["rows"] if "Геотекс" in r["text"]][0]["qty"] == 1800, PT.get("groups"))
# --- помощник: свободные слова → issue_from_text → окно проверки
CALLS = []
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, o): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append((self.path, body))
        if self.path.startswith("/ocr/"): return self._send(200, {"result": {"textAnnotation": {"fullText": "Заявка 7112: Геотекстиль500-1800м2\nЗаявка 7156: Пена монтажная kronbuild standart-50шт"}}})
        msgs = body.get("messages", []); last = msgs[-1]
        if last["role"] == "tool": return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Проверьте и выдайте."}}]})
        return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "issue_from_text", "arguments": json.dumps({"text": "7144: труба 40х40х2 - 294 кг"}, ensure_ascii=False)}}]}}]})
srv = HTTPServer(("127.0.0.1", 8093), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1gis" + S + "abcde", "key": "AQVNisKey_" + S + "_abcdefghijklmnopqrstu", "base": "http://127.0.0.1:8093/v1", "ocr_base": "http://127.0.0.1:8093"}, T["admin"])
ra = api("POST", "/api/vs/ai/ask", {"text": "skini sa zajavke 7144 cev 40x40 294 kg"}, T["admin"])
ia = [a for a in ra.get("actions", []) if a.get("type") == "issue"]
ok("🤖 «skini sa zajavke 7144 …» → issue_from_text → окно проверки (0,294 т трубы)", ra.get("used") == ["issue_from_text"] and ia and ia[0].get("auto") and abs(ia[0]["prop"]["groups"][0]["rows"][0]["qty"] - 0.294) < 1e-9, ra)
PY = api("POST", "/api/vs/issue/parse", {"upload": upl(SHOT)["id"]}, KL)
ok("Помощник подключён → снимок читает Yandex (тем же ключом на сервере): точные цифры", PY.get("src") == "yandex" and [r for r in PY["groups"][0]["rows"]][0]["qty"] == 1800 and any(p.startswith("/ocr/v1/recognizeText") for p, _ in CALLS), PY)
tt = api("POST", "/api/vs/ai/test", {}, T["admin"])
ok("«Проверить связь» показывает и распознавание снимков (OCR)", tt.get("ocr") == "ok", tt)
api("POST", "/api/vs/ai/config", {"off": True}, T["admin"])
# --- СКК: два УПД сегодня с шифрами РД
TODAY = time.strftime("%Y-%m-%d"); DD = time.strftime("%d.%m.%Y")
for x in get("upd_docs", "number~'НК66-'"): api("DELETE", f"/api/collections/upd_docs/records/{x['id']}", None, SU)
U1 = api("POST", "/api/collections/upd_docs/records", {"status": "new", "number": "НК66-" + S, "date": TODAY, "supplier": "ООО Бетон " + S, "uploaded_by": ADM,
    "items": [{"name": "Бортовой камень БР 100.30.15", "qty": 198, "unit": "шт", "objcode": " ВС.24.П0-Э1.3-1.5-РД-НК2", "spec_name": "Бортовой камень БР 100.30.15 ГОСТ 6665-91"},
              {"name": "Лист 8,0х1500х6000", "qty": 9.875, "unit": "т", "objcode": "ВС.24.П1-ЭЗ-РД-00-КЖ1\nВС.24.П1-Э4-РД-0"}]}, SU)
U2 = api("POST", "/api/collections/upd_docs/records", {"status": "new", "number": "НК66-" + S + "Б", "date": TODAY, "supplier": "ООО Кабель " + S, "uploaded_by": ADM,
    "items": [{"name": "Кабель КВВГЭнг(А)-LS 14х1.5 0.66кВ (м) ЭЛЕКТРОКАБЕЛЬ НН 00-00006619", "qty": 100, "unit": "м"}, {"name": "Кабель КВВГЭнг(А)-LS 7х2.5 0.66кВ (м) ЭЛЕКТРОКАБЕЛЬ НН 00-00006639", "qty": 300, "unit": "м"}]}, SU)
ok("Подготовка: два УПД сегодня", U1.get("id") and U2.get("id"), (U1, U2))
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 950}, accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    r = pg.evaluate("""[cmdParse(%s).kind, cmdParse('skini sa zajavke 7112 geotekstil 1800 m2').text, cmdParse('заявка 7112').kind, cmdParse('7156: пена - 50 шт').kind, cmdParse('пропуск 7112').kind,
       skkObj(' ВС.24.П0-Э1.3-1.5-РД-НК2'), skkObj('ВС.24.П1-ЭЗ-РД-00-КЖ1\\nВС.24.П1-Э4-РД-0'), skkObj('ВС.24.П0-Э1.2-РД-ГП2')]""" % json.dumps(TXT, ensure_ascii=False))
    ok("Команды: вставленный текст → выдача; «skini sa zajavke 7112 …» → «7112: …»; «заявка 7112» и «пропуск» — по-старому", r[:5] == ["issue", "7112: geotekstil 1800 m2", "req", "issue", "pass"], r)
    ok("СКК: объект из шифра РД — «1.3-1.5», «3, 4», «1.2»", r[5:] == ["1.3-1.5", "3, 4", "1.2"], r[5:])
    # --- выдача по снимку из ⚡ (кнопка 📎)
    pg.click("#cmdb"); pg.wait_for_timeout(400); pg.set_input_files("#cmdkf", SHOT); t0 = time.time()
    while time.time() - t0 < 60 and not pg.locator("#isok").count(): pg.wait_for_timeout(500)
    ok("📎 в ⚡ → окно «Выдача по снимку — проверьте»: 3 заявки, 6 строк", pg.locator("#modal [data-ig]").count() == 3 and pg.locator("#modal [data-ir]").count() == 6, pg.inner_text("#modal")[:300] if pg.locator("#modal").count() else "нет окна")
    t = pg.inner_text("#modal")
    ok("В окне: «осталось выдать … → после выдачи», пересчёт кг → т, предупреждение про цифры", "после выдачи" in t and "294 кг → 0.294 т" in t and ("неуверенно" in t or "по остатку" in t), t[:900])
    pg.click("#isok"); t0 = time.time()
    while time.time() - t0 < 40 and "Выдано" not in (pg.inner_text("#modal") if pg.locator("#modal").count() else ""): pg.wait_for_timeout(500)
    ok("«Выдать» → итог по трём заявкам, снимок приложен", "Выдано" in pg.inner_text("#modal") and pg.inner_text("#modal").count("снимок приложен") == 3, pg.inner_text("#modal")[:400])
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    IT = {x["id"]: x["qty_issued"] for x in get("request_items", f"request='{R1}' || request='{R2}' || request='{R3}'")}
    ok("Выдано в заявках: 1800 / 645 / 774 / 4 рул; труба 0,294 т; пена 50; грунтовка не тронута", [IT[I1[k]] for k in ("Геотекстиль иглопробивной 500 г/м2", "Мембрана ПВХ Logicroof V-RP 2,0 мм", "Мембрана ПВХ Logicroof V-RP 1,5 мм", "Плёнка пароизоляционная Технониколь", "Грунтовка битумная")] == [1800, 645, 774, 4, 0] and abs(IT[I2["Труба профильная 40х40х2 ГОСТ 30245"]] - 0.294) < 1e-9 and IT[I3["Пена монтажная Kronbuild Standart 750 мл"]] == 50, IT)
    ok("Снимок — в заявках как фото погрузки (все три)", all(get("request_files", f"request='{r}' && kind='shipment'") for r in (R1, R2, R3)))
    lg = get("activity_log", f"action='request_issue' && entity_id='{R1}'")
    ok("Перекрёстно: «История» — обычная выдача по каждой позиции (было → стало)", len(lg) >= 4 and any("выдано 1800 из 1800" in x["summary"] for x in lg), [x["summary"] for x in lg][:3])
    pg.goto(B + f"/#/request/{R1}"); pg.wait_for_timeout(2500)
    ok("Перекрёстно: страница заявки 7112 — выдано, фото погрузки видно", "1800" in pg.inner_text("#main") and pg.locator("#main img").count() >= 1)
    # --- СКК: уведомление на входной контроль
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(2500); pg.click("#updnt"); pg.wait_for_timeout(2000)
    ok("СКК → «📋 Уведомление на входной контроль»: сегодняшние УПД отмечены", pg.locator(f'[data-ntc="{U1["id"]}"]').is_checked() and pg.locator(f'[data-ntc="{U2["id"]}"]').is_checked(), pg.inner_text("#ntl")[:300])
    pg.fill("#ntph", "+7-982-917-06-17"); pg.fill("#ntre", "Босенко А.А.")
    for _ in range(30):
        cs = [c for c in pg.locator("#ntl [data-ntc]").all() if c.get_attribute("data-ntc") not in (U1["id"], U2["id"]) and c.is_checked()]
        if not cs: break
        cs[0].uncheck(); pg.wait_for_timeout(150)
    ok("До спецификации: в кабельном УПД шифра РД нет (0 из 2)", "шифр РД: 0 из 2" in pg.inner_text("#ntl").split("ООО Бетон")[0], pg.inner_text("#ntl")[:500])
    pg.set_input_files("#ntsp", SPEC); pg.wait_for_timeout(3500)
    ok("УПД + спецификация прямо в окне: шифр РД вписан в кабельный УПД (2 из 2 у обоих)", pg.inner_text("#ntl").split("ООО Бетон")[0].count("шифр РД: 2 из 2") == 1 and pg.inner_text("#ntl").count("шифр РД: 2 из 2") >= 2, pg.inner_text("#ntl")[:500])
    with pg.expect_download() as d: pg.click("#ntx")
    fn = "/tmp/uvedomlenie_test.xlsx"; d.value.save_as(fn); ws = openpyxl.load_workbook(fn).active
    ok("Excel: шапка как у СКК (объект, «Информация … на " + DD + " г.», 10 колонок)", ws["A1"].value.startswith('"Многофункциональный') and ws["A2"].value == f"Информация о необходимости осуществления входного контроля ТМЦ на {DD} г." and [ws.cell(3, c).value for c in range(1, 11)] == ["№", "Объект", "Корпус", "Место проведения", "Проект", "Наименование ТМЦ", "Объем ТМЦ", "Дата", "Время", "Ответственное лицо"], [ws["A1"].value, ws["A2"].value])
    rows = [[ws.cell(r, c).value for c in range(1, 11)] for r in range(4, ws.max_row + 1) if isinstance(ws.cell(r, 1).value, (int, float))]
    rk = {x[5]: x for x in rows}
    ok("Строки: бортовой камень — 1.3-1.5, наименование из спецификации, «198 шт», 10:00, Босенко + телефон", rk.get("Бортовой камень БР 100.30.15 ГОСТ 6665-91", [None] * 10)[1:5] == ["1.3-1.5", None, "Основной склад (159 участок)", "ВС.24.П0-Э1.3-1.5-РД-НК2"] and rk["Бортовой камень БР 100.30.15 ГОСТ 6665-91"][6] == "198 шт" and rk["Бортовой камень БР 100.30.15 ГОСТ 6665-91"][8] in ("10:00", "10:30") and rk["Бортовой камень БР 100.30.15 ГОСТ 6665-91"][9] == "Босенко А.А.\n+7-982-917-06-17", rows[:2])
    ok("Лист — «3, 4», «9,875 т»; кабель из спецификации — 1.2, шифр ВС.24.П0-Э1.2-РД-ЭЦ-РЗА; второй УПД — следующее время", rk.get("Лист 8,0х1500х6000", [None] * 10)[1] == "3, 4" and rk["Лист 8,0х1500х6000"][6] == "9,875 т" and any(x[1] == "1.2" and x[4] == "ВС.24.П0-Э1.2-РД-ЭЦ-РЗА" for x in rows) and len({x[8] for x in rows}) == 2 and len(rows) == 4, rows)
    f4 = ws.cell(4, 6).font; last = ws.max_row
    ok("Оформление: Times New Roman 14, рамка, объединённые ячейки; внизу — должность, ФИО и дата подачи", f4.name == "Times New Roman" and f4.sz == 14 and ws.cell(4, 6).border.left.style == "thin" and "A1:J1" in [str(m) for m in ws.merged_cells.ranges] and "Босенко А.А." in str(ws.cell(last - 1, 5).value) and ws.cell(last - 1, 8).value == DD + " г." and ws.cell(last, 8).value == "(дата подачи заявки)", [ws.cell(last - 1, c).value for c in range(1, 11)])
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    br.close()
    # --- приёмка: УПД + спецификация (кладовщик, телефон)
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 390, "height": 844}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    for x in get("receipts", f"upd_number='ПС66-{S}'"): api("DELETE", f"/api/collections/receipts/records/{x['id']}", None, SU)
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1500); pg.click("#rcTun"); pg.wait_for_timeout(1000)
    pg.set_input_files("#tusp", SPEC); pg.wait_for_timeout(3000)
    ED = pg.evaluate("matEdRead(document.querySelector('#turm'))")
    ok("Приёмка → «📑 Спецификация к УПД»: 5 позиций кабеля в материалы (точные названия и метры)", len(ED) == 5 and ED[0]["name"].startswith("Кабель КВВГЭнг(А)-LS 14х1.5") and ED[4]["qty"] == 300 and ED[0]["unit"] == "м" and "5 позиций" in pg.inner_text("#tuspi"), (ED[:2], pg.inner_text("#tuspi")))
    pg.locator("#turm [data-mx]").nth(4).click(); pg.wait_for_timeout(200)
    pg.click("#tusptake"); pg.wait_for_timeout(400)
    ok("Убрал строку → «Взять позиции из спецификации» вернул все 5", len(pg.evaluate("matEdRead(document.querySelector('#turm'))")) == 5)
    pg.fill("#tu", "ПС66-" + S); pg.click("#tunok"); pg.wait_for_timeout(800); pg.fill("#ts", "ООО Электрокабель НН"); pg.click("#tunok"); pg.wait_for_timeout(4000)
    RC = get("receipts", f"upd_number='ПС66-{S}'")
    its = (RC[0].get("upd_items") or []) if RC else []
    ok("Приёмка создана: 5 материалов из спецификации", len(RC) == 1 and len(its) == 5 and its[4]["qty"] == 300, its[:2])
    pg.evaluate("tunClose(true)"); br.close()
ok("Без JS-ошибок", not errs, errs)
srv.shutdown()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
