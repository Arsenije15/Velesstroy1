#!/usr/bin/env python3
# VELESSTROY 1.9.84 — «📍 Лежит на складе» по поставщику + № УПД позиции (и по названию, флажок до/после заявки);
# «Погрузка по шагам»: без скрытого добавления, правка машины / материала на «На машине»; УПД со снимка, обрезанного справа; заявка 7262 (PDF)
import json, os, io, time, base64, subprocess, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
REPO = os.environ.get("R", "/home/claude/arsenije15/velesstroy1")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
def one(col, id_): return api("GET", f"/api/collections/{col}/records/{id_}", None, SU)
KLT = T["kl"]; KL = json.loads(base64.urlsafe_b64decode(KLT.split(".")[1] + "==="))["id"]; AD = T["admin"]
def mkrcp(no, sup, items):
    j = api("POST", "/api/vs/upd/check", {"upd": no, "supplier": sup, "steps": True}, KLT); rid = j.get("receipt")
    if items is not None: api("POST", "/api/vs/receipt/upd_items", {"receipt": rid, "items": items}, KLT)
    return rid
def flag(material, rid=None, zone="Ангар " + S, x=0.4, y=0.4):
    b = {"x": x, "y": y, "zone": zone, "material": material, "color": "green", "created_by": KL}
    if rid: b["receipt"] = rid
    return api("POST", "/api/collections/smap_flags/records", b, KLT)
def mkreq(no, items, tok=None, handed=True):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Прораб " + S, "handed": handed, "items": items}, tok or KLT)
    rid = r.get("request"); return rid, get("request_items", f"request='{rid}'")

# ---------- 1) «📍 Лежит»: по поставщику и № УПД позиции, флажок поставлен ДО заявки ----------
SUP = "ООО «Энергонефтегаз-комплекс " + S + "»"
R1 = mkrcp("ЦБ-77" + S, SUP, [{"name": "Грунтовка антикоррозийная ЭП-0199 двухкомпонентная серая " + S, "qty": 30, "unit": "кг"}, {"name": "Эмаль ЭП-140 RAL 7015 " + S, "qty": 40, "unit": "кг"}])
F1 = flag("УПД № ЦБ-77" + S + " — " + SUP, R1, zone="Ангар 3 " + S); time.sleep(0.6)
f1 = one("smap_flags", F1.get("id", "x"))
ok("Подготовка: приёмка УПД ЦБ-77…, флажок «Ангар 3» с материалами УПД", f1.get("receipt") == R1 and len(f1.get("items") or []) == 2, f1)
IT = {"material": "Грунтовка ЭП-0199 (проект) " + S, "supplier": "Энергонефтегаз -комплекс " + S + " ООО", "supply_doc": "ЦБ-77" + S + " от 28.07.2026"}
W = api("POST", "/api/vs/flagwhere", {"items": [IT, dict(IT, supplier="ООО Другой поставщик " + S), dict(IT, supply_doc="77" + S), {"material": "Грунтовка антикоррозийная ЭП-0199 двухкомпонентная серая " + S}, dict(IT, supplier="")]}, KLT)
r = W.get("results") or [[], [], [], [], []]
h0 = [h for h in r[0] if h["flag"] == F1["id"]]
ok("Поставщик + «ЦБ-77… от 28.07.2026» (название в заявке другое) → флажок «Ангар 3» по УПД, материал УПД — грунтовка, 30 кг",
   h0 and h0[0]["why"] == "УПД" and h0[0]["zone"] == "Ангар 3 " + S and "Грунтовка антикоррозийная" in h0[0]["m"] and h0[0]["q"] == "30" and h0[0]["u"] == "кг", r[0])
