#!/usr/bin/env python3
# VELESSTROY 1.9.65 — папки «Заявки» и «Поставки (УПД)»: файлы З-7137.pdf / П-9209.jpg; «ubaci zajavke 7137, 7087 u poštu» →
# читаются по одному → «Ждут подтверждения» → проверяю и подтверждаю: заявка — «на почте», УПД — приёмка. Без подтверждения ничего не создаётся.
import json, os, time, glob, base64, threading, urllib.request, urllib.parse, requests
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
UP = "/mnt/user-data/uploads/"; F7137 = glob.glob(UP + "4635c867-*.pdf")[0]; F7087 = glob.glob(UP + "c216a805-*.pdf")[0]; F7131 = glob.glob(UP + "faf71934-*.pdf")[0]
KL = T["kl"]; KLI = uid(KL)
def upload(kind, name, path, tok=KL, who=KLI):
    return requests.post(B + "/api/collections/inbox_files/records", headers={"Authorization": tok}, proxies={"http": None},
        data={"kind": kind, "name": name, "uploaded_by": who}, files={"file": ("f" + os.path.splitext(path)[1], open(path, "rb"), "application/pdf" if path.endswith(".pdf") else "image/jpeg")}).json()
# чисто: папка пустая; заявки 7087 / 7144 нет; 7137 есть (дубль); приёмки 9209 нет
for x in get("inbox_files", "id!=''"): api("DELETE", f"/api/collections/inbox_files/records/{x['id']}", None, SU)
for no in ("7087", "7131", "4321"):
    for x in get("requests", f"number='{no}'"): api("DELETE", f"/api/collections/requests/records/{x['id']}", None, SU)
for x in get("receipts", "upd_number='9209'"): api("DELETE", f"/api/collections/receipts/records/{x['id']}", None, SU)
if not get("requests", "number='7137' && status!='cancelled'"):
    api("POST", "/api/vs/request/create", {"number": "7137", "object": "ОП Марина", "recipient": "Иванов", "handed": True, "items": [{"material": "Кабель", "qty_ordered": "1", "unit": "м"}]}, T["admin"])
# --- файлы в папку
api("POST", "/api/vs/auto/cfg", {"upd_auto": False}, T["admin"])   # 1.9.75: здесь проверяется ручная очередь — автоочередь УПД выключаем (до 1.9.75 маршрута нет — 404, не мешает)
a1 = upload("zay", "З-7137.pdf", F7137); a2 = upload("zay", "Z_7087 ОВиК.pdf", F7087); a3 = upload("upd", "П-9209.jpg", H + "u55a.jpg")
a4 = upload("zay", "Z-4321.pdf", H + "aosr_sample.pdf"); a5 = upload("zay", "z-7131.pdf", F7131)
ok("Файлы в папке: номер из имени (З-7137 → 7137, Z_7087 ОВиК → 7087, П-9209 → 9209), статус «в папке», кто положил",
   [a1.get("number"), a2.get("number"), a3.get("number"), a5.get("number")] == ["7137", "7087", "9209", "7131"] and a1.get("status") == "new" and a3.get("kind") == "upd" and a1.get("by_name"), (a1, a3))
ok("Координатор класть файлы в папку не может", requests.post(B + "/api/collections/inbox_files/records", headers={"Authorization": T["coord1"]}, proxies={"http": None}, data={"kind": "zay", "name": "Z-1.pdf", "uploaded_by": uid(T["coord1"])}, files={"file": ("f.pdf", open(F7137, "rb"), "application/pdf")}).status_code in (400, 403))
# --- помощник: «ubaci zajavke 7137, 7087 i 5555 u poštu» → в очередь (5555 нет в папке), окно — папка
FOLDER = "b1gin" + S + "abcde"; KEY = "AQVNinKey_" + S + "_abcdefghijklmnopqrstu"; CALLS = []
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, o): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body)
        msgs = body.get("messages", []); last = msgs[-1]; user = [m for m in msgs if m["role"] == "user"][-1]["content"].lower()
        def tool(name, args): return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        if last["role"] == "tool": return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Поставил в очередь. " + last["content"][:200]}}]})
        if "pošt" in user or "почт" in user: return tool("inbox_queue", {"kind": "zay", "numbers": ["7137", "7087", "5555"]})
        return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8095), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": FOLDER, "key": KEY, "model": "yandexgpt/latest", "base": "http://127.0.0.1:8095/v1"}, T["admin"])
