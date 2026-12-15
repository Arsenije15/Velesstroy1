#!/usr/bin/env python3
# VELESSTROY 1.9.113 — /sverka.html: третье окошко «1С — выгрузка УПД» (сверка 1С ↔ Входной контроль и 1С ↔ ЕСО),
# по умолчанию «Не считать материалы» пусто и «только проектные» снято (Кристина: «не считаем только РБУ, остальное считаем»).
# ЕСО и ВК — те же синтетические файлы, что в ui19112 (берём оттуда), 1С — синтетическая выгрузка по образцу «для Арсения 1С».
# Ukrštanje: Excel (листы ЕСО + 1С в одной книге), поле «Не считать спецификации» действует и на 1С, файлы в чужих окошках, плитка «🚀 Быстро».
import os, json, zipfile, datetime, tempfile, urllib.request, urllib.parse, urllib.error
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui19112.py"), encoding="utf-8").read()
exec(src[src.index("import openpyxl"):src.index("from playwright.sync_api")])   # eco, vk, tmp, D — как в 1.9.112
w1 = openpyxl.Workbook(); c1s = w1.active; c1s.title = "TDSheet"
H1 = ["Дата", "Сумма", "Контрагент", "Приложение к договору", "Номер вход. документа", "Дата вход. документа", "Ответственный", "Проектная поставка", "Пройден ВК"]
for k, h in enumerate(H1): c1s.cell(1, k + 1, h)
C1 = [("А ГРУПП ООО (ОП в г.Краснодар)", "Спец. №82 от 01.09.2024", "АГАG0110-239", "01.10.2024", "Да", "Да"),   # совпадёт с ВК и ЕСО
      ("Юг-Бетон-Сервис ООО", "Спец. №23-РБУ от 01.11.2024", "14521", "03.12.2024", "Да", "Да"),               # РБУ — не считаю
      ("ЭВЕРЕСТ ООО ПКФ", "Спец. №82 от 01.05.2026", "СТ-34670/1", "29.05.2026", "Да", "Нет"),                   # в ВК есть, а в 1С «Пройден ВК = Нет»
      ("Рога и копыта ООО", "Спец. №5 от 01.06.2026", "777001", "10.06.2026", "Нет", "Да"),                      # нет в ВК (при «Да») и нет в ЕСО
      ("Северсталь ПАО", "Спец. №10 от 01.03.2025", "100064258", "19.03.2025", "Да", "Да")]                      # опечатка: в ВК 100054258
for i, (sup, sp, no, d, pr, vkk) in enumerate(C1):
    r = 2 + i; c1s.cell(r, 1, D(d)); c1s.cell(r, 2, 1000 * (i + 1)); c1s.cell(r, 3, sup); c1s.cell(r, 4, sp); c1s.cell(r, 5, no); c1s.cell(r, 6, D(d)); c1s.cell(r, 7, "Кладовщик Тест"); c1s.cell(r, 8, pr); c1s.cell(r, 9, vkk)
c1 = os.path.join(tmp, "1C_test.xlsx"); w1.save(c1)
# ---- 1.9.113: «📥 Вечерний отчёт» — «выдано» = ВСЕГО по позиции (как на листе заявки), пишется только разница ----
import time as _t
S = str(int(_t.time()))[-5:]
def api(m, p, b=None, tok=None):
    h = {"Content-Type": "application/json"}; h.update({"Authorization": tok} if tok else {})
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers=h)).read() or b"{}")
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def user(un):
    if not api("GET", "/api/collections/users/records?filter=" + urllib.parse.quote(f'username="{un}"'), None, SU).get("items"):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("c113kl"); NA, NW = "73" + S[-3:], "74" + S[-3:]
