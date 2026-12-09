#!/usr/bin/env python3
# VELESSTROY 1.9.90 — выдача по порядку прихода: тот же материал в нескольких партиях (флажках) → первой та, что пришла раньше, «⬅ выдать первой»;
# «🕰 старый запас» — самый старый; выбранная партия (0) — в конец; «🕰 Лежит долго» (N дней) + Excel в цвете
import json, os, time, base64, sqlite3, datetime, subprocess, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, tok=SU): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=-created&filter=" + q(flt), None, tok).get("items", [])
KLT = T["kl"]; KL = json.loads(base64.urlsafe_b64decode(KLT.split(".")[1] + "==="))["id"]
def flag(zone, material="", items=None, qty="", unit="", rid=None, old=False):
    b = {"x": 0.3, "y": 0.3, "zone": zone, "material": material or (items[0]["m"] if items else ""), "color": "green", "created_by": KL}
    if items is not None: b["items"] = items
    if qty: b["qty"] = qty; b["unit"] = unit
    if rid: b["receipt"] = rid
    if old: b["old"] = True
    j = api("POST", "/api/collections/smap_flags/records", b, KLT); time.sleep(1.1); return j
def mkrcp(no, sup, items):
    j = api("POST", "/api/vs/upd/check", {"upd": no, "supplier": sup, "steps": True}, KLT); rid = j.get("receipt")
    api("POST", "/api/vs/receipt/upd_items", {"receipt": rid, "items": items}, KLT); return rid