r = api("POST", "/api/vs/ai/ask", {"text": "ubaci zajavke 7137, 7087 i 5555 u poštu"}, T["admin"])
tr = json.loads([m for m in CALLS[-1]["messages"] if m["role"] == "tool"][-1]["content"])
ok("🤖 «ubaci zajavke … u poštu» → inbox_queue: 7137 и 7087 в очередь, 5555 — нет в папке", r.get("used") == ["inbox_queue"] and tr["queued"] == ["7137", "7087"] and tr["missing"] == ["5555"], tr)
ok("Ответ помощника открывает папку «Заявки» сам", any(a.get("type") == "nav" and a.get("hash") == "#/inbox/zay" and a.get("auto") for a in r.get("actions", [])), r.get("actions"))
ok("Ничего ещё не создано (ждёт чтения и подтверждения)", not get("requests", "number='7087'"))
# --- очередь: по одному, по порядку
n1 = api("POST", "/api/vs/inbox/next", {}, KL); n2 = api("POST", "/api/vs/inbox/next", {}, KL); n3 = api("POST", "/api/vs/inbox/next", {}, KL)
ok("Читаются по одному, по порядку: 7137 → 7087, потом очередь пуста", (n1.get("did") or {}).get("number") == "7137" and (n2.get("did") or {}).get("number") == "7087" and not n3.get("did") and n3.get("ready") == 2, (n1, n2, n3))
L = {x["number"]: x for x in api("GET", "/api/vs/inbox/list?kind=zay", None, KL)["items"]}
ok("7087 — «ждёт подтверждения»: № 7087, 24.11.2026, 17 позиций из текста PDF", L["7087"]["status"] == "ready" and L["7087"]["sum"]["number"] == "7087" and L["7087"]["sum"]["date"] == "2026-11-24" and L["7087"]["sum"]["n"] >= 10 and L["7087"]["sum"]["text"], L.get("7087"))
ok("7137 — предупреждение «заявка уже есть в программе»", L["7137"]["sum"]["dup"] and L["7137"]["sum"]["dup"]["number"] == "7137", L["7137"].get("sum"))
ok("Заявки всё ещё не созданы — только после подтверждения", not get("requests", "number='7087'"))
PU = api("GET", "/api/vs/pult", None, T["admin"])
ok("Пульт → «Папки»: 2 ждут подтверждения, 3 не отправлены", PU.get("inb", {}).get("ready") == 2 and PU["inb"]["fresh"] == 3 and PU["inb"]["n"] == 5 and any(i["no"] == "З-7087" and i["miss"][0]["t"] == "ждёт подтверждения" for i in PU["inb"]["items"]), PU.get("inb"))
# --- ошибка: не заявка (АОСР) → «ошибка», понятный текст
api("POST", "/api/vs/inbox/queue", {"kind": "zay", "numbers": ["Z-4321"]}, KL); e4 = api("POST", "/api/vs/inbox/next", {}, KL)
x4 = [x for x in api("GET", "/api/vs/inbox/list?kind=zay", None, KL)["items"] if x["number"] == "4321"][0]
ok("Файл не заявка → «ошибка» с понятным текстом, остальные не пострадали", x4["status"] == "error" and ("таблиц" in x4["error"].lower() or "прочитать" in x4["error"].lower()), x4)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    r = pg.evaluate("""[cmdParse('ubaci zajavke 7137, 7087 i 5555 u poštu'), cmdParse('внеси УПД 9209'), cmdParse('заявки на почте').kind, cmdParse('папка упд'), cmdParse('заявка 7137').kind, cmdParse('Z-7137 в почту'), cmdParse('ubaci sve zajavke u poštu')]""")
    ok("Команды без помощника: «ubaci zajavke … u poštu», «внеси УПД 9209», «папка упд»; «заявки на почте» — по-старому", r[0]["kind"] == "inbox" and r[0]["k"] == "zay" and r[0]["nos"] == ["7137", "7087", "5555"] and r[1]["k"] == "upd" and r[1]["nos"] == ["9209"] and r[2] == "tile" and r[3]["hash"] == "#/inbox/upd" and r[4] == "req" and r[5]["nos"] == ["7137"] and r[6]["all"] is True, r)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.click("#rqInb"); pg.wait_for_timeout(2000)
    t = pg.inner_text("#inbl")
    ok("Папка «Заявки»: «Ждут подтверждения — 2», «Ошибки — 1», «В папке — не отправлены — 1»", "Ждут подтверждения — 2" in t and "Ошибки — 1" in t and "не отправлены — 1" in t and "уже есть в программе" in t, t[:600])
    pg.click('[data-inbok="%s"]' % a2["id"]); pg.wait_for_timeout(2500)
    ok("«Проверить и подтвердить» → форма заявки: № 7087, позиции прочитаны, «Из папки»", pg.input_value("#rn") == "7087" and pg.locator("#rrows [data-row]").count() >= 10 and "Из папки" in pg.inner_text("#ocrs") and not pg.is_checked("#rhd"))
    pg.evaluate("""document.querySelectorAll('#modal [data-xf="request"] input, #modal [data-xf="request"] select').forEach(i=>{if(!i.value){if(i.tagName==='SELECT'&&i.options.length>1)i.selectedIndex=1;else i.value='Бригада 1'}})""")   # обязательные свои поля (Настройки → поля форм)
    pg.click("#mok"); t0 = time.time()
    while time.time() - t0 < 40 and pg.locator("#modal").count(): pg.wait_for_timeout(500)
    pg.wait_for_timeout(1500)
    R87 = get("requests", "number='7087'")
    ok("Сохранил → заявка 7087 «на почте» (не передана), скан приложен", len(R87) == 1 and not R87[0].get("handed_at") and get("request_files", f"request='{R87[0]['id']}' && kind='signed'"), R87)
    x2 = [x for x in api("GET", "/api/vs/inbox/list?kind=zay", None, KL)["items"] if x["id"] == a2["id"]][0]
    ok("В папке: 7087 → «сделано», ссылка на заявку; снова в папке, а не на странице заявки", x2["status"] == "done" and R87 and x2["ref"] == R87[0]["id"] and x2["ref_no"] == "7087" and pg.url.endswith("#/inbox/zay") and "заявка № 7087" in pg.inner_text("#inbl"), (x2, pg.url))
    pg.goto(B + "/#/pult/mail"); pg.wait_for_timeout(2500)
    ok("Перекрёстно: 7087 на пульте «Заявки на почте»", "7087" in pg.inner_text("#pultl"))
    # ошибка → «Заполнить вручную»: номер из имени файла, файл приложится
    pg.goto(B + "/#/inbox/zay"); pg.wait_for_timeout(2000); pg.click('[data-inbman="%s"]' % a4["id"]); pg.wait_for_timeout(1500)
    ok("Ошибка → «Заполнить вручную»: форма с № 4321 и пустой позицией", pg.input_value("#rn") == "4321" and pg.locator("#rrows [data-row]").count() == 1)
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # удалить из папки
    x6 = upload("zay", "Z-8888.pdf", F7137); pg.goto(B + "/#/inbox/upd"); pg.wait_for_timeout(800); pg.goto(B + "/#/inbox/zay"); pg.wait_for_timeout(1800)
    pg.click('[data-inbdel="%s"]' % x6["id"]); pg.wait_for_timeout(1500)
    ok("🗑 Удалить из папки — файл исчез", not get("inbox_files", f"id='{x6['id']}'") and "8888" not in pg.inner_text("#inbl"))
    # УПД: кнопка «Прочитать → в приёмку», чтение в фоне, страница сама доводит до «ждёт подтверждения»
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1500); pg.click("#rcInb"); pg.wait_for_timeout(1500)
    pg.click('[data-inbq="%s"]' % a3["id"]); t0 = time.time()
    while time.time() - t0 < 420 and "Ждут подтверждения" not in pg.inner_text("#inbl") and "Ошибки" not in pg.inner_text("#inbl"): pg.wait_for_timeout(3000)
    t = pg.inner_text("#inbl"); print("УПД читался:", round(time.time() - t0), "с")
    ok("УПД П-9209: прочитан в фоне → «ждёт подтверждения», № 9209, ТЕХНОСОНУС", "Ждут подтверждения — 1" in t and "9209" in t and "ТЕХНОСОНУС" in t.upper(), t[:500])
    ok("Приёмка ещё не создана", not get("receipts", "upd_number='9209'"))
    pg.click('[data-inbok="%s"]' % a3["id"]); pg.wait_for_timeout(2500)
    ok("Подтвердить УПД → «Новая приёмка» с прочитанным: № 9209, материалы, файл УПД", pg.input_value("#tu") == "9209" and pg.locator("#turm [data-mr]").count() >= 1 and pg.locator("#tun").count() == 1)
    pg.click("#tunok"); pg.wait_for_timeout(800); pg.click("#tunok"); pg.wait_for_timeout(4000)
    RC = get("receipts", "upd_number='9209'")
    ok("«Проверить УПД» → приёмка 9209 создана, материалы и файл УПД в ней", len(RC) == 1 and json.loads(json.dumps(RC[0].get("upd_items") or [])) and get("attachments", f"receipt='{RC[0]['id']}' && kind='document'"), RC[:1])
    x3 = [x for x in api("GET", "/api/vs/inbox/list?kind=upd", None, KL)["items"] if x["id"] == a3["id"]][0]
    ok("В папке УПД: «сделано» → приёмка УПД № 9209", x3["status"] == "done" and RC and x3["ref"] == RC[0]["id"], x3)
    pg.evaluate("tunClose(true)"); pg.wait_for_timeout(300)
    br.close()
# --- страница папки закрыта: сервер сам читает раз в минуту
api("POST", "/api/vs/inbox/queue", {"kind": "zay", "numbers": ["7131"]}, KL); t0 = time.time(); st = ""
while time.time() - t0 < 130:
    st = [x for x in api("GET", "/api/vs/inbox/list?kind=zay", None, KL)["items"] if x["number"] == "7131"][0]["status"]
    if st in ("ready", "error"): break
    time.sleep(5)
ok("Папка закрыта — сервер сам прочитал 7131 (раз в минуту) → «ждёт подтверждения»", st == "ready", st)
lg = [x["action"] for x in get("activity_log", "action~'inbox_'")]
ok("«История»: в папку, в очередь, подтверждено", all(a in lg for a in ("inbox_add", "inbox_queue", "inbox_done")), set(lg))
api("POST", "/api/vs/ai/config", {"off": True}, T["admin"])
ok("Без JS-ошибок", not errs, errs)
srv.shutdown()
n = sum(1 for _, c in RES if c); api("POST", "/api/vs/auto/cfg", {"upd_auto": True}, T["admin"])
print(f"{n}/{len(RES)} passed")
