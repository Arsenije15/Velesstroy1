#!/usr/bin/env python3
# VELESSTROY 1.9.60 — поиск УПД в «Приёмке» и у СКК (пометка «СКК»), материалы по номеру УПД (и в общем поиске);
# «Склад / СКК → Приход склада» (сверка с СКК); скорость: кэш «акт по моей заявке», уведомления без строк актов, «что делает сервер»
import json, os, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import openpyxl
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
SUP = f'ООО ПКФ "ЭВЕРЕСТ {S}"'; NO = f"СТ-8{S}/1"; MAT = f"Уголок 63х5 Э{S}"
U = api("POST", "/api/collections/upd_docs/records", {"status": "act", "number": NO, "supplier": SUP, "date": "2026-11-23",
        "items": [{"name": MAT, "qty": 40, "unit": "м"}, {"name": f"Швеллер 12П Э{S}", "qty": 6, "unit": "шт"}], "search_lc": f"{NO.lower()} {SUP.lower()} {MAT.lower()}"}, SU)
ok("Подготовка: УПД у СКК " + NO, U.get("id"), U)

# --- приёмка с похожим номером (без «СТ-» и «/1») и тем же поставщиком — это тот же УПД
j = api("POST", "/api/vs/upd/check", {"upd": f"8{S}", "supplier": f"ООО ПКФ «Эверест {S}»", "steps": True}, T["kl"]); RID = j.get("receipt")
j2 = api("POST", "/api/vs/upd/check", {"upd": f"9{S}", "supplier": f"ООО Нет у СКК {S}", "steps": True}, T["kl"]); RID2 = j2.get("receipt")
api("POST", "/api/vs/receipt/upd_items", {"receipt": RID2, "upd_number": f"9{S}", "items": [{"name": f"Кабель ВВГ 3х2,5 Н{S}", "qty": 100, "unit": "м"}]}, T["kl"])
L0 = api("GET", "/api/vs/receipt/not_in_skk", None, T["kl"])
ok("«Мои УПД, которых нет у СКК»: 8… и СТ-8…/1 того же поставщика — один УПД (в списке нет)", RID and not any(x["id"] == RID for x in L0["items"]) and any(x["id"] == RID2 for x in L0["items"]), [x["upd_number"] for x in L0["items"]][:8])
L1 = api("GET", "/api/vs/receipt/not_in_skk?q=" + q(f"8{S}"), None, T["kl"])
mine = [x for x in L1["items"] if x["src"] == "rcp" and x["id"] == RID]
ok("Поиск по номеру: моя приёмка — «есть у СКК: СТ-8…/1»", mine and mine[0]["in_skk"] and mine[0]["skk"]["number"] == NO, L1["items"][:3])
L2 = api("GET", "/api/vs/receipt/not_in_skk?q=" + q(f"Эверест {S}"), None, T["kl"])
ok("Поиск по поставщику: моя приёмка найдена, УПД СКК не дублируется", len([x for x in L2["items"] if x["src"] == "rcp"]) == 1 and not [x for x in L2["items"] if x["src"] == "skk"], L2["items"][:3])

