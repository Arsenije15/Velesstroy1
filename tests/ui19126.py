#!/usr/bin/env python3
# VELESSTROY 1.9.126 — «📎 Файлы для Claude»: несколько файлов → текст на сервере → один пакет («Копировать» / «Поделиться» / .txt).
# Ukrštanje: файлы из «📝 Текст из файла» (1.9.96) видны и в пакете; после обновления страницы список на месте; чужие файлы не видны;
# журнал действий; на телефоне (390 px) окно открывается, «Поделиться» без поддержки → скачивается .txt.
import json, os, glob, time, uuid, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None, files=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if files:
        bnd = uuid.uuid4().hex; parts = []
        for k, (fn, content, ct) in files.items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (bnd, k, fn, ct)).encode() + content + b"\r\n")
        parts.append(("--%s--\r\n" % bnd).encode()); data = b"".join(parts); h["Content-Type"] = "multipart/form-data; boundary=" + bnd
    elif b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=600).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:800]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL, KL2, VW = user("t125kl", "storekeeper"), user("t125kl2", "storekeeper"), user("t125vw", "viewer")
UP = "/mnt/user-data/uploads/"
F7137 = (glob.glob(UP + "4635c867-*.pdf") + glob.glob(H + "7137*.pdf"))[0]
F7087 = (glob.glob(UP + "c216a805-*.pdf") + glob.glob(UP + "2693a385-*.pdf"))[0]
def up(content, name, ct, tok=KL): return api("POST", "/api/vs/totext", None, tok, files={"f": (name, content, ct)})

# ---------- 1) сервер: свой список, пакет, чужое не видно ----------
a = up(open(F7137, "rb").read(), "7137_НЭЛТ1.pdf", "application/pdf")
time.sleep(1.1); b = up("Привет, это заметка для Claude: УПД 6232".encode(), "заметка.txt", "text/plain")
c = up(open(F7087, "rb").read(), "7087_ОВиК1.pdf", "application/pdf", KL2)
L1 = api("GET", "/api/vs/toclaude/list?days=14", None, KL).get("items", [])
names = [x["fname"] for x in L1]
ok("Список «Файлы для Claude»: свои файлы за 14 дней, новые сверху", names[:2] == ["заметка.txt", "7137_НЭЛТ1.pdf"], names)
ok("Чужой файл (другой кладовщик) в моём списке не виден", "7087_ОВиК1.pdf" not in names, names)
ok("В строке — страницы, способ чтения и число знаков", any(x["fname"] == "7137_НЭЛТ1.pdf" and x["pages"] == 1 and x["how"] == "текст из PDF" and x["chars"] > 100 for x in L1), L1[:2])
P = api("POST", "/api/vs/toclaude/pack", {"ids": [b["id"], a["id"]]}, KL)
t = P.get("text", "")
ok("Пакет: заголовок «ПАКЕТ ДЛЯ CLAUDE … файлов: 2», файлы по порядку добавления", t.startswith("=== ПАКЕТ ДЛЯ CLAUDE") and "файлов: 2" in t and t.find("--- 1/2 · 7137_НЭЛТ1.pdf") < t.find("--- 2/2 · заметка.txt") and t.find("--- 1/2") > 0, t[:300])
ok("Пакет содержит текст файлов (7137 из PDF и заметку)", "7137" in t and "УПД 6232" in t and P.get("n") == 2 and P.get("chars") == len(t), (P.get("n"), P.get("chars")))
ok("Чужой файл в пакет не попадает (400)", api("POST", "/api/vs/toclaude/pack", {"ids": [c["id"]]}, KL).get("_err") == 400)
ok("Пустой выбор — понятная ошибка", "Отметьте" in api("POST", "/api/vs/toclaude/pack", {"ids": []}, KL).get("_msg", ""))
ok("Зритель (viewer) — нет доступа", api("GET", "/api/vs/toclaude/list", None, VW).get("_err") == 403)
lg = get("activity_log", 'action = "toclaude"')
ok("Журнал действий: «📎 Файлы для Claude: пакет из 2 файлов»", any("пакет из 2 файлов" in x["summary"] for x in lg), [x["summary"] for x in lg[-2:]])

