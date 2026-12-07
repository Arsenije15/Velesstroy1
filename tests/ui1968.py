#!/usr/bin/env python3
# VELESSTROY 1.9.68 — дашборд: «чаще всего открываете» (журнал действий + открытия разделов), календарь (брони, заявки, напоминания,
# мои дела, итог дня, часовой пояс), органайзер (= «📝 Заметки»), переводчик (Yandex / разговорник), погода — медиана моделей,
# отказ одной модели, кэш, «краны стоп», бора, прошлый прогноз при сбое. Вход теперь открывает дашборд.
import json, os, time, threading, urllib.request, urllib.parse, datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])

# ---------- мок Open-Meteo: 4 модели отвечают, ECMWF 9 км — «неизвестная модель», UK Met Office — пустая ----------
MSK = datetime.timezone(datetime.timedelta(hours=3)); NOW = datetime.datetime.now(MSK); D0 = NOW.date()
WX = {"calls": [], "down": False}
TEMP = {"ecmwf_ifs025": 5.0, "icon_seamless": 7.0, "meteofrance_seamless": 9.0, "gfs_seamless": 6.0}
def model_series(m):
    t, g, w, d, p, c = [], [], [], [], [], []
    for day in range(8):
        for h in range(24):
            windy = day == 1 and 9 <= h <= 17
            t.append(TEMP[m] + (2 if 12 <= h <= 15 else 0)); g.append((18.0 if m != "gfs_seamless" else 12.0) if windy else 6.0); w.append(9.0 if windy else 3.0)
            d.append(45.0 if windy else 200.0); p.append(1.2 if day == 1 and 12 <= h <= 15 else 0.0); c.append(90.0 if day == 1 else 10.0)
    return {"temperature_2m": t, "apparent_temperature": [x - 2 for x in t], "precipitation": p, "wind_speed_10m": w, "wind_gusts_10m": g, "wind_direction_10m": d,
            "cloud_cover": c, "relative_humidity_2m": [70.0] * len(t), "weather_code": [61 if x else 1 for x in p]}
def times(): return [(D0 + datetime.timedelta(days=k)).isoformat() + "T%02d:00" % h for k in range(8) for h in range(24)]
class WxH(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); ms = qs.get("models", [""])[0].split(",")
        WX["calls"].append(ms)
        if WX["down"]: return self._j(500, {"error": True, "reason": "down"})
        if "ecmwf_ifs" in ms or any(m not in TEMP and m != "ukmo_seamless" for m in ms): return self._j(400, {"error": True, "reason": "Cannot initialize WeatherModel from invalid String value"})
        hr = {"time": times()}; dl = {"time": [(D0 + datetime.timedelta(days=k)).isoformat() for k in range(8)]}
        for m in ms:
            sfx = "" if len(ms) == 1 else "_" + m
            src = model_series(m) if m in TEMP else {k: [None] * 192 for k in model_series("icon_seamless")}
            for k, v in src.items(): hr[k + sfx] = v
            dl["sunrise" + sfx] = [x + "T07:40" for x in dl["time"]]; dl["sunset" + sfx] = [x + "T17:05" for x in dl["time"]]
        self._j(200, {"latitude": 44.56, "longitude": 38.08, "utc_offset_seconds": 10800, "timezone": "Europe/Moscow", "hourly": hr, "daily": dl})
    def _j(self, code, o):
        b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
# ---------- мок Yandex AI: перевод ----------
AI = {"bodies": []}
class AiH(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}"); AI["bodies"].append(b)
        o = {"choices": [{"message": {"role": "assistant", "content": "Gde da istovarim armaturu?"}}]}
        x = json.dumps(o).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(x))); self.end_headers(); self.wfile.write(x)
for port, h in ((8091, WxH), (8090, AiH)):
    srv = HTTPServer(("127.0.0.1", port), h); threading.Thread(target=srv.serve_forever, daemon=True).start()

