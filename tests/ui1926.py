#!/usr/bin/env python3
# VELESSTROY 1.9.26 — скорость: gzip, выборки без total, редкая плановая перезагрузка, копия без сети — догрузкой, напоминания — раз в 5 мин
import json, os, urllib.request, urllib.parse, time, gzip
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def raw(p, tok=None, enc=True):
    r = urllib.request.Request(B + p, headers={**({"Accept-Encoding": "gzip"} if enc else {}), **({"Authorization": tok} if tok else {})})
    x = urllib.request.urlopen(r); return x.headers, x.read()
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
h, b = raw("/")
ok(f"Страница сжата gzip ({len(b)//1024} КБ вместо {len(gzip.decompress(b))//1024} КБ)", h.get("Content-Encoding") == "gzip" and b"<html" in gzip.decompress(b)[:300].lower())
h, b = raw("/", enc=False)
ok("Без поддержки gzip — обычная страница", not h.get("Content-Encoding") and b"<html" in b[:300].lower())
h, b = raw("/api/collections/requests/records?perPage=200", T["admin"])
ok("Ответы API сжаты", h.get("Content-Encoding") == "gzip" and json.loads(gzip.decompress(b))["items"] is not None)
h, b = raw("/api/vs/backup/db", T["admin"])
ok("Перекрёстно: бэкап базы — без сжатия, целый файл SQLite", not h.get("Content-Encoding") and b[:15] == b"SQLite format 3")
for i in range(620):
    api("POST", "/api/collections/suggestions/records", {"field": "t1926", "value": f"Знач {i}", "key": f"t1926|{i}{time.time()}", "count": 1}, SU)
tot = api("GET", "/api/collections/suggestions/records?perPage=1&filter=" + urllib.parse.quote("field='t1926'"), None, T["admin"])["totalItems"]
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    pg = br.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    n = pg.evaluate("all('suggestions','field=\"t1926\"','').then(x=>x.length)")
    ok(f"Выборка больше 500 строк без total: {n} = {tot}", n == tot and tot >= 620)
    n2 = pg.evaluate("all('suggestions','field=\"нет_такого\"','').then(x=>x.length)")
    ok("Пустая выборка — 0", n2 == 0)
    pg.wait_for_timeout(1500)
    ok("Напоминания: тяжёлая часть посчитана и запомнена", pg.evaluate("!!NTF.remAt&&Array.isArray(NTF.rem)"))
    pg.evaluate("NTF.remAt=Date.now()"); c0 = pg.evaluate("NTF.remAt")
    pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500)
    ok("Напоминания: повторная проверка через минуту не грузит заявки заново", pg.evaluate("NTF.remAt") == c0)
    # копия без сети: полная, затем догрузка изменённого
    pg.evaluate("offSnap(true)"); pg.wait_for_timeout(3000)
    rq = api("GET", "/api/collections/requests/records?perPage=1&sort=-created&filter=" + urllib.parse.quote("status='open'"), None, T["admin"])["items"][0]
    full = pg.evaluate("({n:OFF.data.requests.length,i:OFF.data.items.length,f:OFF.data.fullAt})")
    ok("Копия без сети: полная копия сделана", full["n"] > 0 and full["f"])
    api("PATCH", "/api/collections/requests/records/" + rq["id"], {"recipient": "Догрузка-1926"}, SU)
    pg.evaluate("OFF.lastSync=0;offSnap(false)"); pg.wait_for_timeout(2500)
    d = pg.evaluate(f"({{r:(OFF.data.requests.find(x=>x.id==='{rq['id']}')||{{}}).recipient,n:OFF.data.requests.length,f:OFF.data.fullAt}})")
    ok("Копия без сети: догрузилось только изменённое (новое имя, та же полная копия)", d["r"] == "Догрузка-1926" and d["n"] == full["n"] and d["f"] == full["f"], d)
    # перекрёстно: живые обновления — новая заявка появляется без перезагрузки
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2000)
    api("POST", "/api/vs/request/create", {"number": "RT-1926-" + str(int(time.time()))[-5:], "object": "Живой объект", "recipient": "Петров", "items": [{"material": "Песок", "unit": "т", "qty_ordered": "1"}]}, T["kl"])
    pg.wait_for_timeout(4000)
    ok("Перекрёстно: новая заявка пришла сама (realtime), без перезагрузки", "RT-1926-" in pg.locator("#main").inner_text())
    # плановая перезагрузка: при живой связи — без справочников
    CS = []; pg.on("request", lambda r: CS.append(r.url) if "/api/collections/" in r.url else None)
    pg.wait_for_timeout(1500); CS.clear(); pg.evaluate("flushAll(true)"); pg.wait_for_timeout(2500)
    cs = list(CS)
    ok("Плановая перезагрузка: заявки да, справочники (подсказки, пользователи, правила) — нет", any("/requests/" in c for c in cs) and not any(x in c for c in cs for x in ("/suggestions/", "/users/", "/rules/")), cs[:12])
    CS.clear(); pg.evaluate("flushAll()"); pg.wait_for_timeout(2500)
    ok("После возврата на вкладку — всё, включая справочники", any("/suggestions/" in c for c in CS))
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
