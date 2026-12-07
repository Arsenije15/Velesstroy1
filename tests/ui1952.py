#!/usr/bin/env python3
# VELESSTROY 1.9.52 — флажок по шагам (до 30 фото); «заказано» при закрытии и «осталось вывезти» в невыданном; фото в плане погрузки;
# поиск без зависаний; отгрузка: удалить совсем, фото в любой момент, добавить позицию; пропуск с фото и без; фактический остаток
import json, os, io, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import requests, openpyxl
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def passpos(pg, img="/home/claude/pbtest/t36.jpg"):   # 1.9.73: шаги «Позиция N из M» при закрытии (фото, «проверено»)
    for _ in range(30):
        if pg.locator("#tun").count() == 0 or "Позиция" not in pg.locator("#tun h1").inner_text(): return
        k = pg.locator("[data-tqi]").count() and pg.evaluate("(()=>{const i=document.querySelector('#tun input[id^=tip][id$=f]');return i?i.id:''})()")
        if k: pg.set_input_files("#" + k, img); pg.wait_for_timeout(250)
        pg.check("[data-tok]"); pg.click("#tunok"); pg.wait_for_timeout(500)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
KL = api("POST", "/api/collections/users/auth-refresh", None, T["kl"])["record"]["id"]
buf = io.BytesIO(); Image.new("RGB", (240, 160), (30, 140, 90)).save(buf, "JPEG"); JPG = buf.getvalue()
open(H + "p52.jpg", "wb").write(JPG)
def get(col, flt, tok=SU, extra=""): return api("GET", f"/api/collections/{col}/records?perPage=500{extra}&filter=" + q(flt), None, tok).get("items", [])
def fst(name): x = get("fstock", f"name='{name}'"); return x[0] if x else {}
def mkreq(num, mats):
    j = api("POST", "/api/vs/request/create", {"number": num, "object": "Корпус 52", "recipient": "Бригада 7", "items": [{"material": m, "qty_ordered": str(qn), "unit": u} for m, qn, u in mats]}, T["kl"])
    rid = j.get("request"); return rid, get("request_items", f"request='{rid}'", extra="&sort=sort")

# ---------- 1) флажок: до 30 фото ----------
for r in get("smap_flags", "id!=''"): api("DELETE", "/api/collections/smap_flags/records/" + r["id"], None, SU)
fl = requests.post(B + "/api/collections/smap_flags/records", headers={"Authorization": T["kl"]}, proxies={"http": None},
    data={"x": "0.4", "y": "0.4", "material": f"Арматура А500 ф12 Ф{S}", "zone": "", "created_by": KL}, files=[("photo", (f"p{i}.jpg", JPG, "image/jpeg")) for i in range(25)]).json()
ok("Флажок: 25 фото сохраняются (было до 20)", len(fl.get("photo", [])) == 25, str(fl)[:200])
fl2 = requests.post(B + "/api/collections/smap_flags/records", headers={"Authorization": T["kl"]}, proxies={"http": None},
    data={"x": "0.5", "y": "0.5", "material": "Слишком много фото", "created_by": KL}, files=[("photo", (f"p{i}.jpg", JPG, "image/jpeg")) for i in range(31)])
ok("Флажок: 31 фото — отказ (предел 30)", fl2.status_code == 400, fl2.status_code)

