#!/usr/bin/env python3
# VELESSTROY 1.9.120 — ссылка «Поиск» (Соня): поиск по всему (только результаты), «📝 Заявка по ПИД» (ПИД → оперативка, все УПД на выбор, PDF без номера
# и подписей), «📓 Дневник Арсения» (пишет админ, по ссылке — только чтение и фото); кнопка «🔄 Обновить программу» (только админ, файл-запрос).
# Ukrštanje: обычная печать заявки — с подписями; поиск у админа открывает карточки; склад по-прежнему видит заявки; ссылки «Склад: заявки» и «СКК» дневник не видят.
import json, os, subprocess, time, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL = user("m120adm", "admin"), user("m120kl", "storekeeper")
ADMID = get("users", 'username = "m120adm"')[0]["id"]

# ---------- данные: оперативка (ПИД 109635 — две поставки), заявка с фланцем, дневник ----------
PID, PID1 = "1096" + S[-2:], "5550" + S[-2:]
for o in [{"pid": PID, "line_no": 1, "name_proj": "Брус 1с/хвойных пород 100х100х6000", "name_supp": "Брус 1с/хвойных пород s 100 мм B 100 мм L 6000 мм", "unit": "м3", "code": "5.1-КР", "supplier": "УфаСтрой Снаб", "torg": "4000239", "torg_date": "2026-04-14"},
          {"pid": PID, "line_no": 2, "name_proj": "Брус 1с/хвойных пород 100х100х6000", "name_supp": "Брус хвойный 100х100", "unit": "м3", "code": "5.1-КР", "supplier": "Куб Капитал", "torg": "669", "torg_date": "2025-12-25"},
          {"pid": PID1, "line_no": 3, "name_proj": "Доска обрезная 25х100х6000", "name_supp": "Доска обрезная 1с/хвойных пород s 25 мм B 100 мм L 6000 мм", "unit": "м3", "code": "", "subobject": "Корпус 2", "supplier": "Куб Капитал", "torg": "669", "torg_date": "2025-12-25"}]:
    o["search_lc"] = (o["name_proj"] + " " + o["pid"]).lower(); api("POST", "/api/collections/oper_rows/records", o, SU)
RQ = api("POST", "/api/collections/requests/records", {"number": "9" + S[-3:], "status": "open", "object": "Корпус 1", "recipient": "Иванов", "search_lc": ("9" + S[-3:] + " корпус 1 иванов"), "created_by": ADMID}, SU)
api("POST", "/api/collections/request_items/records", {"request": RQ["id"], "material": "Фланец 159 сталь", "qty_ordered": 6, "unit": "шт", "search_lc": "фланец 159 сталь"}, SU)
WL1 = api("POST", "/api/collections/work_log/records", {"text": "Принимаю УПД Куб Капитал, 2 машины " + S, "by": ADMID}, ADM)
ok("Дневник: админ записывает (API)", WL1.get("id"), WL1)
from PIL import Image
IMG = "/tmp/wl120.jpg"; Image.new("RGB", (300, 200), (200, 80, 40)).save(IMG)
r = subprocess.run(["curl", "-s", "--noproxy", "*", "-H", "Authorization: " + ADM, "-F", "text=Выдаю по 7283 брус " + S, "-F", "photos=@" + IMG, B + "/api/collections/work_log/records"], capture_output=True, text=True).stdout
ok("Дневник: запись с фото", '"photos":["' in r, r[:300])
ok("Дневник: кладовщик не пишет (только админ / руководитель)", api("POST", "/api/collections/work_log/records", {"text": "x"}, KL).get("_err") in (400, 403), "")

