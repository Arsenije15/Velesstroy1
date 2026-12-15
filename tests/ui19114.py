#!/usr/bin/env python3
# VELESSTROY 1.9.114 — «📥 УПД за день»: текст от Claude (#УПД ЗА ДЕНЬ …) → 📎 PDF A, B → «✅ Принять» / «Принять всё»:
# каждый УПД — своя приёмка: материалы, «Место: …», «Принял: …», его страницы PDF (вырезаны на сервере), чек-лист и завершение.
# Короткая приёмка вручную (УПД, поставщик, принял, место, материалы, фото). Повтор — «✅ принят», без дублей.
# /sverka.html: «Не считать поставщиков» (Новоросцемент, НЦ ОАО), «✕ убрать» файл, ответственные из ЖВК в «Опечатки».
# Ukrštanje: карточка приёмки (материалы, заметка, файл), журнал действий, 🚀 Быстро (плитка), Excel сверки, «Приёмка» → кнопка.
import os, json, zipfile, tempfile, subprocess, datetime, urllib.request, urllib.parse, urllib.error, time
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def apij(m, p, b=None, tok=None):
    h = {"Content-Type": "application/json"}; h.update({"Authorization": tok} if tok else {})
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers=h)).read() or b"{}")
    except urllib.error.HTTPError as e: return {"_err": e.code, "_msg": e.read().decode()[:300]}
