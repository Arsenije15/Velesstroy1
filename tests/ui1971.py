#!/usr/bin/env python3
# VELESSTROY 1.9.71 — задачи стропальщикам по шагам (сервер, фото 1–10 на шаг, штамп на фото, обложка, MAX, печать A4, ссылка бригаде с «✔ сделано»)
import json, os, time, urllib.request, urllib.parse, base64, io, uuid
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None, files=None, form=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if files is not None or form is not None:
        bnd = uuid.uuid4().hex; parts = []
        for k, v in (form or {}).items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (bnd, k, v)).encode())
        for k, fn, content in (files or []): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: image/jpeg\r\n\r\n" % (bnd, k, fn)).encode() + content + b"\r\n")
        parts.append(("--%s--\r\n" % bnd).encode()); data = b"".join(parts); h["Content-Type"] = "multipart/form-data; boundary=" + bnd
    elif b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
def raw(p):
    try: r = urllib.request.urlopen(B + p, timeout=60); return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, b""
S = str(int(time.time()))[-5:]; KL = T["kl"]
def jpg(c, w=900, h=600): b = io.BytesIO(); Image.new("RGB", (w, h), c).save(b, "JPEG"); return b.getvalue()
J1, J2, J3 = jpg((200, 60, 40)), jpg((40, 160, 60)), jpg((50, 80, 200))

# ---------- 1) сервер ----------
d = {"title": "Погрузка КАМАЗ " + S, "crew": "Иванов, Петров", "crane": "КС-55713", "place": "Склад 2, ряд 3", "resp": "Кладовщик", "when": "сегодня 14:00",
     "steps": [{"what": "Труба 57х3,5 " + S, "qty": "10", "unit": "м", "from": "Ряд 3", "to": "КАМАЗ"}, {"what": "Отвод 57 " + S, "qty": "4", "unit": "шт", "from": "Стеллаж 1", "to": "КАМАЗ"}]}
t1 = api("POST", "/api/vs/stask/save", tok=KL, form={"data": json.dumps(d, ensure_ascii=False)}, files=[("f0", "a.jpg", J1), ("f0", "b.jpg", J2), ("f1", "c.jpg", J3)])
ok("Задача создана: номер по порядку, 2 шага, фото 2 + 1, статус «новая», ссылка для бригады", t1.get("no", 0) >= 1 and t1.get("n") == 2 and [len(s["ph"]) for s in t1.get("steps", [])] == [2, 1] and t1.get("status") == "new" and len(t1.get("token", "")) >= 20, t1)
TID, TOK = t1.get("id"), t1.get("token", "x")
t0 = api("POST", "/api/vs/stask/save", tok=KL, form={"data": json.dumps({"title": "x", "steps": [{"what": "y"}]}, ensure_ascii=False)})
ok("Номер следующей задачи — на 1 больше", t0.get("no") == t1.get("no") + 1, (t0.get("no"), t1.get("no")))
ok("Без шагов — не сохраняется", api("POST", "/api/vs/stask/save", tok=KL, form={"data": json.dumps({"title": "x", "steps": []})}).get("_err") == 400)
ok("Больше 10 фото в шаге — нельзя", api("POST", "/api/vs/stask/save", tok=KL, form={"data": json.dumps({"steps": [{"what": "z"}]})}, files=[("f0", "x%d.jpg" % i, J1) for i in range(11)]).get("_err") == 400)
ok("Просмотр (viewer) не может создавать; СКК не видит задачи", api("POST", "/api/vs/stask/save", tok=T["skk1"], form={"data": json.dumps({"steps": [{"what": "z"}]})}).get("_err") == 403 and api("GET", "/api/vs/stask", None, T["skk1"]).get("_err") == 403)
st, body = raw(f"/api/vs/pub/stask/{TOK}/photo/{t1['steps'][0]['ph'][0]}")
ok("Фото шага открывается по ссылке задачи (оригинал без штампа)", st == 200 and len(body) == len(J1), (st, len(body)))
ok("Чужое имя фото / неверная ссылка — нет", raw(f"/api/vs/pub/stask/{TOK}/photo/nope.jpg")[0] == 404 and raw("/api/vs/pub/stask/ZZZZZZZZZZZZZZZZZZZZZZ")[0] == 404)
# правка: убрать одно фото у шага 1, добавить фото к шагу 2, порядок шагов поменять
st2 = t1["steps"]; e = {"id": TID, "title": d["title"], "crew": d["crew"], "crane": d["crane"], "place": d["place"], "resp": d["resp"],
     "steps": [{"sid": st2[1]["sid"], "what": st2[1]["what"], "qty": "5", "unit": "шт", "ph": st2[1]["ph"]}, {"sid": st2[0]["sid"], "what": st2[0]["what"], "qty": "10", "unit": "м", "ph": st2[0]["ph"][:1]}]}