# ---------- новый кладовщик: чистая история ----------
UN = "dsh" + S
u = api("POST", "/api/collections/users/records", {"username": UN, "email": UN + "@t.local", "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234", "name": "Дашборд Тест", "role": "storekeeper", "active": True}, SU)
TU = api("POST", "/api/collections/users/auth-with-password", {"identity": UN, "password": "Passw0rd1234"}).get("token", "")
ok("Новый кладовщик создан и вошёл", u.get("id") and TU, u)
R0 = api("GET", "/api/vs/dash", None, TU)
ok("Дашборд нового человека: истории нет → пустой рейтинг, настройки погоды по умолчанию (Геленджик)", R0.get("rank") == [] and (R0.get("cfg") or {}).get("place") == "Геленджик", R0)
h = api("POST", "/api/vs/dash/hit", {"h": {"oper": 5, "skk": 2, "BAD KEY": 9, "x": 3}, "tz": -180}, TU)
ok("Открытия разделов: приняты только правильные разделы (5 + 2), мусор отброшен", h.get("n") == 7, h)
rq = api("POST", "/api/vs/request/create", {"number": "Д68-" + S, "object": "ОП Марина", "recipient": "Петров", "handed": True, "items": [{"material": "Арматура А500С d12", "qty_ordered": "1", "unit": "т"}]}, TU)
R1 = api("GET", "/api/vs/dash", None, TU); rk = R1.get("rank", [])
ok("Рейтинг: оперативка (5 открытий) → затем заявки (1 действие = 2 балла) и СКК (2 открытия)", [x["k"] for x in rk][:1] == ["oper"] and {x["k"] for x in rk[1:3]} == {"requests", "skk"}
   and next(x for x in rk if x["k"] == "requests")["acts"] >= 1, rk)
ok("Рейтинг администратора — из настоящего журнала действий (есть действия, разделы известные)", any(x.get("acts", 0) > 0 for x in api("GET", "/api/vs/dash", None, T["admin"]).get("rank", [])))
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Д68 " + S}, T["admin"]); TM = api("POST", "/api/vs/pub/skk/" + lk.get("token", ""), {}).get("token", "")
ok("Вход по ссылке (Монтаж) — дашборд и календарь закрыты", api("GET", "/api/vs/dash", None, TM).get("_err") == 403 and api("GET", "/api/vs/dash/cal?from=2026-01-01&to=2026-01-02", None, TM).get("_err") == 403)

