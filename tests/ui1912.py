#!/usr/bin/env python3
# VELESSTROY 1.9.12 — точный поиск чисел, ссылка «Склад», УПД и фото груза в приёмке
import json, os, io, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
img = io.BytesIO(); Image.new("RGB", (900, 700), (90, 120, 60)).save(img, "JPEG"); open("/tmp/g1.jpg", "wb").write(img.getvalue())
# оперативка: «винт 5.5x32» с «50 мм» в служебной колонке (как в жалобе) и правильный «винт 5,5х50 мм»
rows = [{"pid": "132-02017", "name_proj": "Самосверлящий самонарезающий винт 5.5x32 с шайбой EPDM", "supplier": "Энергонефтегаз", "order_no": "заказ 50 мм", "unit": "шт", "qty": 100, "line_no": 2, "sheet": "Л"},
        {"pid": "132-09050", "name_proj": "Винт самонарезающий 5,5х50 мм", "supplier": "Энергонефтегаз", "unit": "шт", "qty": 40, "line_no": 3, "sheet": "Л"},
        {"pid": "132-09150", "name_proj": "Винт 6х150 мм", "supplier": "Энергонефтегаз", "unit": "шт", "qty": 10, "line_no": 4, "sheet": "Л"}]
r = api("POST", "/api/vs/oper/import", {"import_id": "imp191200", "source": "vint.xlsx", "rows": rows, "final": True}, T["admin"])
ok("Подготовка: оперативка с винтами", "_err" not in r, r)
# ---- ссылки «Склад» ----
ok("«Склад»: СКК выдать не может", api("POST", "/api/vs/skk/links/create", {"name": "Склад Петров", "scope": "sklad"}, T["skk1"]).get("_err") == 403)
ok("«СКК»: кладовщик выдать не может", api("POST", "/api/vs/skk/links/create", {"name": "СКК Иванов", "scope": "skk"}, T["kl"]).get("_err") == 403)
sv = api("POST", "/api/vs/skk/links/create", {"name": "Склад просмотр", "scope": "sklad", "mode": "view"}, T["kl"])
sw = api("POST", "/api/vs/skk/links/create", {"name": "Склад работа", "scope": "sklad", "mode": "work"}, T["admin"])
sk = api("POST", "/api/vs/skk/links/create", {"name": "СКК Иванов", "scope": "skk", "mode": "view"}, T["skk1"])
ok("Ссылки созданы (склад: просмотр/работа, СКК)", sv.get("scope") == "sklad" and sw.get("scope") == "sklad" and sk.get("scope") == "skk", (sv, sw, sk))
pv = api("POST", "/api/vs/pub/skk/" + sv["token"]); pw = api("POST", "/api/vs/pub/skk/" + sw["token"])
ok("«Склад»: вход, роли просмотр / кладовщик, scope=sklad", pv["record"]["role"] == "viewer" and pw["record"]["role"] == "storekeeper" and pw["record"]["scope"] == "sklad")
TV, TW = pv["token"], pw["token"]
ok("«Склад»: УПД (новый приход) видны", "items" in api("GET", "/api/collections/upd_docs/records?perPage=1", None, TW))
ok("«Склад»: оперативка и МПЗ видны", "items" in api("GET", "/api/collections/oper_rows/records?perPage=1", None, TW) and "items" in api("GET", "/api/collections/mpz_stock/records?perPage=1", None, TW))
ok("«Склад»: журнал актов несоответствия виден", "items" in api("GET", "/api/collections/acts/records?perPage=1", None, TW))
ok("«Склад»: акты СКК закрыты", api("GET", "/api/collections/skk_acts/records", None, TW).get("_err") == 403)
ok("«Склад»: заявки, ресурсы, задачи закрыты", all(api("GET", "/api/collections/%s/records" % c, None, TW).get("_err") == 403 for c in ["requests", "resources", "topics", "receipts"]))
ok("«Склад»: выдать ссылку нельзя", api("POST", "/api/vs/skk/links/create", {"name": "Ещё кто-то", "scope": "sklad"}, TW).get("_err") == 403)
ok("«Склад»: спецификацию в УПД загрузить нельзя (это СКК)", api("POST", "/api/vs/upd/spec", {"upds": [C["uid"]], "rows": []}, TW).get("_err") == 403)
ok("«СКК»-ссылка: журнал актов виден, оперативка видна", "items" in api("GET", "/api/collections/acts/records?perPage=1", None, api("POST", "/api/vs/pub/skk/" + sk["token"])["token"]))
Lk = api("GET", "/api/vs/skk/links", None, T["kl"]); Ls = api("GET", "/api/vs/skk/links", None, T["skk1"]); La = api("GET", "/api/vs/skk/links", None, T["admin"])
ok("Список: кладовщик видит только «Склад», СКК — только «СКК», админ — все", all(x["scope"] == "sklad" for x in Lk["links"]) and all(x["scope"] == "skk" for x in Ls["links"]) and len(La["links"]) == len(Lk["links"]) + len(Ls["links"]), (len(Lk["links"]), len(Ls["links"]), len(La["links"])))
ok("СКК не может отключить ссылку «Склад»", api("POST", "/api/vs/skk/links/off", {"id": sv["id"]}, T["skk1"]).get("_err") == 403)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    errs = []
    # ---- точный поиск ----
    pg = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1500)
    cases = [("винт 50 мм", "Самосверлящий винт 5.5x32 с шайбой", False), ("винт 50 мм", "Винт самонарезающий 5,5х50 мм", True), ("винт 50 мм", "Винт 6х150 мм", False),
             ("50", "Отвод 5.50", False), ("5,5х32", "винт 5.5x32", True), ("фланец 159", "Фланец 159х4,5 ст.20", True), ("159", "Фланец 1590", False), ("5.5", "винт 5,5х50", True), ("57", "Отвод 90, 57х3,5", True)]
    got = [pg.evaluate("([q,t])=>wmatch(q,t)", [q, t]) for q, t, _ in cases]
    ok("Поиск: число только целым числом (9 случаев: 50 ≠ 150 / 5.50, 5,5 = 5.5, слова в любом порядке)", got == [c[2] for c in cases], list(zip([c[0] + " | " + c[1] for c in cases], got)))
    pg.goto(B + "/#/oper"); pg.wait_for_timeout(1500)
    pg.fill("#opq", "винт 50 мм"); pg.click("#opb"); pg.wait_for_timeout(1500)
    t = pg.locator("#opl").inner_text()
    ok("Оперативка: «винт 50 мм» → только 5,5х50 (без 5.5x32 и 6х150)", "132-09050" in t and "132-02017" not in t and "132-09150" not in t and "Найдено 1" in t, t[:300])
    pg.fill("#opq", "винт"); pg.click("#opb"); pg.wait_for_timeout(1500)
    ok("Оперативка: «винт» → все три", all(x in pg.locator("#opl").inner_text() for x in ["132-02017", "132-09050", "132-09150"]))
    # ---- приёмка: УПД и фото груза ----
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1200)
    ok("Приёмка: кнопки «📄 УПД» и «📷 Фото груза» рядом с номером УПД", pg.locator("#nf label", has_text="УПД").count() >= 1 and pg.locator("#nfc").count() == 1 and pg.locator("#nfu").count() == 1)
    pg.fill("#nu", "77001"); pg.fill("#ns", "ООО Тест Приёмка")
    pg.set_input_files("#nfu", "/tmp/g1.jpg"); pg.set_input_files("#nfc", ["/tmp/g1.jpg", "/tmp/g1.jpg"]); pg.wait_for_timeout(300)
    ok("Приёмка: выбранные файлы видны (1 УПД + 2 фото)", pg.locator("#nfp .pill").count() == 3)
    pg.locator("#nfp [data-nfx]").last.click(); pg.wait_for_timeout(200)
    ok("Приёмка: лишнее фото убирается", pg.locator("#nfp .pill").count() == 2)
    pg.click("#nb"); pg.wait_for_timeout(3000)
    rid = pg.url.split("#/receipt/")[-1] if "#/receipt/" in pg.url else ""
    at = api("GET", "/api/collections/attachments/records?filter=" + urllib.parse.quote(f'receipt="{rid}"'), None, T["admin"]) if rid else {}
    kinds = sorted(x["kind"] for x in at.get("items", []))
    ok("Приёмка: создана, к ней прикреплены УПД (документ) и фото груза", rid and kinds == ["document", "material"], (pg.url, kinds))
    ok("Перекрёстно: файлы видны на странице приёмки", pg.locator("#main img").count() >= 2 or "Фото" in pg.locator("#main").inner_text())
    # ---- UI ссылки «Склад» ----
    p2 = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU").new_page(); p2.on("pageerror", lambda e: errs.append(str(e)))
    p2.goto(B + "/?k=" + sw["token"]); p2.wait_for_timeout(2500)
    ok("UI «Склад»: заголовок «Склад», в меню один пункт «Склад»", p2.locator("#main h1").first.inner_text().strip() == "Склад" and len(p2.locator("nav.top a").all()) == 1 and "СКЛАД" in p2.locator("nav.top").inner_text().upper(), (p2.locator("#main h1").first.inner_text(), p2.locator("nav.top").inner_text()))
    tabs = [b.inner_text() for b in p2.locator("[data-skt]").all()]
    ok("UI «Склад»: вкладки — Новый приход, Оперативка, МПЗ, Журнал актов", tabs == ["Новый приход", "Оперативка", "МПЗ", "Журнал актов"], tabs)
    ok("UI «Склад»: открыт «Новый приход»", "Свежий приход" in p2.locator("#skkb").inner_text() or "Прихода пока нет" in p2.locator("#skkb").inner_text())
    p2.locator('[data-skt="jact"]').click(); p2.wait_for_timeout(1500)
    ok("UI «Склад»: журнал актов открывается", p2.locator("#afq").count() == 1)
    p2.locator('[data-skt="oper"]').click(); p2.wait_for_timeout(1500)
    p2.fill("#opq", "винт 50 мм"); p2.click("#opb"); p2.wait_for_timeout(1500)
    ok("UI «Склад»: поиск в оперативке «винт 50 мм» → 1", "Найдено 1" in p2.locator("#opl").inner_text())
    for h in ["#/skkact/x", "#/requests", "#/topics", "#/updedit/new"]:
        p2.goto(B + "/" + h); p2.wait_for_timeout(700)
    ok("UI «Склад»: акты СКК и другие разделы → назад на «Склад»", p2.url.endswith("#/skk"), p2.url)
    ok("UI «Склад»: кнопки выдачи ссылок нет", p2.locator("#skkln").count() == 0)
    # кладовщик выдаёт ссылку «Склад» через окно
    p3 = br.new_context(viewport={"width": 1280, "height": 900}).new_page(); p3.on("pageerror", lambda e: errs.append(str(e)))
    p3.goto(B + "/"); p3.fill("#li", "kl"); p3.fill("#lp", "Passw0rd1234"); p3.click("#lb"); p3.wait_for_timeout(1500)
    p3.goto(B + "/#/skk"); p3.wait_for_timeout(1500); p3.click("#skkln"); p3.wait_for_timeout(800)
    opts = [o.get_attribute("value") for o in p3.locator("#sks option").all()]
    ok("UI кладовщик: в окне страницы «Склад», «Склад: заявки» и «ОМТС» (без СКК) — 1.9.62", opts == ["sklad", "zay", "omts"], opts)
    p3.fill("#skn", "Бригада Петрова"); p3.click("#skc"); p3.wait_for_timeout(1200)
    ok("UI кладовщик: ссылка «Склад» выдана", "Бригада Петрова" in p3.locator("#modal").inner_text() and "СКЛАД" in p3.locator("#modal").inner_text())
    ok("Без ошибок JS", not errs, errs)
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
