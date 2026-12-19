#!/usr/bin/env python3
# VELESSTROY 1.9.121 — «🕳 Пропущено» за N дней: УПД без фото груза (нет ни фото в приходе, ни фото в приёмке); заявки, по которым выдавали,
# без пропуска / без фото того, что ушло / с остатком по позициям. Чужие заявки (keeper) не входят. Excel — 2 цветных листа.
# Ukrštanje: обычное «Незакрытое» открывается как раньше; по ссылке «Поиск» — нет доступа; срок (дни) меняется.
import json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, zipfile, glob
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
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
ADM, KL = user("m121adm", "admin"), user("m121kl", "storekeeper")
ADMID = get("users", 'username = "m121adm"')[0]["id"]
from PIL import Image
IMG = "/tmp/m121.jpg"; Image.new("RGB", (200, 150), (40, 120, 200)).save(IMG)
def upfile(col, fields, fkey):
    a = ["curl", "-s", "--noproxy", "*", "-H", "Authorization: " + SU]
    for k, v in fields.items(): a += ["-F", f"{k}={v}"]
    a += ["-F", f"{fkey}=@{IMG}", B + f"/api/collections/{col}/records"]
    return json.loads(subprocess.run(a, capture_output=True, text=True).stdout or "{}")
# УПД: A — без фото; B — фото в приходе; C — фото только в приёмке; D — черновик (не считается)
UA = api("POST", "/api/collections/upd_docs/records", {"number": "A" + S, "date": "2026-12-10", "supplier": "Куб Капитал", "status": "new", "uploaded_by": ADMID}, SU)
UB = api("POST", "/api/collections/upd_docs/records", {"number": "B" + S, "date": "2026-12-11", "supplier": "УфаСтрой", "status": "new"}, SU)
upfile("upd_photos", {"upd": UB["id"], "kind": "cargo"}, "file")
UC = api("POST", "/api/collections/upd_docs/records", {"number": "C" + S, "date": "2026-12-12", "supplier": "Сардоникс", "status": "ok"}, SU)
RC = api("POST", "/api/collections/receipts/records", {"upd_number": "C" + S, "status": "completed"}, SU)
upfile("attachments", {"receipt": RC.get("id", ""), "kind": "material", "uploaded_by": ADMID}, "file")
UD = api("POST", "/api/collections/upd_docs/records", {"number": "D" + S, "status": "draft"}, SU)
# заявки: R1 — выдано частично, без пропуска и фото; R2 — всё выдано, пропуск + фото (не в списке); R3 — ничего не выдано (не в списке); R4 — чужая (не в списке); R5 — всё выдано, пропуск есть, фото нет
def req(no, keeper=""):
    r = api("POST", "/api/collections/requests/records", {"number": no, "status": "open", "object": "Корпус " + no[-1], "recipient": "Иванов", "created_by": ADMID, "keeper": keeper}, SU)
    return r
def item(r, mat, o, i): return api("POST", "/api/collections/request_items/records", {"request": r["id"], "material": mat, "qty_ordered": o, "qty_issued": i, "unit": "шт"}, SU)
R1, R2, R3, R4, R5 = req("71" + S[-3:]), req("72" + S[-3:]), req("73" + S[-3:]), req("74" + S[-3:], keeper="Петров"), req("75" + S[-3:])
item(R1, "Фланец 159", 6, 4); item(R1, "Болт М16", 20, 20); item(R1, "Гайка М16", 20, 0)
item(R2, "Труба 57", 10, 10); api("POST", "/api/collections/passes/records", {"request": R2["id"], "request_no": R2["number"], "status": "confirmed"}, SU); upfile("request_files", {"request": R2["id"], "kind": "shipment", "uploaded_by": ADMID}, "file")
item(R3, "Кабель", 100, 0)
item(R4, "Арматура", 5, 2)
item(R5, "Уголок", 3, 3); api("POST", "/api/collections/passes/records", {"request_nos": "x " + R5["number"] + " y", "status": "confirmed"}, SU)

