#!/usr/bin/env python3
# VELESSTROY 1.9.89 — 🔑 код получателя при отгрузке (водитель не знает), 🚚 ссылка водителю (приёмка по коду на его телефоне),
# 📱 SMS (SMS.ru — здесь тестовый сервер, денег не тратит): код получателю и заказчику — ссылка «все ваши заявки»; лимит, журнал, ключ только на сервере
import json, os, re, time, threading, stat, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import requests
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]; LET = "".join("АБВГДЕЖЗИК"[int(c)] for c in S)   # в названиях машин без цифр — код не спутать
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, tok=SU): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=-created&filter=" + q(flt), None, tok).get("items", [])
def one(col, id_, tok=SU): return api("GET", f"/api/collections/{col}/records/{id_}", None, tok)
JPG = open(H + "t36.jpg", "rb").read()
KL = json.load(open(H + "ctx.json"))["ids"]["kl"]
# ---------- тестовый «SMS.ru» ----------
SMS = []
class Mock(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, o):
        b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0); f = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode()).items()}; f["_path"] = self.path; SMS.append(f)
        to = f.get("to", "")
        if to.endswith("0000"): return self._send({"status": "OK", "status_code": 100, "sms": {to: {"status": "ERROR", "status_code": 202, "status_text": "Неправильно указан номер телефона получателя"}}, "balance": 99.5})
        self._send({"status": "OK", "status_code": 100, "sms": {to: {"status": "OK", "status_code": 100, "sms_id": "t" + str(len(SMS)), "cost": "6.00"}}, "balance": 99.5})
    def do_GET(self):
        SMS.append({"_path": self.path}); self._send({"status": "OK", "status_code": 100, "balance": 123.45})
srv = ThreadingHTTPServer(("127.0.0.1", 5077), Mock); threading.Thread(target=srv.serve_forever, daemon=True).start()
sends = lambda: [x for x in SMS if x.get("_path") == "/sms/send"]
KEY = "TEST1234-ABCD-EF56-7890-ABCDEF123456"

# ---------- 1. настройки: только администратор; ключ не возвращается ----------
st = api("GET", "/api/vs/sms/status", None, T["admin"])
ok("Настройки SMS: по умолчанию выключено (код получателя выкл., SMS не подключены)", st.get("on") is False and st.get("code_on") is False and st.get("cap") == 100, st)
ok("Кладовщику настройки SMS недоступны", api("GET", "/api/vs/sms/status", None, T["kl"]).get("_err") == 403, "")
ok("В шаблоне SMS с кодом нет {код} — не сохраняется", "{код}" in api("POST", "/api/vs/sms/config", {"tpl_code": "Груз отправлен"}, T["admin"]).get("_msg", ""), "")
ok("Включить SMS без ключа нельзя (подсказка вставить api_id)", "api_id" in api("POST", "/api/vs/sms/config", {"sms_code": True}, T["admin"]).get("_msg", ""), "")
r = api("POST", "/api/vs/sms/config", {"key": KEY, "url": "http://127.0.0.1:5077", "code_on": True, "sms_code": True, "sms_order": True, "cap": 50, "base": B}, T["admin"])
ok("Сохранено: SMS включены, ключ показан только хвостом •••3456, полного ключа в ответе нет", r.get("on") and r.get("key") == "•••3456" and KEY not in json.dumps(r) and r.get("code_on") and r.get("sms_order"), r)
env = H + "backup_state/sms.env"
ok("Ключ лежит только на сервере: backup_state/sms.env с правами 600, в базе (org_settings) ключа нет",
   os.path.exists(env) and stat.S_IMODE(os.stat(env).st_mode) == 0o600 and KEY in open(env).read() and KEY not in json.dumps(get("org_settings", "key='sms_cfg'")), (os.path.exists(env), get("org_settings", "key='sms_cfg'")))

# ---------- 2. SMS заказчику: телефон вписали → SMS со ссылкой; новая заявка того же получателя — SMS сразу ----------
REC = "Прораб Петров " + LET
def mkreq(num, mats, rec=REC):
    j = api("POST", "/api/vs/request/create", {"number": num, "object": "Корпус 7", "recipient": rec, "items": [{"material": m, "qty_ordered": str(qn), "unit": u} for m, qn, u in mats], "handed": True}, T["kl"])
    return j["request"]