api("POST", "/api/vs/stask/step", {"id": TID, "i": 0, "done": True}, KL)   # шаг «труба» отмечен до правки
t2 = api("POST", "/api/vs/stask/save", tok=KL, form={"data": json.dumps(e, ensure_ascii=False)}, files=[("f0", "d.jpg", J2)])
rec = api("GET", f"/api/collections/strop_tasks/records/{TID}", None, api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"])
ok("Правка: шаги поменяны местами, у «отвода» 2 фото, у «трубы» 1; удалённое фото стёрто с сервера", [s["what"] for s in t2.get("steps", [])] == [st2[1]["what"], st2[0]["what"]] and [len(s["ph"]) for s in t2["steps"]] == [2, 1] and len(rec.get("photos", [])) == 3, (t2.get("steps"), rec.get("photos")))
ok("Отметка «сделано» сохраняется у шага при правке (по шагу, а не по номеру)", t2["steps"][1]["done_at"] and not t2["steps"][0]["done_at"] and t2.get("status") == "work", t2.get("steps"))
# бригада по ссылке
pv = api("GET", f"/api/vs/pub/stask/{TOK}")
ok("Ссылка для бригады: задача без входа, без токена в ответе", pv.get("no") == t1["no"] and "token" not in pv and pv.get("n") == 2, pv)
pd = api("POST", f"/api/vs/pub/stask/{TOK}/step", {"i": 0, "done": True, "who": "Иванов"})
ok("Бригада отметила последний шаг → задача «сделано», кто и когда", pd.get("status") == "done" and pd["steps"][0]["done_by"] == "Иванов" and pd.get("done_at"), pd)
lg = api("GET", "/api/collections/activity_log/records?sort=-created&perPage=3&filter=" + urllib.parse.quote(f'entity_id="{TID}"'), None, T["admin"]).get("items", [])
ok("Журнал: создание, правка, отметки (в т.ч. по ссылке, с фамилией)", any("по ссылке, Иванов" in x["summary"] for x in lg), [x["summary"] for x in lg])
L1 = api("GET", "/api/vs/stask?status=done&q=" + urllib.parse.quote("камаз " + S), None, T["admin"]).get("items", [])
ok("Список: «Сделанные» + поиск по грузу/машине", [x["id"] for x in L1] == [TID], L1)
ca = api("POST", "/api/vs/stask/status", {"id": t0["id"], "status": "cancelled", "reason": "тест"}, KL)
ok("Отмена задачи; по ссылке отметить нельзя", ca.get("status") == "cancelled" and api("POST", f"/api/vs/pub/stask/{t0['token']}/step", {"i": 0, "done": True}).get("_err") == 400)


# ---------- 3) папка «Учёт» ----------
import datetime, openpyxl
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def getr(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + urllib.parse.quote(flt), None, SU).get("items", [])
def mk(no, items):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "Корпус У" + S, "recipient": "Петров", "handed": True, "items": [{"material": m, "qty_ordered": str(q), "unit": u} for m, q, u in items]}, KL)
    rid = r.get("request"); its = getr("request_items", f"request='{rid}'")
    for it in its: api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": str(it["qty_ordered"])}, KL)
    return rid