api("POST", "/api/vs/foreign/quick", {"text": f"{NA}\tЛоток 600х100 Т{S}\t33\tшт\tНЭЛТ\n{NA}\tЛоток перфорированный Т{S}\t32\tшт\tНЭЛТ", "only": True}, KL)
r1 = api("POST", "/api/vs/foreign/report", {"text": f"{NA}\t1\tЛоток\t5\tшт\n{NA}\t2\tЛоток перф\t32\tшт", "date": "2026-12-12"}, KL)
pv = api("POST", "/api/vs/foreign/report/preview", {"text": f"{NA}\t1\tЛоток\t9\tшт\n{NA}\t2\tЛоток перф\t32\tшт\n{NA}\t2\tЛоток перф\t30\tшт", "date": "2026-12-14"}, KL)
R = pv.get("rows", [])
ok("Отчёт 12.12 записан (5 и 32); отчёт 14.12 «как на листе»: поз.1 9 → было 5 → +4; поз.2 32 → ⚪ уже внесено; 30 → ⚪ «на листе меньше»",
   r1.get("wrote") == 2 and len(R) == 3 and R[0].get("st") == "ok" and R[0].get("qty") == 4 and R[0].get("base") == 5 and R[0].get("total") == 9 and R[1].get("st") == "dup" and not R[1].get("less") and R[2].get("st") == "dup" and R[2].get("less"), R)
