#!/usr/bin/env python3
# VELESSTROY 1.9.76
# — «❓ Как писать правила для помощника» на странице «📚 Документы для помощника» + «＋ Записать правило» (📏, без неудачного ответа)
# — окна: клик мимо не закрывает; ✕ всегда вверху справа (и при прокрутке, и после перерисовки окна); «Отмена» остаётся; то же — окно команды/помощника и «обойти запрет»
# — «сегодня» по местному времени (в 00–03 МСК было «вчера» по UTC): форма заявки, подсказка помощнику
import json, os, time, threading, urllib.request, urllib.parse, datetime, base64
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
KL = T["kl"]; AD = T["admin"]
MSK = datetime.timezone(datetime.timedelta(hours=3))

# ---------- мок модели: запоминаем системную подсказку ----------
CALLS = []
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body)
        b = json.dumps({"choices": [{"message": {"role": "assistant", "content": "ок"}}]}, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = HTTPServer(("127.0.0.1", 8096), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1g76" + S + "abcde", "key": "AQVN76Key_" + S + "_abcdefghijklmnopqrstu", "base": "http://127.0.0.1:8096/v1"}, AD)
def sysprompt(txt="вопрос " + S):
    CALLS.clear(); api("POST", "/api/vs/ai/ask", {"text": txt}, AD); return CALLS[0]["messages"][0]["content"] if CALLS else ""

# ================= 1) правила помощнику (API) =================
R1 = "Когда спрашивают арматуру ф18 / f18 / Ø18 / d18 — это диаметр 18 мм, не 180 и не 1800. Метка " + S + "."
LONG = "Когда присылают сообщение со списком «заявка — материал — кол-во» — это отгрузка. " + ("Позиции и количества бери из сообщения. " * 13) + "КОНЕЦ-" + S
r1 = api("POST", "/api/vs/ai/feedback", {"rule": True, "q": "", "a": "", "good": False, "fix": R1}, KL)
r2 = api("POST", "/api/vs/ai/feedback", {"rule": True, "q": "отгрузи по скрину " + S, "a": "", "good": False, "fix": LONG}, AD)
ok("Правило записывает кладовщик и администратор (📏)", r1.get("id") and r2.get("id"), (r1, r2))
ok("Просмотр (СКК) правило записать не может — 403", api("POST", "/api/vs/ai/feedback", {"rule": True, "fix": "Когда что-то — делай что-то " + S}, T["skk1"]).get("_err") == 403)
ok("Пустое правило — нельзя", api("POST", "/api/vs/ai/feedback", {"rule": True, "fix": ""}, KL).get("_err") == 400)
fb = api("POST", "/api/vs/ai/feedback", {"q": "как закрыть заявку " + S, "a": "нажмите закрыть", "good": False, "fix": "Сначала фото по каждой позиции " + S}, KL)
sm = sysprompt()
ok("В подсказке модели: «ПРАВИЛА СКЛАДА — соблюдай всегда» и оба правила", "ПРАВИЛА СКЛАДА" in sm and ("Метка " + S) in sm and ("КОНЕЦ-" + S) in sm, sm[-900:])
ok(f"Длинное правило ({len(LONG)} знаков) — целиком, не обрезано на 300", len(LONG) > 600 and LONG in sm)
ok("Пример вопроса правила — в подсказке («пример вопроса: «отгрузи по скрину …»»)", ("пример вопроса: «отгрузи по скрину " + S) in sm)
ok("Правила идут раньше уроков 👎; урок 👎 по-прежнему в подсказке (перекрёстно с 1.9.73)", "УРОКИ ОТ СКЛАДА" in sm and sm.find("ПРАВИЛА СКЛАДА") < sm.find("УРОКИ ОТ СКЛАДА") and ("Сначала фото по каждой позиции " + S) in sm)
ok("«Сегодня» в подсказке — местная дата (МСК), не UTC", (" Сегодня " + datetime.datetime.now(MSK).strftime("%Y-%m-%d") + ".") in sm, sm[-60:])
ls = api("GET", "/api/vs/ai/lessons", None, AD).get("items", [])
L1 = [x for x in ls if ("Метка " + S) in x.get("fix", "")]; L2 = [x for x in ls if ("КОНЕЦ-" + S) in x.get("fix", "")]
ok("В «🧠 Уроки помощника»: правило без вопроса — «📏 общее правило», с вопросом — «📏 отгрузи по скрину …»", L1 and L1[0]["q"] == "📏 общее правило" and L2 and L2[0]["q"] == "📏 отгрузи по скрину " + S, (L1[:1], L2[:1]))
lg = get("activity_log", f"action='ai_feedback' && entity_id='{r1.get('id')}'")
ok("Журнал: «📏 правило помощнику: …»", lg and lg[0]["summary"].startswith("📏 правило помощнику: Когда спрашивают арматуру"), [x.get("summary") for x in lg])
api("POST", "/api/vs/ai/lessons/set", {"id": L1[0]["id"] if L1 else "x", "active": False}, AD)
sm2 = sysprompt("ещё " + S)
ok("Правило выключено → в подсказке его нет, второе осталось", ("Метка " + S) not in sm2 and ("КОНЕЦ-" + S) in sm2)
api("POST", "/api/vs/ai/lessons/set", {"id": L2[0]["id"] if L2 else "x", "del": True}, AD)
api("POST", "/api/vs/ai/lessons/set", {"id": L1[0]["id"] if L1 else "x", "del": True}, AD)
ok("Правила удалены", not [x for x in api("GET", "/api/vs/ai/lessons", None, AD).get("items", []) if S in x.get("fix", "") and x["q"].startswith("📏")])
g = api("GET", "/api/vs/ai/docs/guide", None, AD).get("text", "")
ok("Справочник помощника знает про «❓ Как писать правила», «＋ Записать правило» и ✕ у окон", "Как писать правила" in g and "Записать правило" in g and "клик мимо окна его не закрывает" in g)

# ================= 2) UI =================
errs = []
def login(pg, who):
    pg.goto(B + "/"); pg.fill("#li", who); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
def mx_info(pg):
    return pg.evaluate("""()=>{const b=document.querySelector('#modal .box'),x=document.querySelector('#modal .box>.mx');if(!b||!x)return null;
      const B=b.getBoundingClientRect(),X=x.getBoundingClientRect();const e=document.elementFromPoint(X.left+X.width/2,X.top+X.height/2);
      return {bt:B.top,br:B.right,xt:X.top,xr:X.right,xb:X.bottom,w:X.width,hit:!!(e&&e.closest('.mx')),inview:X.top>=0&&X.bottom<=innerHeight,txt:x.textContent}}""")
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
    login(pg, "admin")
    pg.goto(B + "/#/aidocs"); pg.wait_for_timeout(1800)
    hw = pg.locator("#adhow")
    ok("«📚 Документы для помощника»: карточка «❓ Как писать правила для помощника» (свёрнута)", hw.count() == 1 and "Как писать правила" in hw.locator("summary").inner_text() and not pg.locator("#adhow table").is_visible())
    hw.locator("summary").click(); pg.wait_for_timeout(300); ht = hw.inner_text()
    ok("Раскрыта: куда писать (📏 Правило / 📘 Справочник / 📄 Документ), как писать, пример ф18, пример раздела «## … / ключи:», проверка",
       pg.locator("#adhow table tr").count() == 4 and all(k in ht for k in ("Правило", "Справочник", "Документ", "Одно правило — одна мысль", "ф18", "## Отгрузка по сообщению", "ключи:", "Проверка")), ht[:400])
    ok("Кнопки «＋ Записать правило» и «🧠 Уроки и правила помощника» (администратор)", pg.locator("#adrule").is_visible() and pg.locator("#adles").is_visible())
    pg.click("#adrule"); pg.wait_for_timeout(400)
    ok("«＋ Записать правило» → окно «📏 Правило для помощника»", pg.locator("#modal").count() == 1 and "Правило для помощника" in pg.locator("#modal").inner_text())
    mi = mx_info(pg)
    ok("✕ вверху справа окна, нажимается", mi and mi["txt"] == "✕" and mi["hit"] and abs(mi["xr"] - mi["br"]) < 30 and abs(mi["xt"] - mi["bt"]) < 30, mi)
    pg.mouse.click(5, 5); pg.wait_for_timeout(300)
    ok("Клик мимо окна — окно НЕ закрылось", pg.locator("#modal").count() == 1)
    pg.fill("#arf", "коротко"); pg.click("#mok"); pg.wait_for_timeout(500)
    ok("Короткое правило — ошибка, окно осталось", pg.locator("#modal").count() == 1)
    pg.fill("#arq", "сколько ф18 " + S); pg.fill("#arf", "Когда спрашивают ф18 — ищи 18 мм по всем заявкам, таблицей. UI-" + S)
    ok("Счётчик знаков «N / 700»", ("/ 700") in pg.locator("#arn").inner_text() and pg.locator("#arn").inner_text().startswith(str(len("Когда спрашивают ф18 — ищи 18 мм по всем заявкам, таблицей. UI-" + S))))
    pg.click("#mok"); pg.wait_for_timeout(1200)
    ui = [x for x in api("GET", "/api/vs/ai/lessons", None, AD).get("items", []) if ("UI-" + S) in x.get("fix", "")]
    ok("Сохранено → окно закрылось, правило в базе с вопросом «📏 сколько ф18 …»", pg.locator("#modal").count() == 0 and ui and ui[0]["q"] == "📏 сколько ф18 " + S, ui)
    pg.click("#adles"); pg.wait_for_timeout(1000); lt = pg.locator("#modal").inner_text()
    ok("«🧠 Уроки и правила»: правило показано как «📏 Правило · «сколько ф18 …»» без «Как надо:»", ("📏 Правило · «сколько ф18 " + S + "»") in lt and ("UI-" + S) in lt, lt[:500])
    pg.click("#modal [data-close]"); pg.wait_for_timeout(300)
    ok("«Закрыть» (data-close) по-прежнему закрывает", pg.locator("#modal").count() == 0)
    if ui: api("POST", "/api/vs/ai/lessons/set", {"id": ui[0]["id"], "del": True}, AD)
    # длинное окно: ✕ виден при прокрутке
    pg.evaluate("modal('<h3>Длинное окно</h3>'+'<p>строка</p>'.repeat(200)+'<button class=\"btn\" data-close id=\"lc\">Отмена</button>')"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#modal .box').scrollTop=99999"); pg.wait_for_timeout(300)
    mi2 = mx_info(pg)
    ok("Окно прокручено до низа — ✕ всё равно виден вверху справа и нажимается", mi2 and mi2["hit"] and mi2["inview"] and abs(mi2["xr"] - mi2["br"]) < 30 and mi2["xt"] - mi2["bt"] < 30, mi2)
    pg.mouse.click(mi2["xr"] - 10, mi2["xt"] + 10) if mi2 else None; pg.wait_for_timeout(300)
    ok("Клик по ✕ — окно закрыто", pg.locator("#modal").count() == 0)
    # перерисовка окна (box.innerHTML) — ✕ возвращается
    pg.evaluate("modal('<h3>Окно</h3>')"); pg.evaluate("document.querySelector('#modal .box').innerHTML='<h3>Перерисовано</h3><button class=\"btn\" data-close>Отмена</button>'"); pg.wait_for_timeout(200)
    ok("Окно перерисовано (как в «Ресурсах»/«Ссылках») — ✕ снова на месте", pg.locator("#modal .box>.mx").count() == 1 and "Перерисовано" in pg.locator("#modal").inner_text())
    pg.click("#modal [data-close]"); pg.wait_for_timeout(200)
    ok("«Отмена» закрывает", pg.locator("#modal").count() == 0)
    # окно команды / помощника
    pg.evaluate("cmdOpen('')"); pg.wait_for_timeout(500)
    ok("Окно команды/помощника: ✕ есть", pg.locator("#cmdk").count() == 1 and pg.locator("#cmdkx").is_visible())
    pg.mouse.click(5, 880); pg.wait_for_timeout(300)
    ok("Клик мимо окна команды — не закрылось (разговор с помощником не теряется)", pg.locator("#cmdk").count() == 1)
    pg.click("#cmdkx"); pg.wait_for_timeout(200)
    ok("✕ — окно команды закрыто", pg.locator("#cmdk").count() == 0)
    # «обойти запрет»
    pg.evaluate("()=>{window._ov='?';askOverride('⛔ Тест запрета').then(v=>window._ov=v)}"); pg.wait_for_timeout(300)
    ok("Окно «⚠ Действие запрещено»: ✕ есть", pg.locator("#ovrm #ovr_x").is_visible())
    pg.click("#ovr_x"); pg.wait_for_timeout(200)
    ok("✕ — окно закрыто, запрет не обойдён (ответ «нет»)", pg.locator("#ovrm").count() == 0 and pg.evaluate("window._ov") is None)
    # обычное окно программы (форма заявки): ✕, клик мимо не закрывает, набранное на месте
    pg.evaluate("requestForm()"); pg.wait_for_timeout(1500)
    inp = pg.locator("#modal input:not([type=checkbox]):not([type=date]):not([type=file])").first; inp.fill("Набранный текст " + S)
    pg.mouse.click(5, 5); pg.wait_for_timeout(300)
    ok("Форма заявки: клик мимо — окно и набранный текст на месте", pg.locator("#modal").count() == 1 and inp.input_value() == "Набранный текст " + S)
    ok("Форма заявки: ✕ вверху справа", (mx_info(pg) or {}).get("hit"))
    pg.locator("#modal .box>.mx").click(); pg.wait_for_timeout(200)
    ok("✕ закрыл форму", pg.locator("#modal").count() == 0)
    # кладовщик: кнопка правила есть, «Уроки» — только у руководителя/администратора
    pk = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pk.on("pageerror", lambda e: errs.append(str(e)))
    login(pk, "kl"); pk.goto(B + "/#/aidocs"); pk.wait_for_timeout(1800); pk.locator("#adhow summary").click(); pk.wait_for_timeout(200)
    ok("Кладовщик: «＋ Записать правило» есть, «🧠 Уроки» — нет (список уроков у руководителя)", pk.locator("#adrule").is_visible() and pk.locator("#adles").count() == 0)
    pk.close()
    # телефон
    pm = br.new_context(viewport={"width": 390, "height": 760}, locale="ru-RU", has_touch=True, is_mobile=True).new_page(); pm.on("pageerror", lambda e: errs.append(str(e)))
    login(pm, "admin"); pm.goto(B + "/#/aidocs"); pm.wait_for_timeout(1800); pm.locator("#adhow summary").click(); pm.wait_for_timeout(200); pm.locator("#adrule").click(); pm.wait_for_timeout(400)
    mm = mx_info(pm)
    ok("Телефон: ✕ виден в окне справа вверху, нажимается", mm and mm["hit"] and mm["inview"] and mm["xr"] <= 390 and mm["w"] >= 32, mm)
    pm.touchscreen.tap(195, 20); pm.wait_for_timeout(300)
    ok("Телефон: тап мимо окна (по затемнению) — не закрылось", pm.locator("#modal").count() == 1)
    pm.locator("#modal .box>.mx").tap(); pm.wait_for_timeout(300)
    ok("Телефон: тап по ✕ — закрыто", pm.locator("#modal").count() == 0)
    ok("Телефон: страница без горизонтальной прокрутки (карточка правил)", pm.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), pm.evaluate("[document.documentElement.scrollWidth,innerWidth]"))
    pm.close()
    # ================= 3) «сегодня» в 01:30 МСК =================
    cx = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", timezone_id="Europe/Moscow"); pd = cx.new_page(); pd.on("pageerror", lambda e: errs.append(str(e)))
    pd.clock.install(time=datetime.datetime(2026, 12, 1, 22, 30, tzinfo=datetime.timezone.utc))
    login(pd, "admin")
    vv = pd.evaluate("[new Date().toISOString().slice(0,10), tday(), String(new Date().getHours())]")
    ok("01:30 МСК: по UTC ещё 01.12, а «сегодня» в программе — 02.12", vv[0] == "2026-12-01" and vv[1] == "2026-12-02" and vv[2] == "1", vv)
    pd.evaluate("requestForm()"); pd.wait_for_timeout(1500)
    ok("Новая заявка в 01:30 МСК: «Дата заявки» = 02.12.2026 (было 01.12)", pd.input_value("#rd") == "2026-12-02", pd.input_value("#rd") if pd.locator("#rd").count() else None)
    pd.locator("#modal .box>.mx").click()
    cx.close()
    br.close()
api("POST", "/api/vs/ai/config", {"off": True}, AD); srv.shutdown()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.76: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
