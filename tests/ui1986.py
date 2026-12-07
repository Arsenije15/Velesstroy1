#!/usr/bin/env python3
# VELESSTROY 1.9.86 — «📋 Таблица от DeepSeek» в приёмке: вставил ответ DeepSeek → номер УПД, поставщик, материалы;
# понимает «|», табуляцию, «;» и строку только с пробелами (копия с телефона); несколько УПД — очередь приёмок; запрос для DeepSeek меняется в программе
import json, os, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=200&filter=" + q(flt), None, SU).get("items", [])
# --- примеры ответов DeepSeek
SAMPLE = 'УПД № Поставщик Материал Количество Ед. изм.\n18-' + S + ' ООО "ТЕХНОКОМ" Керамзитовый гравий в МКР (0,9м3) 10-20 82 шт'   # ровно как пришло с телефона (без «|»)
PIPES = ("```\nУПД № | Поставщик | Материал | Количество | Ед. изм.\n|---|---|---|---|---|\n"
         "| 9573-" + S + " | ООО «ТЕХНОСОНУС» | Мембрана Звукоизол ФЛЕКС смк (2,5м х 1м х 12мм) 2.5м2 | 480,000 | рул |\n"
         "| ЦБ-498-" + S + " | ООО «Энергонефтегаз-комплекс» | Грунтовка ЭП-0199 | 54 | кг |\n"
         "| ЦБ-498-" + S + " | ООО «Энергонефтегаз-комплекс» | Эмаль ЭП-140 | 2,5 | т |\n| Итого | | | 536,5 | |\n```")
TABS = "УПД №\tПоставщик\tМатериал\tКоличество\tЕд. изм.\n77-" + S + "\tИП Петров А. В.\tФланец 1-150-16 ст.20\t12\tшт"
SPACES2 = ("1744-" + S + " ИП Петров А. В. Растворитель Р-4 20 л\n"
           "1744-" + S + " ИП Петров А. В. Труба стальная электросварная 108х4 ГОСТ 10704-91\n"
           "сталь 20 длина 12 м 36 м\n"
           "Итого 56")
if not get("fstock", "id!=''"): api("POST", "/api/vs/fstock/init", {"from": "", "confirm": True, "note": "тест 1.9.86"}, T["boss"])   # учёт «Фактический остаток» включён
# 1.9.87: настоящий ответ DeepSeek на 4 УПД (с телефона, без «|») — «ООО ПКФ "ЭВЕРЕСТ"», «1 200,000», 0,096 т
MULTI = ("УПД № Поставщик Материал Количество Ед. изм.\n"
         "СТ-86438/1 ООО ПКФ \"ЭВЕРЕСТ\" Демпферная лента 1 200,000 шт\n"
         "613 ООО \"ПК МЕТКОНЦЕПТ\" Металлические конструкции подземной части (Лестницы и ограждения корпусов А) 0,096 т\n"
         "614 ООО \"ПК МЕТКОНЦЕПТ\" Металлические конструкции подземной части. Корпус В2 (Пандусы и лестницы) 0,195 т\n"
         "9573 ООО \"ТЕХНОСОНУС\" Мембрана Звукоизол ФЛЕКС смк (2,5м х 1м х 12мм) 2.5м2 480,000 рул")
