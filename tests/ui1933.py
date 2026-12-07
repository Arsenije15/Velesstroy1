#!/usr/bin/env python3
# VELESSTROY 1.9.33 — «Монтаж»: пример данных, выдача по накладной, заявка на закупку, журнал, поиск по всем разделам
import json, os, urllib.request, urllib.parse, time
os.environ["no_proxy"] = "*"
import openpyxl
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote
S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def reset_demo():
    for r in api("GET", "/api/collections/org_settings/records?filter=" + q("key='mz_demo'"), None, SU).get("items", []):
        api("DELETE", "/api/collections/org_settings/records/" + r["id"], None, SU)
def cnt(col, f, tok):
    return api("GET", f"/api/collections/{col}/records?perPage=1&filter=" + q(f), None, tok).get("totalItems", -1)
reset_demo()
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Владица33 " + S}, T["admin"])
lv = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "view", "name": "Просмотр33 " + S}, T["admin"])
TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]; TV = api("POST", "/api/vs/pub/skk/" + lv["token"], {})["token"]
ok("До первого входа пример не создан", api("GET", "/api/vs/mz/demo", None, TM).get("seeded") in (None, "", False))
ok("Просмотр: создать пример / выдать по накладной нельзя", api("POST", "/api/vs/mz/demo", {"action": "seed"}, TV).get("_err") in (400, 403) and api("POST", "/api/vs/mz/issue", {"who": "x", "lines": []}, TV).get("_err") in (400, 403))
ok("Обычный кладовщик: пример / документы «Монтажа» закрыты", api("POST", "/api/vs/mz/demo", {"action": "seed"}, T["kl"]).get("_err") in (400, 403) and api("GET", "/api/collections/mz_docs/records", None, T["kl"]).get("totalItems", 0) == 0)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    c.add_init_script("window.AudioContext=function(){const n=()=>({connect(){},start(){},stop(){},type:'',frequency:{value:0},gain:{setValueAtTime(){},exponentialRampToValueAtTime(){}}});return {currentTime:0,destination:{},createOscillator:n,createGain:n,resume(){}}};")
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/?k=" + lk["token"] + "#/mz"); pg.wait_for_timeout(5000)
    st = api("GET", "/api/vs/mz/demo", None, TM)
    di = cnt("mz_items", "demo=true", TM); dd = cnt("mz_docs", "demo=true&&kind='issue'", TM); dp = cnt("mz_docs", "demo=true&&kind='purchase'", TM)
    ok(f"Первый вход: пример создан сам ({di} позиций, {dd} накладных, {dp} заявка на закупку)", st.get("seeded") and di >= 30 and dd == 6 and dp == 1, (st, di, dd, dp))
    secs = {s: cnt("mz_items", f"demo=true&&section='{s}'", TM) for s in ["arm", "scaf", "tool", "cons", "mat"]}
    ok("Пример во всех разделах: арматура, леса/опалубка, инструмент, расходники, материал", all(v > 0 for v in secs.values()), secs)
    t = pg.locator("#main").inner_text()
    ok("Плашка «ПРИМЕР … исчезнет при первой загрузке таблицы» + кнопки выдачи и закупки", "ПРИМЕР" in t and "первой загрузке" in t and pg.locator("#mziss").count() == 1 and pg.locator("#mzpur").count() == 1)
    low = [x for x in api("GET", "/api/collections/mz_items/records?perPage=500&filter=" + q("demo=true&&min_qty>0"), None, TM)["items"] if x["qty"] < x["min_qty"]]
    ok(f"В примере есть позиции ниже минимума ({len(low)}) — видно, как выглядит 🔔", len(low) >= 2 and "НИЖЕ" in pg.locator("#main").inner_text().upper())
    # повторный вход не создаёт второй пример
    pg.reload(); pg.wait_for_timeout(3500)
    ok("Повторный вход — пример не дублируется", cnt("mz_items", "demo=true", TM) == di)
    # поиск по всем разделам
    pg.fill("#mzq", "электрод"); pg.wait_for_timeout(1500)
    t = pg.locator("#main").inner_text()
    ok("Поиск «электрод» со страницы Арматура находит расходники (по всем разделам)", "Поиск по всем разделам" in t and "Электроды" in t and "Расходники" in t, t[:600])
    pg.fill("#mzq", ""); pg.wait_for_timeout(1200)
    # выдача по накладной
    a12 = api("GET", "/api/collections/mz_items/records?filter=" + q("demo=true&&name='Арматура А500С'&&size='d12'"), None, TM)["items"][0]
    wire = api("GET", "/api/collections/mz_items/records?filter=" + q("demo=true&&name='Проволока вязальная'"), None, TM)["items"][0]
    pg.click("#mziss"); pg.wait_for_timeout(1200)
    sw = pg.evaluate("[...document.querySelectorAll('#dl_mz_who option')].map(o=>o.value)")
    ok("Подсказки «Кому»: бригады из прошлых выдач уже предлагаются", any("Бригада Петрова" in x for x in sw), sw)
    def pick(i, part):
        pg.evaluate("([i,part])=>{const o=[...document.querySelectorAll('#ildl option')].find(o=>o.value.includes(part));const inp=document.querySelector(`[data-ii=\"${i}\"]`);inp.value=o.value;inp.dispatchEvent(new Event('change'))}", [i, part])
        pg.wait_for_timeout(300)
    pg.fill("#iwho", "Бригада Теста " + S); pg.fill("#ibas", "Армирование колонн, секция 4")
    pick(0, "Арматура А500С d12"); pg.fill('[data-iq="0"]', "999"); pg.locator('[data-iq="0"]').dispatch_event("change"); pg.wait_for_timeout(300)
    ok("Больше остатка — сразу видно «На складе только …»", "На складе только" in pg.locator("#modal").inner_text())
    pg.click("#iadd"); pg.wait_for_timeout(300); pick(1, "Проволока вязальная"); pg.fill('[data-iq="1"]', "5"); pg.locator('[data-iq="1"]').dispatch_event("change")
    pg.click("#mok"); pg.wait_for_timeout(1500)
    ok("Выдача больше остатка не проходит — ничего не списано", api("GET", "/api/collections/mz_items/records/" + wire["id"], None, TM)["qty"] == wire["qty"] and pg.locator("#modal #iwho").count() == 1)
    pg.fill('[data-iq="0"]', "1,5"); pg.locator('[data-iq="0"]').dispatch_event("change"); pg.wait_for_timeout(200)
    pg.fill('[data-in="1"]', "на колонны К1–К4"); pg.click("#mok"); pg.wait_for_timeout(2500)
    d = api("GET", "/api/collections/mz_docs/records?filter=" + q(f"who='Бригада Теста {S}'"), None, TM)["items"]
    ok("Накладная оформлена: ВН-0007, 2 строки, открыта страница документа", d and d[0]["number"] == "ВН-0007" and len(d[0]["lines"]) == 2 and "#/mzdoc/" in pg.url, (d, pg.url))
    D = d[0]
    ok("Остатки списаны: арматура −1,5 т, проволока −5", abs(api("GET", "/api/collections/mz_items/records/" + a12["id"], None, TM)["qty"] - (a12["qty"] - 1.5)) < 1e-6 and api("GET", "/api/collections/mz_items/records/" + wire["id"], None, TM)["qty"] == wire["qty"] - 5)
    mv = api("GET", "/api/collections/mz_moves/records?filter=" + q(f"doc='{D['id']}'"), None, TM)["items"]
    ok("Движения выдачи привязаны к накладной (кому, примечание строки)", len(mv) == 2 and all(m["kind"] == "out" and m["who"] == "Бригада Теста " + S for m in mv) and any(m["note"].find("К1–К4") >= 0 for m in mv), mv)
    ok("Накладную нельзя переписать задним числом (строки/номер)", api("PATCH", "/api/collections/mz_docs/records/" + D["id"], {"lines": []}, TM).get("_err") in (400, 403, 404) and api("PATCH", "/api/collections/mz_docs/records/" + D["id"], {"number": "ВН-9999"}, TM).get("_err") in (400, 403, 404))
    ok("Создать документ в обход формы нельзя", api("POST", "/api/collections/mz_docs/records", {"kind": "issue", "who": "x", "number": "ВН-1"}, TM).get("_err") in (400, 403))
    with pg.expect_download() as dl: pg.click("#dxl")
    dl.value.save_as(H + "mz33n.xlsx"); ws = openpyxl.load_workbook(H + "mz33n.xlsx").active
    vals = [[c.value for c in r] for r in ws.iter_rows()]
    ok("Excel накладной: шапка «НАКЛАДНАЯ НА ВЫДАЧУ № ВН-0007», строки, подписи, цветная шапка", "ВН-0007" in str(vals[0][0]) and any(r[1] == "Арматура А500С" and r[4] == 1.5 for r in vals) and any("Получил" in str(x) for r in vals for x in r) and ws.cell(4, 1).fill.fgColor.rgb not in (None, "00000000"), vals[:6])
    pg.click("#dpr"); pg.wait_for_timeout(600); t = pg.locator("#prt").inner_text()
    ok("PDF/печать накладной: получатель, Отпустил / Получил", "НАКЛАДНАЯ НА ВЫДАЧУ" in t and "Бригада Теста " + S in t and "Отпустил" in t and "Получил" in t)
    pg.click("#pfX"); pg.wait_for_timeout(300)
    # подсказка запомнилась
    pg.goto(B + "/#/mzitem/" + a12["id"]); pg.wait_for_timeout(1500)
    t = pg.locator("#main").inner_text()
    ok("Карточка позиции: выдача по ВН видна, ссылка на накладную, кнопка «В накладную»", "Бригада Теста " + S in t and pg.locator(f'a[href="#/mzdoc/{D["id"]}"]').count() >= 1 and pg.locator("#mziss1").count() == 1)
    pg.click("#mziss1"); pg.wait_for_timeout(1200)
    sw = pg.evaluate("[...document.querySelectorAll('#dl_mz_who option')].map(o=>o.value)")
    ok("Новая бригада запомнилась в подсказках; позиция уже подставлена", ("Бригада Теста " + S) in sw and "Арматура А500С" in pg.locator('[data-ii="0"]').input_value())
    pg.evaluate("closeModal()")
    # заявка на закупку
    pg.goto(B + "/#/mz"); pg.wait_for_timeout(1500); pg.click("#mzpur"); pg.wait_for_timeout(1200)
    pg.fill("#pbas", "Пополнение, секция 4 " + S); pg.click("#plow"); pg.wait_for_timeout(500)
    nlow = pg.locator("[data-pn]").count()
    ok(f"«Добавить всё, что ниже минимума» — {nlow} строк с остатком", nlow >= 2 and "на складе" in pg.locator("#modal").inner_text())
    pg.click("#padd"); pg.wait_for_timeout(300); i = nlow
    pg.fill(f'[data-pn="{i}"]', "Нивелир лазерный " + S); pg.locator(f'[data-pn="{i}"]').dispatch_event("change"); pg.wait_for_timeout(300)
    pg.fill(f'[data-pu="{i}"]', "шт"); pg.fill(f'[data-pq="{i}"]', "2"); pg.fill(f'[data-pt="{i}"]', "для разбивки осей")
    pg.click("#mok"); pg.wait_for_timeout(2500)
    pd = api("GET", "/api/collections/mz_docs/records?filter=" + q(f"basis='Пополнение, секция 4 {S}'"), None, TM)["items"]
    ok("Заявка на закупку сохранена: ЗЗ-0002, черновик, новая позиция + ниже минимума", pd and pd[0]["number"] == "ЗЗ-0002" and pd[0]["status"] == "draft" and len(pd[0]["lines"]) == nlow + 1 and any(l["name"] == "Нивелир лазерный " + S and l["qty"] == 2 for l in pd[0]["lines"]), pd)
    P = pd[0]
    ok("Заявка на закупку не трогает остатки", api("GET", "/api/collections/mz_items/records/" + wire["id"], None, TM)["qty"] == wire["qty"] - 5)
    with pg.expect_download() as dl: pg.click("#dxl")
    dl.value.save_as(H + "mz33z.xlsx"); ws = openpyxl.load_workbook(H + "mz33z.xlsx").active
    vals = [[c.value for c in r] for r in ws.iter_rows()]
    ok("Excel заявки: «ЗАЯВКА НА ЗАКУПКУ № ЗЗ-0002», столбец «На складе», Составил/Согласовал/Утвердил", "ЗЗ-0002" in str(vals[0][0]) and "На складе" in vals[3] and any("Утвердил" in str(x) for r in vals for x in r), vals[:5])
    pg.click("#dpr"); pg.wait_for_timeout(600); t = pg.locator("#prt").inner_text()
    ok("PDF заявки: «нужно к», Составил / Согласовал / Утвердил", "ЗАЯВКА НА ЗАКУПКУ" in t and "Нужно к" in t and "Утвердил" in t and "Нивелир лазерный" in t)
    pg.click("#pfX"); pg.wait_for_timeout(300)
    pg.select_option("#dst", "sent"); pg.wait_for_timeout(1500)
    ok("Статус заявки → «Отправлена»", api("GET", "/api/collections/mz_docs/records/" + P["id"], None, TM)["status"] == "sent")
    pg.set_input_files("#dfl", H + "cert1.pdf"); pg.wait_for_timeout(2500)
    x = api("GET", "/api/collections/mz_docs/records/" + P["id"], None, TM)
    ok("Скан с подписями приложен → «Подписана»", len(x["files"]) == 1 and x["status"] == "signed" and "Подписанные сканы" in pg.locator("#main").inner_text())
    ok("Просмотр: статус заявки менять нельзя", api("PATCH", "/api/collections/mz_docs/records/" + P["id"], {"status": "draft"}, TV).get("_err") in (400, 403, 404))
    # документы
    pg.goto(B + "/#/mzdocs"); pg.wait_for_timeout(1500)
    t = pg.locator("#main").inner_text()
    ok("Документы: накладные (пример + ВН-0007)", "ВН-0001" in t and "ВН-0007" in t and "ПРИМЕР" in t)
    pg.fill("#dq", "Теста " + S); pg.wait_for_timeout(1500)
    ok("Поиск документов по получателю", pg.locator("#dl a.card").count() == 1)
    pg.fill("#dq", ""); pg.wait_for_timeout(1000); pg.click('[data-dk="purchase"]'); pg.wait_for_timeout(1200)
    t = pg.locator("#main").inner_text()
    ok("Вкладка «Заявки на закупку»: ЗЗ-0001 (пример) и ЗЗ-0002 «ПОДПИСАНА»", "ЗЗ-0001" in t and "ЗЗ-0002" in t and "ПОДПИСАНА" in t)
    # журнал
    pg.goto(B + "/#/mzjournal"); pg.wait_for_timeout(2000)
    t = pg.locator("#main").inner_text()
    ok("Журнал за 30 дней: приходы, выдачи, возврат, списание (пример)", "Приход: " in t or "приход" in t.lower())
    nrow = pg.locator(".tw table tr").count()
    ok(f"Журнал: {nrow - 1} движений, ВН-0007 со ссылкой на накладную", nrow > 40 and pg.locator(f'a[href="#/mzdoc/{D["id"]}"]').count() == 2, nrow)
    pg.fill("#jw", "Бригада Теста " + S); pg.click("#jgo"); pg.wait_for_timeout(1500)
    ok("Фильтр «Кому» → только 2 выдачи этой бригаде", pg.locator(".tw table tr").count() == 3)
    with pg.expect_download() as dl: pg.click("#jx")
    dl.value.save_as(H + "mz33j.xlsx"); ws = openpyxl.load_workbook(H + "mz33j.xlsx").active
    vals = [[c.value for c in r] for r in ws.iter_rows()]
    ok("Excel журнала: отфильтровано, № накладной, цвет операции", len(vals) == 6 and all(r[9] == "ВН-0007" for r in vals[4:]) and ws.cell(5, 2).fill.fgColor.rgb not in (None, "00000000"), vals)
    pg.fill("#jw", ""); pg.select_option("#jk", "wo"); pg.click("#jgo"); pg.wait_for_timeout(1500)
    ok("Фильтр «Операция: списание» — списание кругов из примера", "Круг отрезной" in pg.locator("#main").inner_text() and pg.locator(".tw table tr").count() == 2)
    pg.select_option("#jk", ""); pg.select_option("#js", "scaf"); pg.click("#jgo"); pg.wait_for_timeout(1500)
    t = pg.locator(".tw").inner_text()
    ok("Фильтр «Раздел: леса/опалубка» — нет арматуры", "Щит опалубки" in t and "Арматура" not in t)
    pg.click('[data-jt="hold"]'); pg.wait_for_timeout(2000)
    t = pg.locator("#main").inner_text()
    ok("«Числится за получателями»: щиты за Ахмедовым 30−8=22, Бригада Теста — 1,5 т", "Бригада Ахмедова" in t and "22" in t and "Бригада Теста " + S in t, t[:900])
    ok("Возвращённый вибратор за бригадой Иванова не числится", not any("Вибратор" in r and "Иванова" in r for r in pg.locator(".tw tr").all_inner_texts()))
    with pg.expect_download() as dl: pg.click("#jx")
    dl.value.save_as(H + "mz33h.xlsx"); wb = openpyxl.load_workbook(H + "mz33h.xlsx")
    ok("Excel «Числится за получателями»", any(r[0] == "Бригада Теста " + S and r[4] == 1.5 for r in wb.active.iter_rows(values_only=True)))
    # перекрёстно: старый отчёт «Выдано по бригадам» видит выдачу по накладной
    pg.goto(B + "/#/mz"); pg.wait_for_timeout(1500); pg.click("#mzrep"); pg.wait_for_timeout(400)
    with pg.expect_download() as dl: pg.click("#mzr2")
    dl.value.save_as(H + "mz33r.xlsx"); wb = openpyxl.load_workbook(H + "mz33r.xlsx")
    ok("Перекрёстно: отчёт 1.9.32 «Выдано по бригадам» включает выдачу по накладной", any(r[0] == "Бригада Теста " + S for r in wb["Выдано по бригадам"].iter_rows(values_only=True)))
    pg.evaluate("closeModal()")
    # первая настоящая таблица убирает пример
    r = api("POST", "/api/vs/mz/import", {"section": "tool", "file_name": "instr.xlsx", "rows": [{"name": "Болгарка Bosch " + S, "size": "125", "unit": "шт", "qty": 3, "min": 1}]}, TM)
    ok("Первая загрузка таблицы: пример убран", r.get("demo_cleared") and cnt("mz_items", "demo=true", TM) == 0 and cnt("mz_docs", "demo=true", TM) == 0 and cnt("mz_moves", "demo=true", TM) == 0, r)
    ok("…а своё осталось: ВН-0007, ЗЗ-0002, новая позиция из таблицы", cnt("mz_docs", f"id='{D['id']}'||id='{P['id']}'", TM) == 2 and cnt("mz_items", f"name='Болгарка Bosch {S}'", TM) == 1)
    ok("ВН-0007 после удаления позиций примера цела: 2 строки со снимком наименований", [l["name"] for l in api("GET", "/api/collections/mz_docs/records/" + D["id"], None, TM)["lines"]] == ["Арматура А500С", "Проволока вязальная"])
    pg.reload(); pg.wait_for_timeout(3500)
    ok("После загрузки пример больше не появляется, плашки нет", cnt("mz_items", "demo=true", TM) == 0 and "ПРИМЕР" not in pg.locator("#main").inner_text())
    r2 = api("POST", "/api/vs/mz/import", {"section": "tool", "rows": [{"name": "Болгарка Bosch " + S, "size": "125", "qty": 4}]}, TM)
    ok("Вторая загрузка — demo_cleared уже не ставится", not r2.get("demo_cleared") and r2.get("updated") == 1, r2)
    # кнопка «Убрать пример сейчас»
    reset_demo(); pg2 = c.new_page(); pg2.on("pageerror", lambda e: errs.append(str(e))); pg2.on("dialog", lambda d: d.accept())
    pg2.goto(B + "/?k=" + lk["token"] + "#/mz"); pg2.wait_for_timeout(5000)
    n2 = cnt("mz_items", "demo=true", TM)
    pg2.click("#mzdemox"); pg2.wait_for_timeout(3000)
    ok(f"Кнопка «Убрать пример сейчас» ({n2} → 0)", n2 > 10 and cnt("mz_items", "demo=true", TM) == 0 and "ПРИМЕР" not in pg2.locator("#main").inner_text())
    nav = [x.strip() for x in pg2.locator("nav.top a").all_inner_texts()]
    ok("Меню: Склад, Заявки (1.9.67), Журнал, Документы, Задачи, Темы, Нормативы, Переводчик, Инструкция", nav == ["СКЛАД", "ЗАЯВКИ", "ЖУРНАЛ", "ДОКУМЕНТЫ", "ЗАДАЧИ", "ТЕМЫ", "НОРМАТИВЫ", "ПЕРЕВОДЧИК", "ИНСТРУКЦИЯ"], nav)
    pg2.goto(B + "/#/mzhelp"); pg2.wait_for_timeout(1000)
    t = pg2.locator("#main").inner_text()
    ok("Инструкция объясняет накладную, закупку, журнал, пример", all(w in t for w in ["Выдача по накладной", "Заявка на закупку", "Журнал", "Пример данных"]))
    # мобильный вид
    m = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", user_agent="Mozilla/5.0 (Linux; Android 13) Mobile")
    mp = m.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(B + "/?k=" + lk["token"] + "#/mzdoc/" + D["id"]); mp.wait_for_timeout(3000)
    ok("Телефон: накладная открывается, кнопки PDF/Excel видны", mp.locator("#dpr").is_visible() and mp.locator("#dxl").is_visible())
    mp.goto(B + "/#/mzjournal"); mp.wait_for_timeout(2000)
    ok("Телефон: журнал без горизонтального вылезания страницы", mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"))
    m.close()
    ok("Изоляция: кладовщик-СКЛАД не видит накладные «Монтажа»", api("GET", "/api/collections/mz_docs/records", None, T["kl"]).get("totalItems", 0) == 0)
    ok("Без JS-ошибок", not errs, errs[:3])
    br.close()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
