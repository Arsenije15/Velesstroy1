#!/usr/bin/env python3
# VELESSTROY 1.9.13 — УПД с текстом в PDF, УПД в акте, массовое устранение, журнал, подписи, подсказки, уведомление
import json, os, sys, urllib.request, urllib.parse, importlib.util
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]
UPD = "/mnt/user-data/uploads/7e5402b4-____________________016-30316____09.11.26.pdf"
SPEC = "/mnt/user-data/uploads/084ed8cd-415325.____2912____09.11.2026_..________1.7.___-1-1.xlsx"
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
# ---- распознавание (скрипт напрямую) ----
sp = importlib.util.spec_from_file_location("o", "/home/claude/arsenije15/velesstroy1/pb_hooks/ocr_upd.py"); m = importlib.util.module_from_spec(sp); sys.argv = ["x"]; sp.loader.exec_module(m)
fx = [("Кабenb КВВГЭнкА)- LS 5х1.5 (м)", "Кабель КВВГЭнг(А)-LS 5х1.5 (м)"), ("Кабель TOKOM ELECTRIC nnHr(A)-HF 3x1.5", "Кабель TOKOM ELECTRIC ППнг(А)-HF 3х1.5"), ("ППГнГА)-НЕ 3х6", "ППГнг(А)-HF 3х6"), ("Фланец 159х4,5 ст.20", "Фланец 159х4,5 ст.20")]
got = [m.fix_name(a) for a, _ in fx]
ok("Скан: марки кабеля исправляются (Кабenb, nnHr(A), нкА), -НЕ), остальное не трогается", got == [b for _, b in fx], got)
ok("Поставщик «Общество с ограниченной ответственностью Электротехнологии» → ООО", m.clean_org('"Общество с ограниченной ответственностью "Электротехнологии""') == 'ООО "Электротехнологии"')
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    errs = []
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "skk1"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500)
    # ---- новый акт: УПД рядом со спецификацией ----
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1200); pg.locator('[data-skt="acts"]').click(); pg.wait_for_timeout(1000); pg.click("#actnew"); pg.wait_for_timeout(2000)
    ok("Редактор акта: кнопка «📄 УПД (PDF / фото)» рядом со «Спецификация (Excel)»", pg.locator("#aeupf").count() == 1 and pg.locator("label:has(#aeupf) + label:has(#aespec)").count() == 1)
    pg.set_input_files("#aeupf", UPD)
    for _ in range(60):
        pg.wait_for_timeout(1000)
        if "016/30316" in pg.locator("#aeform").inner_text(): break
    t = pg.locator("#aeform").inner_text()
    ok("УПД 016/30316 (текстовый PDF) прочитан и добавлен в акт", "016/30316" in t, t[:300])
    ok("Поставщик из УПД — ООО «Электротехнологии»", "Электротехнологии" in pg.locator("#aes").input_value(), pg.locator("#aes").input_value())
    ups = api("GET", "/api/collections/upd_docs/records?filter=" + urllib.parse.quote('number="016/30316"'), None, T["admin"])["items"]
    its = ups[0]["items"] if ups else []
    names = [x["name"] for x in its]
    ok("УПД: ровно 5 позиций, без «Руководитель…/(сдачи)» в конце", len(its) == 5, names)
    ok("УПД: наименования точно как в PDF (КВВГЭнг(А)-LS 4х2.5 …)", names[1] == "Кабель КВВГЭнг(А)-LS 4х2.5 (м) ЭЛЕКТРОКАБЕЛЬ НН 00-00006632" and all(n.startswith("Кабель КВВГЭнг(А)-LS") for n in names), names)
    ok("УПД: количества 100/100/100/100/300 м", [x["qty"] for x in its] == [100, 100, 100, 100, 300] and all(x["unit"] == "м" for x in its), [(x["qty"], x["unit"]) for x in its])
    ok("УПД: проверка суммы — сошлась с «Всего к оплате» 150 649,00", ups and (ups[0].get("ocr") or {}).get("check", {}).get("sum_ok"), (ups[0].get("ocr") or {}).get("check") if ups else "")
    # спецификация к этому УПД → шифр в позициях акта
    pg.set_input_files("#aespec", SPEC); pg.wait_for_timeout(3000)
    pg.click("#aeaddi"); pg.wait_for_timeout(800)
    if pg.locator("#modal").count():
        b = pg.locator("#modal button", has_text="Выбрать все")
        if b.count(): b.first.click()
        else:
            for c in pg.locator("#modal input[type=checkbox]").all(): c.check()
        pg.locator("#modal #mok").click(); pg.wait_for_timeout(800)
    codes = [c.input_value() for c in pg.locator('[data-ar] [data-k="code"]').all()]
    ok("Перекрёстно: спецификация 2912 → шифр «ВС.24.П0-Э1.2-РД-ЭЦ-РЗА» во всех 5 строках", len(codes) == 5 and all(c == "ВС.24.П0-Э1.2-РД-ЭЦ-РЗА" for c in codes), codes)
    pg.fill("#aen", "П-1913"); dlg = []
    pg.once("dialog", lambda d: (dlg.append(d.message), d.accept()))
    pg.click("#aesave"); pg.wait_for_timeout(3000)
    ok("Новый поставщик из УПД: предложено добавить в справочник", dlg and "нет в справочнике" in dlg[0], dlg)
    aid = pg.url.split("#/skkact/")[-1] if "#/skkact/" in pg.url else ""
    ok("Акт П-1913 сохранён", aid, (pg.url, pg.locator("#toast").inner_text()))
    if not aid: br.close(); print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed"); sys.exit(0)
    # ---- подписи в одну линию ----
    pg.click("#actpr"); pg.wait_for_timeout(800)
    tops = pg.evaluate("[...document.querySelectorAll('#prt .ap-s')].map(r=>[...r.querySelectorAll('i')].map(i=>Math.round(i.getBoundingClientRect().top)))")
    ok("Печать: линии «должность, Ф.И.О.», «подпись», «дата» на одном уровне в каждой строке", tops and all(max(r) - min(r) <= 1 for r in tops), tops)
    pg.click("#pfX"); pg.wait_for_timeout(300)
    # ---- выбрать все и устранить одной записью ----
    pg.check("#fxall"); pg.wait_for_timeout(200)
    ok("«Выбрать все»: отмечены 5, кнопка «Устранить выбранные (5)»", "(5)" in pg.locator("#fxsel").inner_text())
    pg.click("#fxsel"); pg.wait_for_timeout(500)
    note = "Предоставлены паспорта качества и сертификаты соответствия на кабельную продукцию по всем позициям УПД"
    pg.fill("#fxn", note); pg.click("#modal #mok"); pg.wait_for_timeout(2000)
    a = api("GET", "/api/collections/skk_acts/records/" + aid, None, T["admin"])
    ok("Массовое устранение: все 5 строк устранены одной записью, акт закрыт", a["status"] == "closed" and all(r.get("fixed") and r.get("fix_note") == note for r in a["rows"]), [(r.get("fixed"), r.get("fix_note")) for r in a["rows"]])
    t = pg.locator("#main").inner_text()
    ok("Закрытый акт: «в работе N дн.»", "в работе" in t and "дн." in t, t[:400])
    # ---- журнал Excel ----
    with pg.expect_download() as dl: pg.click("#actjx")
    dl.value.save_as("/home/claude/pbtest/shots/journal.xlsx")
    import openpyxl
    ws = openpyxl.load_workbook("/home/claude/pbtest/shots/journal.xlsx").active
    hd = [c.value for c in ws[1]]
    # 1.9.19: заголовки — как в «Журнале Актов несоответствия» СКК (A…S)
    want = ["№ акта", "Дата выдачи Акта", "Наименование поставщика", "№ ТОРГ-12", "Шифр проекта", "Наименование ТМЦ", "Единицы измерения", "Количество", "Причина составления акта", "Код акта", "Сотрудник ОСК", "Статус документа"]
    ok("Excel для журнала: колонки как в журнале СКК (№ акта … Код акта, Сотрудник ОСК, Статус документа … Примечания к акту … на складе)", all(str(hd[k] or "").startswith(w) for k, w in enumerate(want)) and str(hd[15]).startswith("Примечания к акту") and str(hd[17]).startswith("на складе"), hd)
    ok("Excel для журнала: 5 строк, № акта объединён, ед. «м», кол-во числом 100, «Устранено»", ws.max_row == 6 and ws["A2"].value == "П-1913" and "A2:A6" in [str(r) for r in ws.merged_cells.ranges] and ws["G2"].value == "м" and ws["H2"].value == 100 and ws["L2"].value == "Устранено", (ws.max_row, ws["A2"].value, [str(r) for r in ws.merged_cells.ranges], ws["G2"].value, ws["H2"].value, ws["L2"].value))
    # перекрёстно: файл читается разбором «Журнала актов» (тот же разбор, что при загрузке журнала)
    import base64
    b64 = base64.b64encode(open("/home/claude/pbtest/shots/journal.xlsx", "rb").read()).decode()
    pa = pg.evaluate("""async b=>{const u=Uint8Array.from(atob(b),c=>c.charCodeAt(0));const f=new File([u],"j.xlsx");const x=await readXlsx(f);const r=parseActs(await x.rows(x.sheets[0]));return r.map(z=>[z.act_no,z.material.slice(0,14),z.qty,z.unit,z.doc_status,z.author])}""", b64)
    ok("Перекрёстно: файл читается как «Журнал актов» (5 строк акта П-1913, составивший, статус)", len(pa) == 5 and all(z[0] == "П-1913" and z[4] == "Устранено" for z in pa), pa)
    # перекрёстно: этот файл читается разбором «Журнала актов» (тот же, что импорт журнала)
    # ---- подсказка «как устранено» видна целиком ----
    a2 = api("POST", "/api/vs/skk/act/save", {"number": "П-1914", "date": "2026-11-13", "supplier": a["supplier"], "upds": [], "upd_line": "УПД 1", "rows": [{"material": "Кабель", "issue": "Нет паспорта"}]}, T["skk1"])
    pg.goto(B + "/#/skkact/" + a2["id"]); pg.wait_for_timeout(1500)
    pg.locator("[data-fix]").first.click(); pg.wait_for_timeout(500)
    pg.locator("#fxn").focus(); pg.wait_for_timeout(400)
    sp_ = pg.locator(".sugpop .sgi").all_inner_texts() if pg.locator(".sugpop").count() else []
    ok("Подсказка «как устранено»: длинный текст виден целиком (не обрезан)", note in sp_, sp_)
    if pg.locator(".sugpop .sgi").count():
        pg.locator(".sugpop .sgi").first.click(); pg.wait_for_timeout(200)
    ok("Подсказка: выбор подставляет текст", pg.locator("#fxn").input_value() == note)
    pg.locator("#modal [data-close]").first.click(); pg.wait_for_timeout(300)
    # ---- уведомление о закрытии акта ----
    p2 = br.new_context(viewport={"width": 1280, "height": 900}).new_page(); p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(B + "/"); p2.fill("#li", "admin"); p2.fill("#lp", "Passw0rd1234"); p2.click("#lb"); p2.wait_for_timeout(2500)
    a3 = api("POST", "/api/vs/skk/act/save", {"number": "П-1915", "date": "2026-11-13", "supplier": a["supplier"], "upds": [], "upd_line": "УПД 2", "rows": [{"material": "Труба", "issue": "Нет маркировки"}]}, T["skk1"])
    found = False
    for _ in range(10):
        p2.wait_for_timeout(500)
        if "Новый акт СКК № П-1915" in p2.locator("body").inner_text(): found = True; break
    ok("Уведомление всем: у другого пользователя всплыло «Новый акт СКК № П-1915 … замечаний: 1»", found)
    uid = api("GET", "/api/collections/skk_acts/records/" + a2["id"], None, T["admin"])["rows"][0]["uid"]
    api("POST", "/api/vs/skk/act/fix", {"act": a2["id"], "uid": uid, "fixed": True, "note": "ok"}, T["skk1"])
    found = False
    for _ in range(10):
        p2.wait_for_timeout(500)
        if "П-1914 закрыт" in p2.locator("body").inner_text(): found = True; break
    ok("Уведомление: у другого пользователя всплыло «Акт СКК № П-1914 закрыт … в работе N дн.»", found)
    ok("Без ошибок JS", not errs, errs)
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