# ---------- ссылка «Поиск» ----------
L = api("POST", "/api/vs/skk/links/create", {"name": "Соня " + S, "mode": "work", "scope": "find"}, ADM)
ok("Ссылка «Поиск» создаётся (админ)", L.get("token") and L.get("scope") == "find", L)
ok("Кладовщик ссылку «Поиск» не выдаёт", api("POST", "/api/vs/skk/links/create", {"name": "x", "mode": "view", "scope": "find"}, KL).get("_err") == 403, "")
PUB = api("POST", "/api/vs/pub/skk/" + L.get("token", ""))
FT = PUB.get("token", ""); FREC = PUB.get("record", {})
ok("Вход по ссылке: scope find, роль «просмотр» (даже если просили «работа»)", FREC.get("scope") == "find" and FREC.get("role") == "viewer", FREC)
for col in ["requests", "request_items", "upd_docs", "oper_rows", "mpz_stock", "leftovers", "work_log", "receipts", "acts", "skk_acts", "smap_flags", "resources", "request_shipments"]:
    j = api("GET", f"/api/collections/{col}/records?perPage=5&skipTotal=1", None, FT)
    ok(f"По ссылке «Поиск» читается {col}", "_err" not in j, j)
j = api("GET", "/api/collections/request_items/records?perPage=50&skipTotal=1&expand=request&filter=" + q('search_lc~"фланец"'), None, FT)
ok("По ссылке «Поиск» видна позиция заявки и сама заявка (expand)", any(i.get("expand", {}).get("request", {}).get("id") == RQ["id"] for i in j.get("items", [])), j)
ok("Шапка заявки по ПИД читается по ссылке", "head" in api("GET", "/api/vs/pidzay/head", None, FT), "")
# ничего не меняет
ok("По ссылке нельзя создать заявку", api("POST", "/api/collections/requests/records", {"number": "1", "status": "open"}, FT).get("_err") == 403, "")
ok("По ссылке нельзя изменить заявку", api("PATCH", "/api/collections/requests/records/" + RQ["id"], {"note": "x"}, FT).get("_err") == 403, "")
ok("По ссылке нельзя писать в дневник", api("POST", "/api/collections/work_log/records", {"text": "x"}, FT).get("_err") == 403, "")
ok("По ссылке нельзя удалить запись дневника", api("DELETE", "/api/collections/work_log/records/" + WL1.get("id", ""), None, FT).get("_err") == 403, "")
ok("По ссылке закрыты другие разделы (/api/vs/sleep)", api("GET", "/api/vs/sleep", None, FT).get("_err") == 403, "")
ok("По ссылке нельзя менять шапку по умолчанию", api("POST", "/api/vs/pidzay/head", {"head": {"object": "x"}}, FT).get("_err") == 403, "")
ok("По ссылке нельзя запустить обновление", api("POST", "/api/vs/admin/update", {}, FT).get("_err") == 403, "")
ok("По ссылке не видны пользователи-коллекции чужих разделов (mz_items)", api("GET", "/api/collections/mz_items/records", None, FT).get("_err") == 403, "")
ok("Обновление входа по ссылке работает (auth-refresh)", api("POST", "/api/collections/users/auth-refresh", None, FT).get("token"), "")
# ukrštanje: склад и другие ссылки
ok("Ukrštanje: кладовщик по-прежнему видит заявки", len(api("GET", "/api/collections/requests/records?perPage=500", None, KL).get("items", [])) >= 1, "")
for sc in ["zay", "skk"]:
    un = f"m120{sc}{S}"
    api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": "viewer" if sc == "zay" else "skk_view", "scope": sc, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    tk = api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"}).get("token", "")
    j = api("GET", "/api/collections/work_log/records", None, tk)
    ok(f"Ukrštanje: ссылка «{sc}» дневник не видит", j.get("_err") == 403 or not j.get("items"), j)