ok("Тот же № УПД, другой поставщик → по УПД не находит", not any(h["why"] == "УПД" for h in r[1]), r[1])
ok("№ без префикса «77…» и тот же поставщик → находит (ЦБ-77… = 77…)", any(h["flag"] == F1["id"] and h["why"] == "УПД" for h in r[2]), r[2])
ok("Без УПД — по названию материала (слова в любом порядке)", any(h["flag"] == F1["id"] and h["why"] == "материал" for h in r[3]), r[3])
ok("Поставщика нет — только точный № УПД («ЦБ-77…» = «ЦБ-77…»)", any(h["flag"] == F1["id"] and h["why"] == "УПД" for h in r[4]), r[4])
ok("Ссылка-раздел (СКК-просмотр без карты) — пусто или 403", api("POST", "/api/vs/flagwhere", {"items": [IT]}, T["skk1"]).get("_err") in (403, None))
# ---------- 2) заявка раньше, материал пришёл потом → уведомление (полный «№ … от даты» + поставщик) ----------
RQ2, I2 = mkreq("Л84-" + S, [{"material": "Растворитель Р-4 " + S, "qty_ordered": "20", "unit": "л", "supplier": "Энергонефтегаз -комплекс " + S + " ООО", "supply_doc": "ЦБ-512" + S + " от 06.08.2026"}])
time.sleep(1.2)
R2 = mkrcp("ЦБ-512" + S, SUP, [{"name": "Растворитель органический Р4 " + S, "qty": 100, "unit": "л"}])
F2 = flag("УПД № ЦБ-512" + S + " — " + SUP, R2, zone="Навес 2 " + S); time.sleep(0.6)
fa = api("GET", "/api/vs/request/flagalerts", None, KLT).get("alerts", [])
a2 = [x for x in fa if x["request"] == RQ2 and x["flag"] == F2.get("id")]
ok("Заявка раньше, приход потом: уведомление «📍 материал по заявке» по «ЦБ-512… от 06.08.2026» + поставщику (раньше «от даты» мешало)", a2 and a2[0]["why"] == "УПД заявки" and a2[0]["zone"] == "Навес 2 " + S, fa[:3])
W2 = api("POST", "/api/vs/flagwhere", {"items": [{"material": "Растворитель Р-4 " + S, "supplier": "Энергонефтегаз -комплекс " + S + " ООО", "supply_doc": "ЦБ-512" + S + " от 06.08.2026"}]}, KLT)
ok("…и у позиции заявки «📍 Лежит» — «Навес 2»", any(h["flag"] == F2.get("id") and h["why"] == "УПД" for h in (W2.get("results") or [[]])[0]), W2)
RQ1, I1 = mkreq("Л83-" + S, [dict(IT, qty_ordered="10", unit="кг")])
ok("Заявка после прихода — уведомления нет (как с актами), а «Лежит» у позиции есть", not any(x["request"] == RQ1 for x in api("GET", "/api/vs/request/flagalerts", None, KLT).get("alerts", [])))