errs = []
with sync_playwright() as p:
    br = p.chromium.launch()
    c = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True, accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    reqs = []; pg.on("request", lambda r: reqs.append(r.url) if "/api/" in r.url else None)
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # --- уведомления: акты СКК без строк и не каждую минуту
    reqs.clear(); pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500); pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500)
    sk = [u for u in reqs if "/collections/skk_acts/records" in u]
    ok("Уведомления: акты СКК — один запрос на два обновления, без строк акта", len(sk) <= 1 and all("fields=" in u for u in sk), sk)
    un = [u for u in reqs if "/collections/upd_docs/records" in u]
    ok("Уведомления: «УПД без приёмки» — без позиций (только нужные поля)", all("fields=id%2Cnumber" in u or "fields=id,number" in u for u in un), un)
    # --- «Приёмка материалов»: поиск — и у СКК (пометка «СКК»), с материалами
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(500)
    pg.fill("#rcnsq", f"Э{S}"); pg.wait_for_timeout(2000); t = pg.inner_text("#rcns")
    ok("Поиск по материалу: УПД СКК с пометкой «(СКК)» и его материалы", "(СКК)" in t and NO in t and MAT in t and "40" in t, t[:400])
    pg.fill("#rcnsq", f"9{S}"); pg.wait_for_timeout(2000); t = pg.inner_text("#rcns")
    ok("Ввёл номер своего УПД — видно материалы и «нет у СКК»", f"Кабель ВВГ 3х2,5 Н{S}" in t and "нет у СКК" in t, t[:300])
    pg.fill("#rcnsq", f"8{S}"); pg.wait_for_timeout(2000); t = pg.inner_text("#rcns")
    ok("Номер «8…»: моя приёмка — «есть у СКК: СТ-8…/1»", "есть у СКК" in t and NO in t, t[:300])
    # --- общий поиск (телефон): номер УПД → все материалы этого УПД
    pg.goto(B + "/#/find/" + q(NO)); pg.wait_for_timeout(3500); t = pg.inner_text("#fndr")
    ok("Общий поиск по № УПД: видно все материалы УПД (раньше — пусто)", MAT in t and f"Швеллер 12П Э{S}" in t, t[:400])
    pg.goto(B + "/#/find/" + q(f"9{S}")); pg.wait_for_timeout(3500); t = pg.inner_text("#fndr")
    ok("Общий поиск по № приёмки: материалы приёмки", f"Кабель ВВГ 3х2,5 Н{S}" in t, t[:400])
    # --- «Склад / СКК → Приход склада»
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(2000)
    ok("Вкладка «Приход склада» после «Отчёт»", pg.locator('[data-skt="whin"]').count() == 1 and pg.evaluate("SKK_T().map(t=>t[0]).slice(-2).join()") == "rep,whin")
    pg.click('[data-skt="whin"]'); pg.wait_for_timeout(2000)
    pg.fill("#whn", f"УТ-7{S}"); pg.fill("#whs", f"ООО Склад-Тест {S}"); pg.fill("#whc", "привёз Камаз 583"); pg.click("#whadd"); pg.wait_for_timeout(1500)
    pg.fill("#whn", NO); pg.fill("#whs", SUP); pg.press("#whn", "Enter"); pg.wait_for_timeout(1500)
    W = get("wh_upds", f"number='УТ-7{S}'")
    ok("Добавлен УПД от склада (кто вписал, дата, примечание)", W and W[0]["by_name"] and W[0]["date"] and W[0]["note"] == "привёз Камаз 583", W)
    pg.click("#whpb"); pg.fill("#wht", f"УТ-7{S}; ООО Склад-Тест {S}; 24.11.2026\nУТ-6{S}\tООО Склад-Тест {S}\t25.11.26\n"); pg.click("#whpadd"); pg.wait_for_timeout(1500)
    W6 = get("wh_upds", f"number='УТ-6{S}'")
    ok("Список из Excel: новый добавлен (дата 25.11.26 → 2026-11-25), повтор пропущен", W6 and W6[0]["date"] == "2026-11-25" and len(get("wh_upds", f"number='УТ-7{S}'")) == 1, W6)
    pg.fill("#whq", S); pg.wait_for_timeout(1500); t = pg.inner_text("#whl")
    ok("Список: «НЕТ У СКК» у пропущенных, «есть у СКК» у СТ-8…/1, приёмки тоже здесь", "НЕТ У СКК" in t and "есть у СКК" in t and f"9{S}" in t and "Приёмка" in t and "Склад" in t, t[:500])
    rows = pg.locator("#whl tr").all_inner_texts()
    r8 = [r for r in rows if NO in r or f"8{S}" in r]
    ok("Один УПД — одна строка: склад + приёмка + СКК (СТ-8…/1 и 8… того же поставщика)", len(r8) == 1 and "Склад" in r8[0] and "Приёмка" in r8[0] and "есть у СКК" in r8[0], r8)
    pg.click('[data-whm="miss"]'); pg.wait_for_timeout(1500); t = pg.inner_text("#whl")
    ok("Фильтр «Нет у СКК»: только пропущенные", f"УТ-7{S}" in t and f"9{S}" in t and NO not in t, t[:400])
    with pg.expect_download() as d: pg.click("#whx")
    d.value.save_as(H + "wh60.xlsx"); ws = openpyxl.load_workbook(H + "wh60.xlsx").active; vals = [r for r in ws.iter_rows(values_only=True)]
    ok("Excel «Приход склада»: шапка, «НЕТ» красным", vals[3][1] == "№ УПД" and any(r[1] == f"УТ-7{S}" and r[4] == "НЕТ" for r in vals) and ws.cell(5, 5).fill.fgColor.rgb not in (None, "00000000"), vals[:6])
    # перекрёстно: СКК внесла пропущенный УПД — он сам стал «есть у СКК»
    api("POST", "/api/collections/upd_docs/records", {"status": "new", "number": f"УТ7{S}", "supplier": f"ООО «Склад-Тест {S}»", "date": "2026-11-25"}, SU)
    pg.click('[data-whm=""]'); pg.wait_for_timeout(1500)
    r7 = [r for r in pg.locator("#whl tr").all_inner_texts() if f"УТ-7{S}" in r]
    ok("Перекрёстно: СКК внесла УПД (другая запись номера) — строка стала «есть у СКК»", r7 and "есть у СКК" in r7[0], r7)
    pg.locator(f'[data-whdel="{W6[0]["id"]}"]').click(); pg.wait_for_timeout(1500)
    ok("Удаление УПД из списка", not get("wh_upds", f"number='УТ-6{S}'"))
    # --- «⏱ Скорость» → что делает сервер
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlSpd"); pg.wait_for_timeout(500); pg.click("#spsv"); pg.wait_for_timeout(2000); t = pg.inner_text("#modal")
    ok("«Что делает сервер»: нагрузка, память, на что тратит время", "Сервер сейчас" in t and "Нагрузка" in t and "На что сервер тратит время" in t and "/api/" in t, t[:400])
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    br.close()
# --- СКК видит «Приход склада», но не вписывает
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "skk1"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500); pg.click('[data-skt="whin"]'); pg.wait_for_timeout(2000)
    t = pg.inner_text("#skkb")
    ok("СКК: видит «Приход склада» и пропущенные, формы ввода нет", f"УТ-7{S}" in t and pg.locator("#whadd").count() == 0 and pg.locator("[data-whdel]").count() == 0, t[:300])
    br.close()
