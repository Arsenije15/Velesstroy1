#!/usr/bin/env python3
# VELESSTROY 1.9.62 — 🤖 помощник (Yandex AI Studio: проверяем на поддельном сервере с тем же API), пропуск по нескольким заявкам,
# «Ответственный» = кто делает пропуск, заявитель — в скобках под материалом; «пришло … за 3 месяца»; ОМТС по ссылке ставит подпись
import json, os, time, threading, urllib.request, urllib.parse, stat, glob
from http.server import BaseHTTPRequestHandler, HTTPServer
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:500]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
FOLDER = "b1gtest" + S + "abc"; KEY = "AQVNtestSecretKey_" + S + "_abcdefghijklmnop"
# --- поддельный Yandex AI Studio (тот же OpenAI-совместимый API): проверяет ключ и папку, вызывает инструменты
CALLS = []
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, o): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _auth(self): return self.headers.get("Authorization") == "Bearer " + KEY and self.headers.get("OpenAI-Project") == FOLDER
    def do_GET(self):
        if not self._auth(): return self._send(401, {"error": {"message": "bad key"}})
        if self.path.endswith("/models"): return self._send(200, {"data": [{"id": f"gpt://{FOLDER}/yandexgpt/latest"}, {"id": f"gpt://{FOLDER}/aliceai-llm/latest"}]})
        self._send(404, {})
    def do_POST(self):
        if not self._auth(): return self._send(401, {"error": {"message": "bad key"}})
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body)
        msgs = body.get("messages", []); last = msgs[-1]; user = [m for m in msgs if m["role"] == "user"][-1]["content"].lower()
        def tool(name, args): return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        if last["role"] == "tool": return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Готово. Данные: " + last["content"][:600]}}], "usage": {"total_tokens": 99}})
        if "работает" in user: return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Да"}}]})
        if "пропуск" in user or "propusk" in user: return tool("make_pass", {"requests": [NO1, NO2]})
        if "где" in user or "nađi" in user: return tool("search_material", {"query": "швеллер 18 " + S})
        if "экран" in user: return tool("open_screen", {"screen": "map"})
        return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8097), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()

NO1, NO2, NO3 = "А62-" + S, "Б62-" + S, "В62-" + S
def mkreq(no, obj, who, mats):
    return api("POST", "/api/vs/request/create", {"number": no, "object": obj, "recipient": who, "handed": True, "items": [{"material": m, "qty_ordered": "4", "unit": "т"} for m in mats]}, T["admin"]).get("request")
R1 = mkreq(NO1, "ОП Геленджик", "Мубалиев " + S, [f"Сталь арматурная 12 А{S}", f"Сталь арматурная 16 А{S}"])
R2 = mkreq(NO2, "ОП Марина", "Мустафаев " + S, [f"Швеллер 18 Б{S}"]); R3 = mkreq(NO3, "ОП Марина", "Иванов " + S, [f"Уголок 75 В{S}"])
ok("Подготовка: три заявки", R1 and R2 and R3)
api("POST", "/api/collections/fstock/records", {"name": f"Швеллер 18 Б{S}", "key": "шв18" + S, "qty": 12, "unit": "шт", "place": "Ряд 4", "search_lc": f"швеллер 18 б{S}"}, SU)
RC = api("POST", "/api/vs/upd/check", {"upd": "Е62-" + S, "supplier": "ООО Металл " + S, "steps": True}, T["kl"]).get("receipt")
api("POST", "/api/vs/receipt/upd_items", {"receipt": RC, "upd_number": "Е62-" + S, "items": [{"name": f"Сталь арматурная 12 А{S}", "qty": 7.5, "unit": "т"}, {"name": f"Сталь арматурная 12 А{S}", "qty": 2.5, "unit": "т"}]}, T["kl"])

