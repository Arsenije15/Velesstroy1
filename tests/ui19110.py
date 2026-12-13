#!/usr/bin/env python3
# VELESSTROY 1.9.110 — 💬 Чат склада: вставка переписки (WhatsApp iOS / Android, Telegram), разбор: выдачи → 📥 (кто выдал = автор),
# задачи → 📌 дневник, файлы, повтор не задваивает, слова-задачи в программе, Excel.
# Ukrštanje: 📥 вечерний отчёт (lib19109) — журнал «Чужие» и «⏳ Ждут заявки», 🧠 дневник, 📁 папки, журнал действий, 1.9.107 большие числа.
import json, os, time, zipfile, uuid, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
def form(p, fields, files, tok):
    bd = uuid.uuid4().hex; body = b""
    for k, v in fields.items(): body += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (fn, ct, data) in files: body += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n'.encode() + data + b"\r\n"
    body += f"--{bd}--\r\n".encode()
    r = urllib.request.Request(B + p, data=body, method="POST", headers={"Authorization": tok, "Content-Type": "multipart/form-data; boundary=" + bd})
    try: return json.loads(urllib.request.urlopen(r, timeout=120).read())
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, s="created"): return api("GET", f"/api/collections/{col}/records?perPage=500&sort={s}&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("c110kl", "storekeeper"); VW = user("c110vw", "viewer"); AD = user("c110ad", "admin")
KLID = get("users", 'username = "c110kl"')[0]["id"]
P = "96" + S[-2:]; NA, NB = P + "1", P + "2"
w = api("POST", "/api/vs/foreign/quick", {"text": "\n".join([f"{NA}\tРевизия чугунная Т{S}\t10\tшт\tДёмка", f"{NA}\tХомут Т{S}\t100\tшт\tДёмка"]), "only": True}, KL)
ok("Заготовка: чужая заявка NA (2 поз.)", w.get("made") == {"req": 1, "item": 2}, w)
D1, D2, N3 = "Дёмка" + S, "Трофимов" + S, "Никита" + S
T = "\n".join([f"[13.12.2026, 09:12:33] {D1}: {NA} 1 4 ПЛ 8", f"{NA} поз 2 — 15 шт с Ангар",
    f"[13.12.2026, 09:15] {D2}: завтра проверить остаток арматуры 12 Т{S}",
    "13.12.2026, 10:01 - Кристина: заявка " + NA + " пришла",
    "13.12.2026, 10:02 - Сообщения и звонки защищены сквозным шифрованием",
    f"13.12.2026, 10:05 - {N3}: <Медиафайлы отсутствуют>",
    f"{N3}, [12.12.2026 18:40]", f"выдал {NB} 1 7,5 м", "",
    f"[13.12.2026, 11:00] {D1}: кран на 11 площадке сломан Т{S}"])
pv = api("POST", "/api/vs/chat/preview", {"text": T}, VW); M = pv.get("msgs", []); s = pv.get("sum", {})
ok("Разбор: 6 сообщений (служебная строка WhatsApp пропущена)", len(M) == 6, [(m.get("author"), m.get("text")) for m in M])
ok("Авторы и время из трёх форматов (iOS, Android, Telegram)", [m["author"] for m in M] == [D1, D2, "Кристина", N3, N3, D1] and M[0]["at"] == "2026-12-13 09:12" and M[4]["at"] == "2026-12-12 18:40", [(m["author"], m["at"]) for m in M])
ok("Типы: выдача, задача, ссылка, файл, выдача, сообщение", [m["kind"] for m in M] == ["issue", "task", "ref", "media", "issue", "msg"], [m["kind"] for m in M])
i1 = M[0].get("issues", [])
ok("Строки выдачи: 🟢 NA поз.1 = 4 (ПЛ 8), поз.2 = 15 шт (Ангар); NB → 🔴 ждёт", [(r["pos"], r["qty"], r["src"], r["st"]) for r in i1] == [(1, 4, "ПЛ 8", "ok"), (2, 15, "Ангар", "ok")] and M[4]["issues"][0]["st"] == "wait" and M[4]["issues"][0]["qty"] == 7.5, (i1, M[4].get("issues")))
ok("Итог просмотра: выдачи 2 сообщ. (🟢 2, 🔴 1), задач 1", (s.get("issue"), s.get("ok"), s.get("wait"), s.get("task")) == (2, 2, 1, 1), s)
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
sv = form("/api/vs/chat/save", {"text": T, "mode": "paste", "apply": "1"}, [("f", (f"З-{NA}.pdf", "application/pdf", PDF))], KL)
ok("Отправлено: 6 в чат, выдач записано 2, ждут 1, задач 1, файл 1", (sv.get("saved"), sv.get("wrote"), sv.get("waited"), sv.get("tasks"), sv.get("files")) == (6, 2, 1, 1, 1), sv)
FI = get("foreign_issues", f"number='{NA}'")
ok("Ukrštanje 📥: журнал — кто выдал = автор сообщения, откуда, дата сообщения, заметка «💬 чат»", len(FI) == 2 and all(x["keeper"] == D1 for x in FI) and {x["source"] for x in FI} == {"ПЛ 8", "Ангар"} and FI[0]["date"].startswith("2026-12-13") and "💬 чат" in FI[0]["note"], FI)
PN = [x for x in api("GET", "/api/vs/foreign/pending", None, KL).get("rows", []) if x["number"] == NB]
ok("Ukrštanje ⏳: NB ждёт заявки (7,5 м, кто выдал Никита, дата 12.12)", len(PN) == 1 and PN[0]["qty"] == 7.5 and PN[0]["keeper"] == N3 and PN[0]["date"] == "2026-12-12", PN)
DI = get("diary", f"user='{KLID}' && text ~ 'Т{S}'")
ok("Ukrštanje 🧠: задача в дневнике «📌 сделать» с автором и временем", len(DI) == 1 and DI[0]["cat"] == "todo" and DI[0]["text"].startswith("💬 " + D2 + " (13.12 09:15)"), DI)
L = api("GET", "/api/vs/chat/list?days=3650&q=" + q(S), None, VW)
ok("Список (наблюдатель видит): поиск по коду теста — 5 сообщений, «Что записано» в ответе", len(L.get("rows", [])) == 5 and any(r["result"].get("wrote") == 2 for r in L["rows"]), L)
CM = get("chat_msgs", f"text ~ '{NA}' || text ~ 'Т{S}' || author = '{N3}'", "at")
ok("Файл прикреплён к последнему сообщению", any(m["files"] for m in CM if "сломан" in m["text"]), [(m["text"][:30], m["files"]) for m in CM])
sv2 = form("/api/vs/chat/save", {"text": T, "mode": "paste", "apply": "1"}, [], KL)
ok("Вставили ту же переписку ещё раз — ничего не задвоилось", sv2.get("saved") == 0 and sv2.get("dup") == 6 and len(get("foreign_issues", f"number='{NA}'")) == 2, sv2)
T3 = f"[13.12.2026, 12:00] {D1}: {NA} 1 2 Ангар"
sv3 = form("/api/vs/chat/save", {"text": T3, "apply": "1"}, [], VW)
m3 = get("chat_msgs", f"text = '{NA} 1 2 Ангар'")
ok("Наблюдатель пишет в чат, но не записывает выдачу", sv3.get("saved") == 1 and sv3.get("wrote") == 0 and m3 and m3[0]["status"] == "", (sv3, m3))
ok("Наблюдатель не разносит позже", api("POST", "/api/vs/chat/apply", {"id": m3[0]["id"]}, VW).get("_err") in (401, 403))
ap = api("POST", "/api/vs/chat/apply", {"id": m3[0]["id"]}, KL)
ok("Кладовщик «📥 Разнести» позже — записано 1", ap.get("result", {}).get("wrote") == 1 and get("chat_msgs", f"id='{m3[0]['id']}'")[0]["status"] == "done", ap)
ok("Повторно «Разнести» — нельзя (уже)", api("POST", "/api/vs/chat/apply", {"id": m3[0]["id"]}, KL).get("_err") == 400)
lk = api("GET", "/api/vs/chat/list?days=3650&kind=issue&who=" + q(D1), None, KL)
ok("Фильтр автор + тип «выдачи»", lk.get("rows") and all(r["author"] == D1 and r["kind"] == "issue" for r in lk["rows"]) and D1 in lk.get("authors", []), lk)
# слова-задачи
ok("Слова-задачи меняет только руководитель / админ", api("POST", "/api/vs/chat/cfg", {"task": "привезти"}, KL).get("_err") in (401, 403))
c = api("POST", "/api/vs/chat/cfg", {"task": "привезти, zakaži"}, AD)
p2 = api("POST", "/api/vs/chat/preview", {"text": f"привезти щебень Т{S}"}, KL)
ok("Новое слово «привезти» → задача (без новой версии)", c.get("task") == ["привезти", "zakaži"] and p2["msgs"][0]["kind"] == "task", (c, p2.get("msgs")))
p3 = api("POST", "/api/vs/chat/preview", {"text": f"завтра проверить Т{S}"}, KL)
ok("…а старые слова больше не работают; «↩ Как было» возвращает", p3["msgs"][0]["kind"] == "msg" and "завтра" in api("POST", "/api/vs/chat/cfg", {"reset": 1}, AD).get("task", []), p3["msgs"][0])
# удаление
dm = get("chat_msgs", f"text = 'заявка {NA} пришла'")[0]
ok("✕ удалить сообщение (наблюдатель не может, кладовщик может)", api("POST", "/api/vs/chat/del", {"id": dm["id"]}, VW).get("_err") in (401, 403) and api("POST", "/api/vs/chat/del", {"id": dm["id"]}, KL).get("ok") and not get("chat_msgs", f"id='{dm['id']}'"))
ok("Ukrštanje журнал действий: «💬 Чат: сообщений 6, выдач записано 2…»", any("Чат: сообщений 6, выдач записано 2" in x["summary"] for x in get("activity_log", "action='chat'", "-created")))
p4 = api("POST", "/api/vs/chat/preview", {"text": f"{NA} 1 99999999"}, KL)
ok("Ukrštanje 1.9.107: невозможно большое — ошибка строки, не запись", p4["msgs"][0]["issues"][0]["st"] == "err", p4["msgs"][0])
ok("Пустое сообщение — понятная ошибка", "Пусто" in api("POST", "/api/vs/chat/save", {"text": "  "}, KL).get("_body", ""))

if os.environ.get("NOUI") != "1":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
        pg.goto(B + "/"); pg.fill("#li", "c110kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
        ok("💬 «Чат склада» в меню разделов", pg.query_selector("a[href='#/chat']") is not None)
        pg.goto(B + "/#/chat"); pg.wait_for_timeout(2500)
        ok("Экран «💬 Чат склада» (chat.js), «сразу разнести» включено", pg.query_selector("#cht") is not None and pg.is_checked("#chap"))
        T5 = f"[13.12.2026, 14:00] Вася{S}: {NA} 2 3 ПЛ 8\n[13.12.2026, 14:05] Вася{S}: надо проверить кран Т{S}"
        pg.fill("#cht", T5); pg.wait_for_timeout(2000); t = pg.inner_text("#chpv")
        ok("Просмотр: 2 сообщения, 🟢 выдача, 📌 задача", "Сообщений: 2" in t and "🟢" in t and "задач: 1" in t, t[:400])
        pg.click("#chsend"); pg.wait_for_timeout(2500); t = pg.inner_text("#chres")
        ok("Отправлено: «выдач записано: 1 · задач в дневник: 1», поле очищено", "выдач записано: 1" in t and "задач в дневник: 1" in t and pg.input_value("#cht") == "", t)
        pg.fill("#chq", "Вася" + S); pg.wait_for_timeout(1500); t = pg.inner_text("#chl")
        ok("Лента: сообщения Васи, «📥 записано 1», «📌 в дневнике»", ("Вася" + S) in t and "записано 1" in t and "в дневнике" in t, t[:400])
        with pg.expect_download() as d: pg.click("#chx")
        zz = zipfile.ZipFile(d.value.path()); xs = "".join(zz.read(n).decode() for n in zz.namelist() if n.endswith(".xml"))
        ok("Excel «Чат склада»: автор, сообщение, «записано 1»", "Чат склада" in xs and ("Вася" + S) in xs and "записано 1" in xs)
        pg.fill("#chq", "сломан Т" + S); pg.wait_for_timeout(1500)
        b = pg.query_selector("[data-chr^='zay|']")
        n0 = len(get("inbox_files", "kind='zay'"))
        if b: b.click(); pg.wait_for_timeout(3000)
        ok("Ukrštanje 📁: файл из чата «➜ 📁 Заявки» лёг в папку", b is not None and len(get("inbox_files", "kind='zay'")) == n0 + 1 and "#/inbox/zay" in pg.url, pg.url)
        ok("Bez JS grešaka", not errs, errs)
        br.close()
print(f"\nИТОГ 1.9.110: {sum(1 for _, c in RES if c)} из {len(RES)}")
