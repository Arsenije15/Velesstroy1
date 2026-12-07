#!/usr/bin/env python3
# VELESSTROY 1.9.37 — «Монтаж»: нормативы (расход на работы, нормы выдачи), расчёт → заявка на закупку, предупреждение сверх нормы, загрузка таблицы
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
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
for col in ["org_settings"]:
    for r in api("GET", f"/api/collections/{col}/records?filter=" + q("key='mz_demo'"), None, SU).get("items", []): api("DELETE", f"/api/collections/{col}/records/" + r["id"], None, SU)
for r in api("GET", "/api/collections/mz_norms/records?perPage=500", None, SU).get("items", []): api("DELETE", "/api/collections/mz_norms/records/" + r["id"], None, SU)
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Владица37 " + S}, T["admin"])
lv = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "view", "name": "Просмотр37 " + S}, T["admin"])
TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]; TV = api("POST", "/api/vs/pub/skk/" + lv["token"], {})["token"]
# таблица нормативов
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Расход"
ws.append(["Нормы расхода"]); ws.append([])
ws.append(["Вид работ", "Ед. работ", "Наименование", "Размер / марка", "Ед.", "Расход на 1 ед. работ"])
ws.append(["Бетонирование плит " + S, "м3", "Проволока вязальная", "1,2 мм", "кг", 2.5]); ws.append(["", "", "Фиксатор «стульчик»", "30 мм", "шт", 15])
w2 = wb.create_sheet("Выдача"); w2.append(["Наименование", "Размер / марка", "Ед.", "Норма", "Период, дней", "На кого"]); w2.append(["Перчатки х/б " + S, "", "пара", 4, 30, "человек"])
wb.save(H + "norms37.xlsx")
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    c.add_init_script("window.AudioContext=function(){const n=()=>({connect(){},start(){},stop(){},type:'',frequency:{value:0},gain:{setValueAtTime(){},exponentialRampToValueAtTime(){}}});return {currentTime:0,destination:{},createOscillator:n,createGain:n,resume(){}}};")
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); dialogs = []
    def dlg(d): dialogs.append(d.message); d.accept()
    pg.on("dialog", dlg)
    pg.goto(B + "/?k=" + lk["token"] + "#/mz"); pg.wait_for_timeout(5000)
    nav = [x.strip() for x in pg.locator("nav.top a").all_inner_texts()]
    ok("Меню «Монтажа»: «Нормативы»", "НОРМАТИВЫ" in nav, nav)
    pg.goto(B + "/#/mznorms"); pg.wait_for_timeout(3000)
    N = api("GET", "/api/collections/mz_norms/records?perPage=200", None, TM)["items"]
    ok(f"Пример нормативов создан сам ({len(N)}), связан с позициями склада", len(N) == 15 and all(n["demo"] for n in N) and sum(1 for n in N if n["item"]) >= 12, [(n["name"], n["item"]) for n in N][:5])
    t = pg.locator("#main").inner_text()
    ok("Страница: плашка ПРИМЕР, две вкладки, виды работ", "ПРИМЕР" in t and "Расход на работы (9)" in t and "Нормы выдачи (6)" in t and "Армирование стен и колонн" in t)
    stk = lambda n: api("GET", "/api/collections/mz_items/records?filter=" + q(f"name='{n}'"), None, TM)["items"][0]["qty"]
    kb = stk("Кирпич М150")
    pg.select_option("#nwk", "Кладка перегородок (1/2 кирпича)"); pg.wait_for_timeout(1500); pg.fill("#nvol", "120"); pg.wait_for_timeout(2500)
    t = pg.locator("#mznb").inner_text().replace("\xa0", " ")
    ok(f"Расчёт: кладка 120 м2 → кирпич 6240 шт (на складе {kb:g} — не хватает {6240-kb:g}), цемент 24 мешка", "6240" in t and f"{6240-kb:g}" in t and "24" in t, t[:600])
    with pg.expect_download() as dl: pg.click("#ncx")
    dl.value.save_as(H + "n37c.xlsx"); vals = [[x.value for x in r] for r in openpyxl.load_workbook(H + "n37c.xlsx").active.iter_rows()]
    ok("Excel расчёта: нужно / на складе / не хватает", any(r[0] == "Кирпич М150" and r[4] == 6240 and r[6] == 6240 - kb for r in vals), vals[:6])
    ok("Кирпич — проектный: «в закупку» его не предлагает", pg.locator("#ncp").count() == 0 and "по заявке Велесстроя" in t)
    ed = stk("Электроды УОНИ 13/55") if False else [x for x in api("GET", "/api/collections/mz_items/records?filter=" + q("name='Электроды УОНИ 13/55'&&size='d4'"), None, TM)["items"]][0]["qty"]
    pg.select_option("#nwk", "Сварка закладных деталей"); pg.wait_for_timeout(1500); pg.fill("#nvol", "400"); pg.wait_for_timeout(2500)
    t = pg.locator("#mznb").inner_text()
    dfe = ("%g" % round(160 - ed, 3)).replace(".", ",")
    ok(f"Сварка 400 шт: электроды 160 кг (есть {ed:g} → не хватает {dfe}), круги 100", "160" in t and dfe in t and "100" in t, t[:500])
    pg.click("#ncp"); pg.wait_for_timeout(1500)
    names = pg.evaluate("[...document.querySelectorAll('[data-pn]')].map(i=>i.value)"); qs = pg.evaluate("[...document.querySelectorAll('[data-pq]')].map(i=>i.value)")
    ok("Перекрёстно: нехватка → форма заявки на закупку (электроды — нехватка)", "Электроды УОНИ 13/55" in names and dfe.replace(",", ".") in qs and "Сварка закладных деталей" in pg.locator("#pbas").input_value(), (names, qs))
    pg.click("#mok"); pg.wait_for_timeout(2500)
    ok("Заявка на закупку из норм сохранена", "#/mzdoc/" in pg.url)
    # нормы выдачи
    pg.goto(B + "/#/mznorms"); pg.wait_for_timeout(1500); pg.click('[data-nt="issue"]'); pg.wait_for_timeout(2500)
    t = pg.locator("#mznb").inner_text()
    ok("Нормы выдачи: из примера видно выдачи бригадам и норму", "Круг отрезной" in t and "Бригада" in t and ("в норме" in t or "СВЕРХ НОРМЫ" in t), t[:500])
    with pg.expect_download() as dl: pg.click("#nix")
    dl.value.save_as(H + "n37i.xlsx"); ws2 = openpyxl.load_workbook(H + "n37i.xlsx").active
    ok("Excel «Выдача по нормам» с цветной шапкой", ws2.cell(4, 1).value == "Позиция" and ws2.cell(4, 1).fill.fgColor.rgb not in (None, "00000000"))
    # выдача сверх нормы — предупреждение
    pg.goto(B + "/#/mz"); pg.wait_for_timeout(2000); pg.click("#mziss"); pg.wait_for_timeout(1200)
    pg.fill("#iwho", "Бригада Нормы " + S)
    pg.evaluate("()=>{const o=[...document.querySelectorAll('#ildl option')].find(o=>o.value.includes('Пена монтажная'));const inp=document.querySelector('[data-ii=\"0\"]');inp.value=o.value;inp.dispatchEvent(new Event('change'))}"); pg.wait_for_timeout(400)
    pg.fill('[data-iq="0"]', "10"); pg.locator('[data-iq="0"]').dispatch_event("change"); pg.wait_for_timeout(300)
    pg.click("#mok"); pg.wait_for_timeout(2500)
    ok("Выдача 10 пены при норме 6 на 30 дн. → предупреждение «СВЕРХ НОРМЫ», можно выдать", any("СВЕРХ НОРМЫ" in d and "Пена монтажная" in d for d in dialogs) and "#/mzdoc/" in pg.url, dialogs)
    # своя норма вручную
    pg.goto(B + "/#/mznorms"); pg.wait_for_timeout(1500); pg.click('[data-nt="work"]'); pg.wait_for_timeout(1200); pg.click("#nadd"); pg.wait_for_timeout(800)
    pg.fill("#nfw", "Монтаж лесов " + S); pg.fill("#nfwu", "м2"); pg.fill("#nfn", "Башмак"); pg.locator("#nfn").dispatch_event("change"); pg.fill("#nfq", "0,2"); pg.click("#mok"); pg.wait_for_timeout(1500)
    n = api("GET", "/api/collections/mz_norms/records?filter=" + q(f"work='Монтаж лесов {S}'"), None, TM)["items"]
    ok("Своя норма: связана с позицией «Башмак», 0,2 шт на м2", n and n[0]["qty"] == 0.2 and n[0]["item"] and n[0]["unit"] == "шт", n)
    ok("Просмотр: нормы видит, менять не может", api("GET", "/api/collections/mz_norms/records", None, TV).get("totalItems", 0) > 0 and api("POST", "/api/collections/mz_norms/records", {"kind": "work", "work": "x", "name": "x", "qty": 1}, TV).get("_err") in (400, 403))
    ok("Основной склад и чужие — норм «Монтажа» не видят", api("GET", "/api/collections/mz_norms/records", None, T["kl"]).get("totalItems", 0) == 0)
    # загрузка таблицы
    pg.click("#nimp"); pg.wait_for_timeout(500); pg.set_input_files("#nff", H + "norms37.xlsx"); pg.wait_for_timeout(3000)
    t = pg.locator("#main").inner_text()
    N2 = api("GET", "/api/collections/mz_norms/records?perPage=200", None, TM)["items"]
    ok("Таблица нормативов: 2 строки расхода (вид работ протянут вниз) + 1 норма выдачи", sum(1 for x in N2 if x["work"] == "Бетонирование плит " + S) == 2 and any(x["kind"] == "issue" and x["name"] == "Перчатки х/б " + S and x["per"] == "человек" for x in N2), [(x["work"], x["name"]) for x in N2])
    ok("Загрузка таблицы убрала пример (нормы и склад), своя норма осталась", not any(x["demo"] for x in N2) and any(x["work"] == "Монтаж лесов " + S for x in N2) and api("GET", "/api/collections/mz_items/records?perPage=1&filter=" + q("demo=true"), None, TM)["totalItems"] == 0)
    pg.locator("#modal [data-close]").first.click(); pg.wait_for_timeout(300)
    pg.goto(B + "/#/mznorms"); pg.wait_for_timeout(2000)
    ok("После загрузки пример норм больше не появляется", "ПРИМЕР" not in pg.locator("#main").inner_text() and not any(x["demo"] for x in api("GET", "/api/collections/mz_norms/records?perPage=200", None, TM)["items"]))
    with pg.expect_download() as dl: pg.click("#ntpl")
    dl.value.save_as(H + "n37t.xlsx"); wb3 = openpyxl.load_workbook(H + "n37t.xlsx")
    ok("Шаблоны Excel: два листа с шапкой", wb3.sheetnames == ["Расход на работы", "Нормы выдачи"])
    m = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", user_agent="Mozilla/5.0 (Linux; Android 13) Mobile")
    mp = m.new_page(); mp.on("pageerror", lambda e: errs.append(str(e)))
    mp.goto(B + "/?k=" + lk["token"] + "#/mznorms"); mp.wait_for_timeout(4000)
    ok("Телефон: нормативы без вылезания", mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"))
    m.close()
    ok("Без JS-ошибок", not errs, errs[:3])
    br.close()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