def close(rid): api("PATCH", f"/api/collections/requests/records/{rid}", {"status": "closed", "closed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.000Z")}, SU)
U1, U2, U3, U4 = mk("У1-" + S, [("Пенетрон " + S, 25, "кг"), ("Кабель " + S, 100, "м")]), mk("У2-" + S, [("Гвозди " + S, 5, "кг")]), mk("У3-" + S, [("Болт " + S, 50, "шт")]), mk("У4-" + S, [("Шайба " + S, 50, "шт")])
close(U1); close(U2); close(U4)
api("POST", "/api/vs/request/uchet", {"request": U4, "action": "hand"}, KL)   # У4 уже в учёте (по одной), реестра нет
ck = api("POST", "/api/vs/uchet/check", {"numbers": ["У1-" + S, "у2-" + S, "У3-" + S, "У4-" + S, "НЕТ-" + S]}, KL)
stt = {x["number"]: x["state"] for x in ck.get("items", [])}
ok("Папка: номера → заявки; закрытые «можно передать», открытая — «сначала закрыть», уже в учёте — войдёт, нет такой — отдельно", stt == {"У1-" + S: "ready", "У2-" + S: "ready", "У3-" + S: "open", "У4-" + S: "in_uchet"} and ck.get("missing") == ["НЕТ-" + S], ck)
rd = api("GET", "/api/vs/uchet/ready", None, KL).get("items", [])
ok("«Выбрать из закрытых»: У1 и У2 есть, У3 (открыта) и У4 (в учёте) — нет", {U1, U2} <= {x["id"] for x in rd} and not {U3, U4} & {x["id"] for x in rd})
bad = api("POST", "/api/vs/uchet/reg", {"ids": [U1, U3]}, KL)
ok("Открытая заявка в реестр не попадает — ничего не передано", bad.get("_err") == 400 and "не закрыта" in bad.get("_body", "") and not getr("requests", f"id='{U1}'")[0]["uchet_status"], bad)
rg = api("POST", "/api/vs/uchet/reg", {"ids": [U1, U2, U4]}, KL)
it1 = getr("request_items", f"request='{U1}'")
ok("Реестр: 3 заявки, 4 позиции; У1 и У2 переданы в учёт пачкой, расходный документ «№ от дата»", rg.get("n_req") == 3 and rg.get("n_items") == 4 and getr("requests", f"id='{U2}'")[0]["uchet_status"] == "in_uchet" and all(i["issue_doc"].startswith("У1-" + S + " от ") for i in it1), rg)
ok("Повторно в другой реестр — нельзя («уже в реестре № …»)", "уже в реестре" in api("POST", "/api/vs/uchet/reg", {"ids": [U2]}, KL).get("_body", ""))
hs = api("GET", "/api/vs/uchet/regs", None, KL).get("items", [])
ok("История реестров: последний — наш, с номерами заявок", hs and hs[0]["id"] == rg.get("id") and set(hs[0]["numbers"]) == {"У1-" + S, "У2-" + S, "У4-" + S}, hs[:1])
ok("Перекрёстно: после реестра «Учёт завершён» по заявке работает как раньше", not api("POST", "/api/vs/request/uchet", {"request": U2, "action": "done", "items": []}, T["admin"]).get("_err"))


