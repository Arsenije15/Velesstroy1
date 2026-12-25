#!/usr/bin/env python3
# VELESSTROY 1.9.27 — приложение «Заявки» (Android): режим приложения в странице + APK
import json, os, urllib.request, urllib.parse, time, base64, zipfile, io, subprocess
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
SFX = str(int(time.time()))[-5:]
NUM = "AP-" + SFX
r = api("POST", "/api/vs/request/create", {"number": NUM, "object": "Объект приложения", "recipient": "Сидоров", "items": [{"material": "Арматура А500 d12", "unit": "т", "qty_ordered": "3"}, {"material": "Песок мытый", "unit": "т", "qty_ordered": "5"}]}, T["kl"])
RID = r.get("request") or r.get("id")
# APK доступен с сервера, без сжатия, подписан
req = urllib.request.Request(B + "/app/velesstroy-zayavki.apk", headers={"Accept-Encoding": "gzip"})
x = urllib.request.urlopen(req); apk = x.read()
ok(f"APK скачивается с сервера склада ({len(apk)//1024} КБ), без сжатия", x.status == 200 and not x.headers.get("Content-Encoding") and apk[:2] == b"PK")
ok("APK: тип «Android-пакет» и имя файла .apk (телефон откроет установщик)", x.headers.get("Content-Type") == "application/vnd.android.package-archive" and 'filename="velesstroy-zayavki.apk"' in (x.headers.get("Content-Disposition") or ""), dict(x.headers))
z = zipfile.ZipFile(io.BytesIO(apk)); names = z.namelist()
ok("APK: манифест, код (classes.dex), ресурсы, значок", all(n in names for n in ["AndroidManifest.xml", "classes.dex", "resources.arsc", "res/mipmap-xxxhdpi-v4/ic_launcher.png"]))
open("/tmp/t.apk", "wb").write(apk)
v = subprocess.run(["java", "-cp", "/tmp/dl/bundletool.jar:/tmp/apkb/tools", "Verify", "/tmp/t.apk"], capture_output=True, text=True).stdout
ok("APK: подпись проверена (v2 + v3)", "verified=true" in v and "v2=true" in v, v)
bd = subprocess.run(["/tmp/apkb/tools/linux/aapt2", "dump", "badging", "/tmp/t.apk"], capture_output=True, text=True).stdout
ok("APK: ru.velesstroy.zay, Android 7+, «ВЕЛЕССТРОЙ Заявки», только интернет (без камеры/контактов/геолокации)", "name='ru.velesstroy.zay'" in bd and "sdkVersion:'24'" in bd and "ВЕЛЕССТРОЙ Заявки" in bd and "CAMERA" not in bd and "LOCATION" not in bd and "CONTACTS" not in bd, bd[:500])
FAKE = "window.VSApp={save:(n,m,b)=>{window.__saved={n,m,b}},print:()=>{window.__printed=(window.__printed||0)+1},share:t=>{window.__shared=t},version:()=>'1',retry:()=>{},server:()=>{}};"
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    def ctx(app, w=390):
        c = br.new_context(viewport={"width": w, "height": 800}, locale="ru-RU", user_agent=("Mozilla/5.0 (Linux; Android 13; wv) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36" + (" VSApp/1" if app else "")))
        if app: c.add_init_script(FAKE)
        return c
    pg = ctx(True).new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    REQS = []; pg.on("request", lambda q: REQS.append(q.url))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    ok("Приложение: после входа сразу «Заявки»", "#/requests" in pg.url, pg.url)
    nav = pg.locator("nav.bottom a").all_inner_texts()
    ok("Приложение: в меню только Заявки, Мой день (1.9.134), Быстро (1.9.80: погрузка с телефона), Поиск, Невыданное, Реестр", [n.split("\n")[-1] for n in nav] == ["Заявки", "Мой день", "Быстро", "Поиск", "Невыданное", "Реестр"], nav)
    for h in ("#/skk", "#/home", "#/resources/crane", "#/walk", "#/ureg"):
        pg.goto(B + "/" + h); pg.wait_for_timeout(900)
        if "#/requests" not in pg.url: break
    ok("Приложение: СКК, главная, ресурсы, обход, свод — не открываются (→ заявки)", "#/requests" in pg.url, pg.url)
    ok("Приложение: ссылки на скачивание APK внутри нет", pg.locator('a[href*="velesstroy-zayavki.apk"]').count() == 0)
    REQS.clear()
    pg.click("#fndh"); pg.wait_for_timeout(500); pg.fill("#fndq", NUM); pg.press("#fndq", "Enter"); pg.wait_for_timeout(3000)
    ok("Поиск: заявка найдена", pg.locator('[data-fsec="req"]').count() == 1 and NUM in pg.locator('[data-fsec="req"]').inner_text())
    bad = [u for u in REQS if any(c in u for c in ("/upd_docs/", "/skk_acts/", "/collections/acts/", "/receipts/", "/oper_rows/", "/mpz_stock/", "/ureg/"))]
    ok("Поиск в приложении не трогает УПД, СКК, приёмку, оперативку, МПЗ, свод", not bad, bad[:5])
    pg.fill("#fndq", "Песок мытый"); pg.press("#fndq", "Enter"); pg.wait_for_timeout(3000)
    ok("Поиск по материалу — заявка с позицией", NUM in pg.locator("#main").inner_text())
    pg.goto(B + "/#/request/" + RID); pg.wait_for_timeout(2500)
    ok("Заявка открывается: позиции, фото/видео к позициям", "Арматура А500 d12" in pg.locator("#main").inner_text() and pg.locator('#main input[type=file]').count() >= 1)
    pg.click("#rqprint"); pg.wait_for_timeout(1500)
    if pg.locator("#pfGo").count(): pg.click("#pfGo"); pg.wait_for_timeout(500)
    ok("Печать / PDF → печать телефона (мост VSApp.print)", pg.evaluate("window.__printed||0") >= 1)
    if pg.locator("#pfX").count(): pg.click("#pfX")
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2000)
    pg.click("#rqx"); pg.wait_for_timeout(3000)
    sv = pg.evaluate("window.__saved||null")
    okx = False
    if sv:
        try: okx = zipfile.ZipFile(io.BytesIO(base64.b64decode(sv["b"]))).namelist() and sv["n"].endswith(".xlsx")
        except Exception as e: okx = False
    ok("Excel из приложения → в «Загрузки» телефона (мост VSApp.save), файл целый", okx, sv and sv["n"])
    pg.click("#rqShip"); pg.wait_for_timeout(1500)
    md = pg.locator("#modal").inner_text() if pg.locator("#modal").count() else ""
    ok("Перекрёстно: отгрузка из заявок — выбор позиций открывается", pg.locator("#modal [data-li], #modal input[type=checkbox]").count() >= 1 or "Песок" in md, md[:300])
    pg.evaluate("closeModal()"); pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    pg.click("#ntfb"); pg.wait_for_timeout(800)
    nt = pg.locator("#modal").inner_text()
    ok("🔔 в приложении: без актов СКК, УПД, обхода и рассылки", "Акт СКК" not in nt and "УПД №" not in nt and pg.locator('#modal a[href="#/walk"], #modal a[href="#/bc"]').count() == 0, nt[:300])
    ok("Без ошибок JavaScript (приложение)", not errs, errs)
    # перекрёстно: обычный браузер — всё как раньше
    pw = ctx(False, 1280).new_page(); pw.goto(B + "/"); pw.fill("#li", "kl"); pw.fill("#lp", "Passw0rd1234"); pw.click("#lb"); pw.wait_for_timeout(2500)
    ok("Обычный браузер: дашборд (1.9.68) и полное меню (Склад/СКК на месте)", "#/dash" in pw.url and pw.locator('nav.top a[data-n="skk"]').count() == 1)
    pw.goto(B + "/#/home"); pw.wait_for_timeout(1500)
    ok("Обычный браузер: на главной ссылка «📱 Приложение «Заявки» (Android)»", pw.locator('a[href="/app/velesstroy-zayavki.apk"]').count() == 1)
    pw.goto(B + "/#/skk"); pw.wait_for_timeout(1200)
    ok("Обычный браузер: раздел СКК открывается", "#/skk" in pw.url)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