# ---------- 2) страница: компьютер (несколько файлов сразу) и телефон ----------
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True); ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=B)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "t125kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500)
    ok("«Инструменты»: кнопка «📎 Файлы для Claude» рядом с «📝 Текст из файла»", pg.locator("#tlCl").count() == 1 and "Файлы для Claude" in pg.locator("#tlCl").inner_text())
    pg.click("#tlCl"); pg.wait_for_selector("#tcl", timeout=10000); pg.wait_for_timeout(800)
    ok("Окно открыто, сегодняшние файлы уже отмечены", pg.locator("#tcl input:checked").count() >= 2, pg.locator("#tcl").inner_text()[:300])
    pg.set_input_files("#tcf", [{"name": "zap1.txt", "mimeType": "text/plain", "buffer": "Заявка 7301 кабель 50 м".encode()},
                                {"name": "zap2.txt", "mimeType": "text/plain", "buffer": "Заявка 7302 труба 20 м".encode()}])
    pg.wait_for_selector("text=Прочитано: 2", timeout=120000); pg.wait_for_timeout(500)
    ok("Несколько файлов сразу: «✅ Прочитано: 2», оба в списке и отмечены", "zap1.txt" in pg.locator("#tcl").inner_text() and "zap2.txt" in pg.locator("#tcl").inner_text() and pg.locator("#tcl input:checked").count() >= 4)
    pg.click("#tccp"); pg.wait_for_timeout(1500)
    clip = pg.evaluate("navigator.clipboard.readText()")
    ok("«📋 Копировать пакет»: в буфере пакет со всеми отмеченными (7137 и обе заявки)", clip.startswith("=== ПАКЕТ ДЛЯ CLAUDE") and "Заявка 7301" in clip and "Заявка 7302" in clip and "7137_НЭЛТ1.pdf" in clip, clip[:200])
    with pg.expect_download() as d: pg.click("#tcdl")
    txt = open(d.value.path(), encoding="utf-8-sig").read()
    ok("«⬇ Скачать .txt»: файл «для_claude_ДД.ММ.ГГГГ.txt» с тем же пакетом", d.value.suggested_filename.startswith("для_claude_") and txt == clip, d.value.suggested_filename)
    pg.locator("#tcl input[type=checkbox]").first.uncheck(); pg.wait_for_timeout(300)
    ok("Снять отметку — счётчик «Отмечено» меняется", "Отмечено:" in pg.locator("#tcsum").inner_text())
    pg.reload(); pg.wait_for_timeout(2500); pg.goto(B + "/#/tools"); pg.wait_for_timeout(1200); pg.click("#tlCl"); pg.wait_for_selector("#tcl", timeout=10000); pg.wait_for_timeout(800)
    ok("Ukrštanje: после обновления страницы файлы на месте (сервер, не телефон)", "zap2.txt" in pg.locator("#tcl").inner_text())
    pg.click("#modal [data-close]"); pg.wait_for_timeout(400); pg.goto(B + "/#/tools"); pg.wait_for_timeout(1200); pg.click("#tlTxt"); pg.wait_for_timeout(1500)
    ok("Ukrštanje: «📝 Текст из файла» показывает последний файл из «Файлы для Claude»", "zap2.txt" in pg.locator("#txi").inner_text(), pg.locator("#txi").inner_text())
    ok("Нет ошибок JavaScript (компьютер)", not errs, errs)
    # телефон: 390 px, «Поделиться» без поддержки → скачивание .txt
    m = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, accept_downloads=True); mp = m.new_page(); merr = []; mp.on("pageerror", lambda e: merr.append(str(e)))
    mp.add_init_script("try{delete Navigator.prototype.share;delete Navigator.prototype.canShare}catch(e){}")
    mp.goto(B + "/"); mp.fill("#li", "t125kl"); mp.fill("#lp", "Passw0rd1234"); mp.click("#lb"); mp.wait_for_timeout(2500)
    mp.evaluate("toClaude()"); mp.wait_for_selector("#tcl", timeout=10000); mp.wait_for_timeout(800)
    bb = mp.locator("#tcsh").bounding_box()
    ok("Телефон 390 px: окно открыто, кнопка «📤 Поделиться» на экране", bb is not None and bb["x"] >= 0 and bb["x"] + bb["width"] <= 392, bb)
    with mp.expect_download() as d2: mp.click("#tcsh")
    ok("«Поделиться» там, где нельзя, — скачивается .txt (ничего не теряется)", d2.value.suggested_filename.endswith(".txt"))
    ok("Нет ошибок JavaScript (телефон)", not merr, merr)
    br.close()

npass = sum(1 for _, c in RES if c); print(f"ИТОГ 1.9.126: {npass}/{len(RES)} passed")