# ---------- календарь ----------
crane = api("POST", "/api/collections/resources/records", {"category": "crane", "name": "Кран Д68-" + S, "qty_total": 1, "unit": "шт"}, SU)
d3 = D0 + datetime.timedelta(days=3); d4 = d3 + datetime.timedelta(days=1); d5 = d3 + datetime.timedelta(days=2)
# бронь с 21:30 UTC (= 00:30 МСК следующего дня) на два дня: в календаре — d4 и d5, не d3
st = datetime.datetime.combine(d3, datetime.time(21, 30)).strftime("%Y-%m-%d %H:%M:%S.000Z"); en = datetime.datetime.combine(d5, datetime.time(15, 0)).strftime("%Y-%m-%d %H:%M:%S.000Z")
rs = api("POST", "/api/collections/reservations/records", {"resource": crane.get("id"), "qty": 1, "site": "Корпус 4 · " + S, "purpose": "монтаж колонн", "start": st, "end": en, "status": "reserved"}, SU)
rq2 = api("POST", "/api/collections/requests/records", {"number": "К68-" + S, "object": "ОП Марина", "recipient": "Сидоров", "status": "open", "planned_date": d5.strftime("%d.%m.%Y")}, SU)
nt = api("POST", "/api/collections/request_notes/records", {"request": rq2.get("id"), "text": "Позвонить Сидорову " + S, "done": False, "remind_at": datetime.datetime.combine(d5, datetime.time(7, 0)).strftime("%Y-%m-%d %H:%M:%S.000Z")}, SU)
zr = datetime.datetime.combine(d3, datetime.time(6, 0)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
api("POST", "/api/vs/zametki/sync", {"items": [{"id": "t68" + S, "text": "Проверить пломбы " + S, "at": NOW.isoformat(), "done": False, "remind": zr, "u": int(time.time() * 1000)}]}, TU)
f, t = (D0 - datetime.timedelta(days=1)).isoformat(), (D0 + datetime.timedelta(days=10)).isoformat()
C = api("GET", f"/api/vs/dash/cal?from={f}&to={t}&tz=-180", None, TU); E = C.get("events", [])
mine = lambda k, s: [e for e in E if e["k"] == k and s in (e.get("ti", "") + e.get("s", ""))]
rd = sorted(e["d"] for e in mine("res", "Корпус 4 · " + S))
ok("Бронь крана с 00:30 МСК — на каждый день брони (2 дня), по местному времени, со временем начала", rd == [d4.isoformat(), d5.isoformat()] and mine("res", S)[0].get("t") == "00:30", [rd, mine("res", S)[:1]])
ok("Открытая заявка: «планируемая дата получения» (текст дд.мм.гггг) → в календаре", [e["d"] for e in mine("req", "К68-" + S)] == [d5.isoformat()], mine("req", "К68-"))
ok("Напоминание по заявке → в календаре в 10:00 МСК", [(e["d"], e["t"]) for e in mine("rnote", "К68-" + S)] == [(d5.isoformat(), "10:00")], mine("rnote", "К68-"))
ok("Моё дело из «📝 Заметки» с напоминанием → в календаре (09:00 МСК)", [(e["d"], e["t"]) for e in mine("note", "пломбы " + S)] == [(d3.isoformat(), "09:00")], mine("note", "пломбы"))
ok("Итог дня: сегодняшние действия склада (заявок создано…) — из журнала", any(e["k"] == "sum" and e["d"] == D0.isoformat() and "заявок создано" in e["s"] for e in E), [e for e in E if e["k"] == "sum"])
ok("Чужое дело не видно другому человеку", not any("пломбы " + S in e.get("ti", "") for e in api("GET", f"/api/vs/dash/cal?from={f}&to={t}&tz=-180", None, T["kl"]).get("events", [])))
ok("Неверный период / дольше 62 дней → понятная ошибка", api("GET", "/api/vs/dash/cal?from=2026-02-30x&to=2026-03-01", None, TU).get("_err") == 400 and api("GET", "/api/vs/dash/cal?from=2026-01-01&to=2026-06-01", None, TU).get("_err") == 400)

# ---------- погода ----------
ok("Настройка погоды: кладовщику нельзя; чужой адрес прогноза не принимается", api("POST", "/api/vs/dash/config", {"place": "X"}, TU).get("_err") == 403
   and api("POST", "/api/vs/dash/config", {"wx_base": "http://evil.example"}, T["admin"]).get("_err") == 400)
cf = api("POST", "/api/vs/dash/config", {"place": "Геленджик", "lat": "44,5622", "lon": "38.0848", "crane_ms": 15, "wx_base": "http://127.0.0.1:8091"}, T["admin"])
ok("Настройка погоды сохранена (запятая в широте понята)", (cf.get("cfg") or {}).get("lat") == 44.5622, cf)
W = api("GET", "/api/vs/dash/wx?force=1", None, TU); n = W.get("now") or {}; Dd = W.get("days") or [{}, {}]
ok("Погода: одна неизвестная модель не ломает прогноз — спрошены по одной, ECMWF взят 0,25°, пустая UK Met Office отброшена",
   sorted(m["name"] for m in W.get("models", [])) == sorted(["ECMWF IFS 0,25°", "ICON (DWD)", "ARPEGE (Météo-France)", "GFS (NOAA)"]), [W.get("models"), W.get("_body")])
nh = NOW.hour; base = 6.5 + (2 if 12 <= nh <= 15 else 0)
ok("Сейчас: медиана 4 моделей (5, 6, 7, 9 → 6,5°), порывы 6 м/с — краны можно", n.get("t") == base and n.get("g") == 6 and n.get("crane") == "ok", n)
ok("Завтра: порывы 18 м/с у 3 из 4 моделей, северо-восток → «краны стоп» и «бора»; дождь 4×1,2 мм", Dd[1].get("crane") == "stop" and Dd[1].get("bora") is True and Dd[1].get("p") == 4.8 and Dd[1].get("ic") in ("🌧", "🌦"), Dd[1])
ok("Согласие моделей: разброс 4° → низкое (52%); 8 дней прогноза, восход/закат", W.get("agree") == 52 and len(Dd) == 8 and Dd[0].get("sr") == "07:40", [W.get("agree"), len(Dd), Dd[0]])
c0 = len(WX["calls"]); W2 = api("GET", "/api/vs/dash/wx", None, TU)
ok("Повторный запрос — из кэша (30 мин), сервер прогноза не дёргается", W2.get("cached") is True and len(WX["calls"]) == c0, [len(WX["calls"]), c0])
W3 = api("GET", "/api/vs/dash/wx?force=1", None, TU)
ok("Обновление: неизвестная модель запомнена — один общий запрос без неё", len(WX["calls"]) == c0 + 1 and "ecmwf_ifs" not in WX["calls"][-1] and "ecmwf_ifs025" in WX["calls"][-1], WX["calls"][-1:])
WX["down"] = True; W4 = api("GET", "/api/vs/dash/wx?force=1", None, TU); c1 = len(WX["calls"])
ok("Сервер прогноза недоступен (500) → показан прошлый прогноз с пометкой; по одной модели не переспрашиваем", W4.get("stale") is True and (W4.get("now") or {}).get("t") == base and c1 == c0 + 2, [W4.get("_body") or {k: W4.get(k) for k in ("stale", "err")}, c1 - c0])
W5 = api("GET", "/api/vs/dash/wx", None, TU); WX["down"] = False
ok("После сбоя открытие дашборда не дёргает сервер прогноза — показан последний прогноз", (W5.get("now") or {}).get("t") == base and len(WX["calls"]) == c1, len(WX["calls"]) - c1)
api("POST", "/api/vs/dash/config", {"wx_base": "http://127.0.0.1:8089"}, T["admin"]); W6 = api("GET", "/api/vs/dash/wx", None, TU)
ok("Нет связи с сервером прогноза и нет прошлого → ответ без ошибки запроса, с понятным текстом (без красного в консоли)", W6.get("none") is True and "Прогноз не получен" in W6.get("err", "") and "_err" not in W6, W6)
api("POST", "/api/vs/dash/config", {"wx_base": "http://127.0.0.1:8091"}, T["admin"]); api("GET", "/api/vs/dash/wx?force=1", None, TU)

# ---------- переводчик ----------
ok("Перевод без Yandex → понятный отказ (браузер берёт разговорник)", "не подключён" in api("POST", "/api/vs/dash/tr", {"text": "Здравствуйте", "from": "ru", "to": "sr"}, TU).get("_body", ""))
ac = api("POST", "/api/vs/ai/config", {"key": "AQVN" + "x" * 30, "folder": "b1gtest68folder", "base": "http://127.0.0.1:8090/v1"}, T["admin"])
tr = api("POST", "/api/vs/dash/tr", {"text": "Где разгрузить арматуру?", "from": "ru", "to": "sr"}, TU)
sysm = (AI["bodies"][-1]["messages"][0]["content"] if AI["bodies"] else "")
ok("Перевод через Yandex: русский → сербский, в запросе — роль переводчика стройки, языки указаны", tr.get("text") == "Gde da istovarim armaturu?" and tr.get("via") == "yandex" and "сербский" in sysm and "русский" in sysm, [tr, sysm[:200]])
ok("Перевод: одинаковые языки / пусто → ошибка", api("POST", "/api/vs/dash/tr", {"text": "a", "from": "ru", "to": "ru"}, TU).get("_err") == 400 and api("POST", "/api/vs/dash/tr", {"text": " ", "from": "ru", "to": "sr"}, TU).get("_err") == 400)

# ---------- браузер ----------
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 390, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", UN); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3500)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    ok("Вход открывает дашборд", "#/dash" in pg.url and pg.locator("#dsh").count() == 1, pg.url)
    pg.wait_for_timeout(1500)
    tl = pg.eval_on_selector_all("#dtiles [data-dt]", "a=>a.map(x=>x.dataset.dt)")
    ok("Плитки: 6 штук, первая — «Оперативка» (чаще всего), рядом заявки и СКК; на плитке — сколько раз открывали", len(tl) == 6 and tl[0] == "oper" and set(tl[1:3]) == {"requests", "skk"} and "открыто 5" in pg.inner_text("#dtiles"), [tl, pg.inner_text("#dtiles")[:300]])
    ok("Плитка «Заявки» — живое число открытых", pg.locator('#dtiles [data-dt="requests"] .n').count() == 1)
    wx = pg.inner_text("#dwx").lower()
    ok("Погода на дашборде: место, температура, «Краны: можно», по часам, 8 дней, согласие моделей", "геленджик" in wx and "краны: можно" in wx and "по часам" in wx and "8 дней" in wx and "согласие моделей" in wx and "ecmwf" in wx, wx[:400])
    ok("Предупреждение сверху: завтра ветер — краны стоп", "краны стоп" in pg.inner_text("#dalr"), pg.inner_text("#dalr"))
    ok("Чип погоды в шапке дашборда", "°" in pg.inner_text("#dwxc") and "порывы" in pg.inner_text("#dwxc"), pg.inner_text("#dwxc"))
    cal = pg.inner_text("#dcal").lower()
    ok("Календарь: месяц, дни недели, сегодня выбрано, легенда", "пн" in cal and "краны/техника" in cal and pg.locator("#dcal [data-cd].td.sel").count() == 1, cal[:200])
    pg.click(f'#dcal [data-cd="{d4.isoformat()}"]'); pg.wait_for_timeout(1200)
    ok("Клик по дню брони → кран и место в списке дня, прогноз дня", "Корпус 4 · " + S in pg.inner_text("#dcal") and "порывы" in pg.inner_text("#dcal .cday"), pg.inner_text("#dcal .cday")[:400])
    ok("Завтра в календаре — значок «⛔» (краны стоп)", "⛔" in pg.inner_text(f'#dcal [data-cd="{(D0 + datetime.timedelta(days=1)).isoformat()}"]'))
    pg.click("#dcadd"); pg.wait_for_timeout(300)
    ok("«＋ Дело на этот день» → дата в органайзере", pg.input_value("#dorgd").startswith(d4.isoformat()), pg.input_value("#dorgd"))
    pg.fill("#dorgt", "Встретить кран " + S); pg.click("#dorgf button[type=submit]"); pg.wait_for_timeout(2000)
    Z = api("GET", "/api/vs/zametki", None, TU).get("items", [])
    zz = [x for x in Z if x.get("text") == "Встретить кран " + S]
    ok("Органайзер: дело добавлено и ушло на сервер — то же, что в «📝 Заметки»", len(zz) == 1 and zz[0].get("remind", "").startswith(d4.isoformat()[:8]), zz)
    ok("Дело видно в органайзере («На неделе») и в календаре", "Встретить кран " + S in pg.inner_text("#dorg") and "Встретить кран " + S in pg.inner_text("#dcal"), pg.inner_text("#dorg")[:300])
    ok("Органайзер: моё дело из «📝 Заметки» (с телефона) тоже здесь", "Проверить пломбы " + S in pg.inner_text("#dorg"))
    pg.fill("#dorgt", "набираю текст"); pg.evaluate("render(['requests','receipts'])"); pg.wait_for_timeout(500)
    ok("Обновление данных в реальном времени не стирает набранное и не перерисовывает весь дашборд", pg.input_value("#dorgt") == "набираю текст" and pg.locator("#dsh").count() == 1)
    pg.fill("#dorgt", "")
    pg.click(f'#dorg [data-zd="{zz[0]["id"] if zz else "x"}"]'); pg.wait_for_timeout(2000)   # click, не check: отмеченное дело сразу уходит из списка (check ждал галочку на исчезнувшем элементе — гонка)
    Z2 = [x for x in api("GET", "/api/vs/zametki", None, TU).get("items", []) if x.get("text") == "Встретить кран " + S]
    ok("Галочка «сделано» → дело закрыто и на сервере, ушло из списка", Z2 and Z2[0].get("done") is True and "Встретить кран " + S not in pg.inner_text("#dorg"), Z2)
    # переводчик: Yandex (мок) включён
    pg.fill("#dtrq", "Где разгрузить арматуру?"); pg.click("#dtrg"); pg.wait_for_timeout(1500)
    ok("Переводчик: русский → сербский через Yandex", "Gde da istovarim armaturu?" in pg.inner_text("#dtro") and "Yandex" in pg.inner_text("#dtr"), pg.inner_text("#dtr")[:300])
    pg.click("#dtrb"); pg.wait_for_timeout(300); big = pg.locator("#langbig").count(); bt = pg.inner_text("#langbig") if big else ""; pg.evaluate("document.getElementById('langbig')&&document.getElementById('langbig').remove()")
    ok("«🔍 Крупно» — показать собеседнику на весь экран", big == 1 and "Gde da istovarim" in bt, bt)
    pg.screenshot(path="/tmp/d68_m.png", full_page=True)
    pg.click("#dtrs"); pg.wait_for_timeout(200)
    ok("⇄ меняет языки и переносит перевод в поле", pg.input_value("#dtrf") == "sr" and pg.input_value("#dtrt") == "ru" and pg.input_value("#dtrq") == "Gde da istovarim armaturu?")
    sw = pg.evaluate("document.documentElement.scrollWidth")
    ok("Телефон 390 px: без горизонтальной прокрутки", sw <= 392, sw)
    # учёт открытий → рейтинг (перекрёстно с журналом)
    for _ in range(4): pg.evaluate("location.hash='#/receive'"); pg.wait_for_timeout(250); pg.evaluate("location.hash='#/dash'"); pg.wait_for_timeout(250)
    pg.wait_for_timeout(4000)
    rr = {x["k"]: x for x in api("GET", "/api/vs/dash", None, TU).get("rank", [])}
    ok("Открытия разделов копятся на сервере: «Приёмка» открыта 4 раза", rr.get("receive", {}).get("opens") == 4, rr.get("receive"))
    pg.click("#dwhy"); pg.wait_for_timeout(300)
    ok("«почему так?» — таблица: открытий / действий / баллы", "баллы" in pg.inner_text("#modal").lower() and "Оперативка" in pg.inner_text("#modal"), pg.inner_text("#modal")[:300])
    pg.click("#modal [data-close]"); pg.goto(B + "/#/home"); pg.wait_for_timeout(1500)
    ok("Классическая главная на месте (#/home)", "Главная" in pg.inner_text("h1"))
    # без Yandex — разговорник в браузере
    api("POST", "/api/vs/ai/config", {"off": True}, T["admin"])
    pg.goto(B + "/#/dash"); pg.wait_for_timeout(2500)
    pg.select_option("#dtrf", "ru"); pg.wait_for_timeout(200); pg.select_option("#dtrt", "sr"); pg.wait_for_timeout(200)
    pg.fill("#dtrq", "Здравствуйте"); pg.click("#dtrg"); pg.wait_for_timeout(800)
    ok("Без Yandex: перевод из встроенного разговорника («Здравствуйте!» → «Dobar dan!»)", "Dobar dan!" in pg.inner_text("#dtro") and "разговорник" in pg.inner_text("#dtr"), pg.inner_text("#dtr")[:300])
    # администратор: настройка погоды из дашборда
    pa = br.new_page(viewport={"width": 1366, "height": 950}); pa.on("pageerror", lambda e: errs.append(str(e)))
    pa.goto(B + "/"); pa.fill("#li", "admin"); pa.fill("#lp", "Passw0rd1234"); pa.click("#lb"); pa.wait_for_timeout(3500)
    if pa.locator("#tun").count(): pa.click("#tunx"); pa.wait_for_timeout(300)
    ok("Администратор тоже входит на дашборд; в меню «ДАШБОРД» первым", "#/dash" in pa.url and pa.locator("nav.top a").first.inner_text().strip().upper().split("\n")[-1].strip() == "ДАШБОРД", pa.url)
    pa.click("#dcfg"); pa.wait_for_timeout(300); pa.fill("#dccr", "12"); pa.click("#dcok"); pa.wait_for_timeout(2500)
    pa.screenshot(path="/tmp/d68_d.png", full_page=True)
    ok("⚙ Порог ветра 12 м/с → прогноз пересчитан (сегодня порывы 6 — можно, завтра стоп)", (api("GET", "/api/vs/dash", None, TU).get("cfg") or {}).get("crane_ms") == 12 and "порог 12" not in pa.inner_text("#dwx") and "Краны: можно" in pa.inner_text("#dwx"), pa.inner_text("#dwx")[:200])
    ok("Изменение настройки — в журнале", len(get("activity_log", "action='dash_config'")) >= 1)
    br.close()
ok("Без ошибок JavaScript", not errs, errs[:5])
api("POST", "/api/vs/dash/config", {"wx_base": "", "crane_ms": 15}, T["admin"])
for x in get("reservations", f"site~'{S}'"): api("DELETE", f"/api/collections/reservations/records/{x['id']}", None, SU)
api("DELETE", f"/api/collections/resources/records/{crane.get('id')}", None, SU)
n_ok = sum(1 for _, c in RES if c); print(f"ИТОГ 1.9.68: прошло {n_ok} из {len(RES)}")