errs = []
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True).new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2200)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    P = lambda t: pg.evaluate("t=>dsParse(t)", t)
    g = P(SAMPLE)
    ok("Твой пример с телефона (без «|», только пробелы): УПД 18, ООО \"ТЕХНОКОМ\", «Керамзитовый гравий в МКР (0,9м3) 10-20», 82 шт",
       len(g) == 1 and g[0]["upd"] == "18-" + S and g[0]["sup"] == 'ООО "ТЕХНОКОМ"' and g[0]["items"] == [{"name": "Керамзитовый гравий в МКР (0,9м3) 10-20", "qty": 82, "unit": "шт"}], g)
    g = P(PIPES)
    ok("С «|» (блок кода, строка «---», «Итого»): 2 УПД; 480,000 → 480 рул; ЦБ-498 — 2 строки (54 кг, 2,5 т); «Итого» не строка",
       len(g) == 2 and g[0]["items"][0]["qty"] == 480 and g[0]["items"][0]["unit"] == "рул" and g[0]["sup"] == "ООО «ТЕХНОСОНУС»" and len(g[1]["items"]) == 2 and g[1]["items"][1]["qty"] == 2.5 and g[1]["items"][1]["unit"] == "т", g)
    g = P(TABS)
    ok("Табуляция (копия таблицы из чата): ИП Петров А. В., «Фланец 1-150-16 ст.20», 12 шт", len(g) == 1 and g[0]["sup"] == "ИП Петров А. В." and g[0]["items"][0] == {"name": "Фланец 1-150-16 ст.20", "qty": 12, "unit": "шт"}, g)
    g = P(SPACES2)
    ok("Пробелы: «ИП Петров А. В.»; длинное название на 2 строки склеено; «Итого» пропущено",
       len(g) == 1 and g[0]["sup"] == "ИП Петров А. В." and len(g[0]["items"]) == 2 and g[0]["items"][0] == {"name": "Растворитель Р-4", "qty": 20, "unit": "л"}
       and g[0]["items"][1]["name"] == "Труба стальная электросварная 108х4 ГОСТ 10704-91 сталь 20 длина 12 м" and g[0]["items"][1]["qty"] == 36 and g[0]["items"][1]["unit"] == "м", g)
    g = P(MULTI)
    exp = [("СТ-86438/1", 'ООО ПКФ "ЭВЕРЕСТ"', "Демпферная лента", 1200, "шт"),
           ("613", 'ООО "ПК МЕТКОНЦЕПТ"', "Металлические конструкции подземной части (Лестницы и ограждения корпусов А)", 0.096, "т"),
           ("614", 'ООО "ПК МЕТКОНЦЕПТ"', "Металлические конструкции подземной части. Корпус В2 (Пандусы и лестницы)", 0.195, "т"),
           ("9573", 'ООО "ТЕХНОСОНУС"', "Мембрана Звукоизол ФЛЕКС смк (2,5м х 1м х 12мм) 2.5м2", 480, "рул")]
    got = [(x["upd"], x["sup"], x["items"][0]["name"], x["items"][0]["qty"], x["items"][0]["unit"]) for x in g]
    ok("Твой пример на 4 УПД: 4 приёмки; «ООО ПКФ \"ЭВЕРЕСТ\"» целиком; «1 200,000» → 1200 шт; 0,096 т и 0,195 т; 480 рул", got == exp, got)
    g = pg.evaluate("t=>dsParse(t,['ООО ПКФ Эверест'])", "СТ-1-" + S + " ООО ПКФ Эверест Демпферная лента 10 шт")
    ok("Поставщик без кавычек, но уже известный в программе («ООО ПКФ Эверест») — берётся целиком", len(g) == 1 and g[0]["sup"] == "ООО ПКФ Эверест" and g[0]["items"][0]["name"] == "Демпферная лента", g)
    g = P("5-" + S + " ООО \"Север Демпферная лента 10 шт")
    ok("Кавычка не закрыта — не съедает материал (поставщик «ООО \"Север», материал «Демпферная лента»)", len(g) == 1 and g[0]["items"][0]["name"] == "Демпферная лента" and g[0]["items"][0]["qty"] == 10, g)
    ok("«Лист 2 250 шт» — 250 шт (не 2250): тысячи склеиваются только у «1 200,000»", P("7-" + S + " ООО \"Альфа\" Лист 2 250 шт")[0]["items"][0] == {"name": "Лист 2", "qty": 250, "unit": "шт"}, P("7-" + S + " ООО \"Альфа\" Лист 2 250 шт"))
    ok("Пустой / мусор → ничего (подскажет формат)", P("привет, вот таблица:") == [] and P("") == [], P("привет, вот таблица:"))
    # --- в туннеле приёмки
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1200); pg.click("#rcTun"); pg.wait_for_timeout(900)
    ok("Приёмка, шаг 1 «УПД»: первым — «📋 Таблица от DeepSeek» (поле, «Разобрать», «Скопировать запрос»)", pg.locator("#tuds").count() == 1 and pg.locator("#tudcp").count() == 1 and pg.evaluate("document.querySelector('#tuds').compareDocumentPosition(document.querySelector('#tuuf'))&4") > 0, "")
    pg.click("#tuded"); pg.wait_for_timeout(400)
    ok("«✏ Запрос» — текст запроса для DeepSeek (столбцы в нужном порядке), можно изменить", "УПД № | Поставщик | Материал | Количество | Ед. изм." in pg.input_value("#tudpt"), pg.input_value("#tudpt")[:200])
    pg.fill("#tudpt", pg.input_value("#tudpt") + "\nЕсли УПД несколько — каждый своими строками. " + S); pg.click("#tudps"); pg.wait_for_timeout(700)
    ok("Запрос сохранён в программе (для всех, после перезагрузки тоже)", ("каждый своими строками. " + S) in (api("GET", "/api/vs/dsprompt", None, T["admin"]).get("prompt") or ""), api("GET", "/api/vs/dsprompt", None, T["admin"]))
    pg.fill("#tudt", SAMPLE); pg.click("#tudgo"); pg.wait_for_timeout(600)
    ED = pg.evaluate("matEdRead(document.querySelector('#turm'))")
    ok("Вставил → «Разобрать»: номер УПД 18 в поле, материал в «Материалы по УПД», карточка «📋 Из таблицы DeepSeek»",
       pg.input_value("#tu") == "18-" + S and len(ED) == 1 and ED[0]["name"] == "Керамзитовый гравий в МКР (0,9м3) 10-20" and ED[0]["qty"] == 82 and ED[0]["unit"] == "шт" and "Из таблицы DeepSeek" in pg.inner_text("#turc"), (pg.input_value("#tu"), ED))
    ok("Кнопки «Прочитать УПД» нет — PDF не нужен", pg.locator("#turgo").count() == 0, "")
    pg.click("#tunok"); pg.wait_for_timeout(800)
    ok("Шаг «Поставщик и машина»: поставщик ООО \"ТЕХНОКОМ\" уже вписан", pg.input_value("#ts") == 'ООО "ТЕХНОКОМ"', pg.input_value("#ts"))
    pg.fill("#tv", "Вагон 65980138"); pg.click("#tunok"); pg.wait_for_timeout(3500)
    R = get("receipts", f"upd_number='18-{S}'")
    r = R[0] if R else {}
    ok("Приёмка создана: УПД 18, поставщик, «1 поз. по УПД», материал в приёмке (82 шт)", len(R) == 1 and r.get("supplier") == 'ООО "ТЕХНОКОМ"' and r.get("qty_doc") == "1 поз. по УПД" and (r.get("upd_items") or [{}])[0].get("qty") == 82, r)
    mv = get("fstock_moves", f"src='receipt' && ref='{r.get('id','x')}'")
    ok("Перекрёстно: приход из таблицы попал в «Фактический остаток» (+82)", len(mv) == 1 and mv[0]["delta"] == 82, mv)
    pg.evaluate("tunClose(true)"); pg.wait_for_timeout(500)
    # --- несколько УПД в одной таблице → очередь приёмок
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1200); pg.click("#rcTun"); pg.wait_for_timeout(900)
    pg.fill("#tudt", PIPES); pg.click("#tudgo"); pg.wait_for_timeout(600)
    ok("2 УПД в таблице: этот — 9573, «ещё 1 УПД в очереди: № ЦБ-498» (после этой приёмки — следующая)", pg.input_value("#tu") == "9573-" + S and "ещё 1 УПД в очереди" in pg.inner_text("#tudr") and ("ЦБ-498-" + S) in pg.inner_text("#tudr"), pg.inner_text("#tudr"))
    pg.click("#tunok"); pg.wait_for_timeout(800); pg.click("#tunok"); pg.wait_for_timeout(3500)
    for _ in range(10):
        if pg.locator("#tun").count() == 0 or "Завершить приёмку" in pg.locator("#tun h1").inner_text(): break
        if pg.locator("[data-tci]").count():
            for k in range(pg.locator("[data-tci]").count()): pg.locator("[data-tci]").nth(k).check()
        if pg.locator("#tunsk").count() and ("Фото груза" in pg.locator("#tun h1").inner_text() or "Где выгрузили" in pg.locator("#tun h1").inner_text()): pg.click("#tunsk")
        else: pg.click("#tunok")
        pg.wait_for_timeout(1500)
    pg.click("#tunok"); pg.wait_for_timeout(3500)
    ok("Завершил приёмку 9573 → сразу открылась следующая: УПД ЦБ-498, «Энергонефтегаз-комплекс», 2 материала",
       pg.locator("#tun").count() == 1 and pg.input_value("#tu") == "ЦБ-498-" + S and len(pg.evaluate("matEdRead(document.querySelector('#turm'))")) == 2 and "Из таблицы DeepSeek" in pg.inner_text("#turc"), pg.inner_text("#tun")[:300] if pg.locator("#tun").count() else "нет туннеля")
    r1 = get("receipts", f"upd_number='9573-{S}'")
    ok("Приёмка 9573 завершена (480 рул в приёмке)", r1 and r1[0]["status"] == "completed" and r1[0]["upd_items"][0]["qty"] == 480, r1[:1])
    pg.click("#tunok"); pg.wait_for_timeout(800)
    ok("Шаг «Поставщик» второй приёмки: ООО «Энергонефтегаз-комплекс»", pg.input_value("#ts") == "ООО «Энергонефтегаз-комплекс»", pg.input_value("#ts"))
    pg.click("#tunx"); pg.wait_for_timeout(600)
    ok("Вышел — очередь сброшена (третьей приёмки не будет)", pg.evaluate("RCPQ.length") == 0, pg.evaluate("RCPQ.length"))
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1200); pg.click("#rcTun"); pg.wait_for_timeout(900)
    pg.fill("#tudt", MULTI.replace("СТ-86438/1", "СТ-86438/1-" + S)); pg.click("#tudgo"); pg.wait_for_timeout(600)
    ok("Туннель: вставил 4 УПД → этот СТ-86438/1 (1200 шт), «ещё 3 УПД в очереди: № 613, № 614, № 9573»", pg.input_value("#tu") == "СТ-86438/1-" + S and "ещё 3 УПД в очереди: № 613, № 614, № 9573" in pg.inner_text("#tudr") and pg.evaluate("matEdRead(document.querySelector('#turm'))")[0]["qty"] == 1200, pg.inner_text("#tudr"))
    pg.click("#tunx"); pg.wait_for_timeout(600)
    ok("Ошибок JS нет", not errs, errs[:3])
    br.close()
n_ok = sum(1 for _, c in RES if c)
print(f"ИТОГ: {n_ok}/{len(RES)} passed", flush=True)