# ---------- 2) закрытие: поправить «заказано»; невыданное: «осталось вывезти» ----------
R1, I1 = mkreq("ЗК-" + S, [(f"Кабель ВВГнг 3х2,5 К{S}", 10, "м"), (f"Труба 57х3 К{S}", 5, "м")])
api("POST", "/api/vs/request/issue", {"item": I1[0]["id"], "qty_issued": "4"}, T["kl"])
api("POST", "/api/vs/request/issue", {"item": I1[1]["id"], "qty_issued": "5"}, T["kl"])
requests.post(B + "/api/collections/request_files/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"request": R1, "kind": "close", "uploaded_by": KL}, files={"file": ("c.jpg", JPG, "image/jpeg")})
bad = api("POST", "/api/vs/request/status", {"request": R1, "action": "close", "comment": "остаток позже", "qty": [{"item": I1[0]["id"], "qty_ordered": "3"}]}, T["kl"])
ok("Закрытие: «заказано» меньше выданного — отказ", bad.get("_err") == 400 and "меньше уже выданного" in bad.get("_body", ""), bad)
cl = api("POST", "/api/vs/request/status", {"request": R1, "action": "close", "comment": "остаток позже", "leftover": True, "qty": [{"item": I1[0]["id"], "qty_ordered": "6,5"}]}, T["kl"])
it0 = api("GET", "/api/collections/request_items/records/" + I1[0]["id"], None, SU)
lf = get("leftovers", f"request='{R1}'")
ok("Закрытие: «заказано» 10 → 6,5, в невыданное ушло 2,5", cl.get("status") == "closed" and it0["qty_ordered"] == 6.5 and len(lf) == 1 and lf[0]["qty"] == 2.5, (cl, it0.get("qty_ordered"), lf))
lg = get("activity_log", f"action='request_close' && entity_id='{R1}'")
ok("Журнал: изменение количества записано", lg and "заказано 10 → 6.5" in lg[0]["summary"], lg[:1])
L1 = lf[0]["id"]
x = api("POST", "/api/vs/leftover/qty", {"id": L1, "left": "1,5", "reason": "пересчитали"}, T["kl"])
v = api("GET", "/api/collections/leftovers/records/" + L1, None, SU)
ok("Невыданное: «осталось вывезти» 2,5 → 1,5", x.get("changed") == 1 and v["qty"] == 1.5 and v["status"] == "open" and "пересчитали" in json.dumps(v["log"], ensure_ascii=False), v)
api("POST", "/api/vs/leftover/qty", {"id": L1, "left": "0"}, T["kl"])
ok("Невыданное: 0 — позиция закрыта", api("GET", "/api/collections/leftovers/records/" + L1, None, SU)["status"] == "done")
ok("Невыданное: просмотр (viewer) менять не может", api("POST", "/api/vs/leftover/qty", {"id": L1, "left": "1"}, T["coord1"]).get("_err") in (401, 403))
api("POST", "/api/vs/leftover/qty", {"id": L1, "left": "2"}, T["kl"])
ok("Невыданное: снова больше 0 — снова «к выдаче»", api("GET", "/api/collections/leftovers/records/" + L1, None, SU)["status"] == "open")

# ---------- 3) отгрузка: добавить позицию, удалить совсем ----------
R2, I2 = mkreq("ОТ-" + S, [(f"Швеллер 16П О{S}", 8, "шт"), (f"Уголок 63х5 О{S}", 4, "шт")])
R3, I3 = mkreq("ОТБ-" + S, [(f"Лист 10 мм О{S}", 2, "т")])
sh = api("POST", "/api/vs/shipment/create", {"vehicle": "КАМАЗ О" + S, "lines": [{"item": I2[0]["id"], "qty": "8"}], "steps": ["Погрузка"]}, T["kl"])
SH = sh.get("shipment")
u = api("POST", "/api/vs/shipment/update", {"shipment": SH, "vehicle": "КАМАЗ О" + S, "lines": [{"item": I2[0]["id"], "qty": "8"}], "add": [{"item": I2[1]["id"], "qty": "3"}, {"item": I3[0]["id"], "qty": "2"}]}, T["kl"])
s1 = api("GET", "/api/collections/request_shipments/records/" + SH, None, SU)
ok("Отгрузка: после формирования добавлены 2 позиции (в т.ч. из другой заявки)", u.get("changed") and len(s1["lines"]) == 3 and R3 in s1["requests"], (u, s1.get("lines")))
lg = get("activity_log", f"action='shipment_edit'", extra="&sort=-created")
ok("Журнал: «добавлено: № …»", lg and "добавлено: № ОТБ-" + S in lg[0]["summary"], lg[:1])
requests.post(B + "/api/collections/request_files/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"request": R2, "kind": "shipment", "shipment": SH, "uploaded_by": KL}, files={"file": ("s.jpg", JPG, "image/jpeg")})
ok("Удалить без причины — отказ", api("POST", "/api/vs/shipment/delete", {"shipment": SH, "reason": ""}, T["kl"]).get("_err") == 400)
api("POST", "/api/vs/request/shipment/action", {"shipment": SH, "action": "send"}, T["kl"])
ok("Отправленную кладовщик удалить не может", api("POST", "/api/vs/shipment/delete", {"shipment": SH, "reason": "ошибка"}, T["kl"]).get("_err") == 403)
api("POST", "/api/vs/request/shipment/action", {"shipment": SH, "action": "deliver", "issue": [{"item": I2[0]["id"], "qty": 8}, {"item": I2[1]["id"], "qty": 3}, {"item": I3[0]["id"], "qty": 2}]}, T["kl"])
ok("Доставлено, выдача записана", api("GET", "/api/collections/request_items/records/" + I2[1]["id"], None, SU)["qty_issued"] == 3)
d = api("POST", "/api/vs/shipment/delete", {"shipment": SH, "reason": "дубль " + S}, T["boss"])
ok("Руководитель удаляет доставленную, выданное возвращается", d.get("ok") and api("GET", "/api/collections/request_items/records/" + I2[1]["id"], None, SU)["qty_issued"] == 0 and api("GET", "/api/collections/request_items/records/" + I3[0]["id"], None, SU)["qty_issued"] == 0, d)
ok("Отгрузки и её фото больше нет", api("GET", "/api/collections/request_shipments/records/" + SH, None, SU).get("_err") == 404 and not get("request_files", f"request='{R2}' && kind='shipment'"))
lg = get("activity_log", "action='shipment_delete'", extra="&sort=-created")
ok("Журнал: удаление, причина, возврат выданного", lg and "дубль " + S in lg[0]["summary"] and "выданное уменьшено" in lg[0]["summary"], lg[:1])
ok("Заявки на месте (пересечение)", api("GET", "/api/collections/requests/records/" + R2, None, SU).get("id") == R2)
sh2 = api("POST", "/api/vs/shipment/create", {"vehicle": "ГАЗель Ч" + S, "lines": [{"item": I2[0]["id"], "qty": "1"}]}, T["kl"])["shipment"]
ok("Свою подготовленную кладовщик удаляет сам", api("POST", "/api/vs/shipment/delete", {"shipment": sh2, "reason": "не та машина"}, T["kl"]).get("ok"))

# ---------- 4) фактический остаток ----------
ok("Начать остаток может только руководитель", api("POST", "/api/vs/fstock/init", {"from": "", "confirm": True}, T["kl"]).get("_err") == 403)
MP = f"Труба профильная 40х20 Ф{S}"
for n, u_, qe in [(MP, "м", 100), (MP, "м", 20), (f"Болт М16х60 Ф{S}", "шт", 500)]:
    api("POST", "/api/collections/mpz_stock/records", {"import_id": "f52" + S, "name": n, "search_lc": n.lower(), "unit": u_, "qty_end": qe, "warehouse": "Основной"}, SU)
ini = api("POST", "/api/vs/fstock/init", {"from": "mpz", "confirm": True, "note": "тест"}, T["boss"])
ok("Остаток начат из последней ведомости МПЗ (одинаковые сложены)", ini.get("n") == 2 and fst(MP).get("qty") == 120, (ini, fst(MP)))
R4, I4 = mkreq("ФО-" + S, [(f"труба  ПРОФИЛЬНАЯ 40x20 ф{S}", 30, "м"), (f"Саморез кровельный Ф{S}", 50, "шт")])
api("POST", "/api/vs/request/issue", {"item": I4[0]["id"], "qty_issued": "12"}, T["kl"])
mv = get("fstock_moves", f"stock='{fst(MP).get('id')}' && kind='out'")
ok("Выдача по заявке уменьшает остаток (название другим регистром, x/х)", fst(MP).get("qty") == 108 and mv and "ФО-" + S in mv[0]["ref_no"], (fst(MP), mv[:1]))
api("POST", "/api/vs/request/issue", {"item": I4[0]["id"], "qty_issued": "10"}, T["kl"])
ok("Уменьшили выданное — остаток вернулся", fst(MP).get("qty") == 110)
api("POST", "/api/vs/request/issue", {"item": I4[1]["id"], "qty_issued": "20"}, T["kl"])
pm = get("fstock_moves", "pending=true")
ok("Нет такой позиции — движение в «Не сопоставлено»", len(pm) == 1 and pm[0]["delta"] == -20, pm)
U = requests.post(B + "/api/collections/upd_docs/records", headers={"Authorization": SU}, proxies={"http": None},
    data={"status": "new", "number": "У" + S, "supplier": "ООО Металл", "items": json.dumps([{"name": MP, "qty": "15", "unit": "м"}, {"name": f"Саморез кровельный Ф{S}", "qty": "100", "unit": "шт"}])}).json()
ok("УПД нового прихода увеличивает остаток", fst(MP).get("qty") == 125, fst(MP))
requests.patch(B + "/api/collections/upd_docs/records/" + U["id"], headers={"Authorization": SU}, proxies={"http": None}, data={"note": "правка"})
ok("Повторное сохранение того же УПД не считается дважды", fst(MP).get("qty") == 125)
pm = get("fstock_moves", "pending=true", extra="&sort=created")
ok("Приход незнакомого материала — тоже в «Не сопоставлено»", len(pm) == 2 and pm[1]["delta"] == 100, pm)
nw = api("POST", "/api/vs/fstock/link", {"move": pm[1]["id"], "action": "new"}, T["kl"])
SM = fst(f"Саморез кровельный Ф{S}")
ok("«＋ Новая позиция» из прихода: 100 шт; расход с тем же названием учтён сразу (80)", SM.get("qty") == 80 and not get("fstock_moves", "pending=true"), (nw, SM))
api("POST", "/api/vs/request/issue", {"item": I4[1]["id"], "qty_issued": "25"}, T["kl"])
ok("Дальше эта позиция списывается сама (75)", fst(f"Саморез кровельный Ф{S}").get("qty") == 75)
R5, I5 = mkreq("ФО2-" + S, [(f"Профтруба 40*20 Ф{S}", 5, "м")])
api("POST", "/api/vs/request/issue", {"item": I5[0]["id"], "qty_issued": "5"}, T["kl"])
pm = get("fstock_moves", "pending=true")
lk = api("POST", "/api/vs/fstock/link", {"move": pm[0]["id"], "stock": fst(MP)["id"]}, T["kl"])
ok("Привязать другое название к позиции (запоминается как синоним)", lk.get("qty") == 120 and "|" + f"профтруба 40*20 ф{S}|" in fst(MP).get("alias_lc", ""), (lk, fst(MP).get("alias_lc")))
R6, I6 = mkreq("ФО3-" + S, [(f"ПРОФТРУБА 40*20 Ф{S}", 2, "м")])
api("POST", "/api/vs/request/issue", {"item": I6[0]["id"], "qty_issued": "2"}, T["kl"])
ok("Синоним работает со следующей заявкой (118)", fst(MP).get("qty") == 118 and not get("fstock_moves", "pending=true"))
c_ = api("POST", "/api/vs/fstock/count", {"id": fst(MP)["id"], "qty": "117,5", "reason": "пересчёт"}, T["kl"])
mc = get("fstock_moves", f"stock='{fst(MP)['id']}' && kind='count'")
ok("Пересчёт: 118 → 117,5, в истории −0,5", c_.get("qty") == 117.5 and mc and mc[0]["delta"] == -0.5, (c_, mc[:1]))
ok("Пересчёт без причины — отказ", api("POST", "/api/vs/fstock/count", {"id": fst(MP)["id"], "qty": "1", "reason": ""}, T["kl"]).get("_err") == 400)
ok("Добавить дубль названия — отказ", api("POST", "/api/vs/fstock/save", {"name": MP.upper(), "unit": "м"}, T["kl"]).get("_err") == 400)
sv = api("POST", "/api/vs/fstock/save", {"name": f"Сетка кладочная Ф{S}", "unit": "шт", "qty": "40", "place": "Ангар 2"}, T["kl"])
ok("＋ Позиция вручную с начальным остатком", fst(f"Сетка кладочная Ф{S}").get("qty") == 40 and fst(f"Сетка кладочная Ф{S}").get("place") == "Ангар 2", sv)
# невыданное (выдача без заявки) — тоже расход; пересечение с закрытием заявки
R7, I7 = mkreq("ФО4-" + S, [(f"Сетка кладочная Ф{S}", 10, "шт")])
api("POST", "/api/vs/request/issue", {"item": I7[0]["id"], "qty_issued": "4"}, T["kl"])
requests.post(B + "/api/collections/request_files/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"request": R7, "kind": "close", "uploaded_by": KL}, files={"file": ("c.jpg", JPG, "image/jpeg")})
api("POST", "/api/vs/request/status", {"request": R7, "action": "close", "comment": "потом", "leftover": True}, T["kl"])
L7 = get("leftovers", f"request='{R7}'")[0]["id"]
api("POST", "/api/vs/leftover/issue", {"id": L7, "qty": "3", "to": "Бригада 9"}, T["kl"])
ok("Выдача из «Невыданного» тоже уменьшает остаток (40 − 4 − 3 = 33)", fst(f"Сетка кладочная Ф{S}").get("qty") == 33, fst(f"Сетка кладочная Ф{S}"))
ok("Связанные с заявками: чужие (coord) остаток не видят", api("GET", "/api/collections/fstock/records?perPage=1", None, T["coord1"]).get("items", []) == [])
ok("Удалить позицию — только руководитель", api("POST", "/api/vs/fstock/del", {"id": fst(f"Сетка кладочная Ф{S}")["id"]}, T["kl"]).get("_err") == 403)

# ---------- UI ----------
errs = []; reqs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True, accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.on("request", lambda r: reqs.append(r.url) if "/api/collections/" in r.url else None)
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # --- флажок по шагам
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500); pg.click('[data-md="flag"]'); pg.wait_for_timeout(300)
    pg.evaluate("""(()=>{const c=document.querySelector('#mapc'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width*0.62,clientY:r.top+r.height*0.62}))})()"""); pg.wait_for_timeout(900)
    ok("Новый флажок открывается туннелем «по одному материалу»", pg.locator("#tun #ftm").count() == 1, pg.inner_text("body")[:300])
    pg.fill("#ftm", f"Швеллер 20П Т{S}"); pg.fill("#ftq", "6"); pg.fill("#ftu", "шт"); pg.set_input_files("#ftpf", [H + "p52.jpg", H + "p52.jpg"]); pg.wait_for_timeout(300)
    pg.click("#ftnext"); pg.wait_for_timeout(500)
    ok("«＋ Следующий материал»: первый в списке, поле пустое", f"Швеллер 20П Т{S}" in pg.inner_text("#tun") and pg.input_value("#ftm") == "" and "Материал 2" in pg.inner_text("#tun"))
    pg.fill("#ftm", f"Уголок 75х6 Т{S}"); pg.fill("#ftq", "12"); pg.set_input_files("#ftpf", H + "p52.jpg"); pg.wait_for_timeout(200)
    pg.click("#ftnext"); pg.wait_for_timeout(400)
    pg.fill("#ftm", f"Лист 8 мм Т{S}"); pg.click("#tunok"); pg.wait_for_timeout(500)
    ok("«Довольно» → шаг «Где и как»", pg.locator("#ftn").count() == 1)
    pg.fill("#ftn", "у ворот 2"); pg.check("#ftold"); pg.click("#tunok"); pg.wait_for_timeout(500)
    t = pg.inner_text("#tun")
    ok("Проверка: 3 материала, 3 фото", "Материалов: 3" in t and "Фото: 3" in t, t[:400])
    pg.click("#tunok"); pg.wait_for_timeout(2500)
    F = get("smap_flags", f"material='Швеллер 20П Т{S}'")
    ok("Флажок сохранён: материал + 2 ещё, 3 фото, старый запас, примечание", F and len(F[0]["items"]) == 2 and len(F[0]["photo"]) == 3 and F[0]["old"] and F[0]["note"] == "у ворот 2", F[:1])
    ok("После сохранения — снова карта", pg.locator("#tun").count() == 0 and pg.locator("#mapc").count() == 1)
    # добавить материал к существующему флажку
    pg.evaluate(f"mapFlagView('{F[0]['id']}')"); pg.wait_for_timeout(800)
    pg.click("#fadd"); pg.wait_for_timeout(600)
    pg.fill("#ftm", f"Проволока вязальная Т{S}"); pg.fill("#ftq", "3"); pg.click("#tunok"); pg.wait_for_timeout(400); pg.click("#tunok"); pg.wait_for_timeout(400); pg.click("#tunok"); pg.wait_for_timeout(2000)
    F2 = api("GET", "/api/collections/smap_flags/records/" + F[0]["id"], None, SU)
    ok("«＋ Материал (по одному)» дописывает к флажку", len(F2["items"]) == 3 and F2["items"][2]["m"] == f"Проволока вязальная Т{S}" and F2["material"] == f"Швеллер 20П Т{S}", F2.get("items"))
    # обычная форма доступна из туннеля
    pg.click('[data-md="flag"]'); pg.wait_for_timeout(300)
    pg.evaluate("""(()=>{const c=document.querySelector('#mapc'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width*0.3,clientY:r.top+r.height*0.7}))})()"""); pg.wait_for_timeout(800)
    pg.click("#ftform"); pg.wait_for_timeout(600)
    ok("Из туннеля — «Одна форма / другая отметка»", pg.locator("#modal #fm").count() == 1 and pg.locator("#modal [data-ic='gate']").count() == 1)
    pg.click("#modal [data-close]"); pg.wait_for_timeout(300)
    # --- закрытие заявки по шагам с правкой «заказано»
    R8, I8 = mkreq("ЗТ-" + S, [(f"Арматура ф16 З{S}", 20, "т")])
    api("POST", "/api/vs/request/issue", {"item": I8[0]["id"], "qty_issued": "12"}, T["kl"])
    requests.post(B + "/api/collections/request_files/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"request": R8, "kind": "close", "uploaded_by": KL}, files={"file": ("c.jpg", JPG, "image/jpeg")})
    pg.goto(B + f"/#/request/{R8}"); pg.wait_for_timeout(2500)
    if pg.locator("#oldok").count(): pg.click("#oldok"); pg.wait_for_timeout(300)
    pg.click("#rqclose"); pg.wait_for_timeout(700); pg.click("#tunok"); pg.wait_for_timeout(600); passpos(pg)
    ok("Шаг «Невыданное»: поле «заказано»", pg.locator("[data-tqo]").count() == 1 and pg.input_value("[data-tqo]") == "20")
    pg.fill("[data-tqo]", "15"); pg.wait_for_timeout(200)
    ok("«Осталось вывезти» пересчитывается сразу (3 т)", "3 т" in pg.inner_text("[data-tql]"), pg.inner_text("[data-tql]"))
    pg.fill("#tcm", "остальное не нужно"); pg.click("#tunok"); pg.wait_for_timeout(600)
    for _ in range(4):
        if pg.locator("#tun").count() == 0: break
        pg.click("#tunok"); pg.wait_for_timeout(1200)
    pg.evaluate("closeModal()")   # 1.9.73: окно «к печати» после закрытия
    it8 = api("GET", "/api/collections/request_items/records/" + I8[0]["id"], None, SU); l8 = get("leftovers", f"request='{R8}'")
    ok("Закрыто: заказано 15, в невыданное 3 т", api("GET", "/api/collections/requests/records/" + R8, None, SU)["status"] == "closed" and it8["qty_ordered"] == 15 and l8 and l8[0]["qty"] == 3, (it8.get("qty_ordered"), l8))
    # --- невыданное: ✏ Кол-во
    pg.goto(B + "/#/leftovers"); pg.wait_for_timeout(2000)
    pg.click(f'[data-lfq="{l8[0]["id"]}"]'); pg.wait_for_timeout(400); pg.fill("#lfqv", "1"); pg.fill("#lfqr", "пересчёт"); pg.click("#mok"); pg.wait_for_timeout(1500)
    ok("Невыданное: «✏ Кол-во» → осталось 1", api("GET", "/api/collections/leftovers/records/" + l8[0]["id"], None, SU)["qty"] == 1)
    # --- поиск: лёгкие запросы
    reqs.clear(); pg.goto(B + "/#/find/" + q("швеллер")); pg.wait_for_timeout(3500)
    ur = [u_ for u_ in reqs if "upd_docs" in u_]
    ok("Поиск: УПД без тяжёлого поля распознавания, без подсчёта total", ur and all("fields=" in u_ and "skipTotal=1" in u_ for u_ in ur), ur[:2])
    ok("Поиск находит заявку", f"ОТ-{S}" in pg.inner_text("#fndr"), pg.inner_text("#fndr")[:300])
    pg.fill("#fndq", "шв"); pg.wait_for_timeout(1200)
    ok("Поиск: 2 буквы при наборе не запускают поиск", f"ОТ-{S}" in pg.inner_text("#fndr"))
    # --- фактический остаток: страница
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    ok("В заявках кнопка «📊 Фактический остаток»", pg.locator('a[href="#/fstock"]').count() == 1)
    pg.goto(B + "/#/fstock/" + q(f"профильная Ф{S}")); pg.wait_for_timeout(2000)
    ok("Остаток: позиция найдена, 117,5 м", "117,5" in pg.inner_text("#fsl"), pg.inner_text("#main")[:400])
    pg.click("[data-fsh]"); pg.wait_for_timeout(1000); t = pg.inner_text("#modal")
    ok("История: расход по заявке, приход по УПД, пересчёт", "ФО-" + S in t and "УПД № У" + S in t and "Пересчёт" in t, t[:500])
    pg.click("#modal [data-close]"); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.click("#fsx")
    pth = H + "f52.xlsx"; dl.value.save_as(pth); ws = openpyxl.load_workbook(pth).active
    ok("Excel фактического остатка: заголовок, шапка, позиция", ws["A1"].value == "ФАКТИЧЕСКИЙ ОСТАТОК СКЛАДА" and ws["D4"].value == "Остаток" and ws["A5"].value == MP and ws["D5"].value == 117.5, [ws["A1"].value, ws["A5"].value, ws["D5"].value])
    ok("Excel: остаток с цветом (заливка)", ws["D5"].fill and ws["D5"].fill.fgColor and ws["D5"].fill.fgColor.rgb not in (None, "00000000"), ws["D5"].fill.fgColor.rgb if ws["D5"].fill else None)
    # не сопоставлено → привязать в окне
    P0 = len(get("fstock_moves", "pending=true"))   # выдача по заявке ЗТ (закрыта в туннеле выше) — тоже ждёт сопоставления
    ok("Пересечение: выдача по заявке, закрытой туннелем, попала в «Не сопоставлено»", P0 == 1 and get("fstock_moves", "pending=true")[0]["ref_no"] == "Заявка № ЗТ-" + S)
    R9, I9 = mkreq("ФО5-" + S, [(f"Болты м16*60 Ф{S}", 9, "шт")])
    api("POST", "/api/vs/request/issue", {"item": I9[0]["id"], "qty_issued": "9"}, T["kl"])
    pg.goto(B + "/#/fstock"); pg.wait_for_timeout(2000)
    ok("Баннер «Не сопоставлено: 2»", f"НЕ СОПОСТАВЛЕНО: {P0 + 1}" in pg.inner_text("#main"), pg.inner_text("#main")[:300])
    pg.click("#fspb"); pg.wait_for_timeout(800)
    MV = get("fstock_moves", f"pending=true && name~'Болты м16'")[0]["id"]
    pg.fill(f'[data-fpq="{MV}"]', f"болт м16х60 ф{S}"); pg.wait_for_timeout(900)
    pg.fill(f'[data-fpq="{MV}"]', f"Болт М16х60 Ф{S}"); pg.click(f'[data-fpl="{MV}"]'); pg.wait_for_timeout(1500)
    ok("Привязано в окне: болты 500 − 9 = 491", fst(f"Болт М16х60 Ф{S}").get("qty") == 491 and len(get("fstock_moves", "pending=true")) == P0, fst(f"Болт М16х60 Ф{S}"))
    # карточка заявки показывает факт
    pg.goto(B + f"/#/request/{R4}"); pg.wait_for_timeout(2500)
    if pg.locator("#oldok").count(): pg.click("#oldok"); pg.wait_for_timeout(300)
    ok("В заявке у позиции: «📊 Факт. на складе: 117,5 м»", "Факт. на складе: 117,5 м" in pg.inner_text("#main"), pg.inner_text("#main")[:200])
    # --- отгрузка: план погрузки с фото, пропуск с фото, удалить
    sh3 = api("POST", "/api/vs/shipment/create", {"vehicle": "МАН П" + S, "lines": [{"item": I2[0]["id"], "qty": "2"}, {"item": I2[1]["id"], "qty": "1"}]}, T["kl"])["shipment"]
    requests.post(B + "/api/collections/request_files/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"request": R2, "kind": "shipment", "shipment": sh3, "uploaded_by": KL}, files={"file": ("s.jpg", JPG, "image/jpeg")})
    pg.goto(B + f"/#/request/{R2}"); pg.wait_for_timeout(2500)
    if pg.locator("#oldok").count(): pg.click("#oldok"); pg.wait_for_timeout(300)
    pg.click(f'[data-shplan="{sh3}"]'); pg.wait_for_timeout(1500)
    ok("План погрузки: у позиций кнопка «📷 Фото»", pg.locator("#modal [data-plup]").count() == 2)
    pg.set_input_files(f'#modal [data-plup="{I2[0]["id"]}"]', [H + "p52.jpg", H + "p52.jpg"]); pg.wait_for_timeout(3000)
    ok("Фото у позиции плана: 2 миниатюры и в таблице плана", pg.locator(f'#modal [data-plph="{I2[0]["id"]}"] img').count() == 2 and pg.locator("#plv img").count() == 2 and len(get("request_files", f"item='{I2[0]['id']}'")) == 2)
    pg.click("#plp"); pg.wait_for_timeout(800)
    ok("Печать плана — с фото позиции", pg.locator("#prt img").count() == 2)
    pg.click("#pfX"); pg.wait_for_timeout(300)
    if pg.locator("#modal").count(): pg.click("#modal [data-close]"); pg.wait_for_timeout(300)
    pg.reload(); pg.wait_for_timeout(2500)
    if pg.locator("#oldok").count(): pg.click("#oldok"); pg.wait_for_timeout(300)
    ok("Фото позиции видно и в карточке заявки (пересечение)", pg.locator(f'[data-imup="{I2[0]["id"]}"]').count() == 1 and pg.locator("#main img[alt='Фото позиции']").count() >= 2)
    pg.click(f'[data-shx="pass"][data-sh="{sh3}"]'); pg.wait_for_timeout(1000)
    ok("Пропуск: две кнопки — без фото и «С ФОТО», фото отгрузки отмечено", pg.locator("#mok").count() == 1 and pg.locator("#mokph").count() == 1 and pg.locator("[data-pph]:checked").count() == 1)
    pg.set_input_files("#ppg", H + "p52.jpg"); pg.wait_for_timeout(300)
    pg.click("#mokph"); pg.wait_for_timeout(1500)
    ok("Печать «С ФОТО»: таблица + лист с 2 фото", pg.locator("#prt .pp-tb").count() == 1 and pg.locator("#prt .pp-ph img").count() == 2, pg.locator("#prt .pp-ph img").count())
    pg.click("#pfX"); pg.wait_for_timeout(300)
    pg.click(f'[data-shx="pass"][data-sh="{sh3}"]'); pg.wait_for_timeout(800); pg.click("#mok"); pg.wait_for_timeout(1000)
    ok("Печать без фото — как раньше (без листа фото)", pg.locator("#prt .pp-tb").count() == 1 and pg.locator("#prt .pp-ph").count() == 0)
    pg.click("#pfX"); pg.wait_for_timeout(300)
    # добавить позицию в UI
    pg.click(f'[data-shx="edit"][data-sh="{sh3}"]'); pg.wait_for_timeout(700); pg.click("#seab"); pg.wait_for_timeout(1500)
    pg.fill("#seaq", f"Лист 10 мм О{S}"); pg.wait_for_timeout(600); pg.click("[data-sea]"); pg.wait_for_timeout(300); pg.fill("[data-seaq]", "1,5"); pg.click("#mok"); pg.wait_for_timeout(2000)
    s3 = api("GET", "/api/collections/request_shipments/records/" + sh3, None, SU)
    ok("UI: «＋ Добавить позицию» в отгрузку", len(s3["lines"]) == 3 and s3["lines"][2]["qty"] == 1.5, s3.get("lines"))
    pg.wait_for_timeout(800)
    pg.click(f'[data-shdel="{sh3}"]'); pg.wait_for_timeout(500); pg.click("#sdok"); pg.wait_for_timeout(500)
    ok("UI: без причины не удаляет", api("GET", "/api/collections/request_shipments/records/" + sh3, None, SU).get("id") == sh3)
    pg.fill("#sdr", "создана по ошибке"); pg.click("#sdok"); pg.wait_for_timeout(2500)
    ok("UI: «🗑 Удалить отгрузку» — удалена, карточка заявки обновилась", api("GET", "/api/collections/request_shipments/records/" + sh3, None, SU).get("_err") == 404 and f"МАН П{S}" not in pg.inner_text("#main"))
    c.close(); br.close()
ok("Без JS-ошибок", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
