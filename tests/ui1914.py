#!/usr/bin/env python3
# VELESSTROY 1.9.14 — поле уведомлений 🔔 в шапке
import json, os, urllib.request
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
sup = api("GET", "/api/collections/suppliers/records?perPage=1", None, T["admin"])["items"]
SUP = sup[0]["name"] if sup else "ООО Тест"
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    def page(u):
        pg = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500); return pg
    pa = page("admin")
    ok("🔔 в шапке у администратора; при первом входе цифры нет", pa.locator("#ntfb").count() == 1 and not pa.locator("#ntfn").is_visible())
    a = api("POST", "/api/vs/skk/act/save", {"number": "N-1", "date": "2026-11-13", "supplier": SUP, "upds": [], "upd_line": "УПД 1", "rows": [{"material": "Кабель", "issue": "Нет паспорта"}, {"material": "Труба", "issue": "Нет маркировки"}]}, T["skk1"])
    ok("Подготовка: акт N-1 составлен (СКК)", a.get("id"), a)
    pa.wait_for_timeout(3000)
    ok("Новый акт → у админа на 🔔 цифра 1", pa.locator("#ntfn").is_visible() and pa.locator("#ntfn").inner_text() == "1", pa.locator("#ntfn").inner_text())
    rows = api("GET", "/api/collections/skk_acts/records/" + a["id"], None, T["admin"])["rows"]
    api("POST", "/api/vs/skk/act/fix", {"act": a["id"], "uids": [r["uid"] for r in rows], "fixed": True, "note": "ok"}, T["skk1"])
    pa.wait_for_timeout(3000)
    ok("Акт закрыт → цифра 2", pa.locator("#ntfn").inner_text() == "2", pa.locator("#ntfn").inner_text())
    pa.click("#ntfb"); pa.wait_for_timeout(500)
    t = pa.locator("#modal").inner_text()
    ok("Поле уведомлений: «Новый акт № N-1» и «Акт закрыт № N-1 … в работе N дн.», отмечены НОВОЕ", "Новый акт № N-1" in t and "Акт закрыт № N-1" in t and "в работе" in t and t.count("НОВОЕ") == 2, t[:400])
    pa.locator("#modal a[href]").first.click(); pa.wait_for_timeout(1500)
    ok("Перекрёстно: клик по уведомлению открывает акт, окно закрыто", "#/skkact/" + a["id"] in pa.url and pa.locator("#modal").count() == 0, pa.url)
    ok("Прочитано → цифры нет", not pa.locator("#ntfn").is_visible())
    pa.reload(); pa.wait_for_timeout(3000)
    ok("После перезагрузки прочитанное не возвращается", not pa.locator("#ntfn").is_visible())
    ps = page("skk1")
    ok("Первый вход на устройстве — старые уведомления не сыплются (цифры нет)", ps.locator("#ntfb").count() == 1 and not ps.locator("#ntfn").is_visible(), ps.locator("#ntfn").inner_text())
    a2 = api("POST", "/api/vs/skk/act/save", {"number": "N-2", "date": "2026-11-13", "supplier": SUP, "upds": [], "upd_line": "УПД 2", "rows": [{"material": "Отвод", "issue": "Ржавчина"}]}, T["skk1"])
    ps.wait_for_timeout(3000); pa.wait_for_timeout(500)
    ok("Свой новый акт составителю не считается, другим — да", not ps.locator("#ntfn").is_visible() and pa.locator("#ntfn").inner_text() == "1", (ps.locator("#ntfn").inner_text(), pa.locator("#ntfn").inner_text()))
    lk = api("POST", "/api/vs/skk/links/create", {"name": "Склад Т", "scope": "sklad", "mode": "view"}, T["admin"])
    pl = br.new_context().new_page(); pl.goto(B + "/?k=" + lk["token"]); pl.wait_for_timeout(2500)
    ok("По ссылке «Склад» 🔔 нет", pl.locator("#ntfb").count() == 0)
    ok("Без ошибок JS", not errs, errs)
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
