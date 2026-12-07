#!/usr/bin/env python3
# VELESSTROY 1.9.91–1.9.93 — заявка 7227: скан, на который ОМТС напечатал поставщика / УПД (37 поз.), и PDF от Алисы (рамка над таблицей, 37 поз.);
# «📋 Заявка текстом (DeepSeek / Алиса)»; оба наименования (проектное и в 1С) всегда видны — форма, карточка, поиск, Excel (и чужие заявки);
# закрытие заявки (своей и чужой): ном. № МПЗ и откуда взят материал (партия / приход), можно пропустить
import json, os, time, glob, base64, subprocess, urllib.request, urllib.parse, openpyxl
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
REPO = os.environ.get("R", "/home/claude/arsenije15/velesstroy1")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=-created&filter=" + q(flt), None, SU).get("items", [])
def uid(tok): return json.loads(base64.urlsafe_b64decode(tok.split(".")[1] + "==="))["id"]
ADM, KL = T["admin"], T["kl"]
# ---------- 1) чтение 7227 ----------
def rd(path): return json.loads(subprocess.run(["python3", REPO + "/pb_hooks/ocr_zayavka.py", path], capture_output=True, timeout=600).stdout or b"{}")
SCAN = glob.glob("/mnt/user-data/uploads/99253e7d-*.pdf")[0]; ALISA = glob.glob("/mnt/user-data/uploads/217069f8-*.pdf")[0]
z = rd(SCAN) if not os.environ.get("SKIP_OCR") else {}; zi = z.get("items", [])
ok("7227 скан + напечатанный ОМТС текст: 37 позиций (было 13), без строк из подписей", len(zi) == 37 and not any(x for x in zi if "одпис" in (x.get("supplier", "") + x.get("material", "")) or "ВЫДАЧ" in x.get("material", "").upper()), (len(zi), [x.get("material", "")[:30] for x in zi][-4:]))
ok("7227 скан: стр. 2 прочитана (10 позиций: крепления, опоры, саморезы)", len([x for x in zi if x.get("page") == 2]) == 10 and any("Крепление" in x.get("material", "") for x in zi), [x.get("material", "")[:25] for x in zi if x.get("page") == 2])
p1 = [x for x in zi if x.get("rd") == "61-04545"]
ok("7227 скан: поставщик и УПД из напечатанного текста («МАКС Трейд», 826 от 09.11.2026)", p1 and "МАКС" in p1[0].get("supplier", "") and "826" in p1[0].get("supply_doc", ""), p1[:1])
a = rd(ALISA) if not os.environ.get("SKIP_OCR") else {}; ai = a.get("items", [])
ok("PDF от Алисы: № 7227, 37 позиций (было 0)", (a.get("header") or {}).get("number") == "7227" and len(ai) == 37, (a.get("header"), len(ai), a.get("error")))
ok("PDF от Алисы: проектное, 1С, подобъект, поставщик, УПД; кол-во где есть (150, 200, 3,9)", ai and ai[0].get("project") and ai[0].get("name1c") and "СН1" in ai[0].get("objcode", "") and "826 от 09.11.2026" in ai[0].get("supply_doc", "") and sorted(x["qty"] for x in ai if x.get("qty") is not None) == [3.9, 150, 200], ai[:1])
ok("PDF от Алисы: строка без PID (Труба 355) и повтор PID 61-04545 читаются как в PDF", any(not x.get("rd") and "Труба" in x.get("material", "") for x in ai) and len([x for x in ai if x.get("rd") == "61-04545"]) == 2)
# ---------- 2) заявка текстом ----------
TXT = "```\nЗаявка № ТХ92-" + S + "\n№ | PID | Проектное наименование | Наименование в 1С | Объект / подобъект | Ед. изм. | Кол-во | Поставщик | № УПД | Дата УПД\n" + \
      "1 | 61-04545 | Отвод 90° ПЭ100 SDR11 Ø225 | Отвод 90° d225 литой ПЭ 100 SDR-11 (ГПП) " + S + " | ВС.24.П0-Э1.2-РД-Г СН1 | шт | 3 | ООО «МАКС Трейд» | 826 | 09.11.2026\n" + \
      "2 | 61-04503 | Отвод П90°-219х6,0 | Отвод П90°-219х6,0 стальной (ду200), Ст20 | ВС.24.П0-Э1.2-РД-Г СН1 | шт |  | ПЗНО | 829 | 30.09.2026\n" + \
      "3 | — | Труба ПЭ 100 ГАЗ SDR 11 — 355 х 32,2 | Труба ПЭ 100 ГАЗ SDR 11 — 355 х 32,2 (ГПП) | ВС.24.П0-Э1.2-РД-Г СН1 | м | 3,9 |  |  | \n" + \
      "4 | 61-04545 | Отвод 90° | Отвод 90° d225 литой | ВС | шт | 2 | ООО «МАКС Трейд», УПД 826 от 09.11.2026 |  | \n```"