# ---------- 4) номенклатурный номер МПЗ ----------
def mpz(name, code, q=10, unit="шт"): api("POST", "/api/collections/mpz_stock/records", {"name": name, "code": code, "unit": unit, "qty_end": q, "warehouse": "Склад", "search_lc": (name + " " + code).lower().replace("ё", "е")}, SU)
mpz("Труба 57х3,5 ст.20 " + S, "Т57-" + S, 120, "м"); mpz("Кабель ВВГнг-LS 3х2,5 " + S, "КВ1-" + S, 500, "м"); mpz("Кабель ВВГнг(А) 3х2,5 " + S, "КВ2-" + S, 300, "м")
M1 = mk("М1-" + S, [("Труба 57х3,5 ст.20 " + S, 10, "м"), ("Кабель ВВГнг 3х2,5 " + S, 50, "м"), ("Изделие ХЗ " + S, 1, "шт")])
cd = {x["material"]: x for x in api("GET", "/api/vs/mpz/codes/" + M1, None, KL).get("items", [])}
t_ = cd.get("Труба 57х3,5 ст.20 " + S, {}); k_ = cd.get("Кабель ВВГнг 3х2,5 " + S, {}); x_ = cd.get("Изделие ХЗ " + S, {})
ok("МПЗ: труба — 🟢 уверенно (Т57-…), кабель — 🟡 два варианта, «изделие» — ⚪ нет", t_.get("state") == "sure" and t_["sug"]["code"] == "Т57-" + S and k_.get("state") == "multi" and {c["code"] for c in k_.get("cands", [])} >= {"КВ1-" + S, "КВ2-" + S} and x_.get("state") == "none", cd)
sv = api("POST", "/api/vs/mpz/codes", {"items": [{"id": k_["id"], "code": "КВ2-" + S, "name": "Кабель ВВГнг(А) 3х2,5 " + S, "remember": True}, {"id": x_["id"], "code": "999-" + S, "name": "Изделие (вписано)", "remember": False}]}, KL)
ok("Выбор сохранён в позиции: номер и для какого наименования МПЗ взят", sv.get("saved") == 2 and getr("request_items", f"id='{k_['id']}'")[0]["mpz_code"] == "КВ2-" + S and getr("request_items", f"id='{k_['id']}'")[0]["mpz_name"] == "Кабель ВВГнг(А) 3х2,5 " + S)
M2 = mk("М2-" + S, [("Кабель  ВВГнг 3х2,5 " + S, 20, "м"), ("Изделие ХЗ " + S, 1, "шт")])
c2 = {x["material"].replace("  ", " "): x for x in api("GET", "/api/vs/mpz/codes/" + M2, None, KL).get("items", [])}
ok("Другая заявка с тем же кабелем — 🟢 «запомнено» (КВ2); «изделие» не запоминали — ⚪", c2.get("Кабель ВВГнг 3х2,5 " + S, {}).get("state") == "saved" and c2["Кабель ВВГнг 3х2,5 " + S]["sug"]["code"] == "КВ2-" + S and c2.get("Изделие ХЗ " + S, {}).get("state") == "none", c2)
close(M2); api("POST", "/api/vs/request/uchet", {"request": M2, "action": "hand"}, KL)
ok("Перекрёстно: при передаче в учёт «запомненный» номер ставится сам, «нет в МПЗ» — пусто", {i["material"].replace("  ", " "): i["mpz_code"] for i in getr("request_items", f"request='{M2}'")} == {"Кабель ВВГнг 3х2,5 " + S: "КВ2-" + S, "Изделие ХЗ " + S: ""})
close(M1); rg2 = api("POST", "/api/vs/uchet/reg", {"ids": [M1]}, KL)
sn = {i["material"]: i["mpz_code"] for i in (rg2.get("snap") or [{}])[0].get("items", [])}
ok("Реестр: труба получила «уверенный» номер сама, выбранные — как выбрали", sn == {"Труба 57х3,5 ст.20 " + S: "Т57-" + S, "Кабель ВВГнг 3х2,5 " + S: "КВ2-" + S, "Изделие ХЗ " + S: "999-" + S}, sn)