ok("Без ключа помощник выключен", api("GET", "/api/vs/ai/status", None, T["admin"]).get("on") is False)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); c = br.new_context(viewport={"width": 1366, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    PROMPT = {"v": ""}; pg.on("dialog", lambda d: d.accept(PROMPT["v"]) if d.type == "prompt" else d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # --- команды без помощника
    r = pg.evaluate(f"""[cmdParse('пропуск {NO1} {NO2}').nos, cmdParse('пропуск {NO1} первые две').pos, cmdParse('пропуск {NO1} без второй').loose,
       cmdParse('пришло арматура 12 за 3 месяца'), cmdParse('stiglo kabel 2 nedelje').days, cmdParse('сделай пропуск по {NO1}').kind]""")
    ok("Разбор: «пропуск № №» — один пропуск по двум заявкам; позиции; непонятный хвост → помощник", r[0] == [NO1, NO2] and r[1] == [1, 2] and r[2] is True, r[:3])
    ok("Разбор: «пришло … за 3 месяца» = 90 дней, «2 nedelje» = 14", r[3]["kind"] == "arr" and r[3]["days"] == 90 and r[3]["q"] == "арматура 12" and r[4] == 14, r[3:5])
    pg.click("#cmdb"); pg.fill("#cmdki", f"пропуск {NO1} {NO2}"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(2000)
    P = [x for x in get("passes", f"request='{R1}'") if R2 in (x.get("requests") or [])]
    ok("«пропуск № №» → один черновик по двум заявкам, заголовок «заявки № …, …»", len(P) == 1 and P[0]["title"] == f"Велесстрой склад — заявки № {NO1}, {NO2}" and len(P[0]["rows"]) == 3 and P[0]["request_nos"] == f"{NO1}, {NO2}", P)
    me = api("POST", "/api/collections/users/auth-refresh", None, T["admin"])["record"]["name"]
    ok("«Ответственный» — кто делает пропуск; заявитель — отдельно (в скобках под материалом)", P and all(x["w"] == me for x in P[0]["rows"]) and P[0]["rows"][0]["a"] == "Мубалиев " + S and P[0]["rows"][2]["a"] == "Мустафаев " + S and P[0]["resp"] == me, (me, P[:1]))
    ok("Окно: под материалом — заявитель, поле «Ответственный» на весь пропуск", pg.input_value('#qprb tr:first-child [data-k="a"]') == "Мубалиев " + S and pg.input_value("#qpw") == me)
    pg.fill("#qpw", "Васич М."); pg.wait_for_timeout(1500)
    P2 = get("passes", f"id='{P[0]['id']}'")[0]
    ok("Меняю «Ответственный» — меняется во всех строках и сохраняется", P2["resp"] == "Васич М." and all(x["w"] == "Васич М." for x in P2["rows"]), P2["rows"])
    PROMPT["v"] = NO3; pg.click("#qpaq"); pg.wait_for_timeout(2500)
    P3 = get("passes", f"id='{P[0]['id']}'")[0]
    ok("«＋ Заявка в этот пропуск» — третья заявка добавлена, «Ответственный» тот же", R3 in P3["requests"] and len(P3["rows"]) == 4 and P3["rows"][3]["a"] == "Иванов " + S and P3["rows"][3]["w"] == "Васич М." and NO3 in P3["title"], P3)
    pg.fill("#qph", "Начальник участка " + S); pg.wait_for_timeout(1200); pg.click("#qpok"); pg.wait_for_timeout(1500); pg.click("#qpp"); pg.wait_for_timeout(1200)
    t = pg.inner_text("#prt")
    ok("Печать: заявитель в скобках под материалом, «Ответственный» — Васич", f"(Мубалиев {S})" in t and "Васич М." in t and f"Сталь арматурная 12 А{S}" in t, t[:400])
    pg.click("#pfX"); pg.wait_for_timeout(300)
    pg.goto(B + f"/#/request/{R2}"); pg.wait_for_timeout(2500)
    ok("Пропуск виден и на странице второй заявки", f"заявки № {NO1}, {NO2}" in pg.inner_text("#rqps"))
    # --- «пришло … за 3 месяца»
    pg.click("#cmdb"); pg.fill("#cmdki", f"пришло сталь арматурная 12 а{S} за 3 месяца"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(2500); t = pg.inner_text("#modal")
    ok("«Пришло … за 3 месяца»: итог 10 т по двум строкам приёмки", "Пришло" in t and "90 дн" in t and "10" in t and "Е62-" + S in t, t[:300])
    with pg.expect_download() as d: pg.click("#arrx")
    ok("Excel прихода выгружается", d.value.suggested_filename.startswith("Prihod_"))
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # --- 🤖 подключение (администратор)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlAi"); pg.wait_for_timeout(600)
    pg.fill("#aif", FOLDER); pg.fill("#aik", KEY); pg.fill("#aim", "yandexgpt/latest"); pg.click("#aisv"); pg.wait_for_timeout(1200)
    api("POST", "/api/vs/ai/config", {"base": "http://127.0.0.1:8097/v1"}, T["admin"])
    st = api("GET", "/api/vs/ai/status", None, T["admin"])
    ok("Ключ сохранён: в ответе только «•••» и 4 последних знака", st.get("on") and st.get("key") == "•••" + KEY[-4:] and KEY not in json.dumps(st), st)
    envf = glob.glob(H + "backup_state/ai.env") + glob.glob("/home/claude/**/backup_state/ai.env", recursive=True)
    ok("Ключ — в файле с правами 600, не в базе", envf and oct(os.stat(envf[0]).st_mode & 0o777) == "0o600" and KEY.encode() not in open(H + "pb_data/data.db", "rb").read(), envf)
    ok("Кладовщик видит только «подключён/нет», без папки и ключа", api("GET", "/api/vs/ai/status", None, T["kl"]) == {"on": True})
    pg.click("#aits"); pg.wait_for_timeout(1500); t = pg.inner_text("#aires")
    ok("«Проверить связь»: модель ответила, список моделей", "Связь есть" in t and "«Да»" in t and "aliceai-llm/latest" in t, t)
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # --- свободные слова → помощник → инструменты программы
    n0 = len(CALLS); pg.click("#cmdb"); pg.wait_for_timeout(500)
    pg.fill("#cmdki", "где у нас швеллер 18, сколько осталось?"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(3500); t = pg.inner_text("#cmdkc")
    ok("🤖 «где швеллер 18…» → поиск по программе: остаток 12 шт, ряд 4, открытая заявка", "Ряд 4" in t and "12" in t and NO2 in t and len(CALLS) == n0 + 2, t[:500])
    ok("В запросе к Yandex: модель gpt://папка/yandexgpt/latest, инструменты, история", CALLS[-1]["model"] == f"gpt://{FOLDER}/yandexgpt/latest" and any(x["function"]["name"] == "make_pass" for x in CALLS[-1]["tools"]) and CALLS[-1]["messages"][-1]["role"] == "tool", CALLS[-1].get("model"))
    pg.fill("#cmdki", f"сделай один пропуск по двум заявкам {NO1} и {NO2}"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(4000)
    Pn = [x for x in get("passes", f"request='{R1}' && status='draft'") if R2 in (x.get("requests") or [])]
    ok("🤖 «сделай один пропуск по двум заявкам» → черновик по обеим, окно пропуска открылось", len(Pn) == 1 and pg.locator("#qprb tr").count() == 3 and "ЧЕРНОВИК" in pg.inner_text("#modal"), (len(Pn), pg.locator("#qprb tr").count()))
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    lg = get("activity_log", "action='ai_ask'")
    ok("Перекрёстно: «История» — что спросили помощника и какие инструменты он использовал", any("search_material" in x["summary"] for x in lg) and any("make_pass" in x["summary"] for x in lg), [x["summary"] for x in lg[-3:]])
    # --- пульт: пропуска — журнал (подтверждённые тоже)
    pg.goto(B + "/#/pult/pass"); pg.wait_for_timeout(3000); pg.fill("#pultq", NO3); pg.wait_for_timeout(600); t = pg.inner_text("#pultl")
    ok("Пульт → «Пропуска»: подтверждённый пропуск в журнале (кто подтвердил)", "подтверждён" in t and NO3 in t, t[:300])
    br.close()
# --- ОМТС по ссылке
L = api("POST", "/api/vs/skk/links/create", {"name": "Абрамчук А.В. " + S, "scope": "omts", "mode": "view"}, T["admin"])
ok("Ссылка «ОМТС» создана", L.get("token") and L.get("scope") == "omts", L)
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 390, "height": 844}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/?k=" + L["token"]); pg.wait_for_timeout(3500)
    ok("По ссылке — сразу «ОМТС — согласование заявок», других разделов нет", pg.url.endswith("#/omts") and "согласование заявок" in pg.inner_text("main") and pg.locator('nav.bottom a').count() <= 1, pg.url)
    pg.fill("#omtq", NO1); pg.wait_for_timeout(1500)
    ok("Видна заявка: позиции, «нет подписи ОМТС»", f"Сталь арматурная 12 А{S}" in pg.inner_text("#omtl") and "нет подписи ОМТС" in pg.inner_text("#omtl"))
    pg.click(f'[data-oms="{R1}"]'); pg.wait_for_timeout(1500)
    sg = get("requests", f"id='{R1}'")[0]["signatures"]
    ok("«✅ Согласовано ОМТС» — подпись с ФИО специалиста", sg.get("omts", {}).get("name") == "Абрамчук А.В. " + S and "ОМТС" in sg["omts"].get("who", ""), sg)
    ok("На странице — «Согласовано ОМТС — Абрамчук»", "Согласовано ОМТС — Абрамчук" in pg.inner_text("#omtl"))
    tok = pg.evaluate("S.auth"); br.close()
ok("По ссылке ОМТС другие данные закрыты (пульт, заявки, пропуск)", api("GET", "/api/vs/pult", None, tok).get("_err") == 403 and api("GET", "/api/collections/requests/records", None, tok).get("_err") == 403 and api("POST", "/api/vs/pass/draft", {"no": NO1}, tok).get("_err") == 403)
PU = api("GET", "/api/vs/pult", None, T["admin"]); it = [x for x in PU["open"]["items"] if x["no"] == NO1]
ok("Перекрёстно: на пульте у заявки больше нет «нет подписи: ОМТС»", it and not any("ОМТС" in m["t"] for m in it[0]["miss"]), it)
api("POST", "/api/vs/ai/config", {"key": "WRONG_" + "x" * 30}, T["admin"]); api("POST", "/api/vs/ai/config", {"base": "http://127.0.0.1:8097/v1"}, T["admin"])
bad = api("POST", "/api/vs/ai/ask", {"text": "где швеллер"}, T["admin"])
ok("Неверный ключ — понятная ошибка, а не падение", bad.get("_err") == 400 and "ключ" in json.dumps(bad, ensure_ascii=False).lower(), bad)
api("POST", "/api/vs/ai/config", {"off": True}, T["admin"])
ok("Без JS-ошибок", not errs, errs)
srv.shutdown()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
