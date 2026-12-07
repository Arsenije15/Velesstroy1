#!/usr/bin/env python3
# VELESSTROY 1.9.15 — УПД боком, ссылка «Склад: заявки» + проверка на акт, невыданное, правка отгрузки, напоминания, 7 дней
import json, os, sys, io, sqlite3, uuid, urllib.request, urllib.parse, importlib.util, datetime
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
B = "http://127.0.0.1:8099"
C = json.load(open("/home/claude/pbtest/ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)
def api(m, p, b=None, tok=None, files=None):
    h = {"Authorization": tok} if tok else {}
    data = None
    if files:
        bnd = uuid.uuid4().hex; parts = []
        for k, v in (b or {}).items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (bnd, k, v)).encode())
        for k, (fn, content, ct) in files.items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (bnd, k, fn, ct)).encode() + content + b"\r\n")
        parts.append(("--%s--\r\n" % bnd).encode()); data = b"".join(parts); h["Content-Type"] = "multipart/form-data; boundary=" + bnd
    elif b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
me = lambda tok: api("POST", "/api/collections/users/auth-refresh", None, tok)["record"]["id"]
jb = io.BytesIO(); Image.new("RGB", (600, 400), (100, 100, 100)).save(jb, "JPEG"); JPG = jb.getvalue(); open("/tmp/g2.jpg", "wb").write(JPG)
# ---- 1. УПД положен боком ----
sp = importlib.util.spec_from_file_location("o", "/home/claude/arsenije15/velesstroy1/pb_hooks/ocr_upd.py"); m = importlib.util.module_from_spec(sp); sys.argv = ["x"]; sp.loader.exec_module(m)
import subprocess
d = json.loads(subprocess.run(["python3", "/home/claude/arsenije15/velesstroy1/pb_hooks/ocr_upd.py", "/mnt/user-data/uploads/8e627161-__-4433_12.11.2026.pdf"], capture_output=True, timeout=300).stdout)
its = d.get("items", [])
ok("УПД УТ-4433 (лист боком): №, поставщик, 1 позиция «Гидроизоляция Техноэласт ЭПП» 2440 м2, сумма сошлась", d["header"].get("number") == "УТ-4433" and len(its) == 1 and "Техноэласт" in its[0]["name"] and its[0]["qty"] == 2440 and d["check"].get("sum_ok"), (d["header"], its, d["check"]))
# ---- 2. проверка «есть акт» ----
sup = api("GET", "/api/collections/suppliers/records?perPage=1", None, T["admin"])["items"][0]["name"]
act = api("POST", "/api/vs/skk/act/save", {"number": "A-77", "date": "2026-11-13", "supplier": sup, "upds": [], "upd_line": "УПД 1", "rows": [{"material": "Кабель КВВГЭнг(А)-LS 4х2.5", "issue": "Нет паспорта"}]}, T["skk1"])
r = api("POST", "/api/vs/actcheck", {"names": ["Кабель КВВГЭнг(А)-LS 4х2.5 (м)", "Труба стальная 57х3"]}, T["kl"])
ok("Проверка на акт: кабель → акт A-77, труба → нет", r.get("results") and r["results"][0] and r["results"][0][0]["no"] == "A-77" and r["results"][1] == [], r)
# ---- 3. ссылка «Склад: заявки» ----
ok("Ссылку «Склад: заявки» не выдаёт СКК", api("POST", "/api/vs/skk/links/create", {"name": "Коллега", "scope": "zay"}, T["skk1"]).get("_err") == 403)
lz = api("POST", "/api/vs/skk/links/create", {"name": "Петров склад", "scope": "zay", "mode": "work"}, T["kl"])
pz = api("POST", "/api/vs/pub/skk/" + lz["token"]); TZ = pz["token"]
ok("Вход по ссылке: роль кладовщик, scope=zay", pz["record"]["role"] == "storekeeper" and pz["record"]["scope"] == "zay", pz.get("record"))
rz = api("POST", "/api/vs/request/create", {"number": "Z-1", "object": "Корпус А2", "recipient": "Бригада Петрова", "items": [{"material": "Кабель КВВГЭнг(А)-LS 4х2.5", "unit": "м", "qty_ordered": "100"}]}, TZ)
ok("Коллега создаёт свою заявку", rz.get("request") or rz.get("id"), rz)
lst = api("GET", "/api/collections/requests/records?perPage=200", None, TZ)
ok("Коллега видит только свои заявки", lst.get("totalItems") == 1 and lst["items"][0]["number"] == "Z-1", lst.get("totalItems"))
alln = api("GET", "/api/collections/requests/records?perPage=1", None, T["admin"])
ok("Админ видит заявку коллеги в общем списке", any(x["number"] == "Z-1" for x in api("GET", "/api/collections/requests/records?perPage=500", None, T["admin"])["items"]))
ok("Коллеге: ресурсы видны, журнал актов виден, оперативка видна", all("items" in api("GET", "/api/collections/%s/records?perPage=1" % c, None, TZ) for c in ["resources", "acts", "oper_rows", "mpz_stock"]))
ok("Коллеге закрыто: выдача, приёмка, акты СКК, невыданное, пользователи-ссылки", api("POST", "/api/vs/request/issue", {"item": "x", "qty_issued": 1}, TZ).get("_err") == 403 and all(api("GET", "/api/collections/%s/records" % c, None, TZ).get("_err") == 403 for c in ["receipts", "skk_acts", "leftovers", "topics"]))
ok("Коллеге проверка на акт работает", api("POST", "/api/vs/actcheck", {"names": ["Кабель КВВГЭнг(А)-LS 4х2.5"]}, TZ)["results"][0][0]["no"] == "A-77")
# ---- 4. невыданное ----
rq = api("POST", "/api/vs/request/create", {"number": "L-1", "object": "Корпус Б", "recipient": "Иванов", "items": [{"material": "Труба 57х3,5", "unit": "м", "qty_ordered": "100"}, {"material": "Отвод 90 57х3,5", "unit": "шт", "qty_ordered": "10"}]}, T["kl"])
RID = rq.get("request") or rq.get("id")
items = api("GET", "/api/collections/request_items/records?filter=" + urllib.parse.quote(f'request="{RID}"') + "&sort=sort", None, T["admin"])["items"]
api("POST", "/api/vs/request/issue", {"item": items[0]["id"], "qty_issued": "60"}, T["kl"])
# ---- 5. отгрузка: правка ----
sh = api("POST", "/api/vs/shipment/create", {"request": "", "lines": [{"item": items[0]["id"], "qty": "40"}, {"item": items[1]["id"], "qty": "10"}], "steps": ["Погрузка"], "vehicle": "КАМАЗ 216", "driver": "Хамид"}, T["kl"])
SID = sh.get("shipment")
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    def page(u=None, url=None):
        pg = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True).new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        if u: pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        if url: pg.goto(url); pg.wait_for_timeout(2500)
        return pg
    pk = page("kl")
    pk.goto(B + "/#/request/" + RID); pk.wait_for_timeout(2000)
    pk.locator(f'[data-shx="edit"][data-sh="{SID}"]').click(); pk.wait_for_timeout(500)
    pk.fill("#sev", "КАМАЗ 216 А123"); pk.locator('[data-sex="1"]').click(); pk.fill("#ser", "отвод не поместился"); pk.click("#modal #mok"); pk.wait_for_timeout(1500)
    s1 = api("GET", "/api/collections/request_shipments/records/" + SID, None, T["admin"])
    ok("Отгрузка (готовится): машина изменена, отвод снят — осталась 1 позиция", s1["vehicle"] == "КАМАЗ 216 А123" and len(s1["lines"]) == 1 and s1["lines"][0]["qty"] == 40, (s1["vehicle"], s1["lines"]))
    lg = api("GET", "/api/collections/activity_log/records?sort=-created&perPage=1&filter=" + urllib.parse.quote('action="shipment_edit"'), None, T["admin"])["items"]
    ok("Изменение отгрузки — в журнале с причиной", lg and "отвод не поместился" in json.dumps(lg[0], ensure_ascii=False), lg[0] if lg else "")
    # отправить и доставить с записью выдачи
    api("POST", "/api/collections/request_files/records", {"request": RID, "kind": "shipment", "uploaded_by": me(T["kl"]), "shipment": SID}, T["kl"], files={"file": ("a.jpg", JPG, "image/jpeg")})
    api("POST", "/api/vs/request/shipment/action", {"shipment": SID, "action": "send"}, T["kl"])
    api("POST", "/api/vs/request/shipment/action", {"shipment": SID, "action": "deliver", "issue": [{"item": items[0]["id"], "qty": 40}]}, T["kl"])
    q0 = api("GET", "/api/collections/request_items/records/" + items[0]["id"], None, T["admin"])["qty_issued"]
    ok("Доставлено: выдано 60+40=100", q0 == 100, q0)
    ok("Доставленную отгрузку кладовщик менять не может", api("POST", "/api/vs/shipment/update", {"shipment": SID, "vehicle": "X", "lines": [{"item": items[0]["id"], "qty": 30}]}, T["kl"]).get("_err") == 403)
    r5 = api("POST", "/api/vs/shipment/update", {"shipment": SID, "vehicle": "КАМАЗ 216 А123", "lines": [{"item": items[0]["id"], "qty": 30}], "reason": "10 м вернули"}, T["admin"])
    q1 = api("GET", "/api/collections/request_items/records/" + items[0]["id"], None, T["admin"])["qty_issued"]
    ok("Доставленную меняет админ: 40 → 30, выданное в заявке 100 → 90", r5.get("changed") and q1 == 90, (r5, q1))
    # закрыть с невыданным
    api("POST", "/api/collections/request_files/records", {"request": RID, "kind": "close", "uploaded_by": me(T["kl"])}, T["kl"], files={"file": ("c.jpg", JPG, "image/jpeg")})
    pk.goto(B + "/#/request/" + RID); pk.wait_for_timeout(2000); pk.click("#rqclose"); pk.wait_for_timeout(800); pk.click("#tunform"); pk.wait_for_timeout(600)
    ok("Закрытие: предложено «Невыданное — в отдельный список», 2 позиции отмечены", pk.locator("#cclo").is_checked() and pk.locator("[data-lo]:checked").count() == 2)
    pk.fill("#ccm", "остаток выдадим потом"); pk.click("#modal #mok"); pk.wait_for_timeout(2500)
    lf = api("GET", "/api/collections/leftovers/records?filter=" + urllib.parse.quote(f'request="{RID}"') + "&sort=material", None, T["admin"])["items"]
    ok("Невыданное: 2 позиции (труба 10 м, отвод 10 шт)", sorted((x["material"], x["qty"]) for x in lf) == [("Отвод 90 57х3,5", 10), ("Труба 57х3,5", 10)], [(x["material"], x["qty"]) for x in lf])
    pk.goto(B + "/#/requests"); pk.wait_for_timeout(2000)
    ok("На странице заявок — «📦 Невыданное по заявкам» с числом 2", "Невыданное по заявкам" in pk.locator("#main").inner_text() and pk.locator('a[href="#/leftovers"] .pill').inner_text() == "2", pk.locator("#main").inner_text()[:300])
    pk.goto(B + "/#/leftovers"); pk.wait_for_timeout(1500)
    t = pk.locator("#main").inner_text()
    ok("Список невыданного: сгруппировано по объекту «Корпус Б», видно «осталось»", "Корпус Б" in t and "Труба 57х3,5" in t and "Отвод 90" in t, t[:400])
    tid = [x for x in lf if x["material"].startswith("Труба")][0]["id"]
    pk.locator(f'[data-lfi="{tid}"]').click(); pk.wait_for_timeout(400); pk.fill("#lq", "4"); pk.fill("#lt", "Бригада 5"); pk.click("#modal #mok"); pk.wait_for_timeout(1500)
    x = api("GET", "/api/collections/leftovers/records/" + tid, None, T["admin"])
    ok("Выдано без заявки 4 м → осталось 6, история «Бригада 5»", x["issued"] == 4 and x["status"] == "open" and x["log"][0]["to"] == "Бригада 5", x)
    ok("Больше остатка выдать нельзя", api("POST", "/api/vs/leftover/issue", {"id": tid, "qty": 7, "to": "Б"}, T["kl"]).get("_err") == 400)
    api("POST", "/api/vs/leftover/issue", {"id": tid, "qty": 6, "to": "Бригада 5"}, T["kl"])
    ok("Выдали всё → позиция закрыта", api("GET", "/api/collections/leftovers/records/" + tid, None, T["admin"])["status"] == "done")
    pk.goto(B + "/#/leftovers"); pk.wait_for_timeout(1500)
    with pk.expect_download() as dl: pk.click("#lfx")
    dl.value.save_as("/home/claude/pbtest/shots/left.xlsx")
    import openpyxl
    ws = openpyxl.load_workbook("/home/claude/pbtest/shots/left.xlsx").active
    ok("Excel невыданного: таблица с цветом, отвод 10 шт к выдаче", ws["A1"].value == "НЕВЫДАННОЕ ПО ЗАЯВКАМ" and ws["B5"].value == "Отвод 90 57х3,5" and ws["D5"].value == 10 and ws["D5"].fill.fgColor.rgb not in (None, "00000000"), (ws["B5"].value, ws["D5"].value))
    # ---- 6. напоминание в заметке + 7 дней ----
    past = (datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(minutes=2)).isoformat() + "Z"
    rq2 = api("POST", "/api/vs/request/create", {"number": "R-7", "object": "Корпус В", "recipient": "Сидоров", "items": [{"material": "Песок", "unit": "т", "qty_ordered": "5"}]}, T["kl"])
    R2 = rq2.get("request") or rq2.get("id")
    api("POST", "/api/vs/request/note", {"request": R2, "text": "Позвонить поставщику песка", "remind_at": past}, T["kl"])
    db = sqlite3.connect("/home/claude/pbtest/pb_data/data.db"); _o = (datetime.datetime.now(datetime.UTC).replace(tzinfo=None) - datetime.timedelta(days=9)).strftime("%Y-%m-%d %H:%M:%S.000Z"); db.execute("UPDATE requests SET created=?, handed_at=? WHERE id=?", (_o, _o, R2)); db.commit(); _KEEP = db   # не закрывать: закрытие из Python удаляет -wal/-shm работающего сервера → «disk I/O error» в следующих тестах
    pk.reload(); pk.wait_for_timeout(3500)
    pk.click("#ntfb"); pk.wait_for_timeout(600)
    t = pk.locator("#modal").inner_text()
    ok("🔔: «⏰ Напоминание — Позвонить поставщику песка»", "Напоминание" in t and "Позвонить поставщику песка" in t, t[:400])
    ok("🔔: «⏳ Заявка № R-7 в работе больше 7 дней» (только у того, кто ввёл; 1.9.22 — от передачи)", "R-7 в работе больше 7 дней" in t, t[:400])
    pk.locator("#modal a", has_text="R-7").first.click(); pk.wait_for_timeout(1500)
    ok("Перекрёстно: клик открывает заявку R-7, в заметке ⏰", "#/request/" + R2 in pk.url and "напомнить" in pk.locator("#main").inner_text())
    pk.fill("#ntx", "Проверить остаток"); pk.fill("#nrm", "2026-12-01T09:30"); pk.click("#nadd"); pk.wait_for_timeout(1500)
    nn = api("GET", "/api/collections/request_notes/records?filter=" + urllib.parse.quote(f'request="{R2}"&&text="Проверить остаток"'), None, T["admin"])["items"]
    ok("Заметка с датой и временем напоминания сохранена", nn and nn[0]["remind_at"].startswith("2026-12-01"), nn[0]["remind_at"] if nn else "")
    pa = page("admin"); pa.click("#ntfb"); pa.wait_for_timeout(500)
    ok("У админа нет чужих «7 дней» и чужих напоминаний", "R-7" not in pa.locator("#modal").inner_text() and "песка" not in pa.locator("#modal").inner_text())
    # ---- 7. UI по ссылке «Склад: заявки» ----
    pz2 = page(url=B + "/?k=" + lz["token"])
    nav = [a.inner_text().strip() for a in pz2.locator("nav.top a").all()]
    ok("Ссылка «Склад: заявки»: меню — Ресурсы склада, Мои заявки, Поиск; открыто «Мои заявки»", nav == ["РЕСУРСЫ СКЛАДА", "МОИ ЗАЯВКИ", "ПОИСК"] and "#/requests" in pz2.url, (nav, pz2.url))
    ok("Видит только свою заявку Z-1", "Z-1" in pz2.locator("#main").inner_text() and "L-1" not in pz2.locator("#main").inner_text())
    pz2.click("#rqNew"); pz2.wait_for_timeout(1500)
    pz2.locator('#modal [data-k="material"]').first.fill("Кабель КВВГЭнг(А)-LS 4х2.5"); pz2.wait_for_timeout(2500)
    ok("Новая заявка: при вводе материала — «⚠ Есть акт: № A-77»", "Есть акт" in pz2.locator("#modal [data-mhint]").first.inner_text() and "A-77" in pz2.locator("#modal [data-mhint]").first.inner_text(), pz2.locator("#modal [data-mhint]").first.inner_text())
    pz2.locator('#modal [data-k="material"]').first.fill("Щебень гранитный фракция 20-40"); pz2.wait_for_timeout(2500)
    ok("Материал без акта — «✔ Актов на этот материал нет»", "Актов на этот материал нет" in pz2.locator("#modal [data-mhint]").first.inner_text())
    pz2.locator("#modal [data-close]").first.click(); pz2.wait_for_timeout(300)
    zid = lst["items"][0]["id"]
    pz2.goto(B + "/#/request/" + zid); pz2.wait_for_timeout(2500)
    t = pz2.locator("#main").inner_text()
    ok("Карточка своей заявки: у позиции «Есть акт № A-77», без кнопок выдачи/закрытия", "Есть акт" in t and "A-77" in t and pz2.locator("#rqclose").count() == 0 and pz2.locator("[data-iq]").count() == 0, t[:300])
    for h in ["#/receive", "#/history", "#/leftovers", "#/skkact/x"]:
        pz2.goto(B + "/" + h); pz2.wait_for_timeout(600)
    ok("Другие разделы → обратно к «Мои заявки»", pz2.url.endswith("#/requests"), pz2.url)
    pz2.goto(B + "/#/resources"); pz2.wait_for_timeout(1500)
    ok("Ресурсы склада открываются (как в программе)", "Ресурсы склада" in pz2.locator("#main").inner_text() and pz2.locator("#rLink").count() == 0)
    pz2.goto(B + "/#/skk"); pz2.wait_for_timeout(1500)
    tabs = [b.inner_text() for b in pz2.locator("[data-skt]").all()]
    ok("«Поиск»: журнал актов, оперативка, МПЗ", tabs == ["Журнал актов", "Оперативка", "МПЗ"], tabs)
    # кладовщик выдаёт ссылку со страницы «Ресурсы склада»
    pk.goto(B + "/#/resources"); pk.wait_for_timeout(1500); pk.click("#rLink"); pk.wait_for_timeout(800)
    ok("«Ресурсы склада» → «🔗 Ссылка для коллеги»: выбрано «Склад: заявки»", pk.locator("#sks").input_value() == "zay")
    ok("Без ошибок JS", not errs, errs)
    br.close()
print(f"\n{sum(1 for _, x in RES if x)}/{len(RES)} passed")
sys.stdout.flush(); os._exit(0)   # без закрытия соединения с базой сервера