DB = H + "pb_data/data.db"; R = os.environ.get("R", "/home/claude/arsenije15/velesstroy1")
def backdate(pairs):   # дата прихода флажков — N дней назад; базу трогаем только при остановленном сервере, потом запускаем снова
    subprocess.run(["pkill", "-f", "pocketbase serve"])
    for _ in range(40):
        if subprocess.run(["pgrep", "-f", "pocketbase serve"], capture_output=True).returncode: break
        time.sleep(0.5)
    c = sqlite3.connect(DB, timeout=30)
    for fid, days in pairs:
        t = (datetime.datetime.utcnow() - datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S.000Z")
        c.execute("UPDATE smap_flags SET created=? WHERE id=?", (t, fid))
    c.commit(); c.close()
    subprocess.Popen(["bash", "-c", f"cd {H} && (VS_SNAP_ANYHOUR=1 VS_SLEEP_NONE=1 nohup ./pocketbase serve --http 127.0.0.1:8099 --dir pb_data --hooksDir {R}/pb_hooks --migrationsDir {R}/pb_migrations --publicDir {R}/pb_public >> pb.log 2>&1 &)"])
    for _ in range(60):
        try:
            if urllib.request.urlopen(B + "/api/health", timeout=3).status == 200: break
        except Exception: pass
        time.sleep(0.5)
def where(items, tok=KLT): return (api("POST", "/api/vs/flagwhere", {"items": items}, tok).get("results") or [[]] * len(items))

M = "Клей плиточный усиленный К" + S
# ---------- 1. три партии одного материала: выбранная (0) — самая старая, потом 24 меш, потом 40 меш ----------
FC = flag("Контейнер В" + S, items=[{"m": M, "q": "0", "u": "меш"}])
FA = flag("Ангар А" + S, items=[{"m": M, "q": "24", "u": "меш"}])
SUP = "ООО «Плиткомир " + S + "»"
RB = mkrcp("ПЛ-90" + S, SUP, [{"name": M, "qty": 40, "unit": "меш"}])
FB = flag("Ангар Б" + S, material="УПД № ПЛ-90" + S + " — " + SUP, rid=RB)
fb = api("GET", "/api/collections/smap_flags/records/" + FB["id"], None, SU)
ok("Подготовка: 3 партии клея — «Контейнер В» (0, раньше всех), «Ангар А» (24), «Ангар Б» (40, по УПД ПЛ-90…)", FC.get("id") and FA.get("id") and fb.get("items") and fb["items"][0]["q"] in ("40", 40), fb)
w = where([{"material": M}])[0]
z = [h["zone"] for h in w]
ok("«📍 Лежит»: первой — «Ангар А» (пришла раньше, остаток есть) с отметкой «⬅ выдать первой»", w and w[0]["flag"] == FA["id"] and w[0].get("first") is True, w)
ok("Дальше — «Ангар Б»; выбранная партия «Контейнер В» (0 меш) — в конце и без отметки", z == ["Ангар А" + S, "Ангар Б" + S, "Контейнер В" + S] and not any(h.get("first") for h in w[1:]), z)
w2 = where([{"material": M, "supplier": SUP, "supply_doc": "ПЛ-90" + S}])[0]
ok("✕ Позиция заявки по УПД ПЛ-90… (партия «Ангар Б»): всё равно первой — более старая «Ангар А»; «Ангар Б» помечен «по УПД»",
   w2 and w2[0]["flag"] == FA["id"] and w2[0].get("first") and any(h["flag"] == FB["id"] and h["why"] == "УПД" for h in w2), w2)

# ---------- 2. «🕰 старый запас» — самый старый, даже если флажок поставлен позже ----------
FD = flag("Старый склад " + S, items=[{"m": M, "q": "10", "u": "меш"}], old=True)
w3 = where([{"material": M}])[0]
ok("«🕰 Старый запас» (флажок поставлен последним) — первой, «⬅ выдать первой», с пометкой old", w3 and w3[0]["flag"] == FD["id"] and w3[0].get("first") and w3[0].get("old") is True, [h["zone"] for h in w3])
pf = api("PATCH", "/api/collections/smap_flags/records/" + FD["id"], {"old": False}, KLT); time.sleep(0.3)
w4 = where([{"material": M}])[0]
ok("Кладовщик снял «старый запас» на карте → снова первой «Ангар А» (порядок по дате прихода), «Старый склад» — последней с остатком", pf.get("old") is False and w4[0]["flag"] == FA["id"] and w4[0].get("first") and [h["flag"] for h in w4].index(FD["id"]) == 2, [h["zone"] for h in w4])
api("PATCH", "/api/collections/smap_flags/records/" + FD["id"], {"old": True}, KLT); time.sleep(0.3)

# ---------- 3. одна партия — без отметки и порядок как раньше; флажок с одним материалом показывает своё количество ----------
M2 = "Пена монтажная зимняя П" + S
FE = flag("Ангар Е" + S, material=M2, qty="12", unit="бал")
w5 = where([{"material": M2}])[0]
ok("Одна партия — отметки «выдать первой» нет (выбирать не из чего)", len(w5) == 1 and not w5[0].get("first"), w5)
ok("Флажок с одним материалом: видно количество «12 бал» (раньше не показывалось)", w5 and w5[0]["q"] == "12" and w5[0]["u"] == "бал", w5)

# ---------- 4. «🕰 Лежит долго»: дольше N дней, остаток не выбран ----------
FL = flag("Площадка Л" + S, material="УПД № 777" + S + " — ООО Тест")
backdate([(FA["id"], 45), (FC["id"], 100), (FD["id"], 120), (FE["id"], 75), (FL["id"], 40)])
ag = api("GET", "/api/vs/aged?days=30", None, KLT)
mine = [r for r in ag.get("rows", []) if S in r["zone"]]
zz = [r["zone"] for r in mine]
ok("Лежит дольше 30 дней: «Старый склад» 120, «Ангар Е» 75, «Ангар А» 45, «Площадка Л» 40; выбранный «Контейнер В» (0) и свежий «Ангар Б» — не попали",
   set(zz) == {"Старый склад " + S, "Ангар Е" + S, "Ангар А" + S, "Площадка Л" + S}, ag if not mine else mine)
ok("Порядок: «🕰 старый запас» сверху, дальше самые старые (75 → 45 → 40); у строки — остаток, ед., дата", zz == ["Старый склад " + S, "Ангар Е" + S, "Ангар А" + S, "Площадка Л" + S] and mine[1]["days"] == 75 and mine[2]["q"] == "24" and mine[2]["u"] == "меш", mine)
ok("Старый флажок без состава («УПД № 777…») — строкой «состав не указан»", any(r["zone"] == "Площадка Л" + S and r["nomat"] and "УПД № 777" in r["m"] for r in mine), mine)
ag2 = api("GET", "/api/vs/aged?days=60", None, KLT); mine2 = [r for r in ag2.get("rows", []) if S in r["zone"]]
ok("Порог 60 дней: «🕰 старый запас» (120 дн.) — сверху, «Ангар Е» (75) — дальше; «Ангар А» (45) не попал", [r["zone"] for r in mine2] == ["Старый склад " + S, "Ангар Е" + S] and mine2[0]["old"], [r["zone"] for r in mine2])
ok("Неверный порог (0, «abc») → по умолчанию 30 дней", api("GET", "/api/vs/aged?days=0", None, KLT).get("days") == 30 and api("GET", "/api/vs/aged?days=abc", None, KLT).get("days") == 30, "")
ok("СКК (видит карту склада) — «Лежит долго» тоже видит", api("GET", "/api/vs/aged?days=30", None, T["skk1"]).get("days") == 30, "")
ok("Координатор «Лежит долго» не видит (нет доступа к карте)", api("GET", "/api/vs/aged?days=30", None, T["coord1"]).get("_err") == 403, "")

# ---------- 5. заявка с этим клеем ----------
rq = api("POST", "/api/vs/request/create", {"number": "FIFO-" + S, "object": "Корпус 3", "recipient": "Прораб " + S, "handed": True, "items": [{"material": M, "qty_ordered": "5", "unit": "меш"}]}, KLT)
RQ = rq.get("request"); IT = get("request_items", f"request='{RQ}'")
errs = []; dl = None
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e) + " @ " + str(getattr(e, "stack", ""))[:500])); pg.on("dialog", lambda x: x.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/request/" + RQ); pg.wait_for_timeout(3000)
    mf = pg.locator(f'[data-mfl="{IT[0]["id"]}"]')
    t = mf.inner_text() if mf.count() else ""
    ok("Страница заявки, «📍 Где грузить»: «сначала партия, которая пришла раньше», первой строкой — «⬅ ВЫДАТЬ ПЕРВОЙ» «Старый склад» (старый запас)",
       "пришла раньше" in t and mf.locator("[data-gfirst]").count() == 1 and "ВЫДАТЬ ПЕРВОЙ" in mf.locator("[data-gfirst]").inner_text() and ("Старый склад " + S) in mf.locator("[data-gfirst]").inner_text(), t[:500])
    # --- форма новой заявки: «📍 Лежит на складе» с отметкой
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.evaluate("requestForm()"); pg.wait_for_timeout(1200)
    row = pg.locator("[data-row]").first
    row.locator('[data-k="material"]').fill(M); pg.wait_for_timeout(2500)
    wt = row.locator("[data-whint]").inner_text() if row.locator("[data-whint]").count() else ""
    fl = row.locator("[data-whint] [data-first]")
    ok("Форма заявки: «📍 Лежит на складе» — первой «⬅ выдать первой» у старого запаса, у партий видна дата «с …»",
       fl.count() == 1 and wt.index("выдать первой") < wt.index("Ангар А" + S) and "старый запас" in wt and " с " in wt, wt[:600])
    pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    # --- карта склада → «🕰 Лежит долго»
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500)
    ok("Карта склада: кнопка «🕰 Лежит долго»", pg.locator("#mpaged").count() == 1, "")
    pg.click("#mpaged"); pg.wait_for_timeout(2000)
    ok("«🕰 Лежит долго»: открылась, порог 30, итог «Лежит дольше 30 дн.: … поз. на … флажках»", pg.input_value("#agn") == "30" and "Лежит дольше 30 дн." in pg.inner_text("#agsum"), pg.inner_text("#main")[:300])
    tt = pg.inner_text("#agt")
    ok("Таблица: «Старый склад» с «🕰 старый запас» и «Ангар А» 24 меш; «Контейнер В» (0) нет", ("Старый склад " + S) in tt and "старый запас" in tt and ("Ангар А" + S) in tt and ("Контейнер В" + S) not in tt, tt[:400])
    pg.fill("#agn", "60"); pg.click("#agb"); pg.wait_for_timeout(1800)
    t60 = pg.inner_text("#agt")
    ok("Порог 60 → «Ангар А» (45 дн.) пропал, заголовок «Лежит дольше 60 дн.»; порог запомнился", ("Ангар А" + S) not in t60 and ("Старый склад " + S) in t60 and "60 дн." in pg.inner_text("h1"), pg.inner_text("h1"))
    pg.reload(); pg.wait_for_timeout(2000)
    ok("✕ После обновления страницы порог 60 сохранился", pg.input_value("#agn") == "60", pg.input_value("#agn"))
    with pg.expect_download() as di: pg.click("#agx")
    dl = di.value; fn = H + "o_aged.xlsx"; dl.save_as(fn)
    ok("⬇ Excel: файл «Lezhit_dolgo_….xlsx»", dl.suggested_filename.startswith("Lezhit_dolgo_") and os.path.getsize(fn) > 2000, dl.suggested_filename)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    ok("Страница заявок: кнопка «🕰 Лежит долго» рядом с «Невыданное»", pg.locator('a[href="#/aged"]').count() >= 1, "")
    br.close()
