#!/usr/bin/env python3
# VELESSTROY 1.9.63 — заявка из PDF (Excel): текст берётся из самого PDF — быстро и без ошибок распознавания;
# по PID — оперативка: поставщик и № УПД, если на бумаге пусто; лимит по PID и сколько уже заявлено; несколько УПД — выбор
import json, os, time, glob, urllib.request, urllib.parse, requests
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:500]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
# 1.9.133: фикстуры в pbtest (uploads из старых чатов терялись): zay_7137.pdf — настоящая заявка; zay_pen.pdf и zay_c9.pdf
# делаются из неё (tests/make_zay_pdf.py): Пенетрон PID 14-04252 без поставщика/УПД; PID 51-04992 (нет в оперативке)
F_KAB = H + "zay_7137.pdf"; F_PEN = H + "zay_pen.pdf"; F_C9 = H + "zay_c9.pdf"
_MK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_zay_pdf.py")
if not os.path.exists(_MK): _MK = os.path.join(os.environ.get("R", "/home/claude/vs_snap"), "tests", "make_zay_pdf.py")
import subprocess
if not os.path.exists(F_PEN): subprocess.run(["python3", _MK, F_KAB, F_PEN, "14-04252|Пенетрон|Пенетрон, мешок 25 кг|ВС.24.П0-АР-01|кг|50,000|||"], check=True)
if not os.path.exists(F_C9): subprocess.run(["python3", _MK, F_KAB, F_C9, "51-04992|Лоток 200х50|Лоток проволочный 200х50|ВС.24.П0-Э1.2-РД-ЭС2|м|30,000|||"], check=True)
import base64; KL = json.loads(base64.urlsafe_b64decode(T["kl"].split(".")[1] + "==="))["id"]
# оперативка: PID 51-00421 — всего 250 м; PID 14-04252 — два УПД
for x in get("oper_rows", "pid='51-00421' || pid='14-04252' || pid='51-00427'"): api("DELETE", f"/api/collections/oper_rows/records/{x['id']}", None, SU)
for x in get("request_items", "rd='51-00421' || rd='14-04252' || rd='51-00427'"): api("DELETE", f"/api/collections/request_items/records/{x['id']}", None, SU)
for x in get("requests", "number='7137'"): api("DELETE", f"/api/collections/requests/records/{x['id']}", None, SU)
api("POST", "/api/collections/oper_rows/records", {"pid": "51-00421", "name_1c": "Кабель силовой ПвКШп(г) 5х6ок-1", "unit": "м", "qty": 250, "supplier": "ООО Самарский кабельный", "torg": "УПД ЦЗСМ-3374 от 20.02.2026", "source": "t", "search_lc": "пвкшп 51-00421"}, SU)
api("POST", "/api/collections/oper_rows/records", {"pid": "14-04252", "name_1c": "Пенетрон, мешок 25 кг", "unit": "кг", "qty": 1000, "supplier": "ООО Пенетрон-Юг", "torg": "УПД 5512 от 01.11.2026; УПД 5590 от 12.11.2026", "source": "t", "search_lc": "пенетрон 14-04252"}, SU)
api("POST", "/api/collections/oper_rows/records", {"pid": "51-00427", "name_1c": "Кабель ПвКШп 5х70", "unit": "км", "qty": 0.2, "supplier": "ООО Самарский кабельный", "torg": "", "source": "t", "search_lc": "пвкшп 51-00427"}, SU)
api("POST", "/api/vs/request/create", {"number": "Р63-" + S, "object": "ОП Марина", "recipient": "Иванов", "handed": True, "items": [{"material": "Кабель ПвКШп 5х6", "qty_ordered": "100", "unit": "м", "rd": "51-00421"}]}, T["admin"])
def ocr(path):
    up = requests.post(B + "/api/collections/request_ocr/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"uploaded_by": KL}, files={"file": (os.path.basename(path)[-12:], open(path, "rb"), "application/pdf")}).json()
    t0 = time.time(); r = api("POST", "/api/vs/request/ocr", {"upload": up.get("id")}, T["kl"]); r["_s"] = time.time() - t0; return r
R = ocr(F_KAB)
it = R.get("items", [])
ok("PDF из Excel читается из текста: 2 позиции, названия и количества точно, без ошибок", len(it) == 2 and it[0]["material"] == "Кабель силовой ПвКШп(г) 5х6ок-1" and it[0]["qty"] == 202 and it[1]["qty"] == 237 and all(x.get("src") == "text" for x in it), [(x.get("material"), x.get("qty")) for x in it])
ok("Быстро: меньше 5 секунд на сервере (раньше 10–40 с)", R.get("ms", 99999) < 5000 and R["_s"] < 8, (R.get("ms"), R["_s"]))
ok("Шапка: № 7137 (над «(номер заявки)»), дата 26.11.2026, объект, договор", R["header"].get("number") == "7137" and R["header"].get("date") == "2026-11-26" and "Геленджик" in R["header"].get("object", "") and R["header"].get("contract_no"), R["header"])
ok("PID 51-00421: всего 250 м, уже заявлено 100, осталось 150 — 202 больше остатка", it and it[0].get("oper", {}).get("max") == 250 and it[0]["oper"]["used"] == 100 and it[0]["oper"]["left"] == 150 and "pid_limit" in it[0].get("warn", []), it[:1])
ok("Поставщик и УПД с бумаги не заменяются оперативкой", it and "Самарский" in it[0]["supplier"] and it[0]["supply_doc"].startswith("ЦЗСМ-3374") and "supplier" not in it[0].get("from_oper", []))
ok("PID 51-00427: в оперативке «км», в заявке «м» — лимит не сравнивается, без ложного предупреждения", len(it) > 1 and it[1].get("oper", {}).get("unit_diff") is True and "pid_limit" not in it[1].get("warn", []), it[1:2])
api("POST", "/api/vs/request/create", {"number": "7137", "object": "ОП Марина", "recipient": "Иванов", "handed": True, "items": [{"material": "Кабель ПвКШп 5х6", "qty_ordered": "202", "unit": "м", "rd": "51-00421"}]}, T["admin"])
Rb = ocr(F_KAB); ib = Rb.get("items", [{}])
ok("Та же заявка сохранена и читается снова — сама себя в «уже заявлено» не считает", ib and ib[0].get("oper", {}).get("used") == 100, ib[:1])
Rc = ocr(F_C9); ic = (Rc.get("items") or [{}])[0]
ok("PID 51-04992 нет в оперативке — отмечено, поставщик пустой — вписать вручную", ic.get("pid_miss") is True and not ic.get("oper"), ic)
R2 = ocr(F_PEN); i2 = (R2.get("items") or [{}])[0]
ok("Пенетрон: на бумаге нет поставщика и УПД — подставлены из оперативки по PID", i2.get("supplier") == "ООО Пенетрон-Юг" and i2.get("supply_doc") == "5512 от 01.11.2026" and set(i2.get("from_oper", [])) >= {"supplier", "supply_doc"}, i2)
ok("Два УПД по PID — оба предложены на выбор", i2.get("oper", {}).get("docs") == ["5512 от 01.11.2026", "5590 от 12.11.2026"], i2.get("oper"))
lg = get("activity_log", "action='request_ocr'")
ok("«История»: «прочитана из PDF (текст)… по PID из оперативки: 1»", any("из PDF (текст)" in x["summary"] and "по PID из оперативки: 1" in x["summary"] for x in lg), [x["summary"] for x in lg[-2:]])
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1366, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.evaluate("requestForm()"); pg.wait_for_timeout(1500)
    pg.set_input_files("#ocrf", F_PEN); pg.wait_for_timeout(9000)
    row = pg.locator("#rrows [data-row]").first
    ok("Форма: поставщик и УПД из оперативки — синие поля", "ocrp" in (row.locator('[data-k="supplier"]').get_attribute("class") or "") and row.locator('[data-k="supply_doc"]').input_value() == "5512 от 01.11.2026" and row.locator('[data-k="rd"]').input_value() == "14-04252")
    t = row.inner_text()
    ok("Под позицией: PID → оперативка, всего 1000 кг, осталось, УПД на выбор", "PID 14-04252" in t and "1" in t and "5590 от 12.11.2026" in t, t[:300])
    row.locator('[data-pdoc="5590 от 12.11.2026"]').click(); pg.wait_for_timeout(300)
    ok("Клик по второму УПД — подставился в поле", row.locator('[data-k="supply_doc"]').input_value() == "5590 от 12.11.2026")
    ok("Сообщение: «из текста PDF», «по PID из оперативки: 1»", "из текста PDF" in pg.inner_text("#ocrs") and "по PID из оперативки: 1" in pg.inner_text("#ocrs"), pg.inner_text("#ocrs"))
    # туннель «Новая заявка» (по шагам): тот же PID-блок в позиции
    pg.goto(B + "/?r=2#/requests"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.evaluate("tunReq()"); pg.wait_for_timeout(1200)
    pg.set_input_files("#tqf", F_PEN); pg.wait_for_timeout(8000)
    ok("Туннель: «по PID из оперативки: 1 (поставщик и УПД подставлены)»", "по PID из оперативки: 1" in pg.inner_text("#tqs"), pg.inner_text("#tqs"))
    pg.click("#tunok"); pg.wait_for_timeout(600); pg.click("#tunok"); pg.wait_for_timeout(800)
    tr = pg.locator("#tun [data-tr]").first; tt = tr.inner_text()
    ok("Туннель, позиции: PID → оперативка, осталось, два УПД на выбор", "PID 14-04252" in tt and "осталось" in tt and "5590 от 12.11.2026" in tt and tr.locator('[data-k="supply_doc"]').input_value() == "5512 от 01.11.2026", tt[:300])
    tr.locator('[data-tpdoc="5590 от 12.11.2026"]').click(); pg.wait_for_timeout(300)
    ok("Туннель: клик по УПД — подставился", tr.locator('[data-k="supply_doc"]').input_value() == "5590 от 12.11.2026")
    pg.evaluate("tunClose(true)")
    br.close()
ok("Без JS-ошибок", not errs, errs)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
