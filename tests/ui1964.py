#!/usr/bin/env python3
# VELESSTROY 1.9.64 — помощник отвечает с доказательствами: «сколько выдано / по каким заявкам» (все заявки, открытые и закрытые),
# под ответом карточки: заявка (кто, когда, сколько), фото (подписанная заявка), пропуск; УПД с фото приёмки; флажок с фото
import json, os, time, io, base64, threading, urllib.request, urllib.parse, requests
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
def jpg(color):
    b = io.BytesIO(); Image.new("RGB", (900, 700), color).save(b, "JPEG", quality=90); return b.getvalue()
def upload(col, data, fname, tok):
    return requests.post(B + f"/api/collections/{col}/records", headers={"Authorization": tok}, proxies={"http": None}, data=data, files={("photo" if col == "smap_flags" else "file"): (fname, jpg((200, 120, 40)), "image/jpeg")}).json()
FOLDER = "b1gev" + S + "abcde"; KEY = "AQVNevKey_" + S + "_abcdefghijklmnopqrstu"; CALLS = []
MAT = f"Штукатурка цементная высокопрочная ОСНОВИТ Стартвэлл PC22 H {S}"
class Y(BaseHTTPRequestHandler):   # поддельный Yandex AI Studio: вызывает инструменты как настоящая модель
    def log_message(self, *a): pass
    def _send(self, code, o): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        if self.headers.get("Authorization") != "Bearer " + KEY: return self._send(401, {"error": {"message": "bad key"}})
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body)
        msgs = body.get("messages", []); last = msgs[-1]; user = [m for m in msgs if m["role"] == "user"][-1]["content"].lower()
        def tool(name, args): return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        if last["role"] == "tool": return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Ответ: " + last["content"][:400]}}]})
        if "material_issues" in user and "из прошлого вопроса" in user: return tool("material_issues", {"query": "основит " + S})
        if "выдано" in user: return tool("material_issues", {"query": "штукатурки основит " + S})
        if "пришло" in user: return tool("material_arrivals", {"query": "арматуры " + S, "days": 30})
        if "где" in user: return tool("search_material", {"query": "основит " + S})
        if "заявка" in user: return tool("request_details", {"number": NA})
        return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8098), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": FOLDER, "key": KEY, "model": "yandexgpt/latest", "base": "http://127.0.0.1:8098/v1"}, T["admin"])
ADM = uid(T["admin"]); KLI = uid(T["kl"])
# --- данные: две заявки на штукатурку (открытая: выдано 600 из 1000; закрытая и подписанная: 500 из 500, фото, пропуск)
NA, NB = "Ш64-" + S, "Щ64-" + S
def mk(no, who, qty):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": who, "handed": True, "items": [{"material": MAT, "qty_ordered": str(qty), "unit": "кг"}, {"material": "Грунтовка " + S, "qty_ordered": "5", "unit": "шт"}]}, T["admin"])
    rid = r.get("request"); its = get("request_items", f"request='{rid}'"); return rid, [x for x in its if x["material"] == MAT][0]["id"]
RA, IA = mk(NA, "Петров " + S, 1000); RB, IB = mk(NB, "Сидоров " + S, 500)
api("POST", "/api/vs/request/issue", {"item": IA, "qty_issued": "600"}, T["kl"]); api("POST", "/api/vs/request/issue", {"item": IB, "qty_issued": "500"}, T["kl"])
api("PATCH", f"/api/collections/requests/records/{RB}", {"status": "closed", "signed_all": True}, SU)
F1 = upload("request_files", {"request": RB, "kind": "signed", "uploaded_by": ADM}, "podpis.jpg", T["admin"])
PB = api("POST", "/api/vs/pass/draft", {"nos": [NB]}, T["admin"]).get("pass", {})
ok("Подготовка: 2 заявки, выдача, фото подписанной заявки, пропуск", RA and RB and F1.get("id") and PB.get("id"), (F1, PB))
# приёмка с фото + флажок с фото
RC = api("POST", "/api/vs/upd/check", {"upd": "Ж64-" + S, "supplier": "ООО Металл " + S, "steps": True}, T["kl"]).get("receipt")
api("POST", "/api/vs/receipt/upd_items", {"receipt": RC, "upd_number": "Ж64-" + S, "items": [{"name": f"Арматура А500 12 {S}", "qty": 7.5, "unit": "т"}]}, T["kl"])
A1 = upload("attachments", {"receipt": RC, "kind": "document", "uploaded_by": KLI}, "upd.jpg", T["kl"])
FL = upload("smap_flags", {"material": f"Штукатурка ОСНОВИТ {S}", "qty": "40", "unit": "меш", "zone": "Ряд 7", "no": "64" + S[-2:], "created_by": ADM}, "flag.jpg", T["admin"])
ok("Подготовка: приёмка с фото, флажок с фото", A1.get("id") and FL.get("id"), (A1, FL))

