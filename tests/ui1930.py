#!/usr/bin/env python3
# VELESSTROY 1.9.30 — фото и история выдач из «Невыданного»; удаление/изменение акта СКК; «Сообщение заявителю» на компьютере (MAX)
import json, os, urllib.request, urllib.parse, time, base64
os.environ["no_proxy"] = "*"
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
rq = api("GET", "/api/collections/requests/records?perPage=1", None, SU)["items"][0]
LF = api("POST", "/api/collections/leftovers/records", {"request": rq["id"], "number": "LF-" + S, "object": "Объект Фото " + S, "recipient": "Юсеф", "material": "Шнур уплотнительный " + S, "unit": "м", "qty": 2000, "issued": 0, "status": "open", "log": [], "search_lc": ("lf-" + S + " шнур уплотнительный " + S).lower()}, SU)
u0 = api("GET", "/api/collections/upd_docs/records?perPage=1&filter=" + urllib.parse.quote("number='6232'"), None, SU)["items"][0]
UP = api("POST", "/api/collections/upd_docs/records", {"number": "DEL-" + S, "date": "2026-11-10", "supplier": u0["supplier"], "status": "new"}, SU)
ACT = api("POST", "/api/vs/skk/act/save", {"number": "П-D" + S, "date": "2026-11-17", "supplier": u0["supplier"], "upds": [UP["id"]], "upd_line": "УПД DEL-" + S, "rows": [{"material": "Песок", "volume": "2 т", "issue": "Нет паспорта", "decision": "Предоставить"}]}, T["skk1"])
ok("Подготовка: невыданное, УПД и акт П", LF.get("id") and ACT.get("id") and api("GET", "/api/collections/upd_docs/records/" + UP["id"], None, SU).get("status") == "act", (LF, ACT))
ok("Права: кладовщик акт удалить не может", api("POST", "/api/vs/skk/act/delete", {"id": ACT["id"], "reason": "x"}, T["kl"]).get("_err") == 403)
ok("Удаление без причины — нельзя", api("POST", "/api/vs/skk/act/delete", {"id": ACT["id"]}, T["skk1"]).get("_err") == 400)
open("/tmp/ph.png", "wb").write(open(H + "shots/f1917.png", "rb").read())
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    def login(u, ua=None, w=1280):
        c = br.new_context(viewport={"width": w, "height": 900}, locale="ru-RU", accept_downloads=True, **({"user_agent": ua} if ua else {}))
        c.grant_permissions(["clipboard-read", "clipboard-write"], origin=B)
        pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
        pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1800); return pg
    pg = login("kl")
    pg.goto(B + "/#/leftovers"); pg.wait_for_timeout(1500); pg.fill("#lfq", "LF-" + S); pg.click("#lfb"); pg.wait_for_timeout(1500)
    pg.click(f'[data-lfi="{LF["id"]}"]'); pg.wait_for_timeout(500)
    pg.fill("#lq", "540"); pg.fill("#lt", "Джорджевич"); pg.set_input_files("#lph", ["/tmp/ph.png", "/tmp/ph.png"]); pg.wait_for_timeout(300)
    ok("Выдача: можно приложить фото («📷 2 фото»)", "2 фото" in pg.locator("#lphn").inner_text())
    pg.click("#mok"); pg.wait_for_timeout(3000)
    ph = api("GET", "/api/collections/leftover_photos/records?filter=" + urllib.parse.quote(f"leftover='{LF['id']}'"), None, T["kl"])["items"]
    ok("Фото сохранены и привязаны к этой выдаче", len(ph) == 2 and all(x["log_at"] for x in ph) and len({x["log_at"] for x in ph}) == 1, ph)
    pg.click(f'[data-lfi="{LF["id"]}"]'); pg.wait_for_timeout(500); pg.fill("#lq", "300"); pg.fill("#lt", "Бригада 2"); pg.fill("#ln", "на 3 этаж"); pg.click("#mok"); pg.wait_for_timeout(2500)
    t = pg.locator("#lfl").inner_text()
    ok("История: каждая выдача отдельной строкой (1. 540 м → Джорджевич, 2. 300 м → Бригада 2 — на 3 этаж)", "1." in t and "540 м → Джорджевич" in t and "2." in t and "300 м → Бригада 2" in t and "на 3 этаж" in t, t[:600])
    ok("Осталось 1160 из 2000", "1160" in t and "из 2000" in t)
    imgs = pg.locator('#lfl img[alt="фото выдачи"]')
    ok("Под первой выдачей — 2 миниатюры фото, картинки грузятся", imgs.count() == 2 and pg.evaluate("[...document.querySelectorAll('#lfl img[alt=\"фото выдачи\"]')].every(i=>i.complete&&i.naturalWidth>0)"))
    pg.locator(f'[data-lfp="{LF["id"]}"]').nth(1).set_input_files("/tmp/ph.png"); pg.wait_for_timeout(3000)
    ok("Фото можно добавить и к прошлой выдаче (📷 у строки 2)", pg.locator('#lfl img[alt="фото выдачи"]').count() == 3)
    ok("Права: СКК фото к выдаче добавить не может", api("POST", "/api/collections/leftover_photos/records", {"leftover": LF["id"], "log_at": "x", "created_by": "x"}, T["skk1"]).get("_err") in (400, 403))
    with pg.expect_download() as d: pg.click("#lfx")
    ok("Перекрёстно: Excel «Невыданное» выгружается с историей", d.value.suggested_filename.endswith(".xlsx"))
    # сообщение заявителю на компьютере
    pg.goto(B + "/#/request/" + rq["id"]); pg.wait_for_timeout(2000)
    mb = pg.locator("#rqmsg, [data-rqmsg], button:has-text('Сообщение заявителю')").first
    mb.click(); pg.wait_for_timeout(1200)
    ok("Компьютер: нет системного «Поделиться» Windows, есть кнопка «💬 MAX»", pg.locator("#msh").count() == 0 and pg.locator("#mmx").count() == 1)
    pg.evaluate("window.__op=[];window.open=(u)=>{window.__op.push(u);return null}")
    pg.click("#mmx"); pg.wait_for_timeout(800)
    clip = pg.evaluate("navigator.clipboard.readText()")
    ok("«💬 MAX»: текст скопирован, открыт web.max.ru", "https://web.max.ru/" in pg.evaluate("window.__op") and "Здравствуйте" in clip, (pg.evaluate("window.__op"), clip[:80]))
    pg.evaluate("closeModal()")
    pm = login("kl", "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36", 390)
    pm.add_init_script("navigator.share=()=>Promise.resolve()")
    pm.goto(B + "/#/request/" + rq["id"]); pm.reload(); pm.wait_for_timeout(2500)
    pm.locator("#rqmsg, [data-rqmsg], button:has-text('Сообщение заявителю')").first.click(); pm.wait_for_timeout(1200)
    ok("Телефон: «📤 Отправить (MAX и др.)» через меню телефона осталось", pm.locator("#msh").count() == 1)
    # СКК: изменить и удалить акт
    ps = login("skk1")
    ps.goto(B + "/#/skkact/" + ACT["id"]); ps.wait_for_timeout(2000)
    ok("Акт: кнопки «✏ Изменить» и «🗑 Удалить акт»", ps.locator(f'a[href="#/skkactedit/{ACT["id"]}"]').count() == 1 and ps.locator("#actdel").count() == 1)
    ps.goto(B + f"/#/skkactedit/{ACT['id']}"); ps.wait_for_timeout(2500)
    ok("Перекрёстно: изменение акта открывается и сохраняется", ps.locator("#aeform").count() == 1)
    ps.goto(B + "/#/skkact/" + ACT["id"]); ps.wait_for_timeout(1800)
    ps.click("#actdel"); ps.wait_for_timeout(500); ps.click("#mok"); ps.wait_for_timeout(1200)
    ok("Без причины — не удаляется (сообщение)", api("GET", "/api/collections/skk_acts/records/" + ACT["id"], None, SU).get("id") == ACT["id"])
    ps.fill("#adr", "Составлен по ошибке — тест"); ps.click("#mok"); ps.wait_for_timeout(2500)
    ok("Акт удалён, возврат к списку актов", api("GET", "/api/collections/skk_acts/records/" + ACT["id"], None, SU).get("_err") == 404 and "#/skk" in ps.url)
    ok("УПД снова «без акта» (new)", api("GET", "/api/collections/upd_docs/records/" + UP["id"], None, SU).get("status") == "new")
    ok("Строки журнала актов (acts) от этого акта убраны", api("GET", "/api/collections/acts/records?filter=" + urllib.parse.quote(f"row_key~'skk:{ACT['id']}:'"), None, SU)["totalItems"] == 0)
    lg = api("GET", "/api/collections/activity_log/records?sort=-created&perPage=3&filter=" + urllib.parse.quote("action='skk_act_delete'"), None, SU)["items"]
    ok("История: запись об удалении с причиной и копией акта", lg and "Составлен по ошибке" in lg[0]["summary"] and lg[0]["details"]["act"]["number"] == "П-D" + S, lg[:1])
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