ok("СКК не может вписывать и смотреть сервер", api("POST", "/api/vs/whin/add", {"number": "X1"}, T["skk1"]).get("_err") == 403 and api("GET", "/api/vs/speed/server", None, T["skk1"]).get("_err") == 403)
# --- «акт по моей заявке»: кэш не мешает — новый акт виден сразу
MATQ = f"Труба профильная 80х80х4 К{S}"
rq = api("POST", "/api/vs/request/create", {"number": "К60-" + S, "object": "Объект 60", "recipient": "Бригада", "items": [{"material": MATQ, "qty_ordered": "5", "unit": "м"}]}, T["admin"])
a1 = api("GET", "/api/vs/request/actalerts", None, T["admin"]); t0 = time.time(); a2 = api("GET", "/api/vs/request/actalerts", None, T["admin"]); dt2 = time.time() - t0
ok("Акт по заявке: повторный запрос из кэша (тот же ответ)", a1 == a2 and not any(x["material"] == MATQ for x in a1.get("alerts", [])), (a1, dt2))
time.sleep(1.2)
SPL = (get("suppliers", "active=true") or [{}])[0].get("name", "")
AC = api("POST", "/api/vs/skk/act/save", {"number": "П-6" + S, "date": "2026-11-25", "supplier": SPL, "upds": [], "upd_line": "УПД 1", "rows": [{"material": MATQ, "issue": "Нет сертификата"}]}, T["skk1"])
a3 = api("GET", "/api/vs/request/actalerts", None, T["admin"])
ok("Перекрёстно: новый акт на материал заявки — уведомление сразу (кэш обновился)", AC.get("id") and any(x["material"] == MATQ for x in a3.get("alerts", [])), (AC, a3))
ok("Без JS-ошибок", not errs, errs)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