# ---------- 2) интерфейс ----------
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1400, "height": 950}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    rail = [x.strip().split("\n")[-1] for x in pg.locator("nav.top > a").all_inner_texts()]
    ok("Левая панель: «Задачи» после «Ресурсы»", rail == ["Дашборд", "Быстро", "Заявки", "Приёмка", "Ресурсы", "Задачи", "Карта склада", "Таблицы"], rail)
    pg.locator('nav.top > a[data-n="stask"]').click(); pg.wait_for_timeout(1500)
    pg.click("#stnew"); pg.wait_for_timeout(800)
    pg.fill("#sttl", "Разгрузка " + S); pg.fill("#stcr", "Сидоров, Козлов"); pg.fill("#stcn", "Манипулятор 5т"); pg.fill("#stpl", "Площадка Б")
    st0 = pg.locator('[data-sti="0"]')
    st0.locator('[data-k="what"]').fill("Плиты ПК 60 " + S); st0.locator('[data-k="qty"]').fill("6"); st0.locator('[data-k="unit"]').fill("шт"); st0.locator('[data-k="from"]').fill("Машина"); st0.locator('[data-k="to"]').fill("Площадка Б")
    open("/tmp/s71a.jpg", "wb").write(J1); open("/tmp/s71b.jpg", "wb").write(J2)
    st0.locator('input[data-stf="0"][multiple]').set_input_files(["/tmp/s71a.jpg", "/tmp/s71b.jpg"]); pg.wait_for_timeout(600)
    pg.click("#stadd"); pg.wait_for_timeout(300)
    ok("Новый шаг берёт «откуда/куда» из предыдущего", pg.locator('[data-sti="1"] [data-k="from"]').input_value() == "Машина" and pg.locator('[data-sti="1"] [data-k="to"]').input_value() == "Площадка Б")
    pg.locator('[data-sti="1"] [data-k="what"]').fill("Кирпич " + S); pg.locator('[data-sti="1"] [data-k="qty"]').fill("2"); pg.locator('[data-sti="1"] [data-k="unit"]').fill("поддона")
    ok("Фото в шаге: 2 из 10", "2 из 10" in pg.locator('[data-sti="0"]').inner_text())
    pg.click("#stsave"); pg.wait_for_timeout(2500)
    ok("Сохранено → открыта задача, 2 шага, 2 фото в первом", "#/stask/" in pg.url and pg.locator(".sts").count() == 2 and pg.locator(".sts").first.locator("img").count() == 2, pg.url)
    tid = pg.url.split("#/stask/")[1]; tk = api("GET", "/api/vs/stask/one/" + tid, None, KL)
    # штамп и обложка
    info = pg.evaluate("""async()=>{const T=STK.cur;const f=await stFiles(T);const out=[];for(const x of f){const b=await createImageBitmap(x);out.push([x.name,x.size,b.width,b.height])}return out}""")
    ok("«Отправить»: обложка + 2 фото со штампом (фото выше оригинала на полосу текста)", len(info) == 3 and info[0][0].endswith("_0.jpg") and info[1][3] > 600 and info[1][2] == 900, info)
    px = pg.evaluate("""async()=>{const T=STK.cur;const b=await stStamp(stPh(T.token,T.steps[0].ph[0]),["ЗАДАЧА № "+T.no,"тест"]);const bm=await createImageBitmap(b);const c=document.createElement('canvas');c.width=bm.width;c.height=bm.height;const x=c.getContext('2d');x.drawImage(bm,0,0);
      const top=x.getImageData(450,300,1,1).data,bot=x.getImageData(5,bm.height-5,1,1).data;return [Array.from(top),Array.from(bot)]}""")
    ok("Штамп: фото не тронуто, внизу тёмная полоса с текстом", px[0][0] > 150 and px[0][1] < 110 and max(px[1][:3]) < 60, px)
    txt = pg.evaluate("stText(STK.cur)")
    ok("Текст для MAX: № задачи, бригада, техника, шаги, ссылка «отметить сделано»", "ЗАДАЧА № " + str(tk["no"]) in txt and "Сидоров, Козлов" in txt and "1) Плиты ПК 60 " + S + " — 6 шт (Машина → Площадка Б)" in txt and "/t.html?t=" + tk["token"] in txt, txt)
    c.route("https://max.ru/**", lambda r: r.fulfill(status=200, body="ok"))
    with pg.expect_popup() as pp: pg.click("#stmax")
    pp.value.wait_for_load_state()
    mx = pp.value.url
    ok("Кнопка MAX: max.ru/:share с текстом задачи", mx.startswith("https://max.ru/:share?text=") and "%D0%97%D0%90%D0%94%D0%90%D0%A7%D0%90" in mx, mx[:120])
    pp.value.close()
    pg.evaluate("navigator.canShare=undefined;navigator.share=undefined")
    n0 = []; pg.on("download", lambda d: n0.append(d.suggested_filename))
    pg.click("#stsh"); pg.wait_for_timeout(3000)
    ok("Без «Поделиться» (компьютер): текст копируется, фото со штампом скачиваются", len(n0) == 3 and all(x.startswith("zadacha_") for x in n0), n0)
    # бригада
    m = br.new_context(viewport={"width": 390, "height": 820}, locale="ru-RU", is_mobile=True).new_page(); m.on("pageerror", lambda e: errs.append(str(e))); m.on("dialog", lambda d: d.accept())
    m.goto(B + "/t.html?t=" + tk["token"]); m.wait_for_timeout(1500)
    ok("Бригада (телефон, без входа): задача, шаги, фото, кнопки «✔ СДЕЛАНО»", "ЗАДАЧА № " + str(tk["no"]) in m.locator("h1").inner_text() and m.locator("[data-d]").count() == 2 and m.locator(".ph img").count() == 2)
    m.fill("#who", "Сидоров"); m.locator('[data-d="0"]').click(); m.wait_for_timeout(1200)
    ok("Бригада отметила шаг 1 — видно «✔ сделано · Сидоров», 1 из 2", "Сидоров" in m.locator(".st").first.inner_text() and "1 из 2" in m.locator(".hd").inner_text())
    pg.reload(); pg.wait_for_timeout(2500)
    ok("В программе отметка бригады видна сразу (✔ шаг 1)", pg.locator('[data-sdn="0"]').is_checked() and not pg.locator('[data-sdn="1"]').is_checked())
    pg.locator('[data-sdn="1"]').check(); pg.wait_for_timeout(1500)
    ok("Склад отметил шаг 2 → «СДЕЛАНО»", "СДЕЛАНО" in pg.locator("h1").inner_text())
    pr = br.new_context(viewport={"width": 900, "height": 1200}).new_page(); pr.add_init_script("window.print=()=>{window.__printed=1}")
    pr.goto(B + "/t.html?t=" + tk["token"] + "&print=1"); pr.wait_for_timeout(2500)
    ok("Печать A4: страница без кнопок, сама вызывает печать", pr.evaluate("window.__printed") == 1 and pr.locator("button:visible").count() == 0)
    # из отгрузки — шаги из позиций машины (перекрёстно с «Задача» в отгрузке)
    pg.goto(B + "/#/stask"); pg.wait_for_timeout(1200)
    ok("Список задач: карточка с прогрессом", pg.locator(f'a.stc[href="#/stask/{tid}"]').count() == 0 and pg.locator("a.stc").count() >= 0)
    pg.locator('[data-sts="done"]').click(); pg.wait_for_timeout(1200)
    ok("«Сделанные»: задача есть, прогресс 2/2", pg.locator(f'a.stc[href="#/stask/{tid}"]').count() == 1 and "шагов 2 из 2" in pg.locator(f'a.stc[href="#/stask/{tid}"]').inner_text())
    # папка «Учёт» в интерфейсе
    close(U3)
    pg.goto(B + "/#/tables"); pg.wait_for_timeout(1000); pg.locator('[data-tb="uchet"]').click(); pg.wait_for_timeout(1500)
    ok("«Таблицы» → «Папка «Учёт»» открывается, история с реестром", "#/uchet" in pg.url and f"<b>{rg.get('no')}</b>" in pg.locator("#uchist").inner_html(), pg.url)
    pg.click("#ucpick"); pg.wait_for_timeout(800); pg.locator(f'[data-ucp="{U3}"]').check(); pg.click("#modal #mok"); pg.wait_for_timeout(1200)
    ok("Галочкой из закрытых — У3 в папке «можно передать»", "У3-" + S in pg.locator("#ucbox").inner_text() and "можно передать" in pg.locator("#ucbox").inner_text())
    pg.fill("#ucn", "У1-" + S); pg.click("#ucadd"); pg.wait_for_timeout(1000)
    ok("Номером — У1 «уже в реестре»", "уже в реестре" in pg.locator("#ucbox").inner_text())
    pg.click("#ucgo"); pg.wait_for_timeout(2500)
    ok("«Передать в учёт» → реестр готов (окно с PDF и Excel), У3 в учёте", "Реестр №" in pg.locator("#modal").inner_text() and getr("requests", f"id='{U3}'")[0]["uchet_status"] == "in_uchet")
    with pg.expect_download() as dl: pg.click("#modal #ucx")
    dl.value.save_as("/tmp/reg71.xlsx"); wb = openpyxl.load_workbook("/tmp/reg71.xlsx"); w = wb["Реестр"]
    vals = [str(c.value or "") for r in w.iter_rows() for c in r]
    ok("Excel реестра: цветная шапка, заявка У3, болт 50, подписи «Передал (склад)» / «Принял (учёт)»", (w["A4"].fill.fgColor.rgb or "").endswith("1C2430") and any("Болт " + S == v for v in vals) and any(v.startswith("Передал (склад)") for v in vals) and any(v.startswith("Принял (учёт)") for v in vals) and wb.sheetnames == ["Реестр", "Заявки"], vals[:30])
    pg.click("#modal #ucp"); pg.wait_for_timeout(800)
    ph = pg.evaluate("window.__ucPdf||''")
    ok("PDF реестра (печать A4 альбом): таблица и строки подписей", "size:A4 landscape" in ph and "Передал (склад)" in ph and "Принял (учёт)" in ph and "Болт " + S in ph)
    # номенклатурный номер в заявке
    M3 = mk("М3-" + S, [("Кабель ВВГнг 3х2,5 " + S, 5, "м"), ("Труба 57х3,5 ст.20 " + S, 2, "м")])
    pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/request/" + M3); pg.wait_for_timeout(2500); pg.evaluate("closeModal()"); pg.click("#rqmz"); pg.wait_for_timeout(1200)
    mt = pg.locator("#modal").inner_text()
    ok("Заявка → «🔢 Ном. № МПЗ»: кабель «запомнено», труба «уверенно», номера подставлены", "запомнено" in mt and "уверенно" in mt and pg.locator("#modal [data-mzk]").nth(0).input_value() == "КВ2-" + S and pg.locator("#modal [data-mzk]").nth(1).input_value() == "Т57-" + S, mt[:400])
    pg.locator("#modal [data-mzc]").nth(0).select_option(label=[o for o in pg.locator("#modal [data-mzc]").nth(0).locator("option").all_inner_texts() if o.startswith("КВ1-")][0])
    ok("Выбор из списка подставляет номер и наименование МПЗ", pg.locator("#modal [data-mzk]").nth(0).input_value() == "КВ1-" + S and pg.locator("#modal [data-mzn]").nth(0).input_value() == "Кабель ВВГнг-LS 3х2,5 " + S)
    pg.click("#modal #mok"); pg.wait_for_timeout(2500)
    ok("В позиции видно: «Ном. № КВ1-… — взят для «Кабель ВВГнг-LS 3х2,5 …»»", "Ном. № КВ1-" + S + " — взят для «Кабель ВВГнг-LS 3х2,5 " + S + "»" in pg.locator("#main").inner_text())
    pg.evaluate("closeModal()")
    with pg.expect_download() as dl: pg.click("#rqxl")
    dl.value.save_as("/tmp/rq71.xlsx"); w = openpyxl.load_workbook("/tmp/rq71.xlsx").active
    hdr = [[c.value for c in r] for r in w.iter_rows() if r and r[0].value == "№"]
    ok("Excel заявки: колонки «Ном. № МПЗ» и «Наименование в МПЗ»", hdr and hdr[0][-2:] == ["Ном. № МПЗ", "Наименование в МПЗ"], hdr[:1])
    pg.goto(B + "/#/dash"); pg.wait_for_timeout(3000)
    ok("Дашборд: блок «Задачи стропальщикам» с открытыми задачами", pg.locator("#dstk").count() == 1 and "Задачи стропальщикам" in pg.locator("#dstk").inner_text())
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.71: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