# --- API: «сколько основит штукатурки выдано» (форма слова другая, чем в заявке — «штукатурки»)
r1 = api("POST", "/api/vs/ai/ask", {"text": "сколько основит штукатурки выдано"}, T["admin"])
res = json.loads([m for m in CALLS[-1]["messages"] if m["role"] == "tool"][-1]["content"])
ok("«сколько … выдано» → material_issues (все заявки), «штукатурки» находит «Штукатурка»", r1.get("used") == ["material_issues"] and res["requests_total"] == 2 and res["requests_with_issue"] == 2, (r1.get("used"), res.get("requests_total")))
ok("Итог выдано 1100 кг из 1500 (а не поставлено / не остаток)", any(t["unit"] == "кг" and t["issued"] == 1100 and t["ordered"] == 1500 for t in res["totals"]), res["totals"])
ok("Подсказка модели: «вопрос о выдаче — material_issues»", "material_issues" in [m for m in CALLS[-1]["messages"] if m["role"] == "user"][-1]["content"])
ev = r1.get("ev", []); cA = [c for c in ev if NA in c["t"]]; cB = [c for c in ev if NB in c["t"]]
ok("Доказательства: карточки обеих заявок", len(cA) == 1 and len(cB) == 1, [c["t"] for c in ev])
ok("Карточка открытой: «выдано 600 из 1000 кг», заявитель, объект", cA and any("выдано 600 из 1000 кг" in x for x in cA[0]["l"]) and "Петров " + S in cA[0]["s"] and "ОП Марина" in cA[0]["s"] and cA[0]["h"] == "#/request/" + RA, cA)
ok("Карточка закрытой: «✍ подписи есть», фото подписанной заявки, пропуск", cB and "✍ подписи есть" in cB[0]["s"] and cB[0]["ph"] and cB[0]["ph"][0]["k"] == "подписанная заявка" and cB[0]["ph"][0]["id"] == F1["id"] and cB[0]["ps"] and cB[0]["ps"][0]["id"] == PB["id"], cB)
ok("Грунтовка из тех же заявок не попала в ответ", not any("Грунтовка" in x for c in ev for x in c["l"]))
# уточняющий вопрос: материал из прошлого вопроса
r2 = api("POST", "/api/vs/ai/ask", {"text": "по каким заявкам?", "history": [{"role": "user", "content": "сколько основит штукатурки выдано"}, {"role": "assistant", "content": r1.get("answer", "")}]}, T["admin"])
um = [m for m in CALLS[-2]["messages"] if m["role"] == "user"][-1]["content"]
ok("«по каким заявкам?» — подсказка: материал из прошлого вопроса; снова две заявки с доказательствами", "из прошлого вопроса: «сколько основит штукатурки выдано»" in um and len(r2.get("ev", [])) == 2, (um[-200:], len(r2.get("ev", []))))
# приход — УПД с фото приёмки; поиск — флажок с фото; заявка по номеру
r3 = api("POST", "/api/vs/ai/ask", {"text": "сколько пришло арматуры за месяц"}, T["admin"]); c3 = [c for c in r3.get("ev", []) if "Ж64-" + S in c["t"]]
ok("Приход: карточка УПД Ж64 с фото из приёмки", c3 and c3[0]["h"] == "#/receipt/" + RC and c3[0]["ph"] and c3[0]["ph"][0]["c"] == "attachments" and any("7.5 т" in x for x in c3[0]["l"]), r3.get("ev"))
r4 = api("POST", "/api/vs/ai/ask", {"text": "где основит лежит?"}, T["admin"]); c4 = [c for c in r4.get("ev", []) if c["h"] == "#/map/f=" + FL.get("id", "")]
ok("Поиск: флажок «Ряд 7» с фото и ссылкой на карту", c4 and c4[0]["ph"] and c4[0]["ph"][0]["c"] == "smap_flags" and "Ряд 7" in c4[0]["t"], r4.get("ev"))
ok("Поиск: открытая заявка — тоже карточкой", any(NA in c["t"] for c in r4.get("ev", [])))
r5 = api("POST", "/api/vs/ai/ask", {"text": "заявка " + NA}, T["admin"]); c5 = r5.get("ev", [])
ok("Заявка по номеру: карточка со всеми позициями", len(c5) == 1 and len(c5[0]["l"]) == 2 and "фото и пропусков по заявке нет" == c5[0]["none"], c5)
# маленькие картинки (миграция 1.9.64): фото приёмки отдаётся уменьшенным
ft = api("POST", "/api/files/token", {}, T["kl"]).get("token")
big = requests.get(B + f"/api/files/attachments/{A1['id']}/{A1['file']}?token={ft}", proxies={"http": None}); sm = requests.get(B + f"/api/files/attachments/{A1['id']}/{A1['file']}?thumb=200x200&token={ft}", proxies={"http": None})
ok("Фото приёмки: есть миниатюра 200×200 (меньше оригинала)", sm.status_code == 200 and big.status_code == 200 and Image.open(io.BytesIO(sm.content)).size == (200, 200) and len(sm.content) < len(big.content), (sm.status_code, len(sm.content), len(big.content)))

errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.click("#cmdb"); pg.wait_for_timeout(400); pg.fill("#cmdki", "сколько основит штукатурки выдано"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(4000)
    t = pg.inner_text("#cmdkc")
    ok("Окно: под ответом карточки заявок «выдано 600 из 1000 кг», «⚠/✍», кнопка пропуска", pg.locator("#cmdkc .aiev").count() == 2 and "выдано 600 из 1000 кг" in t and "✍ подписи есть" in t and "🧾" in t, t[:600])
    img = pg.locator("#cmdkc .aievp img").first
    ok("Фото подписанной заявки показано картинкой (загрузилось)", img.count() and pg.evaluate("i=>i.complete&&i.naturalWidth>0", img.element_handle()) and "thumb=200x200" in img.get_attribute("src"))
    pg.locator("#cmdkc [data-aip]").first.click(); pg.wait_for_timeout(1500)
    ok("Клик по пропуску — открылся пропуск по заявке", pg.locator("#qprb").count() == 1 and NB in pg.inner_text("#modal"), pg.inner_text("#modal")[:200] if pg.locator("#modal").count() else "")
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    pg.click("#cmdb"); pg.wait_for_timeout(400); pg.fill("#cmdki", "сколько основит штукатурки выдано"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(3500)
    pg.locator("#cmdkc [data-aih]", has_text=NA).first.click(); pg.wait_for_timeout(2000)
    ok("Клик по карточке — открылась заявка, окно помощника закрылось", pg.url.endswith("#/request/" + RA) and pg.locator("#cmdk").count() == 0, pg.url)
    pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(500)
    pg.click("#cmdfab"); pg.wait_for_timeout(400); pg.fill("#cmdki", "сколько пришло арматуры за месяц"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(3500)
    if pg.locator("#modal").count(): pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    br.close()
lg = get("activity_log", "action='ai_ask'")
ok("Перекрёстно: «История» — вопрос «сколько … выдано» → material_issues", any("material_issues" in x["summary"] and "выдано" in x["summary"] for x in lg))
api("POST", "/api/vs/ai/config", {"off": True}, T["admin"])
ok("Без JS-ошибок", not errs, errs)
srv.shutdown()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