try:
    import openpyxl
    wb = openpyxl.load_workbook(H + "o_aged.xlsx"); ws = wb.active
    hdr = [c.value for c in ws[4]]
    rr = [r for r in ws.iter_rows(min_row=5, values_only=False) if r[5].value and S in str(r[5].value)]
    first = rr[0] if rr else None
    ok("Excel: заголовок «ЛЕЖИТ НА СКЛАДЕ ДОЛЬШЕ 60 ДН.», колонки «Дней лежит … Старый запас»", str(ws["A1"].value).startswith("ЛЕЖИТ НА СКЛАДЕ ДОЛЬШЕ 60") and hdr[0] == "Дней лежит" and hdr[-1] == "Старый запас", (ws["A1"].value, hdr))
    ok("Excel: «Старый склад» 120 дн. — красная ячейка дней, «да» в «Старый запас», дата прихода — настоящая дата Excel",
       first is not None and first[0].value == 120 and first[0].fill.fgColor.rgb in ("FFFEE2E2", "00FEE2E2") and first[9].value == "да" and isinstance(first[6].value, datetime.datetime), [(c.value, c.fill.fgColor.rgb) for c in first] if first else rr)
except Exception as e:
    ok("Excel читается", False, e)
ok("Ошибок JavaScript нет", not errs, errs)
n = sum(1 for _, c in RES if c); print(f"\nИТОГ: прошло {n} из {len(RES)}")
