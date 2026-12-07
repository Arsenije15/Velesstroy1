#!/usr/bin/env python3
# VELESSTROY 1.9.31 — план погрузки: где лежит, чем грузить, вес, машины; память по материалу; печать/Excel/текст; занятый кран
import json, os, urllib.request, urllib.parse, time, datetime
os.environ["no_proxy"] = "*"
import openpyxl
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
S = str(int(time.time()))[-5:]
CR = api("POST", "/api/collections/resources/records", {"name": "Кран КС-" + S, "category": "crane", "qty_total": 1, "unavailable": False}, SU)
now = datetime.datetime.now(datetime.timezone.utc)
api("POST", "/api/collections/reservations/records", {"resource": CR["id"], "qty": 1, "site": "Корпус 5", "purpose": "Монтаж плит", "start": (now - datetime.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S.000Z"), "end": (now + datetime.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S.000Z"), "status": "reserved"}, SU)
MAT = ["Плита перекрытия ПК 60-15 " + S, "Арматура А500С d12 " + S, "Сетка базальтовая " + S, "Фиксатор стульчик 30 мм " + S]
r = api("POST", "/api/vs/request/create", {"number": "PL-" + S, "object": "Корпус Плана", "recipient": "Петров", "items": [{"material": m, "unit": u, "qty_ordered": q} for m, u, q in zip(MAT, ["шт", "т", "м2", "шт"], ["4", "2", "500", "10500"])]}, T["kl"])
RID = r.get("request") or r.get("id")
ok("Подготовка: заявка из 4 позиций, кран занят по брони", RID and CR.get("id"))
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True); c.grant_permissions(["clipboard-read", "clipboard-write"], origin=B)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    pg.goto(B + "/#/request/" + RID); pg.wait_for_timeout(2500)
    pg.click("#shNew"); pg.wait_for_timeout(1500)
    pg.fill("#shv", "КАМАЗ А123ВС 93"); pg.fill("#shv2", "Манипулятор Е555КХ 93"); pg.wait_for_timeout(500)
    rows = pg.locator("#shl [data-pl]")
    ok("Форма отгрузки: у каждой выбранной позиции поля «Где лежит», «Чем грузить», «вес / длина», «Машина»", rows.count() == 4 and pg.locator("#shl [data-pl] select[data-pf=car]").count() == 4)
    ok("«Чем грузить»: в подсказках кран из ресурсов, КМУ, погрузчик, вилочник, вручную", all(x in pg.evaluate("[...document.querySelectorAll('#ldl option')].map(o=>o.value).join('|')") for x in ["Кран КС-" + S, "КМУ", "Погрузчик", "Вилочник", "Вручную"]))
    plan = [("Площадка 3", "Кран КС-" + S, "1,8 т/шт", "1"), ("Ангар 2", "Погрузчик (вилочный)", "", "1"), ("Ангар 2", "Вручную (стропальщики)", "", "1"), ("Ангар 2", "Вручную (стропальщики)", "", "2")]
    for k, (pl, ld, w, car) in enumerate(plan):
        rw = rows.nth(k)
        rw.locator("[data-pf=place]").fill(pl); rw.locator("[data-pf=load]").fill(ld)
        if w: rw.locator("[data-pf=weight]").fill(w)
        rw.locator("select[data-pf=car]").select_option(car)
    pg.click("#mok"); pg.wait_for_timeout(2500)
    sh = api("GET", "/api/collections/request_shipments/records?sort=-created&perPage=1", None, T["kl"])["items"][0]
    ln = sh["lines"]
    ok("Сохранено в отгрузке: место, способ, вес, машина по позициям; две машины", len(ln) == 4 and ln[0]["place"] == "Площадка 3" and ln[0]["load"] == "Кран КС-" + S and ln[0]["weight"] == "1,8 т/шт" and ln[3]["car"] == 2 and sh["cars"] == ["КАМАЗ А123ВС 93", "Манипулятор Е555КХ 93"], (ln, sh.get("cars")))
    mem = api("GET", "/api/collections/load_memory/records?filter=" + urllib.parse.quote(f"material='{MAT[0]}'"), None, T["kl"])["items"]
    ok("Память по материалу: плита → Площадка 3, кран", mem and mem[0]["place"] == "Площадка 3" and mem[0]["load"] == "Кран КС-" + S)
    pg.goto(B + "/#/request/" + RID); pg.wait_for_timeout(2500)
    ok("Карточка отгрузки: кнопка «🗺 План погрузки»", pg.locator(f'[data-shplan="{sh["id"]}"]').count() == 1)
    pg.click(f'[data-shplan="{sh["id"]}"]'); pg.wait_for_timeout(1500)
    v = pg.locator("#plv").inner_text()
    ok("План: «Что нужно» — кран (занят, Монтаж плит) ⚠, погрузчик, вручную", "Что нужно" in v and "Монтаж плит" in v and "Погрузчик" in v and "Вручную" in v, v[:500])
    i_pl3, i_ang = v.find("Площадка 3"), v.find("Ангар 2")
    ok("План машины 1: сначала место с краном (Площадка 3), потом Ангар 2", 0 <= i_pl3 < i_ang, v[:800])
    seg = v[v.find("1. 📍 Ангар 2") if "1. 📍 Ангар 2" in v else v.find("Ангар 2"):]
    ok("На месте — сначала погрузчик, потом вручную", seg.find("Погрузчик") < seg.find("Вручную"), seg[:300])
    ok("Машина 2 (Манипулятор) — свой список с фиксатором", "Машина 2: Манипулятор Е555КХ 93" in v and v.find("Фиксатор") > v.find("Машина 2"), v[-500:])
    # изменить план: перенести фиксатор на машину 1, сохранить
    pg.locator('#pll [data-pl] select[data-pf=car]').nth(3).select_option("1"); pg.wait_for_timeout(300)
    pg.click("#pls"); pg.wait_for_timeout(2000)
    sh2 = api("GET", "/api/collections/request_shipments/records/" + sh["id"], None, T["kl"])
    ok("Изменение плана сохраняется (фиксатор → машина 1)", sh2["lines"][3]["car"] == 1)
    with pg.expect_download() as d: pg.click("#plx")
    d.value.save_as(H + "plan.xlsx"); ws = openpyxl.load_workbook(H + "plan.xlsx")["План погрузки"]
    vals = [[c.value for c in r] for r in ws.iter_rows()]
    flat = json.dumps(vals, ensure_ascii=False, default=str)
    ok("Excel: «Что нужно» + строки по местам с машиной, способом, весом", "ЧТО НУЖНО" in flat and "Площадка 3" in flat and "1,8 т/шт" in flat and "КАМАЗ А123ВС 93" in flat)
    busy = [r for r in ws.iter_rows() if r[0].value == "Кран КС-" + S]
    ok("Excel: занятый кран выделен красным", busy and busy[0][3].fill.fgColor.rgb.endswith("FF0000"), busy and busy[0][3].fill.fgColor.rgb)
    pg.click("#plm"); pg.wait_for_timeout(600)
    t = pg.evaluate("navigator.clipboard.readText()")
    ok("«Отправить текстом» (компьютер): план скопирован текстом", "План погрузки — КАМАЗ А123ВС 93" in t and "1. Площадка 3" in t, t[:200])
    pg.click("#plp"); pg.wait_for_timeout(800)
    ok("Печать / PDF: лист плана", pg.locator("#prt .pfpage").count() == 1 and "План погрузки" in pg.locator("#prt .pfpage").inner_text())
    pg.click("#pfX"); pg.evaluate("closeModal()")
    # второй раз — подставляется из памяти
    r2 = api("POST", "/api/vs/request/create", {"number": "PL2-" + S, "object": "Корпус Плана", "recipient": "Петров", "items": [{"material": MAT[0], "unit": "шт", "qty_ordered": "2"}]}, T["kl"])
    pg.goto(B + "/#/request/" + (r2.get("request") or r2.get("id"))); pg.wait_for_timeout(2500); pg.click("#shNew"); pg.wait_for_timeout(1500)
    ok("Следующая отгрузка того же материала — место и способ подставлены сами", pg.locator("#shl [data-pf=place]").first.input_value() == "Площадка 3" and pg.locator("#shl [data-pf=load]").first.input_value() == "Кран КС-" + S)
    pg.evaluate("closeModal()")
    # перекрёстно: изменение количества в отгрузке не теряет план
    (api("POST", "/api/vs/shipment/update", {"shipment": sh["id"], "lines": [{"item": l["item"], "qty": (1 if k == 0 else l["qty"])} for k, l in enumerate(sh2["lines"])], "reason": "тест", "vehicle": sh2["vehicle"], "driver": "", "hours": 4, "note": ""}, T["kl"]))
    sh3 = api("GET", "/api/collections/request_shipments/records/" + sh["id"], None, T["kl"])
    ok("Перекрёстно: «✏ Изменить» количество — план (место/способ) сохраняется", sh3["lines"][0]["qty"] == 1 and sh3["lines"][0]["place"] == "Площадка 3", sh3["lines"][0])
    ok("Права: СКК план менять не может", api("POST", "/api/vs/shipment/plan", {"shipment": sh["id"], "lines": []}, T["skk1"]).get("_err") == 403)
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