j = api("GET", "/api/vs/holes/missed?days=30", None, KL)
ok("Ответ для кладовщика (30 дней)", j.get("days") == 30 and "upd" in j and "reqs" in j, j)
un = [u["number"] for u in j.get("upd", [])]
ok("УПД без фото груза — в списке", "A" + S in un, un)
ok("УПД с фото в приходе — нет в списке", "B" + S not in un, un)
ok("УПД с фото груза в приёмке — нет в списке", "C" + S not in un, un)
ok("Черновик УПД — не считается", "D" + S not in un, un)
rn = {r["number"]: r for r in j.get("reqs", [])}
r1 = rn.get(R1["number"], {})
ok("Заявка с выдачей без пропуска и фото — в списке, оба флага", r1 and r1["pass"] is False and r1["photo"] is False, r1)
ok("Остаток по позициям: фланец 2 из 6, гайка 20; болт (всё выдано) — нет", sorted((x["material"], x["left"]) for x in r1.get("left", [])) == [("Гайка М16", 20), ("Фланец 159", 2)], r1.get("left"))
ok("Всё выдано + пропуск + фото — нет в списке", R2["number"] not in rn, list(rn))
ok("Ничего не выдано — нет в списке", R3["number"] not in rn, list(rn))
ok("Чужая заявка (keeper) — нет в списке", R4["number"] not in rn, list(rn))
r5 = rn.get(R5["number"], {})
ok("Пропуск по списку номеров (request_nos) засчитан; нет фото — в списке", r5 and r5["pass"] is True and r5["photo"] is False and not r5["left"], r5)
ok("Итоги считаются", j["sum"]["upd"] >= 1 and j["sum"]["nopass"] >= 1 and j["sum"]["nophoto"] >= 2 and j["sum"]["left"] >= 1, j.get("sum"))
j1 = api("GET", "/api/vs/holes/missed?days=1", None, KL)
ok("Срок меняется (1 день — тоже видно сегодняшнее)", j1.get("days") == 1 and "A" + S in [u["number"] for u in j1.get("upd", [])], j1.get("days"))
ok("Срок не больше 180 дней", api("GET", "/api/vs/holes/missed?days=999", None, KL).get("days") == 180, "")
# нет доступа
L = api("POST", "/api/vs/skk/links/create", {"name": "Соня " + S, "mode": "view", "scope": "find"}, ADM)
FT = api("POST", "/api/vs/pub/skk/" + L.get("token", "")).get("token", "")
ok("По ссылке «Поиск» — нет доступа", api("GET", "/api/vs/holes/missed", None, FT).get("_err") == 403, "")
VW = user("m121vw", "viewer")
ok("Роль «просмотр» — нет доступа", api("GET", "/api/vs/holes/missed", None, VW).get("_err") == 403, "")

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "m121kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/holes"); pg.wait_for_selector("#hlw", timeout=15000); pg.wait_for_timeout(1500)
    ok("Ukrštanje: «Незакрытое» открывается как раньше, есть кнопка «Пропущено»", pg.locator("a[href='#/holes/missed']").count() == 1 and pg.locator("#hlx").count() == 1, "")
    pg.click("a[href='#/holes/missed']"); pg.wait_for_selector("#hmw .card", timeout=15000); pg.wait_for_timeout(1500); t = pg.inner_text("#main")
    ok("Экран «Пропущено»: УПД без фото и заявка с флагами", ("УПД № A" + S) in t and ("№ " + R1["number"]) in t and "нет пропуска" in t and "нет фото того, что ушло" in t, t[:600])
    ok("Экран: остаток по позиции («осталось 2»)", "Фланец 159" in t and "осталось 2" in t, "")
    with pg.expect_download() as d: pg.click("#hmx")
    fp = d.value.path(); z = zipfile.ZipFile(fp); names = z.namelist(); wb = z.read("xl/workbook.xml").decode()
    ok("Excel: два листа («УПД без фото», «Заявки») и цвета", "УПД без фото" in wb and "Заявки" in wb and "xl/styles.xml" in names, wb[:300])
    sh = "".join(z.read(n).decode() for n in names if n.startswith("xl/worksheets/") or n == "xl/sharedStrings.xml")
    ok("Excel: в листах есть УПД A и заявка R1 с «НЕТ»", ("A" + S) in sh and R1["number"] in sh and "НЕТ" in sh, "")
    pg.select_option("#hmd", "7"); pg.wait_for_timeout(2000)
    ok("Смена срока на 7 дней перерисовывает", "УПД № A" + S in pg.inner_text("#main"), "")
    pg.click("a[href='#/holes']"); pg.wait_for_selector("#hlw", timeout=15000)
    ok("Назад в «Незакрытое»", pg.evaluate("location.hash") == "#/holes", pg.evaluate("location.hash"))
    ok("Без ошибок JavaScript", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.121: {sum(1 for _, c in RES if c)} из {len(RES)}")