SU = apij("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
U = "ud" + S
apij("POST", "/api/collections/users/records", {"username": U, "email": U + "@m.local", "name": "Кладовщик " + S, "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
if not apij("GET", "/api/collections/checklist_templates/records?perPage=1&filter=" + urllib.parse.quote('active=true'), None, SU).get("items"):
    apij("POST", "/api/collections/checklist_templates/records", {"title": "Груз осмотрен", "required": True, "active": True, "sort": 1}, SU)
tmp = tempfile.mkdtemp()
from PIL import Image, ImageDraw
def mkpdf(path, n, tag):
    ims = []
    for i in range(n):
        im = Image.new("RGB", (600, 800 + 10 * i + (0 if tag == "A" else 300)), "white"); ImageDraw.Draw(im).text((40, 40), f"{tag} page {i + 1}", fill="black"); ims.append(im)
    ims[0].save(path, save_all=True, append_images=ims[1:])
pa, pb = os.path.join(tmp, "PDF_A_test.pdf"), os.path.join(tmp, "PDF_B_test.pdf"); mkpdf(pa, 5, "A"); mkpdf(pb, 3, "B")
N = lambda k: f"Т{S}-{k}"
TXT = "\n".join(["#УПД ЗА ДЕНЬ 15.12.2026", "УПД №\tДата УПД\tПоставщик\tМатериал\tКол-во\tЕд.\tПринял\tМесто\tФайл\tЗаметка",
    f"{N(1)}\t09.12.2026\tООО \"ПромРегион\"\tАнкер-шуруп R-LX-06X050\t660\tшт\tЗимов\t1 Ангар\tPDF A стр. 1–2\t",
    f"{N(1)}\t09.12.2026\tООО \"ПромРегион\"\tАнкер-шуруп R-LX-08X060\t160\tшт\tЗимов\t1 Ангар\t\t",
    f"{N(2)}\t11.12.2026\tООО \"АШСИБИ\"\tТрубка K-FLEX 13x022\t84,5\tм\t\t\tPDF A стр. 3–5\tв УПД 2 строки сложены",
    f"{N(3)}\t10.12.2026\tООО \"ВЕТА-Инжиниринг\"\tМанжета конусная ВТИ-МК-110/325\t4\tшт\t\t2 Ангар\tPDF B стр. 2\t",
    f"{N(4)}\t14.12.2026\tООО \"СтройПлатформа\"\tРондель ТехноНИКОЛЬ\t3000\tшт\t\t\t\t"])
def recs(no):
    return apij("GET", "/api/collections/receipts/records?filter=" + urllib.parse.quote(f'upd_number="{no}"'), None, SU).get("items", [])
def atts(rid):
    return apij("GET", "/api/collections/attachments/records?filter=" + urllib.parse.quote(f'receipt="{rid}"'), None, SU).get("items", [])
def items(rid):
    r = apij("GET", "/api/collections/receipts/records/" + rid, None, SU); u = r.get("upd_items")
    return u if isinstance(u, list) else []
def pdfpages(a):
    tok = apij("POST", "/api/files/token", {}, SU).get("token", "")
    p = os.path.join(tmp, a["id"] + ".pdf")
    with open(p, "wb") as f: f.write(urllib.request.urlopen(B + f"/api/files/attachments/{a['id']}/{urllib.parse.quote(a['file'])}?token={tok}").read())
    o = subprocess.run(["pdfinfo", "-f", "1", "-l", "20", p], capture_output=True, text=True).stdout
    n = int(([l.split()[-1] for l in o.splitlines() if l.startswith("Pages:")] or ["0"])[0])
    hs = [round(float(l.split("x")[1].split()[0])) for l in o.splitlines() if l.startswith("Page") and "size:" in l]
    return n, hs   # высоты страниц: PDF A стр. k = 800+10(k-1), PDF B — ещё +300
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(accept_downloads=True, viewport={"width": 1280, "height": 900}); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", U); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1500)
    ok("Ukrštanje «Приёмка»: кнопка «📥 УПД за день»", pg.query_selector("#rcUdd") is not None)
    pg.click("#rcUdd"); pg.wait_for_selector("#udt", timeout=15000)
    ok("Раздел открылся (#/updday), часть программы m/updday.js загрузилась", "УПД за день" in pg.inner_text("#main"))
    pg.fill("#udt", TXT); pg.dispatch_event("#udt", "change"); pg.wait_for_timeout(1500)
    L = pg.inner_text("#udlist")
    ok("Вставил текст → 4 УПД, 5 позиций; «Принять всё (4)»", "4 УПД · 5 поз." in L and "Принять всё (4)" in L, L[:300])
    ok("Без PDF — предупреждение «⚠ PDF A не выбран», не блокирует", "PDF A не выбран" in L)
    pg.set_input_files("#udf", [pa, pb]); pg.wait_for_timeout(500)
    ok("📎 два PDF → «PDF A = PDF_A_test.pdf», «PDF B = PDF_B_test.pdf»", "PDF A = PDF_A_test.pdf" in pg.inner_text("#udfn") and "PDF B = PDF_B_test.pdf" in pg.inner_text("#udfn"))
    pg.click("[data-uda='0']"); pg.wait_for_function("!document.querySelector(\"[data-uda='0']\")", timeout=60000); pg.wait_for_timeout(500)
    r1 = recs(N(1)); r1 = r1[0] if r1 else {}
    ok("«✅ Принять» (1 клик) → приёмка УПД " + N(1) + " завершена", r1.get("status") == "completed", r1.get("status"))
    ok("Материалы в приёмке: 2 строки (660 + 160)", [x.get("qty") for x in items(r1.get("id", ""))] == [660, 160], items(r1.get("id", "")))
    ok("Заметка «Место: 1 Ангар · Принял: Зимов»", "Место: 1 Ангар · Принял: Зимов" in r1.get("notes", ""), r1.get("notes"))
    A1 = atts(r1.get("id", ""))
    np1, t1 = pdfpages(A1[0]) if A1 else (0, "")
    ok("PDF: вырезаны именно стр. 1–2 из PDF A (2 страницы нужного размера)", len(A1) == 1 and np1 == 2 and t1 == [800, 810], [len(A1), np1, t1])
    pg.click("#udall"); pg.wait_for_function("!document.querySelector('#udall')", timeout=120000); pg.wait_for_timeout(800)
    r2, r3, r4 = (recs(N(k)) for k in (2, 3, 4)); r2, r3, r4 = (x[0] if x else {} for x in (r2, r3, r4))
    ok("«Принять всё» → остальные 3 УПД завершены", [x.get("status") for x in (r2, r3, r4)] == ["completed"] * 3, [x.get("status") for x in (r2, r3, r4)])
    A2, A3, A4 = atts(r2.get("id", "")), atts(r3.get("id", "")), atts(r4.get("id", ""))
    np2, t2 = pdfpages(A2[0]) if A2 else (0, []); np3, t3 = pdfpages(A3[0]) if A3 else (0, [])
    ok("Страницы: " + N(2) + " — A 3–5 (3 стр.), " + N(3) + " — B 2 (1 стр.), " + N(4) + " — без файла", t2 == [820, 830, 840] and t3 == [1110] and len(A4) == 0, [t2, t3, len(A4)])
    ok("Дробное количество «84,5» и заметка «в УПД 2 строки сложены»", [x.get("qty") for x in items(r2.get("id", ""))] == [84.5] and "в УПД 2 строки сложены" in r2.get("notes", ""), [items(r2.get("id", "")), r2.get("notes")])
    ok("Без «Место»/«Принял» — заметка пустая (ничего не придумано)", not r4.get("notes"), r4.get("notes"))
    pg.goto(B + "/#/updday"); pg.wait_for_selector("#udt"); pg.fill("#udt", TXT); pg.dispatch_event("#udt", "change"); pg.wait_for_timeout(1500)
    L2 = pg.inner_text("#udlist")
    ok("Повторная вставка: все «✅ принят», кнопки «Принять всё» нет — дублей не будет", L2.count("✅ принят") == 4 and "Принять всё" not in L2, L2[:300])
    ok("Ни одного дубля приёмок", all(len(recs(N(k))) == 1 for k in (1, 2, 3, 4)))
    pg.goto(B + "/#/receipt/" + r1.get("id", "")); pg.wait_for_timeout(2500)
    M = pg.inner_text("#main")
    ok("Ukrštanje карточка приёмки: материал, «Место: 1 Ангар», файл PDF", "R-LX-06X050" in M and "Место: 1 Ангар" in M and pg.query_selector(".photos a[href*='/api/files/attachments/']") is not None, [x for x in ("R-LX-06X050", "Место: 1 Ангар") if x not in M])
    LOG = apij("GET", "/api/collections/activity_log/records?perPage=50&sort=-created&filter=" + urllib.parse.quote('summary~"УПД за день"'), None, SU).get("items", [])
    ok("Ukrštanje журнал действий: «📥 УПД за день» + «чек-лист отмечен»", any("УПД за день" in x.get("summary", "") for x in LOG) and any("чек-лист отмечен" in x.get("summary", "") for x in LOG), [x.get("summary") for x in LOG[:4]])
    pg.goto(B + "/#/updday"); pg.wait_for_selector("#udt"); pg.uncheck("#udau")
    pg.fill("#udt", TXT.replace(f"Т{S}-4", f"Т{S}-5")); pg.dispatch_event("#udt", "change"); pg.wait_for_timeout(1200)
    pg.click("[data-uda='3']"); pg.wait_for_timeout(4000)
    r5 = (recs(N(5)) or [{}])[0]
    ok("Галочка снята → приёмка «в работе», ⚠ «не отмечен чек-лист» (без блокировки)", r5.get("status") == "in_progress" and "не отмечен чек-лист" in pg.inner_text("#udlist"), [r5.get("status"), pg.inner_text("#udlist")[-300:]])
    pg.click("#udman summary"); pg.fill("#udmn", N(6)); pg.fill("#udms", "ООО Ручной"); pg.fill("#udma", "Петров"); pg.fill("#udmp", "Ряд Б-3")
    pg.fill("#udmm [data-mn]", "Кабель ВВГ 3х2,5"); pg.fill("#udmm [data-mq]", "150"); pg.fill("#udmm [data-mu]", "м")
    img = os.path.join(tmp, "cargo.jpg"); Image.new("RGB", (300, 200), "gray").save(img); pg.set_input_files("#udmf", img)
    pg.check("#udau"); pg.click("#udmok"); pg.wait_for_function("/приня|работе/.test(document.querySelector('#udmr').textContent)", timeout=60000)
    r6 = (recs(N(6)) or [{}])[0]; A6 = atts(r6.get("id", ""))
    ok("✏ Короткая приёмка вручную: УПД, поставщик, «Принял: Петров», «Место: Ряд Б-3», материал 150 м, фото груза", r6.get("status") == "completed" and r6.get("supplier") == "ООО Ручной" and "Принял: Петров" in r6.get("notes", "") and "Место: Ряд Б-3" in r6.get("notes", "") and [x.get("qty") for x in items(r6.get("id", ""))] == [150] and any(a.get("kind") == "material" for a in A6), [r6.get("status"), r6.get("notes"), len(A6)])
    pg.evaluate("location.hash='#/quick'"); pg.wait_for_timeout(1500)
    ok("Ukrštanje 🚀 Быстро: плитка «📥 УПД за день» доступна", pg.evaluate("!!(QK_ACT.updday&&QK_ACT.updday[4]())"))
    # --- сверка ---
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui19112.py"), encoding="utf-8").read()
    exec(src[src.index("import openpyxl"):src.index("from playwright.sync_api")])
    wv2 = openpyxl.load_workbook(vk); v2 = wv2["Отчет"]; v2.cell(3, 21, "Соответствие проверил.\nОформил"); v2.cell(3, 20, "Визуальный и инструментальный контроль провел")
    for r in range(4, 14): v2.cell(r, 21, "Босенко" if r % 2 else "Иванова"); v2.cell(r, 20, "Козулин")
    vk3 = os.path.join(tmp, "VK_resp.xlsm"); wv2.save(vk3)
    pg.goto(B + "/sverka.html"); pg.wait_for_timeout(400)
    ok("Сверка: «Не считать поставщиков» по умолчанию «Новоросцемент, НЦ ОАО»", pg.input_value("#exp") == "Новоросцемент, НЦ ОАО", pg.input_value("#exp"))
    pg.set_input_files("#ecof", eco); pg.set_input_files("#vkf", vk3); pg.click("#go"); pg.wait_for_function("/Готово|❌/.test(document.querySelector('#st').textContent)", timeout=60000)
    R = pg.evaluate("({eco:ST.R.eco.length,sk:ST.R.skipped,noEco:ST.R.noEco.map(v=>v.no),typo:ST.R.typo.map(x=>[x.e.no,x.v.no,x.v.rOf,x.v.rVk])})")
    ok("НЦ ОАО (цемент) не считается в ЕСО, а его УПД в ВК не попадает в «нет в ЕСО»", R["eco"] == 9 and R["sk"] == 3 and "00ЦБ-ПР6309" not in R["noEco"], R)
    ok("Ответственные из ЖВК у опечаток (оформил / ВК провёл)", R["typo"] and all(t[2] in ("Босенко", "Иванова") and t[3] == "Козулин" for t in R["typo"]), R["typo"])
    with pg.expect_download() as dl: pg.click("#xl")
    with zipfile.ZipFile(dl.value.path()) as z: allx = " ".join(z.read(n).decode("utf8", "ignore") for n in z.namelist())
    ok("Ukrštanje Excel: «ЖВК: соответствие проверил / оформил», «без поставщиков: новоросцемент…»", "оформил" in allx and "Босенко" in allx and "без поставщиков" in allx)
    pg.fill("#exp", ""); pg.dispatch_event("#exp", "change"); pg.wait_for_timeout(500)
    ok("Поле пустое → НЦ ОАО снова считается (11 УПД ЕСО; РБУ по-прежнему нет)", pg.evaluate("ST.R.eco.length") == 11, pg.evaluate("ST.R.eco.length"))
    pg.click("#ecox"); pg.wait_for_timeout(200)
    ok("«✕ убрать» — файл ЕСО убран из окошка", "не выбран" in pg.inner_text("#econ") and pg.evaluate("ST.eco===null"))
    pg.reload(); pg.wait_for_timeout(300)
    ok("Пустое поле поставщиков запоминается (после перезагрузки пусто)", pg.input_value("#exp") == "", pg.input_value("#exp"))
    ok("Bez JS grešaka", not errs, errs)
    br.close()
print(f"\nИТОГ 1.9.114: {sum(1 for _, c in RES if c)} из {len(RES)}")