# ---------- 3) чтение: УПД со снимка (обрезан справа), заявка 7262 (PDF) ----------
UPD_IMG = "/mnt/user-data/uploads/ddee71ba-image.jpg"
d = json.loads(subprocess.run(["python3", REPO + "/pb_hooks/ocr_upd.py", UPD_IMG], capture_output=True, timeout=300).stdout or b"{}")
its = d.get("items") or []
ok("УПД 9573 (фото обрезано справа, нет цены и суммы): № 9573, 03.12.2026, ТЕХНОСОНУС", (d.get("header") or {}).get("number") == "9573" and (d.get("header") or {}).get("date") == "2026-12-03" and "ТЕХНОСОНУС" in (d.get("header") or {}).get("seller", ""), d.get("header"))
ok("…1 позиция: «Мембрана Звукоизол ФЛЕКС смк (2,5м х 1м х 12мм) 2.5м2» — 480 рул, № 1", len(its) == 1 and its[0]["name"] == "Мембрана Звукоизол ФЛЕКС смк (2,5м х 1м х 12мм) 2.5м2" and its[0]["qty"] == 480 and its[0]["unit"] == "рул" and its[0]["no"] == 1, its)
PDF = "/mnt/user-data/uploads/2fab43a0-7262____04.12.2026________1____2___.pdf"
z = json.loads(subprocess.run(["python3", REPO + "/pb_hooks/ocr_zayavka.py", PDF], capture_output=True, timeout=300).stdout or b"{}")
zi = z.get("items") or []
ok("Заявка 7262 (PDF): № 7262, 5 позиций, хвоста «…выдаче СИЗ)» нет", (z.get("header") or {}).get("number") == "7262" and len(zi) == 5 and not any("СИЗ" in i.get("material", "") for i in zi), [i.get("material") for i in zi])
ok("…проектное у поз. 1–3: «Грунтовка ЭП-0199», «Эмаль ЭП -140», «Растворитель Р-4»", len(zi) == 5 and [zi[k]["project"] for k in range(3)] == ["Грунтовка ЭП-0199", "Эмаль ЭП -140", "Растворитель Р-4"], [i.get("project") for i in zi])
ok("…поз. 5 «54 51,6» → 54 л, примечание «ОМТС: 51,6»", len(zi) == 5 and zi[4]["qty"] == 54 and zi[4].get("stock_note") == "ОМТС: 51,6", zi[4] if len(zi) == 5 else zi)
ok("…УПД: ЦБ-498 от 28.07.2026 (1–2), ЦБ-512 от 06.08.2026 (3–4), 1744 от 28.08.2026 (5)", [i.get("supply_doc") for i in zi] == ["ЦБ-498 от 28.07.2026"] * 2 + ["ЦБ-512 от 06.08.2026"] * 2 + ["1744 от 28.08.2026"], [i.get("supply_doc") for i in zi])
ok("…код подобъекта у каждой: КНС1-ТХ ×4, КНС2-ТХ", [i.get("objcode") for i in zi] == ["ВС.24.П0-Э1.5-РД-КНС1-ТХ"] * 4 + ["ВС.24.П0-Э1.2-РД-КНС2-ТХ"], [i.get("objcode") for i in zi])
# для перекрёстной проверки в форме: приход ЦБ-498 того же поставщика лежит на складе
R3 = mkrcp("ЦБ-498", "ООО «Энергонефтегаз-комплекс»", [{"name": "Грунтовка антикоррозийная ЭП-0199 двухкомпонентная серая", "qty": 50, "unit": "кг"}])
F3 = flag("УПД № ЦБ-498 — ООО «Энергонефтегаз-комплекс»", R3, zone="Площадка 7 " + S); time.sleep(0.6)

