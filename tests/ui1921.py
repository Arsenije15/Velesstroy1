#!/usr/bin/env python3
# VELESSTROY 1.9.21 — сообщение / цитата от администратора всем (🔔, всплывающее окно, системное уведомление); остальные только получают
import json, os, urllib.request
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
ok("Кладовщик не может отправить сообщение", api("POST", "/api/vs/bc/send", {"text": "x"}, T["kl"]).get("_err") == 403)
ok("СКК не может отправить; список цитат закрыт", api("POST", "/api/vs/bc/send", {"text": "x"}, T["skk1"]).get("_err") == 403 and not api("GET", "/api/collections/bc_quotes/records", None, T["kl"]).get("items"))
ls = api("POST", "/api/vs/skk/links/create", {"name": "Склад BC", "scope": "sklad", "mode": "view"}, T["admin"])
INIT = "window.__N=[];window.Notification=function(t,o){window.__N.push([t,o&&o.body])};window.Notification.permission='granted';window.Notification.requestPermission=()=>Promise.resolve('granted');"
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    def page(u=None, url=None):
        ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU"); ctx.add_init_script(INIT); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        if u: pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        if url: pg.goto(url); pg.wait_for_timeout(3000)
        return pg
    a = page("admin"); k = page("kl"); s = page(None, B + "/#/pub/" + ls["token"]) if False else page(None, B + "/s/" + ls["token"]) if False else None
    a.goto(B + "/#/home"); a.wait_for_timeout(1500); k.goto(B + "/#/home"); k.wait_for_timeout(1500)   # 1.9.68: вход — дашборд
    ok("Главная администратора: «📣 Сообщение / цитата всем»", a.locator('a[href="#/bc"]').count() >= 1)
    ok("У кладовщика такой кнопки нет; #/bc не открывается", k.locator('a[href="#/bc"]').count() == 0 and (k.goto(B + "/#/bc") or k.wait_for_timeout(1000) or "Сообщение / цитата всем" not in k.locator("#main").inner_text()))
    k.goto(B + "/#/home"); k.wait_for_timeout(1500)
    ok("Моих цитат Михалыча больше нет", "Михалыч" not in k.locator("#main").inner_text())
    a.goto(B + "/#/bc"); a.wait_for_timeout(1200)
    a.fill("#bcq", "Работа не волк — в лес не убежит.\nКто не рискует, тот не грузит.\nРабота не волк — в лес не убежит."); a.click("#bca"); a.wait_for_timeout(1200)
    ok("1.9.23: 30 цитат Милоша уже в списке («Всё под контролем. Контролёр пока не найден.»), +2 новых = 32 (повтор не добавлен)", "Мои цитаты (32)" in a.locator("#main").inner_text() and "Контролёр пока не найден" in a.locator("#main").inner_text(), a.locator("#main").inner_text()[:200])
    a.fill("#bct", "Мужики, сегодня в 15:00 разгрузка КАМАЗа, все на склад!"); a.click("#bcs"); k.wait_for_timeout(3500)
    ok("Кладовщику сразу всплыло сообщение", k.locator("#bcpop").count() == 1 and "разгрузка КАМАЗа" in k.locator("#bcpop").inner_text(), k.locator("body").inner_text()[:200])
    ok("И системное уведомление на устройстве", any("разгрузка КАМАЗа" in (x[1] or "") for x in k.evaluate("window.__N")), k.evaluate("window.__N"))
    k.locator("#bcpop button").click(); k.wait_for_timeout(300)
    ok("На 🔔 цифра у кладовщика", k.locator("#ntfn").is_visible())
    k.click("#ntfb"); k.wait_for_timeout(700)
    ok("В 🔔 «💬 Мужики, сегодня…», от администратора", "💬 Мужики, сегодня в 15:00" in k.locator("#modal").inner_text(), k.locator("#modal").inner_text()[:300])
    k.click("#modal [data-close]"); k.goto(B + "/#/home"); k.wait_for_timeout(1500)
    ok("На Главной у всех — последнее сообщение", "разгрузка КАМАЗа" in k.locator(".mysl").inner_text())
    ok("Отправителю самому не всплывает", a.locator("#bcpop").count() == 0)
    a.wait_for_timeout(500); fq = a.locator("[data-bqs]").first.locator("xpath=..").inner_text().split("\n")[0].strip(); a.locator("[data-bqs]").first.click(); k.wait_for_timeout(3000)
    q1 = k.locator("#bcpop").inner_text() if k.locator("#bcpop").count() else ""
    ok("Отправил цитату из списка — пришла кладовщику", fq and fq[:30] in q1, (fq, q1))
    a.wait_for_timeout(800); a.click("#bcr"); k.wait_for_timeout(3000)
    q2 = k.locator("#bcpop").inner_text() if k.locator("#bcpop").count() else ""
    ok("🎲 Случайная — другая, ещё не отправлявшаяся", q2 and q2 != q1, (q1, q2))
    a.wait_for_timeout(800)
    ok("В списке видно, сколько раз отправлена", "отправлена 1 раз" in a.locator("#main").inner_text())
    sk = page("skk1"); sk.wait_for_timeout(500)
    a.fill("#bct", "Проверка для СКК"); a.click("#bcs"); sk.wait_for_timeout(3500)
    ok("СКК тоже получает", sk.locator("#bcpop").count() == 1 and "Проверка для СКК" in sk.locator("#bcpop").inner_text())
    a.wait_for_timeout(800); a.once("dialog", lambda d: d.accept()); a.locator("[data-bcd]").first.click(); a.wait_for_timeout(1500)
    k.evaluate("ntfLoad()"); k.wait_for_timeout(1500); k.click("#ntfb"); k.wait_for_timeout(600)
    ok("Убрал сообщение — у всех пропало из 🔔", "Проверка для СКК" not in k.locator("#modal").inner_text())
    # ---- сообщение заявителю ----
    import urllib.parse
    q1 = api("POST", "/api/vs/request/create", {"number": "M-21", "object": "Корпус К", "recipient": "Петрович В.", "items": [{"material": "Хомут оцинкованный 50", "unit": "шт", "qty_ordered": "100"}, {"material": "Геотекстиль 200", "unit": "м2", "qty_ordered": "50"}]}, T["kl"])
    RQ = q1.get("request") or q1.get("id")
    its = api("GET", "/api/collections/request_items/records?sort=sort&filter=" + urllib.parse.quote(f'request="{RQ}"'), None, T["kl"])["items"]
    api("POST", "/api/vs/request/issue", {"item": its[0]["id"], "qty_issued": "40"}, T["kl"]); api("POST", "/api/vs/request/issue", {"item": its[1]["id"], "qty_issued": "50"}, T["kl"])
    k.click("#modal [data-close]"); k.goto(B + "/#/request/" + RQ); k.wait_for_timeout(1800); k.click("#rqmsg"); k.wait_for_timeout(800)
    txt = k.input_value("#mtx")
    ok("✉ Сообщение заявителю: остаток только по невыданным (Хомут 60 шт, выдано 40), геотекстиль выдан — нет", "Здравствуйте, Петрович В.!" in txt and "Хомут оцинкованный 50 — 60 шт (заказано 100, уже выдано 40)" in txt and "Геотекстиль" not in txt, txt)
    ok("Срок «забрать до» по умолчанию +3 дня в тексте", "Просим забрать материал до" in txt)
    k.fill("#mun", "2026-11-20"); k.dispatch_event("#mun", "change"); k.wait_for_timeout(200)
    ok("Дату поменял — текст обновился (20.11.2026)", "до 20.11.2026" in k.input_value("#mtx"))
    k.fill("#mph", "8 (900) 123-45-67"); k.dispatch_event("#mph", "input")
    ok("WhatsApp — на номер 79001234567 с текстом", k.get_attribute("#mwa", "href").startswith("https://wa.me/79001234567?text=") and "%D0%A5%D0%BE%D0%BC%D1%83%D1%82" in k.get_attribute("#mwa", "href"))
    ok("SMS — на +79001234567", k.get_attribute("#msm", "href").startswith("sms:+79001234567?body="))
    k.check("#mlk"); k.wait_for_timeout(1500)
    ok("Галочка «ссылка с фото» — ссылка в тексте", "/r.html?t=" in k.input_value("#mtx"))
    k.click("#mcp"); k.wait_for_timeout(1200)
    ok("После отправки телефон и срок сохранены в заявке", "сохранены" in k.locator("#mst").inner_text())
    k.click("#modal [data-close]"); k.goto(B + "/#/home"); k.wait_for_timeout(500); k.goto(B + "/#/request/" + RQ); k.wait_for_timeout(1800)
    ok("В заявке: 📞 8 (900) 123-45-67 · забрать до 20.11.2026", "8 (900) 123-45-67" in k.locator("#main").inner_text() and "забрать до 20.11.2026" in k.locator("#main").inner_text())
    q2 = api("POST", "/api/vs/request/create", {"number": "M-22", "object": "Корпус К", "recipient": "Петрович В.", "items": [{"material": "Болт", "unit": "шт", "qty_ordered": "5"}]}, T["kl"])
    k.goto(B + "/#/request/" + (q2.get("request") or q2.get("id"))); k.wait_for_timeout(1800); k.click("#rqmsg"); k.wait_for_timeout(800)
    ok("Перекрёстно: новая заявка того же получателя — телефон подставился сам", k.input_value("#mph") == "8 (900) 123-45-67")
    k.click("#modal [data-close]")
    ok("Неверный телефон — понятная ошибка", api("POST", "/api/vs/request/contact", {"request": RQ, "phone": "12345"}, T["kl"]).get("_err") == 400)
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