# ---------- шапка по умолчанию ----------
ok("Шапка: кладовщик не меняет по умолчанию", api("POST", "/api/vs/pidzay/head", {"head": {"object": "x"}}, KL).get("_err") == 403, "")
h = api("POST", "/api/vs/pidzay/head", {"head": dict(api("GET", "/api/vs/pidzay/head", None, ADM)["head"], poa_no="777")}, ADM)
ok("Шапка: админ сохраняет по умолчанию", h.get("head", {}).get("poa_no") == "777", h)
ok("Шапка: по ссылке видна новая", api("GET", "/api/vs/pidzay/head", None, FT)["head"]["poa_no"] == "777", "")
api("POST", "/api/vs/pidzay/head", {"reset": True}, ADM)
ok("Шапка: сброс на исходную (дов. 121)", api("GET", "/api/vs/pidzay/head", None, ADM)["head"]["poa_no"] == "121", "")

# ---------- обновление программы ----------
ST = "/home/claude/pbtest/backup_state"
for f in ["update.request", "update.running", "update.unit"]:
    try: os.remove(os.path.join(ST, f))
    except FileNotFoundError: pass
s0 = api("GET", "/api/vs/admin/update", None, ADM)
ok("Обновление: статус для админа; служба ещё не поставлена → ready false", s0.get("ready") is False and s0.get("running") is False, s0)
ok("Обновление: кладовщик — нет доступа", api("GET", "/api/vs/admin/update", None, KL).get("_err") == 403 and api("POST", "/api/vs/admin/update", {}, KL).get("_err") == 403, "")
s1 = api("POST", "/api/vs/admin/update", {}, ADM)
ok("Обновление: запрос положен (файл update.request), статус «идёт»", os.path.exists(os.path.join(ST, "update.request")) and s1.get("running") is True, s1)
ok("Обновление: второй раз — «уже идёт»", "уже идёт" in api("POST", "/api/vs/admin/update", {}, ADM).get("_msg", ""), "")
os.remove(os.path.join(ST, "update.request"))
open(os.path.join(ST, "update.done"), "w").write('{"at":"2026-12-19 18:00:00","ok":true,"commit":"abc1234 1.9.120: test"}')
open(os.path.join(ST, "update.unit"), "w").write(""); open(os.path.join(ST, "version.txt"), "w").write("abc1234 · 1.9.120: test · 19.12.2026 21:00\n")
s2 = api("GET", "/api/vs/admin/update", None, ADM)
ok("Обновление: после службы — версия, «успешно», ready", s2.get("ready") and s2.get("done", {}).get("ok") is True and "1.9.120" in s2.get("version", ""), s2)
ok("Журнал: запуск обновления записан", any("обновление" in x.get("summary", "") for x in get("activity_log", 'action = "app_update"')), get("activity_log", 'action = "app_update"'))

