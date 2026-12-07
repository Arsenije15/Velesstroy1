#!/usr/bin/env python3
# VELESSTROY 1.9.91 — сколько стоит помощник: цена каждого вопроса (по токенам Yandex) в ответе и в журнале, расход за день,
# дневной лимит в ₽ (меняется в программе), запросы короче (история 4×800, результат инструмента ≤3500), снимки по страницам,
# лимит исчерпан → запрос к Yandex не уходит (снимок — бесплатным распознаванием); «копия в облако: вкл/выкл»
import json, os, time, glob, base64, threading, subprocess, urllib.request, urllib.parse, requests
from http.server import BaseHTTPRequestHandler, HTTPServer
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
R = os.environ.get("R", "/home/claude/arsenije15/velesstroy1")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=-created&filter=" + q(flt), None, SU).get("items", [])
def uid(tok): return json.loads(base64.urlsafe_b64decode(tok.split(".")[1] + "==="))["id"]
ADM = T["admin"]; KL = T["kl"]
SHOT = glob.glob("/mnt/user-data/uploads/09671399-*.jpg")[0]
# --- поддельный Yandex: каждый ответ — 5000 токенов (Pro 1,20 ₽ → 6 ₽ за запрос), снимок — печатный текст
CALLS = []
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, o): b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self._send(200, {"data": []})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append((self.path, body))
        if self.path.startswith("/ocr/"): return self._send(200, {"result": {"textAnnotation": {"fullText": "Заявка 7112: Геотекстиль500-1800м2"}}})
        msgs = body.get("messages", []); last = msgs[-1]; U = {"usage": {"prompt_tokens": 4800, "completion_tokens": 200, "total_tokens": 5000}}
        if last["role"] == "tool": return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Нашёл."}}], **U})
        if "переведи" in str(msgs[0].get("content", "")).lower() or "перевод" in str(msgs[0].get("content", "")).lower(): return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Zdravo"}}], **U})
        if "где" in last.get("content", "").lower(): return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "search_material", "arguments": json.dumps({"query": "швеллер " + S}, ensure_ascii=False)}}]}}], **U})
        return self._send(200, {"choices": [{"message": {"role": "assistant", "content": "Ответ"}}], **U})
