#!/usr/bin/env python3
# VELESSTROY 1.9.45 — «Сверка по шифрам» не виснет: общий шифр — понятный отказ, набор не перерисовывает отчёт, кэш списка
import json, os, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
# 300 разных шифров с общим началом — «общий» шифр
P = "ЖК" + S
rows = [{"row_key": f"g45-{S}-{i}", "sheet": "Т", "line_no": i, "omts_no": f"{i}", "project_code": f"{P}.{i:03d}-КЖ", "material": f"Арматура А500С ф{10 + i % 30} партия {i}", "unit": "т", "qty": 1, "qty_issued": 0} for i in range(300)]
imp = "i45" + S
r = api("POST", "/api/vs/archive/import", {"import_id": imp, "rows": rows, "final": True, "file_name": "t45.xlsx", "sheets": ["Т"]}, T["admin"])
ok("Архив с 300 шифрами загружен", not r.get("_err"), r)
t0 = time.time(); L1 = api("GET", "/api/vs/codes/list", None, T["kl"]); t1 = time.time() - t0
t0 = time.time(); L2 = api("GET", "/api/vs/codes/list", None, T["kl"]); t2 = time.time() - t0
ok("Список шифров: второй раз из памяти, тот же самый", L1 == L2 and t2 <= t1 + 0.05, (t1, t2))
ok("Новые шифры есть в списке (кэш обновился после загрузки)", any(c["code"].startswith(P) for c in L1.get("codes", [])))
t0 = time.time(); g = api("GET", "/api/vs/codes/report?code=" + q(P), None, T["kl"]); tg = time.time() - t0
ok("Общий шифр → быстрый понятный отказ с подсказкой точных шифров", g.get("_err") == 400 and "слишком общий" in g["_body"] and P + "." in g["_body"] and tg < 20, (g, tg))
one = api("GET", "/api/vs/codes/report?code=" + q(P + ".007-КЖ"), None, T["kl"])
ok("Точный шифр → отчёт", len(one.get("groups", [])) == 1 and "ф17" in one["groups"][0]["material"], one)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True)
    pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/codes"); pg.wait_for_timeout(2000)
    ok("1.9.53: «Сверка по шифрам» убрана — нет в меню, адрес открывает главную", pg.locator('nav a[data-n="codes"]').count() == 0 and pg.locator("#cdq").count() == 0)
    pg.goto(B + "/#/split"); pg.wait_for_timeout(1500)
    ok("1.9.53: «Поставщики» (распределение по учётчицам) убраны — нет в меню, адрес открывает главную", pg.locator('nav a[data-n="split"]').count() == 0 and pg.locator("#spdz").count() == 0 and pg.locator("nav a").count() > 3)
    br.close()
ok("Без ошибок JS", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
