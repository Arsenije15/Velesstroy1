#!/usr/bin/env python3
# VELESSTROY 1.9.18 — АОСР → Общий журнал работ (Раздел 3 по дням, Раздел 6 по актам; вставка по датам)
import json, os, urllib.request, urllib.parse, base64, uuid, time, io, datetime
os.environ["no_proxy"] = "*"
import openpyxl
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"
C = json.load(open(H + "ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
def upload(tok, uid, path):
    bd = uuid.uuid4().hex; data = open(path, "rb").read()
    body = b"".join([f"--{bd}\r\nContent-Disposition: form-data; name=\"status\"\r\n\r\ndraft\r\n".encode(), f"--{bd}\r\nContent-Disposition: form-data; name=\"uploaded_by\"\r\n\r\n{uid}\r\n".encode(),
        f"--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.pdf\"\r\nContent-Type: application/pdf\r\n\r\n".encode(), data, f"\r\n--{bd}--\r\n".encode()])
    r = urllib.request.Request(B + "/api/collections/aosr/records", data=body, method="POST", headers={"Content-Type": "multipart/form-data; boundary=" + bd, "Authorization": tok})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SK, KL = T["skk1"], T["kl"]
# ---- 1. права ----
ok("Кладовщик не загружает АОСР", upload(KL, C["ids"]["kl"], H + "aosr_sample.pdf").get("_err") in (400, 403))
ok("Кладовщик не сохраняет АОСР", api("POST", "/api/vs/aosr/save", {"number": "X", "date": "2023-01-01"}, KL).get("_err") == 403)
# ---- 2. чтение скана ----
rec = upload(SK, C["ids"]["skk1"], H + "aosr_sample.pdf"); ok("СКК загрузил АОСР (PDF-скан)", rec.get("id"), rec)
api("POST", "/api/vs/aosr/ocr", {"id": rec["id"]}, SK); st = {}; t0 = time.time()
while time.time() - t0 < 200:
    time.sleep(2); st = api("GET", "/api/vs/aosr/ocr_status/" + rec["id"], None, SK)
    if st.get("status") != "running": break
ok("Акт прочитан", st.get("status") == "done", st)
ok("Вид АОСР, № ПК-300-310-03.2-КЖ2-03 (О/З → 0/3), дата 24.01.2023", st.get("kind") == "АОСР" and st.get("number") == "ПК-300-310-03.2-КЖ2-03" and st.get("date") == "2023-01-24", st)
ok("Шифр 1151-300-310-03.2-КЖ2; работы без названия объекта", st.get("code") == "1151-300-310-03.2-КЖ2" and st.get("work_short", "").startswith("Устройство обратной засыпки") and "V=265,42 м³" in st.get("work_short", ""), st.get("work_short"))
ok("п.5: с 23.01.2023 по 24.01.2023", st.get("d_start") == "2023-01-23" and st.get("d_end") == "2023-01-24")
R = st.get("reps") or []
ok("6 подписавших в порядке журнала (последний — Нафиков), без ИНРС/приказов", len(R) == 6 and "Садовниченко Д.В." in R[0] and "Лаврик" in R[1] and "Голобородов" in R[2] and "Кузнецов" in R[3] and "Нуртдинов" in R[4] and "Нафиков" in R[5] and not any("приказ" in x or "ИНРС" in x for x in R), R)
ok("Графа 4 — Нафиков А.Ш.", "Нафиков А.Ш." in st.get("performer", ""))
# ---- 3. сохранение, дубль ----
b1 = {k: st[k] for k in ("kind", "number", "date", "work_full", "code", "work_short", "d_start", "d_end", "reps", "performer")}; b1["id"] = rec["id"]
s1 = api("POST", "/api/vs/aosr/save", b1, SK); ok("Акт сохранён", s1.get("id") == rec["id"], s1)
b2 = dict(b1); b2["id"] = ""
ok("Повтор того же № — ошибка «уже есть»", api("POST", "/api/vs/aosr/save", b2, SK).get("_err") == 400)
ok("Окончание раньше начала — ошибка", api("POST", "/api/vs/aosr/save", dict(b2, number="Z-9", d_start="2023-02-05", d_end="2023-02-01"), SK).get("_err") == 400)
s2 = api("POST", "/api/vs/aosr/save", {"kind": "АООК", "number": "300-09-КМ9-ОК7", "date": "2023-06-15", "work_full": "Комбинированная установка. Сектор 09. Монтаж опор.", "code": "1151-300-09-КМ9", "work_short": "Монтаж опор в осях 1-3/А.", "d_start": "2023-06-10", "d_end": "2023-06-12", "reps": R, "performer": R[5]}, SK)
ok("Второй акт вручную (АООК, 10–12.06.2023)", s2.get("id"), s2)
# ---- 4. запись в журнал ----
b64 = base64.b64encode(open(H + "journal_sample.xlsx", "rb").read()).decode()
ok("Журнал: кладовщику нельзя", api("POST", "/api/vs/aosr/journal", {"ids": [rec["id"]], "b64": b64}, KL).get("_err") == 403)
j = api("POST", "/api/vs/aosr/journal", {"ids": [rec["id"], s2["id"]], "b64": b64}, SK)
ok("Журнал: Раздел 6 +2, Раздел 3 +5 (2 дня + 3 дня)", j.get("r6_added") == 2 and j.get("r3_added") == 5, {k: v for k, v in j.items() if k != "b64"})
wb = openpyxl.load_workbook(io.BytesIO(base64.b64decode(j.get("b64", "") or b"")))
s3, s6 = wb["раздел 3 "], wb["раздел 6 "]
d3 = [(r, s3.cell(r, 1).value, s3.cell(r, 2).value, s3.cell(r, 3).value) for r in range(4, 200) if s3.cell(r, 2).value]
ok("Раздел 3: № п/п подряд 1…N", [x[1] for x in d3] == list(range(1, len(d3) + 1)), [x[1] for x in d3][:5])
ok("Раздел 3: 118 строк было 113 + 5", len(d3) == 118, len(d3))
ix = [i for i, x in enumerate(d3) if x[3] and "обратной засыпки" in str(x[3])]
ok("Раздел 3: 23.01 и 24.01.2023 — по датам между 07.01.2023 и 10.06.2023", len(ix) == 2 and d3[ix[0]][2] == datetime.datetime(2023, 1, 23) and d3[ix[1]][2] == datetime.datetime(2023, 1, 24) and d3[ix[0] - 1][2] <= d3[ix[0]][2] and d3[ix[1] + 1][2] >= d3[ix[1]][2], [(x[1], x[2]) for x in d3[ix[0] - 1: ix[0] + 3]] if ix else "нет")
ok("Раздел 3: графа 3 = шифр + новая строка + работы; графа 4 = Нафиков", d3[ix[0]][3].startswith("1151-300-310-03.2-КЖ2\nУстройство обратной засыпки") and "Нафиков" in str(s3.cell(d3[ix[0]][0], 4).value))
ok("Раздел 3: оформление как у строк журнала (Times New Roman, рамка, формат даты)", s3.cell(d3[ix[0]][0], 3).font.name == "Times New Roman" and s3.cell(d3[ix[0]][0], 3).border.left.style == "thin" and s3.cell(d3[ix[0]][0], 2).number_format == s3.cell(4, 2).number_format)
k3 = [x for x in d3 if x[3] and "Монтаж опор" in str(x[3])]
ok("Раздел 3: АООК 10, 11, 12.06.2023 — три строки", [x[2].day for x in k3] == [10, 11, 12], [(x[1], x[2]) for x in k3])
d6 = [(r, s6.cell(r, 1).value, str(s6.cell(r, 2).value or ""), str(s6.cell(r, 3).value or "")) for r in range(6, 200) if s6.cell(r, 2).value]
ok("Раздел 6: № п/п подряд, 32 строки", [x[1] for x in d6] == list(range(1, len(d6) + 1)) and len(d6) == 32, len(d6))
a6 = [x for x in d6 if "КЖ2-03" in x[2]]
ok("Раздел 6: «АОСР №ПК-300-310-03.2-КЖ2-03.» + п.1 с новой строки", a6 and a6[0][2].startswith("АОСР №ПК-300-310-03.2-КЖ2-03.\nКомбинированная установка"), a6[:1])
ok("Раздел 6: графа 3 — «24.01.2023г.» и 6 подписавших", a6 and a6[0][3].split("\n")[0] == "24.01.2023г." and len(a6[0][3].split("\n")) == 7)
ok("Раздел 6: акт от 24.01.2023 после акта от 14.01.2023", a6 and "14.01.2023" in d6[d6.index(a6[0]) - 1][3], d6[d6.index(a6[0]) - 1][3][:20] if a6 else "")
j2 = api("POST", "/api/vs/aosr/journal", {"ids": [rec["id"], s2["id"]], "b64": j["b64"]}, SK)
ok("Повторная запись в тот же файл — ничего не дублирует", j2.get("r6_added") == 0 and j2.get("r6_skip") == 2 and j2.get("r3_added") == 0 and j2.get("r3_skip") == 5, {k: v for k, v in j2.items() if k != "b64"})
ok("Отметка «внесён в журнал»", api("GET", "/api/collections/aosr/records/" + rec["id"], None, SK).get("journal_at"))
ok("Не .xlsx — понятная ошибка", api("POST", "/api/vs/aosr/journal", {"ids": [rec["id"]], "b64": base64.b64encode(b"x" * 500).decode()}, SK).get("_err") == 400)
# ---- 5. ссылки ----
lw = api("POST", "/api/vs/skk/links/create", {"name": "СКК АОСР", "mode": "work", "scope": "skk"}, T["admin"]); TW = api("POST", "/api/vs/pub/skk/" + lw["token"])["token"]
ok("Ссылка СКК: акты видны и журнал можно дописать", api("GET", "/api/collections/aosr/records?perPage=5", None, TW).get("totalItems", 0) >= 2 and api("POST", "/api/vs/aosr/journal", {"ids": [s2["id"]], "b64": b64}, TW).get("r3_added") == 3)
ls = api("POST", "/api/vs/skk/links/create", {"name": "Склад АОСР", "scope": "sklad", "mode": "view"}, KL); TS = api("POST", "/api/vs/pub/skk/" + ls["token"])["token"]
ok("Ссылка «Склад»: АОСР закрыты", api("GET", "/api/collections/aosr/records", None, TS).get("_err") == 403)
# ---- 6. интерфейс ----
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500); pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500)
    ok("Кладовщику вкладки «Журнал работ (АОСР)» нет", pg.locator('[data-skt="aosr"]').count() == 0 and pg.locator('[data-skt="upd"]').count() == 1)
    pg.click("#lo") if False else None
    ctx2 = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True); pg = ctx2.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "skk1"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500); pg.locator('[data-skt="aosr"]').click(); pg.wait_for_timeout(1500)
    t = pg.locator("#skkb").inner_text()
    ok("СКК: вкладка «Журнал работ (АОСР)», оба акта в списке, «ВНЕСЁН»", "ПК-300-310-03.2-КЖ2-03" in t and "300-09-КМ9-ОК7" in t and "ВНЕСЁН" in t, t[:300])
    api("POST", "/api/vs/aosr/delete", {"id": rec["id"]}, SK); pg.locator('[data-skt="aosr"]').click(); pg.wait_for_timeout(1200)
    pg.set_input_files("#aosf", H + "aosr_sample.pdf"); pg.wait_for_selector("#modal #aen", timeout=120000); pg.wait_for_timeout(500)
    ok("Загрузка в окне: прочитано и открыто окно проверки с номером и датой", pg.input_value("#aen") == "ПК-300-310-03.2-КЖ2-03" and pg.input_value("#aed") == "2023-01-24", pg.input_value("#aen"))
    pv = pg.locator("#aepv").inner_text()
    ok("Предпросмотр: Раздел 6 — 1 строка, Раздел 3 — 2 строки (23.01, 24.01)", "Раздел 6 — 1 строка" in pv and "Раздел 3 — 2 строки" in pv and "23.01.2023" in pv and "24.01.2023" in pv, pv[:300])
    pg.fill("#ae2", "2023-01-26"); pg.wait_for_timeout(200)
    ok("Изменил окончание на 26.01 → 4 строки", "Раздел 3 — 4 строки" in pg.locator("#aepv").inner_text())
    pg.fill("#ae2", "2023-01-24")
    ok("Подписавшие и графа 4 заполнены", "Нафиков" in pg.input_value('[data-rep="5"]') and "Нафиков" in pg.input_value("#aep") and "Садовниченко" in pg.input_value('[data-rep="0"]'))
    pg.click("#modal #mok"); pg.wait_for_timeout(1800)
    ok("Сохранено из окна", pg.locator("#modal").count() == 0 and "ПК-300-310-03.2-КЖ2-03" in pg.locator("#skkb").inner_text())
    pg.locator("[data-asel]").first.check(); pg.locator("[data-asel]").nth(1).check()
    with pg.expect_download() as dl: pg.click("#aosx")
    dl.value.save_as("/tmp/aos_x.xlsx"); w = openpyxl.load_workbook("/tmp/aos_x.xlsx")
    ok("⬇ Строки для журнала: листы «Раздел 3» (5 строк) и «Раздел 6» (2 строки)", w.sheetnames == ["Раздел 3", "Раздел 6"] and w["Раздел 3"].max_row == 3 + 5 and w["Раздел 6"].max_row == 3 + 2, (w.sheetnames, w["Раздел 3"].max_row))
    with pg.expect_download(timeout=60000) as dl2: pg.set_input_files("#aosj", H + "journal_sample.xlsx")
    dl2.value.save_as("/tmp/aos_j.xlsx"); w2 = openpyxl.load_workbook("/tmp/aos_j.xlsx")
    ok("📗 Дописать в мой журнал: файл «…_дополнен.xlsx», 118 строк в Разделе 3", dl2.value.suggested_filename.endswith("_дополнен.xlsx") and sum(1 for r in range(4, 200) if w2["раздел 3 "].cell(r, 2).value) == 118, dl2.value.suggested_filename)
    pg.wait_for_timeout(800)
    ok("Сообщение: «Раздел 6: добавлено 2 · Раздел 3: добавлено 5»", "Раздел 6: добавлено 2" in pg.locator("#aosp").inner_text() and "Раздел 3: добавлено 5" in pg.locator("#aosp").inner_text(), pg.locator("#aosp").inner_text())
    pg.click("#aosm"); pg.wait_for_timeout(600); pg.locator('[data-rep="4"]').click(); pg.wait_for_timeout(400)
    ok("Перекрёстно: подписавшие запомнены — подсказки в новом акте", "Нуртдинов" in (pg.locator(".sugpop").inner_text() if pg.locator(".sugpop").count() else ""))
    pg.click("#modal [data-close]"); pg.locator('[data-skt="upd"]').click(); pg.wait_for_timeout(1500)
    ok("Перекрёстно: остальные вкладки СКК работают (УПД)", "УПД" in pg.locator("#skkb").inner_text())
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