srv = HTTPServer(("127.0.0.1", 8091), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1gc" + S + "abcde", "key": "AQVNcost_" + S + "_abcdefghijklmnopqrstu", "model": "yandexgpt/latest", "base": "http://127.0.0.1:8091/v1", "ocr_base": "http://127.0.0.1:8091"}, ADM)
api("POST", "/api/vs/ai/cost", {"limit": 0, "other": 1.2, "ocr_page": 0.13, "ocr_hand": 1.5, "prices": {"yandexgpt/latest": 1.2, "yandexgpt-lite/latest": 0.2, "aliceai-llm/latest": 0.6}}, ADM)   # повторный запуск — цены как по умолчанию
c0 = api("GET", "/api/vs/ai/cost", None, ADM)
ok("Расход: цены по умолчанию (Pro 1,2 · Lite 0,2 ₽ за 1000 токенов, снимок 0,13 / рукопись 1,5 ₽)", c0.get("prices", {}).get("yandexgpt/latest") == 1.2 and c0["prices"].get("yandexgpt-lite/latest") == 0.2 and c0.get("ocr_page") == 0.13 and c0.get("ocr_hand") == 1.5, c0)
base = c0.get("today", {}).get("rub", 0)
ok("Расход: кладовщик не видит (только админ / руководитель)", api("GET", "/api/vs/ai/cost", None, KL).get("_err") == 403)
# --- вопрос с инструментом: 2 запроса × 5000 токенов × 1,2 ₽ = 12 ₽
n0 = len(CALLS)
hist = [{"role": "user" if i % 2 == 0 else "assistant", "content": ("история " + str(i) + " ") * 400} for i in range(8)]
a1 = api("POST", "/api/vs/ai/ask", {"text": "где швеллер " + S, "history": hist}, ADM)
ok("Вопрос: ответ ≈12 ₽ (2 запроса × 5000 токенов × 1,2 ₽), 10000 токенов", a1.get("rub") == 12 and a1.get("tok") == 10000 and a1.get("calls") == 2, {k: a1.get(k) for k in ("rub", "tok", "calls", "_msg")})
body1 = CALLS[n0][1]; hm = [m for m in body1["messages"] if m["role"] in ("user", "assistant")]
ok("Запрос короче: история — 4 последних сообщения, каждое ≤ 800 знаков (было 6 по 2000)", len(hm) == 5 and all(len(m["content"]) <= 800 for m in hm[:-1]) and "история 7" in hm[-2]["content"], [(m["role"], len(m["content"])) for m in hm])
ok("Ответ модели ≤ 800 токенов (было 1200)", body1.get("max_tokens") == 800, body1.get("max_tokens"))
tmsg = [m for m in CALLS[n0 + 1][1]["messages"] if m["role"] == "tool"]
ok("Результат инструмента ≤ 3500 знаков (было 7000)", tmsg and len(tmsg[0]["content"]) <= 3500, tmsg and len(tmsg[0]["content"]))
lg = [x for x in get("activity_log", "action='ai_ask'") if ("швеллер " + S) in x.get("summary", "")]
ok("Журнал: «🤖 где швеллер … · ≈12 ₽ (10000 ток.)»", lg and "≈12 ₽ (10000 ток.)" in lg[0]["summary"], lg[:1])
c1 = api("GET", "/api/vs/ai/cost", None, ADM)
ok("Расход за день вырос на 12 ₽ и 2 запроса", round(c1["today"]["rub"] - base, 2) == 12 and c1["today"]["calls"] >= 2 and c1["month"] >= 12, c1.get("today"))
# --- переводчик тоже считается
tr = api("POST", "/api/vs/dash/tr", {"text": "Привет", "from": "ru", "to": "sr"}, ADM)
c2 = api("GET", "/api/vs/ai/cost", None, ADM)
ok("Переводчик тоже считается (+6 ₽)", round(c2["today"]["rub"] - c1["today"]["rub"], 2) == 6, (tr, c2.get("today")))
# --- снимок: печатная страница 0,13 ₽ (поддельный Yandex отвечает «page», рукопись не нужна)
up = requests.post(B + "/api/collections/request_ocr/records", headers={"Authorization": KL}, proxies={"http": None}, data={"uploaded_by": uid(KL)}, files={"file": ("shot.jpg", open(SHOT, "rb"), "image/jpeg")}).json()
P1 = api("POST", "/api/vs/issue/parse", {"upload": up.get("id")}, KL)
c3 = api("GET", "/api/vs/ai/cost", None, ADM)
ok("Снимок через Yandex: +0,13 ₽ за страницу, снимков 1", P1.get("src") == "yandex" and round(c3["today"]["rub"] - c2["today"]["rub"], 2) == 0.13 and c3["today"]["ocr"] >= 1, (P1.get("src"), P1.get("_msg"), c3.get("today")))
# --- лимит: сегодня уже ≥18 ₽ → лимит 20 ₽: ещё один вопрос проходит, следующий — нет, запрос к Yandex не уходит
spent = c3["today"]["rub"]
api("POST", "/api/vs/ai/cost", {"limit": round(spent + 2, 2)}, ADM)
a2 = api("POST", "/api/vs/ai/ask", {"text": "просто вопрос"}, ADM)
ok("До лимита — вопрос проходит", a2.get("answer") == "Ответ" and a2.get("rub") == 6, a2)
n1 = len(CALLS)
a3 = api("POST", "/api/vs/ai/ask", {"text": "ещё вопрос"}, ADM)
ok("Лимит исчерпан → понятное сообщение, запрос к Yandex не ушёл (деньги не тратятся)", a3.get("_err") == 400 and "Дневной лимит помощника исчерпан" in a3.get("_msg", "") and len(CALLS) == n1, (a3, len(CALLS) - n1))
tr2 = api("POST", "/api/vs/dash/tr", {"text": "Привет", "from": "ru", "to": "sr"}, ADM)
ok("Лимит: переводчик тоже ждёт, к Yandex не обращается", "Дневной лимит" in str(tr2) and len(CALLS) == n1, tr2)
up2 = requests.post(B + "/api/collections/request_ocr/records", headers={"Authorization": KL}, proxies={"http": None}, data={"uploaded_by": uid(KL)}, files={"file": ("shot.jpg", open(SHOT, "rb"), "image/jpeg")}).json()
P2 = api("POST", "/api/vs/issue/parse", {"upload": up2.get("id")}, KL)
ok("Лимит: снимок читается бесплатным распознаванием (без Yandex) с предупреждением", P2.get("src") != "yandex" and not [c for c in CALLS[n1:] if c[0].startswith("/ocr/")] and "лимит" in json.dumps(P2, ensure_ascii=False).lower(), (P2.get("src"), P2.get("_msg"), P2.get("warning")))
# --- модель Lite и своя цена: 5000 токенов × 0,2 = 1 ₽; лимит 0 — без лимита
api("POST", "/api/vs/ai/cost", {"limit": 0}, ADM); api("POST", "/api/vs/ai/config", {"model": "yandexgpt-lite/latest"}, ADM)
a4 = api("POST", "/api/vs/ai/ask", {"text": "вопрос lite"}, ADM)
ok("Модель Lite: тот же вопрос ≈1 ₽ (в 6 раз дешевле)", a4.get("rub") == 1, a4)
api("POST", "/api/vs/ai/cost", {"prices": {"yandexgpt-lite/latest": "0,4"}}, ADM)
a5 = api("POST", "/api/vs/ai/ask", {"text": "вопрос lite 2"}, ADM)
ok("Цена меняется в программе: Lite 0,4 ₽ → ≈2 ₽", a5.get("rub") == 2, a5)
api("POST", "/api/vs/ai/config", {"model": "yandexgpt/latest"}, ADM)
ok("Лимит/цены меняет только админ", api("POST", "/api/vs/ai/cost", {"limit": 1}, KL).get("_err") == 403)
# --- копия в облако: выкл → флажок на сервере, копия базы не делается, backup.sh не трогает облако; вкл → снова
st0 = api("GET", "/api/vs/backup/cloud", None, ADM)
s1 = api("POST", "/api/vs/backup/cloud/switch", {"on": False}, ADM)
STATE = H + "backup_state"
ok("Выключить копию: флажок cloud.off, статус off, без тревоги", s1.get("off") is True and os.path.exists(STATE + "/cloud.off") and not s1.get("alarm"), s1)
sn = api("POST", "/api/vs/backup/cloud/snapnow", {"force": True}, ADM)
ok("Выключено: «Копию базы сейчас» ничего не отправляет", sn.get("skipped") in ("off", "noconf") or "off" in json.dumps(sn), sn)
os.makedirs("/tmp/bk91", exist_ok=True); open("/tmp/bk91/backup.env", "w").write("S3_KEY='k'\nS3_SECRET='s'\nS3_BUCKET='b'\n"); open("/tmp/bk91/cloud.off", "w").write("x")
try: os.remove("/tmp/bk91/backup.log")
except Exception: pass
rr = subprocess.run(["bash", R + "/backup/backup.sh", "files"], env={**os.environ, "VS_STATE": "/tmp/bk91", "VS_DATA": "/tmp/bk91/data", "VS_BIN": "/nonexistent"}, capture_output=True, text=True, timeout=60)
ok("backup.sh при выключенной копии: выход 0, к облаку не обращается (журнал пуст)", rr.returncode == 0 and not os.path.exists("/tmp/bk91/backup.log"), (rr.returncode, rr.stderr[-300:]))
log = [x for x in get("activity_log", "action='backup_cloud'")]
ok("Журнал: «☁ Копия в облако выключена»", log and "выключена" in log[0]["summary"], log[:1])
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); c = br.new_context(viewport={"width": 1366, "height": 900}, locale="ru-RU")
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/backup"); pg.wait_for_timeout(2500)
    t = pg.inner_text("#cloudbk")
    ok("Страница «💾 Резервные копии»: жёлтое «Копия в облако выключена» и кнопка «▶ Включить»", "выключена" in t and pg.locator("#cbsw").count() and "Включить" in pg.inner_text("#cbsw"), t[:300])
    pg.click("#cbsw"); pg.wait_for_timeout(2500)
    # на тестовом сервере ключей облака нет → после включения кнопки нет, только «не настроена»
    ok("▶ Включить → флажок снят, «выключена» больше не пишется", not os.path.exists(STATE + "/cloud.off") and "выключена" not in pg.inner_text("#cloudbk"), pg.inner_text("#cloudbk")[:300])
    pg.reload(); pg.wait_for_timeout(2500)
    ok("Обновление страницы: состояние сохранилось (включено)", "выключена" not in pg.inner_text("#cloudbk") and api("GET", "/api/vs/backup/cloud", None, ADM).get("off") is False)
    # настройки помощника: расход и лимит
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlAi"); pg.wait_for_timeout(2000)
    t = pg.inner_text("#aicost")
    ok("Настройки помощника: «💰 Расход помощника — Сегодня ≈… ₽», по дням", "Расход помощника" in t and "Сегодня ≈" in t and "за месяц" in t, t[:300])
    pg.fill("#aclim", "25"); pg.click("#acsv"); pg.wait_for_timeout(1500)
    ok("Лимит 25 ₽ сохраняется из окна", api("GET", "/api/vs/ai/cost", None, ADM).get("limit") == 25 and "из 25 ₽" in pg.inner_text("#aicost"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    br.close()
api("POST", "/api/vs/ai/cost", {"limit": 0}, ADM); api("POST", "/api/vs/ai/config", {"off": True}, ADM)
ok("Без ошибок JS", not errs, errs[:3])
srv.shutdown()
print("ИТОГ:", sum(1 for _, x in RES if x), "/", len(RES))
