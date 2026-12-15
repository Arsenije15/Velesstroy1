#!/usr/bin/env python3
# VELESSTROY 1.9.115 — «📥 УПД за день» после ошибки 016/33546 (материал «1», без кол-ва):
# колонки по заголовку (любой порядок, таблица «| … |» из DeepSeek/Алисы, «—» = пусто), проверка строк (⚠, не входит в «Принять всё»,
# принять можно — второй клик, без блокировки), материалы по тапу, «📂 Файлы»: файл .txt + PDF сразу (PDF по имени, целиком),
# «↻ Принять заново»: старая удаляется (причина в журнал), новая — по исправленному тексту.
# Ukrštanje: карточка приёмки, журнал действий (receipt_delete), сам раздел у кладовщика (без ↻), старый формат 1.9.114 (PDF A стр.).
import os, json, tempfile, time, urllib.request, urllib.parse, urllib.error
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def apij(m, p, b=None, tok=None):
    h = {"Content-Type": "application/json"}; h.update({"Authorization": tok} if tok else {})
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers=h)).read() or b"{}")
    except urllib.error.HTTPError as e: return {"_err": e.code, "_msg": e.read().decode()[:300]}
SU = apij("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
M, K = "um" + S, "uk" + S
for u, role in ((M, "manager"), (K, "storekeeper")):
    apij("POST", "/api/collections/users/records", {"username": u, "email": u + "@m.local", "name": "Тест " + u, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
if not apij("GET", "/api/collections/checklist_templates/records?perPage=1&filter=" + urllib.parse.quote('active=true'), None, SU).get("items"):
    apij("POST", "/api/collections/checklist_templates/records", {"title": "Груз осмотрен", "required": True, "active": True, "sort": 1}, SU)
def recs(no): return apij("GET", "/api/collections/receipts/records?filter=" + urllib.parse.quote(f'upd_number="{no}"'), None, SU).get("items", [])
def atts(rid): return apij("GET", "/api/collections/attachments/records?filter=" + urllib.parse.quote(f'receipt="{rid}"'), None, SU).get("items", [])
def items(rid):
    u = apij("GET", "/api/collections/receipts/records/" + rid, None, SU).get("upd_items"); return u if isinstance(u, list) else []
tmp = tempfile.mkdtemp()
from PIL import Image
def mkpdf(path, n):
    ims = [Image.new("RGB", (600, 800 + 10 * i), "white") for i in range(n)]; ims[0].save(path, save_all=True, append_images=ims[1:])
N = lambda k: f"Э{S}-{k}"
MD = "\n".join([f"Вот таблица по УПД за {S}:", "| Поставщик | УПД № | Материал | Ед. | Кол-во | Принял | Место |", "|---|---|---|---|---|---|---|",
    f"| ООО «Электротехнологии» | {N(1)} | Полоса 40х4 оцинк. DKC NC2444 | м | 8 246 | — | 1 Ангар |",
    f"| ООО «Электротехнологии» | {N(2)} | 1 |  |  | — | — |",
    f"| ООО «МАКС Трейд» | {N(3)} | Втулка d315 литая ПЭ 100 SDR-17 | шт | 20 | — | — |"])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 420, "height": 900}); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    def login(u):
        pg.goto(B + "/"); pg.evaluate("try{localStorage.clear()}catch(e){}"); pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000)
        pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    def paste(t):
        pg.goto(B + "/#/updday"); pg.wait_for_selector("#udt", timeout=15000); pg.fill("#udt", t); pg.dispatch_event("#udt", "change"); pg.wait_for_timeout(1500)
        return pg.inner_text("#udlist")
    login(M)
    L = paste(MD)
    ok("Таблица «| … |» из DeepSeek, другой порядок колонок → 3 УПД, 3 поз.", "3 УПД · 3 поз." in L, L[:300])
    ok("Ошибочная строка (материал «1», без кол-ва) → ⚠ «сдвинулись колонки», «Принять всё (2)»", "сдвинулись колонки" in L and "Принять всё (2)" in L, L[:400])
    pg.click("[data-udo='0']"); pg.wait_for_timeout(300)
    L = pg.inner_text("#udlist")
    ok("Тап по строке → видно материал и количество до приёма", "Полоса 40х4 оцинк. DKC NC2444 — 8246 м" in L, L[:400])
    pg.click("#udall"); pg.wait_for_function("!document.querySelector('#udall')", timeout=120000); pg.wait_for_timeout(800)
    r1, r2, r3 = ((recs(N(k)) or [{}])[0] for k in (1, 2, 3))
    ok("«Принять всё» приняло только 2 правильных, ошибочную — нет", r1.get("status") == "completed" and r3.get("status") == "completed" and not r2, [r1.get("status"), r2, r3.get("status")])
    ok("Материал и количество верные: 8246 м; «—» не записано как «Принял: —»", [(x.get("name"), x.get("qty")) for x in items(r1.get("id", ""))] == [("Полоса 40х4 оцинк. DKC NC2444", 8246)] and "Принял" not in r1.get("notes", "") and "Место: 1 Ангар" in r1.get("notes", ""), [items(r1.get("id", "")), r1.get("notes")])
    b = pg.query_selector("[data-uda='1']"); ok("У ошибочной — «⚠ Принять» (не запрещено)", b is not None and "⚠" in b.inner_text())
    b.click(); pg.wait_for_timeout(300)
    ok("Первый клик → «⚠ Точно? С ошибками», ещё ничего не записано", "Точно" in pg.inner_text("[data-uda='1']") and not recs(N(2)))
    pg.click("[data-uda='1']"); pg.wait_for_function("!document.querySelector(\"[data-uda='1']\")", timeout=60000); pg.wait_for_timeout(500)
    ok("Второй клик → приёмка создана (без блокировки)", len(recs(N(2))) == 1)
    # ↻ заново: исправленный текст (tab, порядок 1.9.114)
    FIX = "\n".join(["УПД №\tДата УПД\tПоставщик\tМатериал\tКол-во\tЕд.\tПринял\tМесто\tФайл\tЗаметка",
        f"{N(2)}\t11.12.2026\tООО «Электротехнологии»\tКабель ВВГнг-LS 3х2,5\t150\tм\tЗимов\t1 Ангар\t\t"])
    L = paste(FIX)
    ok("Исправленный текст: строка «✅ принят» + кнопка «↻ Принять заново»", "✅ принят" in L and pg.query_selector("[data-udz='0']") is not None, L[:300])
    old = recs(N(2))[0]["id"]
    pg.click("[data-udz='0']"); pg.wait_for_timeout(300)
    ok("Первый клик ↻ → «Точно? Старая удалится», старая ещё на месте", "Точно" in pg.inner_text("[data-udz='0']") and len(recs(N(2))) == 1)
    pg.click("[data-udz='0']"); pg.wait_for_function("/✅ принят/.test(document.querySelector('#udlist').textContent)&&!document.querySelector('[data-udz=\"0\"][disabled]')", timeout=60000); pg.wait_for_timeout(1500)
    R2 = recs(N(2))
    ok("↻ → старая удалена, одна новая с исправленным материалом 150 м и «Принял: Зимов»", len(R2) == 1 and R2[0]["id"] != old and [x.get("qty") for x in items(R2[0]["id"])] == [150] and "Принял: Зимов" in R2[0].get("notes", ""), [len(R2), R2 and items(R2[0]["id"])])
    LOG = apij("GET", "/api/collections/activity_log/records?perPage=20&sort=-created&filter=" + urllib.parse.quote(f'summary~"{N(2)}"'), None, SU).get("items", [])
    ok("Ukrštanje журнал: «Удалена приёмка … ↻ Принять заново»", any("Удалена приёмка" in x.get("summary", "") and "Принять заново" in x.get("summary", "") for x in LOG), [x.get("summary") for x in LOG][:4])
    # 📂 Файлы: .txt + 2 PDF одним выбором, PDF по имени, порядок обратный
    p4, p5 = os.path.join(tmp, f"УПД__{S}4_от_10.12.26.pdf"), os.path.join(tmp, f"Универсальный_передаточный_документ_{S}5.pdf"); mkpdf(p4, 3); mkpdf(p5, 2)
    TX = os.path.join(tmp, "upd_den.txt")
    open(TX, "w", encoding="utf-8").write("\n".join(["УПД №\tДата УПД\tПоставщик\tМатериал\tКол-во\tЕд.\tПринял\tМесто\tФайл\tЗаметка",
        f"{N(4)}\t10.12.2026\tООО «МАКС Трейд»\tФланец под ПЭ d315 Ру10\t20\tшт\t\t\t{os.path.basename(p4)}\t",
        f"{N(5)}\t11.12.2026\tООО «ВОЗДУШНЫЕ МАГИСТРАЛИ»\tКлапан обратный 1100x1100\t10\tшт\t\t\t{os.path.basename(p5)}\t"]))
    pg.goto(B + "/#/updday"); pg.wait_for_selector("#udt"); pg.fill("#udt", "")
    pg.set_input_files("#udf", [p5, TX, p4]); pg.wait_for_timeout(2000)
    L = pg.inner_text("#udlist")
    ok("📂 Файлы (текст + PDF одним выбором) → текст прочитан, 2 УПД, PDF найдены по имени", "2 УПД · 2 поз." in L and "не выбран" not in L and os.path.basename(p4) in L, L[:400])
    pg.click("#udall"); pg.wait_for_function("!document.querySelector('#udall')", timeout=120000); pg.wait_for_timeout(800)
    r4, r5 = ((recs(N(k)) or [{}])[0] for k in (4, 5)); A4, A5 = atts(r4.get("id", "")), atts(r5.get("id", ""))
    ok("Каждому УПД — свой PDF целиком (не перепутаны)", r4.get("status") == "completed" and r5.get("status") == "completed" and len(A4) == 1 and len(A5) == 1 and A4[0].get("kind") == "document", [r4.get("status"), r5.get("status"), len(A4), len(A5)])
    pg.goto(B + "/#/receipt/" + r4.get("id", "")); pg.wait_for_timeout(2500)
    ok("Ukrštanje карточка приёмки: материал и PDF", "Фланец под ПЭ d315" in pg.inner_text("#main") and pg.query_selector(".photos a[href*='/api/files/attachments/']") is not None)
    login(K)
    L = paste("\n".join(["УПД №\tДата УПД\tПоставщик\tМатериал\tКол-во\tЕд.", f"{N(4)}\t10.12.2026\tООО «МАКС Трейд»\tФланец под ПЭ d315 Ру10\t20\tшт"]))
    ok("Ukrštanje кладовщик: «✅ принят», но без «↻ Принять заново» (удаляет только руководитель)", "✅ принят" in L and pg.query_selector("[data-udz]") is None, L[:200])
    ok("Ukrštanje старый формат 1.9.114 (PDF A стр.) читается как раньше", pg.evaluate("(()=>{const g=udParse('X1\\t01.01\\tООО А\\tБолт М8\\t5\\tшт\\tЗимов\\t1 Ангар\\tPDF B стр. 3–4\\t')[0];return g.fl==='B'&&g.pg==='3–4'&&g.acc==='Зимов'&&!g.bad.length})()"))
    ok("Без ошибок JavaScript на странице", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.115: {sum(1 for _, c in RES if c)} из {len(RES)}")