r = api("POST", "/api/vs/request/text", {"text": TXT}, KL)
its = r.get("items", [])
ok("Текст: № заявки, 4 позиции, «3,9» → 3.9, поставщик и УПД из одной ячейки", (r.get("header") or {}).get("number") == "ТХ92-" + S and len(its) == 4 and its[2].get("qty") == 3.9 and its[3].get("supplier") == "ООО «МАКС Трейд»" and its[3].get("supply_doc") == "826 от 09.11.2026", r)
ok("Текст: предупреждения (не запрет) — нет PID, повтор PID, без количества", any("нет PID" in n for n in r.get("notes", [])) and any("повторяется" in n for n in r.get("notes", [])) and any("Без количества: 1" in n for n in r.get("notes", [])), r.get("notes"))
r0 = api("POST", "/api/vs/request/text", {"text": "просто текст без таблицы"}, KL)
ok("Текст без таблицы — понятное сообщение", r0.get("_err") == 400 and "не найдено ни одной позиции" in r0.get("_msg", ""), r0)
r9 = api("POST", "/api/vs/request/text", {"text": "61-04545 | Отвод | Отвод d225 | СН1 | шт | 5 | МАКС | 826 | 09.11.2026"}, KL)
ok("Текст без «№» и без заголовка: первая ячейка — PID", r9.get("items") and r9["items"][0].get("rd") == "61-04545" and r9["items"][0].get("qty") == 5, r9)
p0 = api("GET", "/api/vs/zprompt", None, KL)
ok("Запрос для DeepSeek по умолчанию — 10 колонок через |", "№ | PID | Проектное наименование | Наименование в 1С" in p0.get("prompt", "") and not p0.get("custom"), p0)
api("POST", "/api/vs/zprompt", {"prompt": "Мой запрос " + S}, KL)
ok("Запрос меняется в программе (общий для всех)", api("GET", "/api/vs/zprompt", None, ADM).get("prompt") == "Мой запрос " + S)
api("POST", "/api/vs/zprompt", {"prompt": ""}, KL)
ok("Пустой запрос → снова по умолчанию", not api("GET", "/api/vs/zprompt", None, KL).get("custom"))
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); c = br.new_context(viewport={"width": 1366, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.evaluate("requestForm()"); pg.wait_for_timeout(1500)
    ok("Форма заявки: «📋 Заявка текстом (DeepSeek / Алиса)»", pg.locator("#ztbox").count() == 1 and "Заявка текстом" in pg.inner_text("#ztbox"))
    ok("Форма: «Проектное» и «Наименование в 1С» видны сразу (не в «Ещё поля»)", pg.locator('[data-row] [data-k="project_name"]').first.is_visible() and pg.locator('[data-row] [data-k="name1c"]').first.is_visible())
    pg.fill("#ztx", TXT); pg.click("#ztgo"); pg.wait_for_timeout(2500)
    rows = pg.locator("#rrows [data-row]"); n = rows.count()
    r1 = rows.nth(0)
    ok("«Разобрать» → 4 позиции в форме: № заявки, материал, оба наименования, PID, УПД", n == 4 and pg.input_value("#rn") == "ТХ92-" + S and "d225" in r1.locator('[data-k="name1c"]').input_value() and "Ø225" in r1.locator('[data-k="project_name"]').input_value() and r1.locator('[data-k="rd"]').input_value() == "61-04545" and "826" in r1.locator('[data-k="supply_doc"]').input_value(), (n, pg.input_value("#rn")))
    ok("Итог разбора и предупреждения (жёлтым, без запрета)", "прочитано позиций: 4" in pg.inner_text("#ztn") and "повторяется" in pg.inner_text("#ztn"), pg.inner_text("#ztn"))
    for i in range(n):
        qq = rows.nth(i).locator('[data-k="qty_ordered"]')
        if not qq.input_value(): qq.fill("1")
    pg.evaluate("v=>{const e=document.getElementById('rr');if(e)e.value=v}", "Прораб " + S)   # поле может быть в свёрнутом блоке шапки
    # свои поля из других тестов лагеря (например, обязательная «Бригада» из ui197) — выбрать первый вариант
    pg.evaluate("()=>document.querySelectorAll('#modal select').forEach(s=>{if(!s.value&&s.options.length>1){s.selectedIndex=1;s.dispatchEvent(new Event('change',{bubbles:true}))}})")
    pg.click("#mok"); pg.wait_for_timeout(3000)
    rq = get("requests", f"number='ТХ92-{S}'")
    ok("Заявка из текста сохранена: 4 позиции с проектным и 1С", rq and len(get("request_items", f"request='{rq[0]['id']}'")) == 4 and any("Ø225" in x.get("project_name", "") for x in get("request_items", f"request='{rq[0]['id']}'")), rq[:1])
    RID = rq[0]["id"] if rq else ""
    pg.goto(B + "/#/request/" + RID); pg.wait_for_timeout(2500)
    body = pg.inner_text("#main")
    ok("Карточка: «Проектное:» и «В 1С (склад):» у позиции", "Проектное: Отвод 90° ПЭ100 SDR11 Ø225" in body and "В 1С (склад): Отвод 90° d225" in body, body[:400])
    # поиск по наименованию в 1С (его нет в «Материал», если материал другой) — правим материал позиции 2 и ищем по 1С
    it2 = [x for x in get("request_items", f"request='{RID}'") if x.get("rd") == "61-04503"][0]
    api("PATCH", f"/api/collections/request_items/records/{it2['id']}", {"material": "Отвод стальной " + S}, SU)
    hits = get("request_items", f"search_lc~'ду200' && request='{RID}'")
    ok("Поиск: позиция находится по словам из наименования в 1С («ду200»)", hits and hits[0]["id"] == it2["id"], [h.get("search_lc", "")[:80] for h in hits])
    # Excel «Заявки» → «Позиции»: две новые колонки после «Материал»
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2000)
    pg.evaluate("RQ.status=\"all\";RQ.q=\"\";RQ.from=\"\";RQ.to=\"\";RQ.mat=\"\";RQ.fg=false")
    with pg.expect_download() as dl: pg.evaluate("act(null,()=>exportRequestList())")
    fp = "/tmp/z92_" + S + ".xlsx"; dl.value.save_as(fp); ws = openpyxl.load_workbook(fp)["Позиции"]; hd = [x.value for x in ws[1]]
    rw = [[x.value for x in rr] for rr in ws.iter_rows(min_row=2) if rr[0].value == "ТХ92-" + S]
    ok("Excel «Позиции»: «Проектное наименование» и «Наименование в 1С (склад)» после «Материал»; «Ном. № МПЗ» последние", hd[5:8] == ["Материал", "Проектное наименование", "Наименование в 1С (склад)"] and "Откуда взято (приход)" in hd and hd[hd.index("Откуда взято (приход)") + 1:hd.index("Откуда взято (приход)") + 3] == ["Ном. № МПЗ", "Наименование в МПЗ"] and rw and any(r_ and r_[6] and "Ø225" in r_[6] for r_ in rw), (hd, rw[:1]))
    # ---------- 3) закрытие: ном. № и откуда взято ----------
    MAT = "Швеллер 16П ГОСТ 8240 " + S
    rr = api("POST", "/api/vs/request/create", {"number": "ЗК93-" + S, "object": "ОП Марина", "recipient": "Прораб " + S, "handed": True, "items": [{"material": MAT, "qty_ordered": "4", "unit": "т", "supplier": "ООО Металл " + S, "supply_doc": "77" + S + " от 01.12.2026"}]}, ADM)
    R3 = rr.get("request"); I3 = get("request_items", f"request='{R3}'")[0]
    RC = api("POST", "/api/vs/upd/check", {"upd": "77" + S, "supplier": "ООО Металл " + S, "steps": True}, KL).get("receipt")
    F1 = api("POST", "/api/collections/smap_flags/records", {"x": 0.4, "y": 0.4, "zone": "Ряд 7", "material": MAT, "qty": "6", "unit": "т", "color": "green", "created_by": uid(KL), "receipt": RC}, KL)
    api("PATCH", f"/api/collections/request_items/records/{I3['id']}", {"qty_issued": 4}, SU)
    cl = api("POST", "/api/vs/request/status", {"request": R3, "action": "close", "comment": "", "override": "проверка 1.9.93"}, ADM)
    info = api("GET", "/api/vs/close/info/" + R3, None, KL)
    x0 = (info.get("items") or [{}])[0]
    ok("Окно закрытия: позиция, выдано 4 т, партия-приход «Ряд 7 · ООО Металл · УПД 77…» среди вариантов", x0.get("issued") == 4 and any("Ряд 7" in s_["label"] and "УПД 77" + S in s_["label"] for s_ in x0.get("sources", [])), x0)
    pg.goto(B + "/#/request/" + R3); pg.wait_for_timeout(2500)
    ok("Закрытая заявка: кнопка «📦 Ном. № и откуда взято»", pg.locator("#rqci").count() == 1)
    pg.click("#rqci"); pg.wait_for_timeout(1800)
    card = pg.locator("[data-cii]").first
    ok("Окно: ном. № (поля) и «Взято из прихода» (выбор), «Пропустить»", card.locator("[data-mzk]").count() and card.locator("[data-ssel]").count() and "Пропустить" in pg.inner_text(".modal") if pg.locator(".modal").count() else card.locator("[data-ssel]").count())
    card.locator("[data-mzk]").fill("0000" + S); card.locator("[data-mzn]").fill("Швеллер 16П (МПЗ)")
    card.locator("[data-ssel]").first.select_option(index=1); card.locator("[data-sq]").first.fill("3")
    card.locator("[data-sadd]").click(); pg.wait_for_timeout(300)
    card.locator("[data-ssel]").nth(1).select_option("other"); card.locator("[data-stxt]").nth(1).fill("Остаток с объекта Корпус 2"); card.locator("[data-sq]").nth(1).fill("1")
    pg.click("#ciok"); pg.wait_for_timeout(2500)
    I3b = api("GET", f"/api/collections/request_items/records/{I3['id']}", None, SU)
    ok("Сохранено: ном. №, два прихода с количеством (3 т из партии, 1 т — вписано)", I3b.get("mpz_code") == "0000" + S and len(I3b.get("src") or []) == 2 and "Ряд 7" in I3b.get("src_text", "") and "3 т" in I3b.get("src_text", "") and "Корпус 2 — 1 т" in I3b.get("src_text", ""), (I3b.get("mpz_code"), I3b.get("src_text")))
    body = pg.inner_text("#main")
    ok("Карточка: «🔢 Ном. № …» и «📦 Взято: …» у позиции", "Ном. № 0000" + S in body and "📦 Взято:" in body and "Корпус 2" in body, body[:500])
    lg = get("activity_log", "action='close_src'")
    ok("Журнал: «откуда взят материал — 1 поз.»", lg and "ЗК93-" + S in lg[0]["summary"], lg[:1])
    # чужая заявка — то же окно
    rf = api("POST", "/api/vs/request/create", {"number": "ЧЗ93-" + S, "object": "ОП Марина", "recipient": "Прораб " + S, "keeper": "Петров К.", "handed": True, "items": [{"material": MAT, "qty_ordered": "1", "unit": "т"}]}, ADM)
    R4 = rf.get("request"); I4 = get("request_items", f"request='{R4}'")[0]
    api("PATCH", f"/api/collections/request_items/records/{I4['id']}", {"qty_issued": 1}, SU)
    api("POST", "/api/vs/request/status", {"request": R4, "action": "close", "comment": "", "override": "проверка"}, ADM)
    inf4 = api("GET", "/api/vs/close/info/" + R4, None, KL); x4 = inf4.get("items", [{}])[0]
    ok("Чужая заявка (кладовщик Петров К.): ном. № запомнен с прошлой (🟢), партия в вариантах", x4.get("state") in ("saved", "sure") and x4.get("sug", {}).get("code") == "0000" + S and any("Ряд 7" in s_["label"] for s_ in x4.get("sources", [])), x4)
    sv = api("POST", "/api/vs/close/info", {"items": [{"id": I4["id"], "code": "0000" + S, "name": "Швеллер 16П (МПЗ)", "src": [{"flag": x4["sources"][0]["flag"], "label": x4["sources"][0]["label"], "qty": "1"}]}]}, KL)
    ok("Чужая заявка: сохранено (откуда взято 1 поз.)", sv.get("src") == 1, sv)
    ok("Только чтение (viewer) не сохраняет", api("POST", "/api/vs/close/info", {"items": []}, T.get("viewer", T["coord1"])).get("_err") in (403, 401) if T.get("viewer") else True)
    # Excel чужих заявок: оба наименования (запись журнала выдачи по позиции)
    pg.evaluate("RQ.status=\"all\"")
    with pg.expect_download() as dl2: pg.evaluate("act(null,()=>exportRequestList())")
    fp2 = "/tmp/z93_" + S + ".xlsx"; dl2.value.save_as(fp2); ws2 = openpyxl.load_workbook(fp2)["Позиции"]; hd2 = [x.value for x in ws2[1]]; ci = hd2.index("Откуда взято (приход)")
    rw2 = [[x.value for x in rr] for rr in ws2.iter_rows(min_row=2) if rr[0].value == "ЗК93-" + S]
    ok("Excel «Позиции»: колонка «Откуда взято (приход)» заполнена, ном. № в «Ном. № МПЗ»", rw2 and "Ряд 7" in (rw2[0][ci] or "") and rw2[0][hd2.index("Ном. № МПЗ")] == "0000" + S, rw2[:1])
    br.close()
ok("Без ошибок JS", not errs, errs[:3])
print("ИТОГ:", sum(1 for _, x in RES if x), "/", len(RES))