r2 = api("POST", "/api/vs/foreign/report", {"text": f"{NA}\t1\tЛоток\t9\tшт\n{NA}\t2\tЛоток перф\t32\tшт", "date": "2026-12-14"}, KL)
FI = api("GET", "/api/collections/foreign_issues/records?perPage=50&sort=created&filter=" + urllib.parse.quote(f"number='{NA}'"), None, SU).get("items", [])
IT = api("GET", "/api/collections/request_items/records?sort=sort,created&filter=" + urllib.parse.quote(f"request='{FI[0]['request']}'"), None, SU).get("items", []) if FI else []
ok("Записано только +4: в заявке поз.1 = 9, поз.2 = 32 (не 64); в журнале «🤝 Чужие» строки 5, 32, 4", r2.get("wrote") == 1 and [x["qty_issued"] for x in IT] == [9, 32] and [x["qty"] for x in FI] == [5, 32, 4], ([x["qty_issued"] for x in IT], [x["qty"] for x in FI]))
api("POST", "/api/vs/foreign/report", {"text": f"{NW}\t1\tКабель Т{S}\t3\tм", "date": "2026-12-12"}, KL)
api("POST", "/api/vs/foreign/report", {"text": f"{NW}\t1\tКабель Т{S}\t5\tм", "date": "2026-12-14"}, KL)
api("POST", "/api/vs/foreign/quick", {"text": f"{NW}\tКабель Т{S}\t10\tм\tНЭЛТ", "only": True}, KL); api("POST", "/api/vs/foreign/pending/retry", {}, KL)
FW = api("GET", "/api/collections/foreign_issues/records?filter=" + urllib.parse.quote(f"number='{NW}'"), None, SU).get("items", [])
IW = api("GET", "/api/collections/request_items/records?filter=" + urllib.parse.quote(f"request='{FW[0]['request']}'"), None, SU).get("items", []) if FW else []
ok("Ukrštanje «⏳ Ждут заявки»: 3 (12.12) и 5 (14.12) до заявки → после заведения выдано 5, не 8", [x["qty_issued"] for x in IW] == [5] and sorted(x["qty"] for x in FW) == [2, 3], ([x["qty_issued"] for x in IW], [x["qty"] for x in FW]))
def done(pg): pg.click("#go"); pg.wait_for_function("/Готово|❌/.test(document.querySelector('#st').textContent)", timeout=120000)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(accept_downloads=True, viewport={"width": 1280, "height": 900}); ctx.add_init_script("try{localStorage.setItem('vs_sverka_exp','')}catch(e){}"); pg = ctx.new_page()   # 1.9.114: без исключения поставщиков (его проверяет ui19114)
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); sent = []
    pg.on("request", lambda r: sent.append(r.url) if r.method != "GET" else None)
    pg.goto(B + "/sverka.html"); pg.evaluate("localStorage.setItem('vs_sverka_ex','цемент, портландцемент, песок, бетон')"); pg.reload(); pg.wait_for_timeout(500)
    ok("Третье окошко «3. 1С — выгрузка УПД» на странице", pg.query_selector("#c1z") is not None and "1С" in pg.inner_text("#c1z"))
    ok("По умолчанию: «Не считать материалы» пусто (старое «цемент…» из браузера не подставляется), «только проектные» снято, «РБУ» в спецификациях",
       pg.input_value("#ex") == "" and not pg.is_checked("#pr") and pg.input_value("#exs") == "РБУ", [pg.input_value("#ex"), pg.is_checked("#pr")])
    pg.set_input_files("#ecof", c1); pg.set_input_files("#vkf", vk); pg.set_input_files("#c1f", eco)   # 1С и ЕСО перепутаны окошками
    done(pg)
    ok("Готово; файлы в чужих окошках — программа сама разложила (ЕСО → 1, 1С → 3)", "Готово" in pg.inner_text("#st") and "ECO_test" in pg.inner_text("#econ") and "1C_test" in pg.inner_text("#c1n"), [pg.inner_text("#st"), pg.inner_text("#econ"), pg.inner_text("#c1n")])
    X = pg.evaluate("""(()=>{const X=ST.R1,R=X.R;return {eco:R.eco.length,skipped:R.skipped,ok:R.ok,noVk:R.noVk.map(c=>c.no),yes:X.noVkYes.map(c=>c.no),noEco:R.noEco.map(v=>v.no).sort(),typo:R.typo.map(x=>[x.e.no,x.v.no]),
       inVkNo:X.inVkNo.map(c=>c.no),cNoE:X.cNoE.map(c=>c.no),eNoC:X.eNoC.map(e=>e.no),ecoOk:ST.R.ok}})()""")
    ok("1С: 4 УПД в сверке, 1 не считаю (спецификация 23-РБУ)", X["eco"] == 4 and X["skipped"] == 1, X)
    ok("1С ↔ ВК: совпало 2 (АГАG кириллица/латиница, «СТ-34670/1» = «СТ/34670/1»)", X["ok"] == 2, X)
    ok("1С есть — в ВК нет: 777001, и он же в списке «Пройден ВК = Да»", X["noVk"] == ["777001"] and X["yes"] == ["777001"], X)
    ok("Опечатка 1С ↔ ВК: 100064258 ↔ 100054258", X["typo"] == [["100064258", "100054258"]], X)
    ok("В 1С «Пройден ВК = Нет», а во входном контроле есть: СТ-34670/1", X["inVkNo"] == ["СТ-34670/1"], X)
    ok("ВК есть — в 1С нет: 14251, 230, ДВ-15, СМ-ЛРГ009165, 00ЦБ-ПР6309 (ЦБ-527 — РБУ, не считаю)", X["noEco"] == sorted(["14251", "230", "ДВ-15", "СМ-ЛРГ009165", "00ЦБ-ПР6309"]), X["noEco"])
    ok("1С ↔ ЕСО: только в 1С — 777001; только в ЕСО — есть 40677845 (Комус), РБУ 14521 не попал", X["cNoE"] == ["777001"] and "40677845" in X["eNoC"] and "14521" not in X["eNoC"], X)
    ok("Сверка ЕСО ↔ ВК на той же странице работает как раньше (совпало 4)", X["ecoOk"] == 4, X)
    ok("На экране оба раздела: «ЕСО ↔ Входной контроль» и «1С ↔ Входной контроль»", "ЕСО ↔ Входной контроль" in pg.inner_text("#res") and "1С ↔ Входной контроль" in pg.inner_text("#res"))
    with pg.expect_download() as dl: pg.click("#xl")
    with zipfile.ZipFile(dl.value.path()) as z:
        xs = {n: z.read(n).decode("utf8", "ignore") for n in z.namelist()}
    allx = " ".join(xs.values()); nsh = len([n for n in xs if n.startswith("xl/worksheets/")])
    ok("Excel (ukrštanje): 10 listova — 4 ЕСО + «Итог 1С», «1С есть, ВК нет», «ВК есть, 1С нет», «Опечатки 1С», «Пройден ВК=Нет, а в ВК есть», «1С ↔ ЕСО»; u boji",
       nsh == 10 and "Итог 1С" in allx and "Пройден ВК=Нет" in allx and "777001" in allx and "только в ЕСО" in allx and "fill" in xs.get("xl/styles.xml", ""), [nsh, dl.value.suggested_filename])
    ok("Ime Excel fajla: Sverka_ECO_VK_1C_…", dl.value.suggested_filename.startswith("Sverka_ECO_VK_1C_"), dl.value.suggested_filename)
    pg.fill("#exs", ""); pg.dispatch_event("#exs", "change"); pg.wait_for_timeout(500)
    T2 = pg.evaluate("ST.R1.R.typo.map(x=>x.e.no).sort()")
    ok("Ukrštanje: prazno «Не считать спецификации» — 1С 14521 se računa (опечатка ↔ 14251)", T2 == ["100064258", "14521"], T2)
    pg.goto(B + "/sverka.html"); pg.set_input_files("#vkf", vk); pg.set_input_files("#c1f", c1); done(pg)
    ok("Samo ВК + 1С (bez ЕСО): radi, nema dela «ЕСО ↔ …» ni «1С ↔ ЕСО»", "Готово" in pg.inner_text("#st") and "ЕСО ↔ Входной контроль" not in pg.inner_text("#res") and "только в ЕСО" not in pg.inner_text("#res") and pg.evaluate("ST.R===null&&ST.R1.R.ok===2"), pg.inner_text("#st"))
    with pg.expect_download() as dl: pg.click("#xl")
    with zipfile.ZipFile(dl.value.path()) as z: n2 = len([n for n in z.namelist() if n.startswith("xl/worksheets/")])
    ok("Excel samo 1С: 5 listova, ime Sverka_1C_VK_…", n2 == 5 and dl.value.suggested_filename.startswith("Sverka_1C_VK_"), [n2, dl.value.suggested_filename])
    pg.goto(B + "/sverka.html"); pg.set_input_files("#c1f", c1); done(pg)
    ok("Samo jedan fajl — jasna poruka «минимум два файла»", "два файла" in pg.inner_text("#st"), pg.inner_text("#st"))
    pg.goto(B + "/sverka.html"); pg.set_input_files("#ecof", eco); pg.set_input_files("#c1f", c1); done(pg)
    ok("ЕСО + 1С bez ВК — poruka «Не нашёл входной контроль (… «№ М-15»)»", "М-15" in pg.inner_text("#st"), pg.inner_text("#st"))
    ok("Файлы никуда не отправлялись (ни одного POST/PUT)", not sent, sent)
    ok("Bez JS grešaka", not errs, errs)
    SU = json.loads(urllib.request.urlopen(urllib.request.Request(B + "/api/collections/_superusers/auth-with-password", data=json.dumps({"identity": "root@t.local", "password": "Passw0rd1234"}).encode(), headers={"Content-Type": "application/json"})).read())["token"]
    def apij(m, p, b=None, tok=None):
        h = {"Content-Type": "application/json"}; h.update({"Authorization": tok} if tok else {})
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers=h)).read() or b"{}")
        except urllib.error.HTTPError as e: return {"_err": e.code}
    if not apij("GET", "/api/collections/users/records?filter=" + urllib.parse.quote('username="c113kl"'), None, SU).get("items"):
        apij("POST", "/api/collections/users/records", {"username": "c113kl", "email": "c113kl@m.local", "name": "C113", "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    pg.goto(B + "/"); pg.fill("#li", "c113kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/foreign"); pg.wait_for_timeout(3000); pg.fill("#ert", f"{NA}\t1\tЛоток\t12\tшт"); pg.wait_for_timeout(1800); t = pg.inner_text("#erp")
    ok("Экран: в просмотре «было 9 → +3» и подсказка «Выдано — всего по позиции»", "было 9" in t and "+3" in t and "всего по позиции" in pg.inner_text("#ercard"), t[:300])
    pg.goto(B + "/"); pg.wait_for_timeout(2500)
    ok("Ukrštanje 🚀 Быстро: плитка «Сверка УПД: ЕСО / 1С ↔ ВК»", pg.evaluate("!!(QK_ACT.sverka&&QK_ACT.sverka[4]()&&/1С/.test(QK_ACT.sverka[1]))"))
    br.close()
print(f"\nИТОГ 1.9.113: {sum(1 for _, c in RES if c)} из {len(RES)}")