n0 = len(sends())
R1 = mkreq("SMS-" + S, [("Арматура А500С Ø12", 10, "т"), ("Сетка кладочная 50х50", 80, "шт")])
ok("Новая заявка без телефона — SMS не уходит", len(sends()) == n0 and not one("requests", R1).get("sms_order_at"), sends()[n0:])
api("POST", "/api/vs/request/contact", {"request": R1, "phone": "8 (900) 123-45-67", "pickup_until": ""}, T["kl"])
o1 = sends()[n0:]
ok("Вписали телефон 8 (900) 123-45-67 → одна SMS на 79001234567: «Заявка SMS-… принята: ссылка»", len(o1) == 1 and o1[0]["to"] == "79001234567" and o1[0]["msg"].startswith("Заявка SMS-" + S + " принята: " + B + "/h/") and o1[0]["api_id"] == KEY, o1)
ok("Ключ уходит только в SMS.ru; в заявке отмечено, что SMS отправлено", bool(one("requests", R1).get("sms_order_at")), one("requests", R1))
api("POST", "/api/vs/request/contact", {"request": R1, "phone": "8 (900) 123-45-67", "pickup_until": "2026-12-31"}, T["kl"])
ok("Повторное сохранение телефона — вторая SMS не уходит (одна на заявку)", len(sends()) == n0 + 1, sends()[n0:])
R2 = mkreq("SMS2-" + S, [("Утеплитель 100 мм", 24, "уп"), ("Профиль ПН 50", 40, "шт")])
o2 = sends()[n0 + 1:]
ok("Новая заявка того же получателя → SMS сразу (телефон из справочника), та же ссылка", len(o2) == 1 and o2[0]["to"] == "79001234567" and o1[0]["msg"].split(": ")[-1] == o2[0]["msg"].split(": ")[-1], o2)
TOK = re.search(r"/h/([A-Za-z0-9]+)$", o1[0]["msg"]).group(1)
rr = requests.get(B + "/h/" + TOK, allow_redirects=False, proxies={"http": None})
ok("Короткая ссылка /h/… открывает страницу «Ваши заявки» (h.html)", rr.status_code == 302 and rr.headers.get("Location") == "/h.html?t=" + TOK, (rr.status_code, rr.headers.get("Location")))
hd = api("GET", "/api/vs/pub/hist/" + TOK)
nums = [x["number"] for x in hd.get("requests", [])]
ok("История заказчика без входа: обе заявки, позиции, заказано/выдано; телефон скрыт (***4567)",
   "SMS-" + S in nums and "SMS2-" + S in nums and hd["phone"] == "***4567" and [i for x in hd["requests"] if x["number"] == "SMS-" + S for i in x["items"]][0]["ordered"] == 10, hd)
ok("Чужая / выдуманная ссылка истории — 404", api("GET", "/api/vs/pub/hist/zzzzzzzzzz").get("_err") == 404, "")

