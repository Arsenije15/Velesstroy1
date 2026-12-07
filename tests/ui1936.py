#!/usr/bin/env python3
# VELESSTROY 1.9.36 — туннели: новая заявка, закрытие заявки, приёмка, утро на складе
import json, os, urllib.request, urllib.parse, time
os.environ["no_proxy"] = "*"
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
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
KL = api("POST", "/api/collections/users/auth-refresh", None, T["kl"])["record"]["id"]
Image.new("RGB", (300, 200), (200, 150, 90)).save(H + "t36.jpg")
MAT = "Кабель ВВГнг 3х2,5 Т" + S
api("POST", "/api/collections/smap_flags/records", {"material": MAT + " барабаны", "x": .1, "y": .58, "zone": "Участок 1", "created_by": KL}, T["kl"])
SUP = "ООО Туннель Поставщик " + S
api("POST", "/api/collections/rules/records", {"supplier": SUP, "action": "allow", "description": "Принимать как обычно", "active": True, "version": 1}, SU)
mail = api("POST", "/api/vs/request/create", {"number": "ПОЧТА-" + S, "object": "Корпус 9", "recipient": "Иванов", "handed": False, "items": [{"material": "Песок", "qty_ordered": "5", "unit": "т"}]}, T["kl"])
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    ok("Автотест без отметки — утренний туннель сам не открывается (старые тесты не мешают)", pg.locator("#tun").count() == 0)
    # ===== новая заявка =====
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.click("#rqNew"); pg.wait_for_timeout(1200)
    ok("«＋ Новая заявка» → туннель на весь экран: «Шаг 1 из 6», «Скан заявки», «Пропустить»", pg.locator("#tun").is_visible() and "Шаг 1 из 6" in pg.locator("#tun").inner_text() and "Скан заявки" in pg.locator("#tun h1").inner_text() and pg.locator("#tunsk").count() == 1)
    ok("Под туннелем ничего не видно (перекрывает весь экран)", pg.evaluate("(()=>{const r=document.querySelector('#tun').getBoundingClientRect();return r.top<=0&&r.left<=0&&r.width>=innerWidth-1&&r.height>=innerHeight-1})()"))
    pg.click("#tunsk"); pg.wait_for_timeout(500)
    pg.click("#tunok"); pg.wait_for_timeout(600)
    ok("Шапка: без № дальше не пускает", "Шапка заявки" in pg.locator("#tun h1").inner_text())
    pg.fill("#tn", "ТУН-" + S); pg.fill("#to", "Корпус 7"); pg.fill("#tr", "Петров П.П."); pg.check("#th"); pg.click("#tunok"); pg.wait_for_timeout(600)
    pg.locator('[data-tr] [data-k="material"]').fill(MAT); pg.locator('[data-tr] [data-k="qty_ordered"]').fill("300"); pg.locator('[data-tr] [data-k="unit"]').fill("м")
    ok("Позиции: есть поля «Док. поставки (УПД)» и «РД»", pg.locator('[data-tr] [data-k="supply_doc"]').count() == 1 and pg.locator('[data-tr] [data-k="rd"]').count() == 1)
    pg.locator('[data-tr] [data-k="supplier"]').fill("ООО Кабельный завод"); pg.locator('[data-tr] [data-k="supply_doc"]').fill("УПД 77" + S + " от 12.11.2026"); pg.locator('[data-tr] [data-k="rd"]').fill("ЭМ-12")
    pg.click("#tradd"); pg.wait_for_timeout(300)
    rows = pg.locator("[data-tr]")
    rows.nth(1).locator('[data-k="material"]').fill("Труба 159х6 Т" + S); pg.click("#tunok"); pg.wait_for_timeout(500)
    ok("Позиции: без количества не пускает", "Позиции" in pg.locator("#tun h1").inner_text())
    rows.nth(1).locator('[data-k="qty_ordered"]').fill("12"); rows.nth(1).locator('[data-k="unit"]').fill("м"); pg.click("#tunok"); pg.wait_for_timeout(2000)
    t = pg.locator("#tun").inner_text()
    ok("«Где лежит»: подсказка из флажка на карте — зона и что там лежит", "Где лежит" in t and "Участок 1" in t and "На карте" in t, t[:600])
    pg.locator('[data-plc="0"]').first.click(); pg.fill('[data-pl="1"]', "Площадка 3, ряд Б"); pg.click("#tunok"); pg.wait_for_timeout(1200)
    ok("«Чем грузить»: кнопки для всех позиций", pg.locator('[data-ldall="Погрузчик (вилочный)"]').count() == 1)
    pg.click('[data-ldall="Погрузчик (вилочный)"]'); pg.fill('[data-ld="1"]', "КМУ (манипулятор)"); pg.click("#tunok"); pg.wait_for_timeout(800)
    t = pg.locator("#tun").inner_text()
    ok("Итог: номер, 2 позиции, УПД, место и техника", "ТУН-" + S in t and "УПД 77" in t and "Участок 1" in t and "КМУ" in t and "СОХРАНИТЬ ЗАЯВКУ" in t)
    pg.click("#tunok"); pg.wait_for_timeout(3000)
    rq = api("GET", "/api/collections/requests/records?filter=" + q(f"number='ТУН-{S}'"), None, T["kl"])["items"]
    ok("Заявка сохранена, сразу в работе, открыта её карточка, туннель закрыт", rq and rq[0]["handed_at"] and "#/request/" + rq[0]["id"] in pg.url and pg.locator("#tun").count() == 0, (rq, pg.url))
    RID = rq[0]["id"]
    its = api("GET", "/api/collections/request_items/records?filter=" + q(f"request='{RID}'"), None, T["kl"])["items"]
    i0 = [i for i in its if i["material"] == MAT]
    ok("УПД, РД и поставщик позиции сохранены", i0 and i0[0]["supply_doc"] == "УПД 77" + S + " от 12.11.2026" and i0[0]["rd"] == "ЭМ-12" and i0[0]["supplier"] == "ООО Кабельный завод", i0)
    ok("В заявке 2 позиции с количеством", sorted((i["material"], i["qty_ordered"]) for i in its) == sorted([(MAT, 300), ("Труба 159х6 Т" + S, 12)]), its)
    mem = api("GET", "/api/collections/load_memory/records?perPage=200", None, T["kl"])["items"]
    mm = {m["material"]: m for m in mem}
    ok("«Где лежит / чем грузить» запомнены для плана погрузки", mm.get(MAT, {}).get("place") == "Участок 1" and mm.get(MAT, {}).get("load") == "Погрузчик (вилочный)" and mm.get("Труба 159х6 Т" + S, {}).get("load") == "КМУ (манипулятор)", list(mm.items())[:3])
    # перекрёстно: план погрузки (1.9.31) подставляет место и технику
    pg.click("#shNew"); pg.wait_for_timeout(1500)
    pls = pg.evaluate("[...document.querySelectorAll('#shl [data-pf=place]')].map(i=>i.value)"); lds = pg.evaluate("[...document.querySelectorAll('#shl [data-pf=load]')].map(i=>i.value)")
    ok("Перекрёстно: форма отгрузки подставила место и технику из туннеля", "Участок 1" in pls and "Площадка 3, ряд Б" in pls and "КМУ (манипулятор)" in lds, (pls, lds))
    pg.evaluate("closeModal()")
    pg.goto(B + "/#/find/" + q("77" + S)); pg.wait_for_timeout(3000)
    ok("Перекрёстно: «Поиск» по номеру УПД находит заявку из туннеля", "ТУН-" + S in pg.locator("#fndr").inner_text())
    # ===== закрытие заявки =====
    pg.goto(B + "/#/request/" + RID); pg.wait_for_timeout(2000); pg.click("#rqclose"); pg.wait_for_timeout(1000)
    t = pg.locator("#tun").inner_text()
    ok("Закрытие по шагам: «Что выдано» — выдано не полностью, таблица", "Что выдано" in t and "ВЫДАНО НЕ ПОЛНОСТЬЮ" in t and MAT in t)
    pg.click("#tunok"); pg.wait_for_timeout(600); passpos(pg)
    ok("«Невыданное»: пропустить нельзя, без комментария не пускает", pg.locator("#tunsk").count() == 0 and (pg.click("#tunok") or True) and "Невыданное" in pg.locator("#tun h1").inner_text())
    pg.fill("#tcm", "остаток — по новой заявке"); pg.locator('[data-tlo]').nth(1).uncheck(); pg.click("#tunok"); pg.wait_for_timeout(1200)
    ok("«Подписи»: 5 подписей", pg.locator("[data-sg]").count() == 5)
    pg.check('[data-sg="omts"]'); pg.fill('[data-sgw="omts"]', "Сидорова А.А."); pg.click("#tunok"); pg.wait_for_timeout(600)
    pg.click("#tunsk"); pg.wait_for_timeout(600)
    pg.click("#tunok"); pg.wait_for_timeout(800)
    ok("Без фото кладовщик закрыть не может — подсказка вернуться", "Закрыть заявку" in pg.locator("#tun h1").inner_text() and api("GET", "/api/collections/requests/records/" + RID, None, T["kl"])["status"] == "open")
    pg.click("#tunbk"); pg.wait_for_timeout(500); pg.set_input_files("#tcpf", H + "t36.jpg"); pg.wait_for_timeout(300); pg.click("#tunok"); pg.wait_for_timeout(600); pg.click("#tunok"); pg.wait_for_timeout(3500); pg.evaluate("closeModal()")   # 1.9.73: окно «к печати»
    r = api("GET", "/api/collections/requests/records/" + RID, None, T["kl"])
    lf = api("GET", "/api/collections/leftovers/records?filter=" + q(f"request='{RID}'"), None, T["kl"]).get("items", [])
    sg = r.get("signatures") or {}
    ok("Заявка закрыта: комментарий, 1 позиция в «Невыданное», подпись ОМТС", r["status"] == "closed" and len(lf) == 1 and lf[0]["material"] == MAT and (sg.get("omts") or {}).get("who") == "Сидорова А.А.", (r.get("status"), len(lf), sg))
    fl = api("GET", "/api/collections/request_files/records?filter=" + q(f"request='{RID}'&&kind='close'"), None, T["kl"])["items"]
    ok("Фото закрытия приложено", len(fl) == 1)
    # ===== приёмка =====
    pg.goto(B + "/#/receive"); pg.wait_for_timeout(1200)
    ok("Приёмка: кнопка «по шагам» и быстрая форма остались", pg.locator("#rcTun").count() == 1 and pg.locator("#nu").count() == 1)
    pg.click("#rcTun"); pg.wait_for_timeout(800)
    ok("УПД: шаг без «Пропустить» (1.9.55: номер не обязателен — «Дальше» и без него)", pg.locator("#tunsk").count() == 0)
    pg.fill("#tu", "Т-" + S); pg.set_input_files("#tuuf", H + "t36.jpg"); pg.click("#tunok"); pg.wait_for_timeout(600)
    pg.fill("#ts", SUP); pg.fill("#tv", "КАМАЗ А001АА 93"); pg.click("#tunok"); pg.wait_for_timeout(3000)
    t = pg.locator("#tun").inner_text()
    ok("Проверка УПД: результат «можно принимать», назад нельзя", "Результат проверки" in t and pg.locator("#tunbk").count() == 0 and "Приёмка остановлена" not in t, t[:400])
    rc = api("GET", "/api/collections/receipts/records?filter=" + q(f"upd_number='Т-{S}'"), None, T["kl"])["items"][0]
    pg.click("#tunok"); pg.wait_for_timeout(600)
    pg.set_input_files("#tucf", [H + "t36.jpg", H + "t36.jpg"]); pg.click("#tunok"); pg.wait_for_timeout(2500)
    at = api("GET", "/api/collections/attachments/records?filter=" + q(f"receipt='{rc['id']}'"), None, T["kl"])["items"]
    ok("Файлы: УПД (документ) + 2 фото груза", sorted(a["kind"] for a in at) == ["document", "material", "material"], [a["kind"] for a in at])
    pg.fill("#tqd", "20"); pg.fill("#tqf", "19"); pg.fill("#tdm", "1 бухта помята"); pg.click("#tunok"); pg.wait_for_timeout(1800)
    box = pg.locator("#tmap").bounding_box()
    pg.mouse.click(box["x"] + box["width"] * 205 / 1600, box["y"] + box["height"] * 580 / 1000); pg.wait_for_timeout(300)
    ok("Где выгрузили: нажатие на схеме → зона «Кабель на барабанах»", "Участок 1" in pg.locator("#tmz").inner_text())
    pg.fill("#tmn", "у ворот"); pg.click("#tunok"); pg.wait_for_timeout(1500)
    fl = api("GET", "/api/collections/smap_flags/records?filter=" + q(f"material~'Т-{S}'"), None, T["kl"])["items"]
    ok("Флажок на карте склада: «УПД № … — поставщик», зелёный", fl and SUP in fl[0]["material"] and fl[0]["color"] == "green" and fl[0]["zone"] == "Участок 1", fl)
    n_chk = pg.locator("[data-tci]").count()
    if n_chk:
        for k in range(n_chk): pg.locator("[data-tci]").nth(k).check()
        pg.click("#tunok"); pg.wait_for_timeout(1500)
    t = pg.locator("#tun").inner_text()
    ok(f"Чек-лист ({n_chk} п.) → итог: количество, повреждения, место", "Завершить приёмку" in t and "19" in t and "помята" in t and "Участок 1" in t, t[:500])
    pg.click("#tunok"); pg.wait_for_timeout(2500)
    rc2 = api("GET", "/api/collections/receipts/records/" + rc["id"], None, T["kl"])
    ok("Приёмка завершена, кол-во и повреждения записаны, открыта карточка", rc2["status"] not in ("in_progress",) and rc2["qty_fact"] in ("19", 19) and "#/receipt/" + rc["id"] in pg.url, (rc2["status"], rc2.get("qty_fact")))
    # перекрёстно: флажок из приёмки — в поиске
    pg.goto(B + "/#/find/" + q("Т-" + S)); pg.wait_for_timeout(3000)
    ok("Перекрёстно: «Поиск» находит флажок приёмки на карте", "На карте склада" in pg.locator("#fndr").inner_text())
    # ===== утро =====
    # утренний туннель сам не открывается с 0 до 4 ночи — ночной прогон: часы телефона на 6 ч вперёд (та же дата)
    import datetime as _dt; _night = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=3))).hour < 4
    m = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", user_agent="Mozilla/5.0 (Linux; Android 13) Mobile", **({"timezone_id": "Asia/Yakutsk"} if _night else {}))
    m.add_init_script("try{localStorage.setItem('vs_tun_test','1')}catch(_){}")
    mp = m.new_page(); mp.on("pageerror", lambda e: errs.append(str(e))); mp.on("dialog", lambda d: d.accept())
    mp.goto(B + "/"); mp.fill("#li", "kl"); mp.fill("#lp", "Passw0rd1234"); mp.click("#lb"); mp.wait_for_timeout(4500)
    ok("Утро: туннель открылся сам (раз в день), на телефоне", mp.locator("#tun").is_visible() and "Доброе утро" in mp.locator("#tun h1").inner_text())
    ok("Сводка: на почте / в работе / приёмки / отгрузки / невыданное", all(x in mp.locator("#tun").inner_text() for x in ["На почте", "Заявки в работе", "Приёмки не закончены", "Невыданное"]))
    mp.click("#tunok"); mp.wait_for_timeout(2500)
    t = mp.locator("#tun").inner_text()
    ok("Таблицы на сегодня: МПЗ, оперативка, реестр, сводный отчёт — когда загружали", all(x in t for x in ["Остатки МПЗ", "Оперативка", "Реестр заявок", "Сводный отчёт прихода"]))
    gb = mp.locator("[data-tgo]")
    if gb.count():
        href = gb.first.get_attribute("data-tgo"); gb.first.click(); mp.wait_for_timeout(1500)
        ok("«Загрузить» → нужный раздел, туннель свёрнут, кнопка «↩» видна", href in mp.url and mp.locator("#tun").count() == 0 and mp.locator("#tunpill").is_visible(), (href, mp.url))
    else:
        mp.click("#tunpause"); mp.wait_for_timeout(800)
        ok("Всё загружено сегодня; «⏸ Свернуть» → кнопка «↩» видна", mp.locator("#tun").count() == 0 and mp.locator("#tunpill").is_visible())
    mp.click("#tunpill"); mp.wait_for_timeout(1500)
    ok("«↩» — обратно на тот же шаг", "Таблицы на сегодня" in mp.locator("#tun h1").inner_text())
    mp.click("#tunsk"); mp.wait_for_timeout(2500)
    t = mp.locator("#tun").inner_text()
    ok("Незавершённое: заявка «на почте» в списке", "Незавершённое" in t and "ПОЧТА-" + S in t, t[:500])
    mp.click("#tunok"); mp.wait_for_timeout(2500)
    ok("Напоминания (как под 🔔)", "Напоминания" in mp.locator("#tun h1").inner_text())
    mp.click("#tunok"); mp.wait_for_timeout(1500); mp.click("#tunok"); mp.wait_for_timeout(600); mp.click("#tunok"); mp.wait_for_timeout(600)
    ok("Готово → туннель закрыт", mp.locator("#tun").count() == 0)
    mp.reload(); mp.wait_for_timeout(4000)
    ok("Второй раз за день не появляется", mp.locator("#tun").count() == 0)
    mp.goto(B + "/#/home"); mp.wait_for_timeout(1500); mp.click("#hmMorn"); mp.wait_for_timeout(1500)
    ok("«☀ Утро на складе» на главной — открыть снова", mp.locator("#tun").is_visible())
    mp.click("#tunx"); mp.wait_for_timeout(400)
    ok("Телефон: туннель без горизонтального вылезания", mp.evaluate("document.documentElement.scrollWidth<=window.innerWidth+2"))
    m.close()
    # права: колега-заявитель (zay) — обычная форма, наблюдатель — без кнопок
    ok("Запомнить место может только склад", api("POST", "/api/vs/loadmem/set", {"lines": [{"material": "x", "place": "y"}]}, T["coord1"]).get("_err") in (400, 403))
    ok("Без JS-ошибок", not errs, errs[:3])
    br.close()
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