# ---------- интерфейс ----------
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 420, "height": 900}); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/?k=" + L["token"]); pg.wait_for_timeout(3000)
    ok("Ссылка открывается на «Поиск»", pg.evaluate("location.hash").startswith("#/find"), pg.evaluate("location.hash"))
    nav = pg.evaluate("[...document.querySelectorAll('nav.bottom a')].map(a=>a.dataset.n)")
    ok("Меню по ссылке: только Поиск, Заявка по ПИД, Дневник", nav == ["find", "pidzay", "wlog"], nav)
    pg.fill("#fndq", "фланец 159"); pg.press("#fndq", "Enter"); pg.wait_for_timeout(4000)
    t = pg.inner_text("#fndr")
    ok("Поиск по ссылке находит заявку", "9" + S[-3:] in t or "Фланец" in t, t[:300])
    ok("Поиск по ссылке: результаты не открываются (нет ссылок, кроме «ещё»)", pg.evaluate("[...document.querySelectorAll('#fndr a')].every(a=>a.hasAttribute('data-fmore'))"), pg.evaluate("document.querySelectorAll('#fndr a').length"))
    h0 = pg.evaluate("location.hash"); pg.evaluate("document.querySelector('#fndr span,#fndr div.card')&&document.querySelector('#fndr span,#fndr div.card').click()"); pg.wait_for_timeout(800)
    ok("Нажатие на результат никуда не ведёт", pg.evaluate("location.hash") == h0, pg.evaluate("location.hash"))
    pg.goto(B + "/#/request/" + RQ["id"]); pg.wait_for_timeout(1500)
    ok("По ссылке карточка заявки не открывается адресом (возврат на «Поиск»)", pg.evaluate("location.hash").startswith("#/find"), pg.evaluate("location.hash"))
    # заявка по ПИД
    pg.evaluate("localStorage.removeItem('vs_pidzay_v1')"); pg.goto(B + "/#/pidzay"); pg.wait_for_selector("[data-pzp]", timeout=15000)
    pg.fill("[data-pzp='0']", PID); pg.press("[data-pzp='0']", "Enter"); pg.wait_for_timeout(2500)
    t = pg.inner_text("#pzrows")
    ok("ПИД → найдено в оперативке, обе поставки на выбор", "найдено в оперативке" in t and "Поставок по этому ПИД: 2" in t and "4000239" in t and "669" in t, t[:400])
    pg.check("[data-pzs='0'][value='1']"); pg.wait_for_timeout(1200); pg.fill("[data-pzq='0']", "10")
    pg.click("#pzadd"); pg.wait_for_timeout(1500); pg.fill("[data-pzp='1']", "99999" + S[-1]); pg.press("[data-pzp='1']", "Enter"); pg.wait_for_timeout(2000)
    ok("Неизвестный ПИД — подсказка, можно вписать вручную (без блокировки)", "не найден в оперативке" in pg.inner_text("#pzrows") and pg.locator("[data-pzm='1']").count() == 1, pg.inner_text("#pzrows")[:300])
    pg.fill("[data-pzm='1']", "Гвозди 100 мм"); pg.fill("[data-pzu='1']", "кг"); pg.fill("[data-pzq='1']", "5")
    pg.click("[data-pzp='0']"); pg.wait_for_timeout(300)
    pg.select_option("#pzk", "проектные")
    pg.click("#pzpdf"); pg.wait_for_selector("#prt", timeout=10000); pt = pg.inner_text("#prt")
    ok("PDF: форма бумажной заявки (П-897), колонки как на бумаге", "Заявка на выдачу ТМЦ" in pt and "Наименование продукции (в соответствии с номенклатурой Поставщика)" in pt and "ПИД" in pt, pt[:500])
    ok("PDF: выбранная поставка (Куб Капитал № 669 от 25.12.2025), ед. м3, кол-во 10", "Куб Капитал" in pt and "669" in pt and "25.12.2025" in pt and "Брус хвойный 100х100" in pt and "УфаСтрой" not in pt, pt[:900])
    ok("PDF: строка, вписанная вручную", "Гвозди 100 мм" in pt and "кг" in pt, "")
    ok("PDF: без подписей и без «Сформировано в системе»", "ПРИНЯТО В РАБОТУ" not in pt and "Отпустил" not in pt and "Сформировано в системе" not in pt, "")
    ok("PDF: «проектные» выбраны (вторая зачёркнута)", pg.evaluate("!!document.querySelector('#prt u')&&document.querySelector('#prt u').textContent==='проектные'"), "")
    ok("PDF: шапка по умолчанию (договор, доверенность 121)", "23-24-ВС/01-ОРСО" in pt and "121" in pt, "")
    pg.click("#pfX") if pg.locator("#pfX").count() else None
    pg.goto(B + "/#/find"); pg.wait_for_timeout(800); pg.goto(B + "/#/pidzay"); pg.wait_for_selector("[data-pzp]", timeout=15000); pg.wait_for_timeout(1500)
    ok("Заявка по ПИД сохраняется на телефоне (после ухода и возврата)", pg.input_value("[data-pzp='0']") == PID and pg.input_value("[data-pzq='0']") == "10", pg.input_value("[data-pzp='0']"))
    pg.click("#pzh"); pg.wait_for_selector("#pzf_poa_no"); ok("Шапка по ссылке: только для этой заявки (кнопки «по умолчанию» нет)", pg.locator("#pzfdef").count() == 0, "")
    pg.fill("#pzf_poa_no", "555"); pg.click("#pzfok"); pg.wait_for_timeout(800)
    ok("Шапка изменена в этой заявке", "дов. 555" in pg.inner_text("#main"), pg.inner_text("#main")[:200])
    # дневник по ссылке
    pg.goto(B + "/#/wlog"); pg.wait_for_timeout(2500); t = pg.inner_text("#main")
    ok("Дневник по ссылке: записи видны", "Принимаю УПД Куб Капитал" in t and "Выдаю по 7283" in t, t[:300])
    ok("Дневник по ссылке: нет поля ввода и удаления", pg.locator("#wlt").count() == 0 and pg.locator("[data-wld]").count() == 0, "")
    ok("Дневник по ссылке: фото показываются", pg.evaluate("[...document.querySelectorAll('.wlph img')].some(i=>i.complete&&i.naturalWidth>0)"), "")
    # админ: дневник, кнопки, обновление
    pg.evaluate("localStorage.removeItem('vs_auth')"); pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "m120adm"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/wlog"); pg.wait_for_selector("#wlt", timeout=15000); pg.fill("#wlt", "Обход склада " + S); pg.click("#wls"); pg.wait_for_timeout(2000)
    ok("Админ: запись в дневник из программы", ("Обход склада " + S) in pg.inner_text("#wll") and len(get("work_log", f'text ~ "Обход склада {S}"')) == 1, "")
    pg.goto(B + "/#/users"); pg.wait_for_selector("#uupd", timeout=15000)
    ok("Пользователи: кнопки «Ссылка «Поиск» (Соня)» и «Обновить программу»", pg.locator("#ufind").count() == 1, "")
    pg.click("#uupd"); pg.wait_for_selector("#upgo", timeout=10000); mt = pg.inner_text("#modal")
    ok("Окно обновления: версия и последнее обновление", "1.9.120" in mt and "успешно" in mt, mt[:300])
    pg.click("[data-close]"); pg.wait_for_timeout(300)
    pg.click("#ufind"); pg.wait_for_selector("#sks", timeout=10000)
    ok("Окно ссылок: есть вариант «Поиск» и выданная ссылка с меткой ПОИСК", pg.evaluate("[...document.querySelectorAll('#sks option')].some(o=>o.value==='find')") and "ПОИСК" in pg.inner_text("#modal"), "")
    ok("Ссылка «Поиск» ведёт на #/find", ("#/find") in pg.evaluate("[...document.querySelectorAll('#modal input[readonly]')].map(i=>i.value).join(' ')"), "")
    pg.click("[data-close]"); pg.wait_for_timeout(300)
    # ukrštanje: поиск у админа открывает карточки; обычная печать — с подписями
    pg.goto(B + "/#/find/" + q("фланец 159")); pg.wait_for_timeout(4000)
    ok("Ukrštanje: у админа в поиске результаты кликабельны (ссылки есть)", pg.evaluate("[...document.querySelectorAll('#fndr a')].some(a=>!a.hasAttribute('data-fmore'))"), "")
    pg.evaluate("printRequest({number:'7283',req_date:'2026-12-19',tmc_kind:'непроектные'},[{rd:'1',material:'Брус',qty_ordered:1}])"); pg.wait_for_selector("#prt"); pt = pg.inner_text("#prt")
    ok("Ukrštanje: обычная печать заявки — с подписями и номером, старые заголовки", "ПРИНЯТО В РАБОТУ" in pt and "7283" in pt and "Проектное наименование МТР" in pt and "Сформировано в системе" in pt, pt[:300])
    pg.evaluate("document.getElementById('prt').remove()")
    pg.goto(B + "/#/pidzay"); pg.wait_for_selector("#pzh", timeout=15000); pg.click("#pzh"); pg.wait_for_selector("#pzf_poa_no")
    ok("Админ: в шапке есть «Сохранить по умолчанию»", pg.locator("#pzfdef").count() == 1, "")
    ok("Без ошибок JavaScript", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.120: {sum(1 for _, c in RES if c)} из {len(RES)}")