# ---------- 3. отгрузка: код выдаётся при отправке, приходит SMS, в API кода не видно ----------
I1 = get("request_items", f"request='{R1}'"); I1 = sorted(I1, key=lambda x: x["sort"])
I2 = sorted(get("request_items", f"request='{R2}'"), key=lambda x: x["sort"])
def ship(item, qty, veh):
    j = api("POST", "/api/vs/shipment/create", {"vehicle": veh, "lines": [{"item": item, "qty": str(qty)}], "steps": ["Погрузка"]}, T["kl"]); sid = j["shipment"]
    requests.post(B + "/api/collections/request_files/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"request": one("request_items", item)["request"], "kind": "shipment", "shipment": sid, "uploaded_by": KL}, files={"file": ("s.jpg", JPG, "image/jpeg")})
    return sid
V1 = "КАМАЗ код " + LET
SH1 = ship(I1[0]["id"], 4, V1)
n1 = len(sends())
sr = api("POST", "/api/vs/request/shipment/action", {"shipment": SH1, "action": "send"}, T["kl"])
cs = sends()[n1:]
m = re.match(r"^Код получения груза по заявке SMS-" + S + r": (\d{4})\. Водителю не сообщайте\.$", cs[0]["msg"]) if cs else None
ok("ОТПРАВИТЬ → код из 4 цифр SMS получателю (79001234567); ответ кладовщику — только «отправлено» без кода",
   m and cs[0]["to"] == "79001234567" and sr.get("sms") and sr["sms"][0]["ok"] and set(sr["sms"][0].keys()) == {"phone", "ok", "error"}, (cs, sr))
C1 = m.group(1) if m else "0000"
ok("SMS с кодом — 1 SMS (до 70 букв, ≈6–9 ₽)", m and len(cs[0]["msg"]) <= 70, cs[0]["msg"] if cs else "")
k1 = one("request_shipments", SH1, T["kl"]); a1 = one("request_shipments", SH1, T["admin"])
ok("Через API программы кода не видно ни кладовщику, ни администратору (поле скрыто), видно только «код выдан»",
   k1.get("pickup_on") is True and "pickup_code" not in k1 and "pickup_code" not in a1 and "pickup_tries" not in k1, k1)
lg = [x for x in get("sms_log", "kind='code'", T["admin"]) if x["shipment"] == SH1]
ok("Журнал SMS (только администратор): текст с кодом записан как «••••», номер скрыт (+7900***4567)",
   lg and "••••" in lg[0]["text"] and C1 not in lg[0]["text"] and lg[0]["phone"] == "+7900***4567" and lg[0]["status"] == "sent" and not get("sms_log", "id!=''", T["kl"]), lg)
al = [x for x in get("activity_log", "summary~'" + V1 + "'") if re.search(r"(?<!\d)" + C1 + r"(?!\d)", x["summary"])]
ok("В общем журнале действий код не пишется (только «код выдан / отправлен»)", not al and any("код получателя" in x["summary"] for x in get("activity_log", "summary~'" + V1 + "'")), al)
ok("Кладовщик код посмотреть не может", api("GET", "/api/vs/shipment/code?id=" + SH1, None, T["kl"]).get("_err") == 403, "")
bc = api("GET", "/api/vs/shipment/code?id=" + SH1, None, T["boss"])
ok("Руководитель видит код («🔑 Показать код») — и это пишется в журнал", bc.get("code") == C1 and any("код получателя показан" in x["summary"] for x in get("activity_log", "summary~'" + V1 + "'")), bc)

# ---------- 4. «Доставлено» у кладовщика: без кода — запрет, неверный — счёт попыток ----------
d0 = api("POST", "/api/vs/request/shipment/action", {"shipment": SH1, "action": "deliver", "issue": [{"item": I1[0]["id"], "qty": 4}]}, T["kl"])
ok("«ДОСТАВЛЕНО» без кода — запрет ⛔ «Нужен код получателя…»", d0.get("_err") == 409 and "Нужен код получателя" in d0.get("_msg", ""), d0)
wrong = "0000" if C1 != "0000" else "1111"
d1 = api("POST", "/api/vs/request/shipment/action", {"shipment": SH1, "action": "deliver", "code": wrong, "issue": []}, T["kl"])
ok("Неверный код — запрет, «осталось попыток: 4», попытка сохранена", d1.get("_err") == 409 and "осталось попыток: 4" in d1.get("_msg", "") and one("request_shipments", SH1).get("pickup_tries") == 1, d1)

# ---------- 5. 5 неверных попыток — блок; руководитель подтверждает с объяснением (обход) ----------
SH2 = ship(I1[1]["id"], 10, "Манипулятор " + LET); n2 = len(sends())
api("POST", "/api/vs/request/shipment/action", {"shipment": SH2, "action": "send"}, T["kl"])
C2 = re.search(r": (\d{4})\.", sends()[n2]["msg"]).group(1)
bad = "0000" if C2 != "0000" else "1111"
for i in range(5): dl = api("POST", "/api/vs/request/shipment/action", {"shipment": SH2, "action": "deliver", "code": bad, "issue": []}, T["kl"])
ok("5-я неверная попытка → «код заблокирован»", "заблокирован" in dl.get("_msg", ""), dl)
dl = api("POST", "/api/vs/request/shipment/action", {"shipment": SH2, "action": "deliver", "code": C2, "issue": []}, T["kl"])
ok("После блокировки даже верный код не проходит", dl.get("_err") == 409 and "заблокирован" in dl.get("_msg", ""), dl)
dl = api("POST", "/api/vs/request/shipment/action", {"shipment": SH2, "action": "deliver", "issue": [], "override": "Получатель потерял код, подтвердил по телефону"}, T["boss"])
s2 = one("request_shipments", SH2)
ok("Руководитель с объяснением — «Доставлено» (обход записан: ⚠ ОБХОД ЗАПРЕТА)", dl.get("ok") and s2["status"] == "delivered" and s2["received_via"] == "override" and any("ОБХОД ЗАПРЕТА" in x["summary"] and "потерял код" in x["summary"] for x in get("activity_log", "action='override'")), (dl, s2))

# ---------- 6. 🚚 ссылка водителю: код вводит человек получателя на телефоне водителя ----------
SH3 = ship(I2[0]["id"], 3, "Газель " + LET)
dlk = api("POST", "/api/vs/share/create", {"shipment": SH3, "hours": 24, "note": "водитель", "kind": "driver"}, T["kl"])
rlk = api("POST", "/api/vs/share/create", {"shipment": SH3, "hours": 24, "note": "прораб"}, T["kl"])
ok("Ссылки: «водителю» и «получателю» — разные", dlk.get("kind") == "driver" and rlk.get("kind") == "" and dlk["token"] != rlk["token"], (dlk, rlk))
ok("До отправки у водителя поля кода нет (код ещё не выдан)", api("GET", "/api/vs/pub/ship/" + dlk["token"]).get("pickup") is None, api("GET", "/api/vs/pub/ship/" + dlk["token"]))
n3 = len(sends()); api("POST", "/api/vs/request/shipment/action", {"shipment": SH3, "action": "send"}, T["kl"]); C3 = re.search(r": (\d{4})\.", sends()[n3]["msg"]).group(1)
pr = api("GET", "/api/vs/pub/ship/" + rlk["token"]); pd = api("GET", "/api/vs/pub/ship/" + dlk["token"])
ok("Ссылка получателя показывает код; ссылка водителя — только «введите код», самого кода в ответе нет",
   pr.get("pickup", {}).get("code") == C3 and pd.get("pickup") == {"need": True, "locked": False} and '"code"' not in json.dumps(pd), (pr.get("pickup"), pd.get("pickup")))
ok("По ссылке получателя приёмку не провести (только у водителя)", api("POST", f"/api/vs/pub/ship/{rlk['token']}/receive", {"code": C3, "name": "Кузнецов"}).get("_err") == 403, "")
ok("Без фамилии — «Напишите, кто принял»", "кто принял" in api("POST", f"/api/vs/pub/ship/{dlk['token']}/receive", {"code": C3, "name": ""}).get("_msg", ""), "")
w3 = "0000" if C3 != "0000" else "1111"
ok("Неверный код на телефоне водителя — «Неверный код получателя»", "Неверный код получателя" in api("POST", f"/api/vs/pub/ship/{dlk['token']}/receive", {"code": w3, "name": "Кузнецов"}).get("_msg", ""), "")
it0 = one("request_items", I2[0]["id"])["qty_issued"]
rc = api("POST", f"/api/vs/pub/ship/{dlk['token']}/receive", {"code": C3, "name": "Кузнецов"})
s3 = one("request_shipments", SH3)
ok("Верный код + «Кузнецов» → ДОСТАВЛЕНО, принял Кузнецов (по коду), выдача 3 уп. записана в заявку",
   rc.get("ok") and rc.get("issued") == 1 and s3["status"] == "delivered" and s3["received_via"] == "code" and s3["received_name"] == "Кузнецов" and one("request_items", I2[0]["id"])["qty_issued"] == it0 + 3, (rc, s3))
ok("Склад видит в журнале «ДОСТАВЛЕНО — принял «Кузнецов» по коду получателя»", any("принял «Кузнецов» по коду получателя" in x["summary"] for x in get("activity_log", "action='shipment_deliver'")), "")
ok("Второй раз — «Груз уже принят»", "уже принят" in api("POST", f"/api/vs/pub/ship/{dlk['token']}/receive", {"code": C3, "name": "Кузнецов"}).get("_msg", ""), "")
hd = api("GET", "/api/vs/pub/hist/" + TOK)
ok("История заказчика: по заявке SMS2 — машина доставлена, принял Кузнецов", any(x["vehicle"] == "Газель " + LET and x["status"] == "delivered" and x["received_name"] == "Кузнецов" for r_ in hd["requests"] for x in r_["ships"]), hd)

# ---------- 7. ✕ ТЕСТ УКРЕЩИВАНИЯ: туннель погрузки уже записал выдачу — по коду второй раз не прибавляется ----------
SH4 = ship(I2[1]["id"], 2, "Валдай " + LET); n4 = len(sends())
api("POST", "/api/vs/request/shipment/action", {"shipment": SH4, "action": "send"}, T["kl"]); C4 = re.search(r": (\d{4})\.", sends()[n4]["msg"]).group(1)
api("PATCH", "/api/collections/request_shipments/records/" + SH4, {"issue_done": True}, SU)
d4 = api("POST", "/api/vs/share/create", {"shipment": SH4, "hours": 2, "kind": "driver"}, T["kl"])
q4 = one("request_items", I2[1]["id"])["qty_issued"]
rc4 = api("POST", f"/api/vs/pub/ship/{d4['token']}/receive", {"code": C4, "name": "Орлов"})
ok("✕ Туннель погрузки: выдача уже записана — приёмка по коду не прибавляет второй раз", rc4.get("ok") and rc4.get("issued") == 0 and one("request_items", I2[1]["id"])["qty_issued"] == q4, (rc4, q4))

# ---------- 8. деньги: месячный лимит, ошибка номера, баланс, проверочная SMS ----------
st = api("GET", "/api/vs/sms/status", None, T["admin"])
api("POST", "/api/vs/sms/config", {"cap": st["month"]["parts"]}, T["admin"])
SH5 = ship(I1[0]["id"], 1, "Урал " + LET); n5 = len(sends())
api("POST", "/api/vs/request/shipment/action", {"shipment": SH5, "action": "send"}, T["kl"])
cap = [x for x in get("sms_log", "kind='code'", T["admin"]) if x["shipment"] == SH5]
ok("Месячный лимит исчерпан → SMS не уходит (в SMS.ru ничего), в журнале SMS «лимит», код всё равно выдан", len(sends()) == n5 and cap and cap[0]["status"] == "cap" and "лимит" in cap[0]["error"] and one("request_shipments", SH5, T["kl"]).get("pickup_on"), (cap, sends()[n5:]))
api("POST", "/api/vs/sms/config", {"cap": 0}, T["admin"])
R3 = mkreq("SMS3-" + S, [("Цемент М500", 5, "т")], rec="Бригада Ноль " + LET)
api("POST", "/api/vs/request/contact", {"request": R3, "phone": "+7 900 000-0000", "pickup_until": ""}, T["kl"])
e3 = [x for x in get("sms_log", "kind='order'", T["admin"]) if x["request"] == R3]
ok("SMS.ru не принял номер → в журнале SMS ошибка «Неправильно указан номер…», в заявке SMS не отмечено", e3 and e3[0]["status"] == "error" and "Неправильно указан номер" in e3[0]["error"] and not one("requests", R3).get("sms_order_at"), e3)
ok("💰 Баланс SMS.ru (тестовый): 123,45 ₽", api("GET", "/api/vs/sms/balance", None, T["admin"]).get("balance") == 123.45, "")
tt = api("POST", "/api/vs/sms/test", {"phone": "+7 900 111-22-33"}, T["admin"])
ok("✉ Проверочная SMS уходит на +79001112233; неверный номер — ошибка", tt.get("ok") and sends()[-1]["to"] == "79001112233" and api("POST", "/api/vs/sms/test", {"phone": "12"}, T["admin"]).get("_err") == 400, tt)

errs = []
with sync_playwright() as p:
    br = p.chromium.launch()
    def page(user):
        pg = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True).new_page(); pg.on("pageerror", lambda e, u=user: errs.append(u + ": " + str(e) + " @ " + str(getattr(e, "stack", ""))[:600])); pg.on("dialog", lambda x: x.accept())
        pg.goto(B + "/"); pg.fill("#li", user); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2200)
        if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
        return pg
    # --- администратор: настройки
    pa = page("admin")
    pa.goto(B + "/#/tools"); pa.wait_for_timeout(900); pa.click("#tlSms"); pa.wait_for_timeout(900)
    ok("«Инструменты» → «📱 SMS и код получателя»: подключено, ключ •••3456, галочки как сохранены", "SMS подключены" in pa.inner_text("#smst") and "•••3456" in pa.inner_text("#smst") and pa.is_checked("#smc") and pa.is_checked("#sms1") and pa.is_checked("#sms2"), pa.inner_text("#smst"))
    ok("Счётчик под шаблоном: SMS с кодом — «1 SMS · ≈8 ₽»", "1 SMS · ≈8 ₽" in pa.inner_text("#smn1"), pa.inner_text("#smn1"))
    TPL = "Заявка {номер} принята. Материалы: {материалы}. Все ваши заявки и что выдано: {ссылка}"
    pa.fill("#smt2", TPL); pa.wait_for_timeout(200)
    exs = TPL.replace("{номер}", "7112").replace("{материалы}", "Арматура А500С Ø12; Сетка 50×50").replace("{ссылка}", B + "/h/aB3dE5gH7k")
    np_ = 1 if len(exs) <= 70 else -(-len(exs) // 67)
    ok(f"Длинный шаблон ({len(exs)} букв) — счётчик сразу показывает {np_} SMS и ≈{np_*8} ₽", np_ >= 2 and f"{np_} SMS · ≈{np_*8} ₽" in pa.inner_text("#smn2"), pa.inner_text("#smn2"))
    ok("Журнал «Последние SMS» в настройках: код в тексте скрыт (••••)", pa.locator("#smlog").count() == 1 and "••••" in pa.inner_text("#smlog") and C1 not in pa.inner_text("#smlog"), "")
    pa.click("[data-close]"); pa.wait_for_timeout(300)
    # --- кладовщик: «Доставлено» с кодом в окне
    pk = page("kl")
    SH6 = ship(I1[0]["id"], 1, "Камаз окно " + LET); n6 = len(sends()); api("POST", "/api/vs/request/shipment/action", {"shipment": SH6, "action": "send"}, T["kl"]); C6 = re.search(r": (\d{4})\.", sends()[n6]["msg"]).group(1)
    pk.goto(B + "/#/request/" + R1); pk.wait_for_timeout(1800)
    card = pk.locator(f'[data-pkc="{SH6}"]')
    ok("Карточка отгрузки: «🔑 ПРИЁМКА ПО КОДУ ПОЛУЧАТЕЛЯ»; у кладовщика кнопки «Показать код» нет", card.count() == 1 and "ПРИЁМКА ПО КОДУ ПОЛУЧАТЕЛЯ" in card.inner_text() and pk.locator(f'[data-shcode="{SH6}"]').count() == 0, card.inner_text() if card.count() else "")
    ok("Кнопка «🚚 Ссылка водителю» у отправленной машины", pk.locator(f'[data-shx="drv"][data-sh="{SH6}"]').count() == 1, "")
    pk.click(f'[data-shx="drv"][data-sh="{SH6}"]'); pk.wait_for_timeout(700)
    ok("Окно «🚚 Ссылка для водителя»: «Кода он не видит»", "Ссылка для водителя" in pk.inner_text("#modal") and "Кода он не видит" in pk.inner_text("#modal"), pk.inner_text("#modal")[:300])
    pk.click("#modal #mok"); pk.wait_for_timeout(900)
    ok("Ссылка водителю создана (в базе вид «driver»)", any(x["kind"] == "driver" for x in get("share_links", f"shipment='{SH6}'")), get("share_links", f"shipment='{SH6}'"))
    pk.click("#modal [data-close]"); pk.wait_for_timeout(300)
    pk.click(f'[data-sha="deliver"][data-sh="{SH6}"]'); pk.wait_for_timeout(900)
    ok("Окно «Доставлено»: поле «Код *» и «Кто принял»", pk.locator("#dlc").count() == 1 and pk.locator("#dln").count() == 1, "")
    pk.fill("#dlc", "0000" if C6 != "0000" else "1111"); pk.click("#modal #mok"); pk.wait_for_timeout(1200)
    ok("Неверный код в окне — отгрузка остаётся «в пути»", one("request_shipments", SH6)["status"] == "sent", one("request_shipments", SH6)["status"])
    if pk.locator("#dlc").count() == 0: pk.click(f'[data-sha="deliver"][data-sh="{SH6}"]'); pk.wait_for_timeout(900)
    pk.fill("#dlc", C6); pk.fill("#dln", "Сидоров"); pk.click("#modal #mok"); pk.wait_for_timeout(1800)
    s6 = one("request_shipments", SH6)
    ok("Верный код «Сидоров» → ДОСТАВЛЕНО по коду, принял Сидоров", s6["status"] == "delivered" and s6["received_via"] == "code" and s6["received_name"] == "Сидоров", s6)
    pk.reload(); pk.wait_for_timeout(1800)
    ok("✕ После обновления страницы: «🔑 ПРИНЯТО ПО КОДУ · принял: Сидоров»", "ПРИНЯТО ПО КОДУ" in pk.locator(f'[data-pkc="{SH6}"]').inner_text() and "Сидоров" in pk.locator(f'[data-pkc="{SH6}"]').inner_text(), pk.locator(f'[data-pkc="{SH6}"]').inner_text())
    # --- «✉ Сообщение заявителю»: бесплатная ссылка на историю
    pk.click("#rqmsg"); pk.wait_for_timeout(900); pk.check("#mhl"); pk.wait_for_timeout(900)
    ok("«✉ Сообщение заявителю» → галочка «все ваши заявки»: в тексте ссылка /h/… (бесплатно — MAX / WhatsApp)", ("/h/" + TOK) in pk.input_value("#mtx"), pk.input_value("#mtx")[-200:])
    pk.click("#modal [data-close]"); pk.wait_for_timeout(300)
    # --- руководитель: показать код
    pb_ = page("boss")
    SH7 = ship(I2[0]["id"], 1, "Ман " + LET); n7 = len(sends()); api("POST", "/api/vs/request/shipment/action", {"shipment": SH7, "action": "send"}, T["kl"]); C7 = re.search(r": (\d{4})\.", sends()[n7]["msg"]).group(1)
    pb_.goto(B + "/#/request/" + R2); pb_.wait_for_timeout(1800)
    pb_.click(f'[data-shcode="{SH7}"]'); pb_.wait_for_timeout(900)
    ok("Руководитель: «🔑 Показать код» — крупно код, «просмотр записан в журнал»", pb_.locator("#pcv").count() == 1 and pb_.inner_text("#pcv").strip() == C7 and "журнал" in pb_.inner_text("#modal"), pb_.inner_text("#modal")[:200] if pb_.locator("#modal").count() else "")
    # --- телефон водителя и получателя
    d7 = api("POST", "/api/vs/share/create", {"shipment": SH7, "hours": 24, "kind": "driver"}, T["kl"]); r7 = api("POST", "/api/vs/share/create", {"shipment": SH7, "hours": 24}, T["kl"])
    pv = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU").new_page(); pv.on("pageerror", lambda e: errs.append(str(e)))
    pv.goto(B + "/v.html?t=" + r7["token"]); pv.wait_for_timeout(1500)
    ok("Ссылка получателя: «🔑 Код получения груза» крупно + «водителю не пересылайте»", pv.locator("#rcode .code").count() == 1 and pv.inner_text("#rcode .code").strip() == C7 and "не пересылайте" in pv.inner_text("#rcode"), pv.inner_text("#m")[:300])
    pv.goto(B + "/v.html?t=" + d7["token"]); pv.wait_for_timeout(1500)
    ok("Ссылка водителя: форма «Приёмка груза по коду», кода на странице нет", pv.locator("#rcf").count() == 1 and pv.locator("#rcode").count() == 0, pv.inner_text("#m")[:300])
    pv.fill("#rcc", "0000" if C7 != "0000" else "1111"); pv.fill("#rcn", "Белов"); pv.click("#rcb"); pv.wait_for_timeout(1200)
    ok("Неверный код на телефоне водителя — красное «Неверный код получателя…»", "Неверный код получателя" in pv.inner_text("#rcm"), pv.inner_text("#rcm"))
    pv.fill("#rcc", C7); pv.click("#rcb"); pv.wait_for_timeout(2500)
    ok("Верный код → «Груз принят», страница показывает ДОСТАВЛЕНО и «Принял: Белов (по коду получателя)»", "ДОСТАВЛЕНО" in pv.inner_text("#m") and "Белов" in pv.inner_text("#m") and one("request_shipments", SH7)["status"] == "delivered", pv.inner_text("#m")[:400])
    # --- страница «Ваши заявки»
    pv.goto(B + "/h/" + TOK); pv.wait_for_timeout(1500)
    ok("SMS-ссылка открывает «Ваши заявки»: обе заявки, «ещё не выдано», машина «принял Белов»", "Заявка № SMS-" + S in pv.inner_text("#m") and "Заявка № SMS2-" + S in pv.inner_text("#m") and "принял Белов" in pv.inner_text("#m"), pv.inner_text("#m")[:500])
    pv.fill("#hq", "Утеплитель"); pv.wait_for_timeout(600)
    ok("Поиск на странице истории: «Утеплитель» — только заявка SMS2", "SMS2-" + S in pv.inner_text("#m") and "Заявка № SMS-" + S + "\n" not in pv.inner_text("#m") and pv.locator(".card h2").count() == 1, pv.inner_text("#m")[:300])
    br.close()
ok("Ошибок JavaScript на страницах нет", not errs, errs)

# ---------- 9. ✕ выключили код — старый порядок «Доставлено» без кода; SMS выключены — ничего не уходит ----------
api("POST", "/api/vs/sms/config", {"code_on": False}, T["admin"])
SH8 = ship(I1[0]["id"], 1, "Без кода " + LET); api("POST", "/api/vs/request/shipment/action", {"shipment": SH8, "action": "send"}, T["kl"])
d8 = api("POST", "/api/vs/request/shipment/action", {"shipment": SH8, "action": "deliver", "issue": []}, T["kl"])
ok("✕ Код выключен: новая машина без кода, «Доставлено» как раньше (без кода)", not one("request_shipments", SH8, T["kl"]).get("pickup_on") and d8.get("ok"), d8)
ok("✕ Удалить отгрузку с кодом — работает как раньше", api("POST", "/api/vs/shipment/delete", {"shipment": SH5, "reason": "тест 1.9.89"}, T["boss"]).get("_err") is None, "")
api("POST", "/api/vs/sms/config", {"off": True}, T["admin"]); n9 = len(sends())
R4 = mkreq("SMS4-" + S, [("Гвозди 100", 2, "кг")], rec="Мастер Офф " + LET)
api("POST", "/api/vs/request/contact", {"request": R4, "phone": "+7 900 555-66-77", "pickup_until": ""}, T["kl"])
off = [x for x in get("sms_log", "kind='order'", T["admin"]) if x["request"] == R4]
ok("SMS отключены (ключ удалён с сервера): ничего не уходит, в журнале «SMS не подключены»", len(sends()) == n9 and off and off[0]["status"] == "off" and KEY not in open(env).read(), (off, sends()[n9:]))
api("POST", "/api/vs/sms/config", {"sms_code": False, "sms_order": False, "code_on": False}, T["admin"])
srv.shutdown()
n = sum(1 for _, c in RES if c); print(f"\nИТОГ: прошло {n} из {len(RES)}")