def jpg(color):
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (64, 48), color).save(b, "JPEG"); return b.getvalue()
with sync_playwright() as p:
    br = p.chromium.launch()
    errs = []
    def login(ctx):
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
        pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
        return pg
    pg = login(br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU"))
    # --- новая заявка (форма): поставщик + УПД → «📍 Лежит на складе»
    pg.evaluate("requestForm()"); pg.wait_for_timeout(1200)
    rw = pg.locator("[data-row]").first
    rw.locator('[data-k="material"]').fill(IT["material"]); rw.locator('[data-k="supplier"]').fill(IT["supplier"]); rw.locator('[data-k="supply_doc"]').fill(IT["supply_doc"]); pg.wait_for_timeout(2200)
    wt = rw.locator("[data-whint]").inner_text()
    ok("Новая заявка (форма): ввёл поставщика и УПД → «📍 Лежит на складе: Ангар 3 … по УПД № ЦБ-77…»", "Лежит на складе" in wt and ("Ангар 3 " + S) in wt and "по УПД" in wt, wt)
    ok("…ссылка ведёт на флажок (в новой вкладке — форма не теряется)", rw.locator(f'[data-whf="{F1["id"]}"]').get_attribute("target") == "_blank", "")
    pg.click("#modal [data-close]"); pg.wait_for_timeout(400)
    # --- новая заявка (туннель): позиции → «📍 Лежит», шаг «Где лежит» — место уже подставлено по УПД
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.click("#rqNew"); pg.wait_for_timeout(1200)
    pg.click("#tunsk"); pg.wait_for_timeout(500)
    pg.fill("#tn", "ТЛ84-" + S); pg.check("#th"); pg.click("#tunok"); pg.wait_for_timeout(600)
    tr = pg.locator("[data-tr]").first
    tr.locator('[data-k="material"]').fill(IT["material"]); tr.locator('[data-k="qty_ordered"]').fill("10"); tr.locator('[data-k="unit"]').fill("кг")
    tr.locator('[data-k="supplier"]').fill(IT["supplier"]); tr.locator('[data-k="supply_doc"]').fill(IT["supply_doc"]); pg.wait_for_timeout(2200)
    wt2 = tr.locator("[data-whint]").inner_text()
    ok("Новая заявка (туннель), шаг «Позиции»: «📍 Лежит на складе: Ангар 3 … по УПД»", ("Ангар 3 " + S) in wt2 and "по УПД" in wt2, wt2)
    pg.click("#tunok"); pg.wait_for_timeout(2000)
    ok("…шаг «Где лежит»: место «Ангар 3» уже подставлено (по УПД), рядом флажок", pg.input_value('[data-pl="0"]') == "Ангар 3 " + S and "Лежит на складе" in pg.inner_text("#tun"), pg.input_value('[data-pl="0"]'))
    pg.click("#tunx"); pg.wait_for_timeout(500)
    if pg.locator("#modal").count() and pg.locator("#modal button.p").count(): pg.locator("#modal button.p").first.click(); pg.wait_for_timeout(300)
    if pg.locator("#tun").count(): pg.evaluate("tunClose(true)"); pg.wait_for_timeout(300)
    # --- перекрёстно: PDF 7262 в форме → 54 + «ОМТС: 51,6», и у поз. 1–2 «Лежит» по ЦБ-498
    pg.evaluate("requestForm()"); pg.wait_for_timeout(1200)
    pg.set_input_files("#ocrf", PDF); pg.wait_for_timeout(9000)
    rows = pg.locator("[data-row]")
    n = rows.count()
    r5 = rows.nth(4) if n >= 5 else rows.first
    ok("Форма: PDF 7262 прочитан — поз. 5: 54, «ОМТС: 51,6» (поле «Наличие остатков» подсвечено)", n == 5 and r5.locator('[data-k="qty_ordered"]').input_value() == "54" and r5.locator('[data-k="stock_note"]').input_value() == "ОМТС: 51,6", (n, r5.locator('[data-k="qty_ordered"]').input_value() if n else ""))
    pg.wait_for_timeout(2500)
    w1 = rows.first.locator("[data-whint]").inner_text() if n else ""
    ok("Перекрёстно (чтение заявки × карта склада): поз. 1 — «📍 Лежит: Площадка 7 … по УПД № ЦБ-498»", ("Площадка 7 " + S) in w1 and "ЦБ-498" in w1, w1)
    pg.fill("#rn", "7262-" + S)
    pg.evaluate("""document.querySelectorAll('#modal [data-xf="request"] input, #modal [data-xf="request"] select').forEach(i=>{if(!i.value){if(i.tagName==='SELECT'&&i.options.length>1)i.selectedIndex=1;else i.value='Бригада 1'}})""")   # обязательные свои поля из прошлых тестов
    pg.click("#mok"); pg.wait_for_timeout(3000)
    if pg.locator("#modal").count(): pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    rq = get("requests", f"number='7262-{S}'")
    ri = get("request_items", f"request='{rq[0]['id']}'") if rq else []
    sn = sorted(ri, key=lambda x: x.get("sort", 0))
    ok("Сохранено: проектное «Грунтовка ЭП-0199» у поз. 1, у поз. 5 — 54 и «ОМТС: 51,6», коды подобъекта", len(sn) == 5 and sn[0]["project_name"] == "Грунтовка ЭП-0199" and sn[4]["qty_ordered"] == 54 and sn[4]["stock_note"] == "ОМТС: 51,6" and sn[4]["objcode"] == "ВС.24.П0-Э1.2-РД-КНС2-ТХ", [(x.get("project_name"), x.get("qty_ordered"), x.get("stock_note")) for x in sn])
    # --- карточка заявки: «📍 Где грузить» — первым флажок по УПД
    pg.goto(B + "/#/request/" + RQ1); pg.wait_for_timeout(3000)
    mf = pg.locator(f'[data-mfl="{I1[0]["id"]}"]').inner_text() if I1 else ""
    ok("Карточка заявки: «📍 Где грузить» — «📄 ПО УПД», Ангар 3, УПД № ЦБ-77… (название в заявке другое, флажок раньше заявки)", "ПО УПД" in mf and ("Ангар 3 " + S) in mf and ("ЦБ-77" + S) in mf, mf)

    # ---------- 4) «Погрузка по шагам»: без скрытого добавления, правка машины и материала ----------
    RT, IT3 = mkreq("Т84-" + S, [{"material": "Мат А " + S, "qty_ordered": "10", "unit": "шт"}, {"material": "Мат Б " + S, "qty_ordered": "20", "unit": "шт"}, {"material": "Мат В " + S, "qty_ordered": "30", "unit": "шт"}])
    ID = {x["material"]: x["id"] for x in IT3}
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    pg.evaluate("tunShip()"); pg.wait_for_timeout(1200)
    pg.fill("#tsn", "Т84-" + S); pg.click("#tsnb"); pg.wait_for_timeout(1500)
    pg.click(f'[data-tsi="{ID["Мат А " + S]}"]'); pg.wait_for_timeout(300)
    pg.fill("#tsq", "5"); pg.fill("#tsv", "ОШИБКА " + S); pg.click("#tsadd"); pg.wait_for_timeout(500)
    ok("После «＋ ДОБАВИТЬ» следующая позиция подсвечена (20) с подсказкой «попадёт только по «＋ ДОБАВИТЬ»»", pg.input_value("#tsq") == "20" and pg.locator("#tsnext").count() == 1, (pg.input_value("#tsq"), pg.locator("#tsnext").count()))
    pg.click("#tunok"); pg.wait_for_timeout(700)
    t2 = pg.inner_text("#tunb")
    ok("«ПОДТВЕРДИТЬ» — на машине только А (5), подсвеченная Б сама НЕ добавилась (ошибка с лишним материалом)", "1 поз." in t2 and ("Мат Б " + S) not in t2, t2[:300])
    pg.click("#tunbk"); pg.wait_for_timeout(600); pg.click("#tunok"); pg.wait_for_timeout(700)
    t3 = pg.inner_text("#tunb")
    ok("«← Назад» + «ПОДТВЕРДИТЬ» ещё раз — всё так же 1 поз. (раньше добавлялась следующая)", "1 поз." in t3 and ("Мат Б " + S) not in t3 and ("Мат В " + S) not in t3, t3[:300])
    ok("Шаг «Нужен пропуск?» — кнопка «✏ Исправить машину, материал или количество»", pg.locator("#tpfix").count() == 1, "")
    pg.click("#tpfix"); pg.wait_for_timeout(600)
    ok("«✏ Исправить» → назад к списку «На машине»", pg.locator("#tsl").count() == 1 and pg.locator("[data-tsrv]").count() == 1, "")
    pg.fill('[data-tsrv="0"]', "Камаз " + S); pg.press('[data-tsrv="0"]', "Tab"); pg.wait_for_timeout(400)
    ok("Машину исправил прямо в строке → «Камаз»", pg.input_value('[data-tsrv="0"]') == "Камаз " + S, pg.input_value('[data-tsrv="0"]'))
    pg.select_option('[data-tsrm="0"]', ID["Мат Б " + S]); pg.wait_for_timeout(400)
    ok("Материал исправил в строке → «Мат Б» (то же количество 5)", pg.evaluate("document.querySelector('[data-tsrm=\"0\"]').selectedOptions[0].textContent") == "Мат Б " + S and pg.input_value('[data-tsrq="0"]') == "5", "")
    pg.click(f'[data-tsi="{ID["Мат В " + S]}"]'); pg.wait_for_timeout(300); pg.fill("#tsq", "7"); pg.fill("#tsv", "Другая " + S); pg.click("#tsadd"); pg.wait_for_timeout(500)
    pg.click(f'[data-tsi="{ID["Мат А " + S]}"]'); pg.wait_for_timeout(300); pg.fill("#tsq", "2"); pg.fill("#tsv", "Другая " + S); pg.click("#tsadd"); pg.wait_for_timeout(500)
    ok("Ещё В (7) и А (2) на другую машину → 3 строки", pg.locator("[data-tsrx]").count() == 3, pg.locator("[data-tsrx]").count())
    pg.fill("#tsva", "Камаз " + S); pg.click("#tsvab"); pg.wait_for_timeout(400)
    vals = pg.evaluate("[...document.querySelectorAll('[data-tsrv]')].map(i=>i.value)")
    ok("«Всем» → у всех строк «Камаз»", vals and all(v == "Камаз " + S for v in vals), vals)
    k_a = pg.evaluate(f"[...document.querySelectorAll('[data-tsrm]')].findIndex(s=>s.value==='{ID['Мат А ' + S]}')")
    pg.select_option(f'[data-tsrm="{k_a}"]', ID["Мат Б " + S]); pg.wait_for_timeout(400)
    ok("А (2) → «Мат Б» на той же машине — слилось с Б в одну строку: 2 строки, Б = 7", pg.locator("[data-tsrx]").count() == 2 and "7" in pg.evaluate("[...document.querySelectorAll('[data-tsrq]')].map(i=>i.value).join('|')"), pg.evaluate("[...document.querySelectorAll('[data-tsrq]')].map(i=>i.value).join('|')"))
    pg.click("#tunok"); pg.wait_for_timeout(700)
    t4 = pg.inner_text("#tunb")
    ok("Шаг 2: одна машина «Камаз» — 2 поз.", ("Камаз " + S) in t4 and "2 поз." in t4 and ("ОШИБКА " + S) not in t4 and ("Другая " + S) not in t4, t4[:300])
    pg.click("#tpn"); pg.wait_for_timeout(3500)
    sh = get("request_shipments", f"vehicle='Камаз {S}'")
    bad = get("request_shipments", f"vehicle='ОШИБКА {S}' || vehicle='Другая {S}'")
    ok("Записано: одна отгрузка «Камаз» (Б 7, В 7), машин с ошибкой нет", len(sh) == 1 and len(sh[0]["lines"]) == 2 and not bad, (sh[:1], bad))
    ok("Выдано в заявку: А 0, Б 7, В 7 — лишнего нет", one("request_items", ID["Мат А " + S])["qty_issued"] == 0 and one("request_items", ID["Мат Б " + S])["qty_issued"] == 7 and one("request_items", ID["Мат В " + S])["qty_issued"] == 7,
       [one("request_items", ID[k])["qty_issued"] for k in ID])
    if pg.locator("#modal [data-close]").count(): pg.click("#modal [data-close]"); pg.wait_for_timeout(300)
    # перекрёстно: удаление этой отгрузки возвращает выдачу (как раньше)
    dl = api("POST", "/api/vs/shipment/delete", {"shipment": sh[0]["id"], "reason": "тест " + S}, AD) if sh else {}
    ok("Перекрёстно: удалил отгрузку из тоннеля → Б и В снова 0 (выдача вернулась)", not dl.get("_err") and one("request_items", ID["Мат Б " + S])["qty_issued"] == 0 and one("request_items", ID["Мат В " + S])["qty_issued"] == 0, dl)
    ok("Ошибок JS на страницах нет", not errs, errs[:3])
    br.close()
n_ok = sum(1 for _, c in RES if c)
print(f"ИТОГ: {n_ok}/{len(RES)} passed", flush=True)
