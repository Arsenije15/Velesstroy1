#!/usr/bin/env python3
# VELESSTROY 1.9.57 — скорость: списки УПД без текста распознавания, заявки не перезапускаются от чужих изменений в других разделах,
# снимок карты склада скачивается один раз, новые индексы, журнал медленных запросов «⏱ Скорость»
import json, os, io, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import requests
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
S = str(int(time.time()))[-5:]
# индексы
ix = {c: " ".join(api("GET", "/api/collections/" + c, None, SU).get("indexes", [])) for c in ["request_files", "upd_photos", "suggestions", "leftovers"]}
ok("Новые индексы: фото позиций/отгрузок, фото УПД, подсказки, невыданное", "idx_rf_item" in ix["request_files"] and "idx_rf_ship" in ix["request_files"] and "idx_updph_upd" in ix["upd_photos"] and "idx_sug_fl" in ix["suggestions"] and "idx_left_req" in ix["leftovers"], ix)
# УПД с тяжёлым распознаванием
big = {"pages": [{"text": "труба " * 20000}], "header": {"number": "Б" + S}}
U = requests.post(B + "/api/collections/upd_docs/records", headers={"Authorization": SU}, proxies={"http": None},
    data={"status": "new", "number": "Б" + S, "supplier": "ООО Тяжёлый", "items": json.dumps([{"name": "Труба 57х3 Б" + S, "qty": 5, "unit": "м"}]), "ocr": json.dumps(big, ensure_ascii=False), "search_lc": ("б" + S + " ооо тяжёлый труба")}).json()
ok("Тестовый УПД с распознаванием ~120 КБ", U.get("id"), U)
errs = []; resp = []; reqs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("response", lambda r: resp.append(r) if "/api/collections/upd_docs/records?" in r.url else None)
    pg.on("request", lambda r: reqs.append(r.url))
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # СКК: список УПД
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1500); pg.click('[data-skt="upd"]'); pg.wait_for_timeout(2500)
    bodies = []
    for r in resp:
        try: bodies.append((r.url, r.json()))
        except Exception: pass
    lst = [b for u, b in bodies if b.get("items")]
    ok("СКК → УПД: список приходит без текста распознавания", lst and all("ocr" not in it for b in lst for it in b["items"]) and all("fields=" in u for u, _ in bodies), [u for u, _ in bodies][:2])
    ok("…и УПД в списке виден", "Б" + S in pg.inner_text("#skkb"))
    sz = max((len(json.dumps(it, ensure_ascii=False)) for b in lst for it in b["items"] if it.get("number") == "Б" + S), default=0)
    ok("…строка этого УПД в списке лёгкая (меньше 3 КБ, с распознаванием была бы >120 КБ)", 0 < sz < 3000, sz)
    pg.goto(B + "/#/upd/" + U["id"]); pg.wait_for_timeout(2000)
    ok("Карточка УПД открывается как раньше (распознавание там есть)", "Б" + S in pg.inner_text("#main") and pg.evaluate(f"api('GET','/api/collections/upd_docs/records/{U['id']}').then(u=>!!u.ocr)"))
    # журнал медленных запросов
    pg.route("**/api/collections/leftovers/records?*", lambda rt: (time.sleep(1.3), rt.continue_()))
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(3500); pg.unroute("**/api/collections/leftovers/records?*")
    lg = pg.evaluate("SPD.list()")
    ok("Медленный запрос (>1 с) записан: экран, время, адрес", any(x["scr"] == "requests" and x["ms"] >= 1000 and "leftovers" in x["p"] for x in lg), lg[-2:])
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1200); pg.click("#tlSpd"); pg.wait_for_timeout(500)
    ok("Инструменты → «⏱ Скорость»: таблица медленных запросов", "leftovers" in pg.inner_text("#modal") and "requests" in pg.inner_text("#modal"))
    pg.click("#modal [data-close]"); pg.wait_for_timeout(200)
    # заявки: чужие изменения в других разделах не перезапускают список
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelector('#rql').dataset.mark='1'")
    api("POST", "/api/collections/suggestions/records", {"field": "material", "value": "Тест " + S, "key": "material|тест " + S, "last": "2026-01-01 00:00:00"}, SU)
    requests.post(B + "/api/collections/upd_docs/records", headers={"Authorization": SU}, proxies={"http": None}, data={"status": "new", "number": "Ч" + S, "supplier": "ООО Чужой"})
    pg.wait_for_timeout(2500)
    ok("Изменение в УПД (другой раздел) — список заявок не перезагружается", pg.evaluate("document.querySelector('#rql')&&document.querySelector('#rql').dataset.mark==='1'"))
    pg.fill("#rqq", "поиск идёт"); pg.focus("#rqq")
    j = api("POST", "/api/vs/request/create", {"number": "СК-" + S, "object": "Корпус 57", "recipient": "Бригада", "items": [{"material": "Кирпич", "qty_ordered": "5", "unit": "шт"}]}, T["kl"])
    pg.wait_for_timeout(2500)
    ok("Пока вводите поиск — новая чужая заявка не сбивает поле", pg.input_value("#rqq") == "поиск идёт" and pg.evaluate("document.querySelector('#rql').dataset.mark==='1'"))
    pg.fill("#rqq", ""); pg.evaluate("RQ.q='';document.activeElement.blur()")
    api("POST", "/api/vs/request/create", {"number": "СК2-" + S, "object": "Корпус 57", "recipient": "Бригада", "items": [{"material": "Кирпич", "qty_ordered": "5", "unit": "шт"}]}, T["kl"])
    pg.wait_for_timeout(3000)
    try: pg.wait_for_function("t=>document.querySelector('#rql')&&document.querySelector('#rql').innerText.includes(t)", arg="СК2-" + S, timeout=8000)
    except Exception: pass
    ok("Новая заявка (тот же раздел) — список обновился сам", "СК2-" + S in pg.inner_text("#rql"), pg.inner_text("#rql")[:200])
    # карта: свой снимок скачивается один раз
    cfg = api("GET", "/api/collections/smap_cfg/records?perPage=1", None, SU).get("items", [])
    buf = io.BytesIO(); Image.new("RGB", (1600, 1000), (40, 90, 40)).save(buf, "JPEG")
    if cfg: r = requests.patch(B + "/api/collections/smap_cfg/records/" + cfg[0]["id"], headers={"Authorization": T["admin"]}, proxies={"http": None}, files={"bg": ("sat.jpg", buf.getvalue(), "image/jpeg")}).json()
    else: r = requests.post(B + "/api/collections/smap_cfg/records", headers={"Authorization": T["admin"]}, proxies={"http": None}, data={"zones": "[]", "bg_opacity": "0.6"}, files={"bg": ("sat.jpg", buf.getvalue(), "image/jpeg")}).json()
    ok("Свой снимок склада загружен", r.get("bg"), r)
    reqs.clear(); pg.goto(B + "/#/map"); pg.wait_for_timeout(3000)
    n1 = sum(1 for u in reqs if "/api/files/smap_cfg/" in u)
    ok("Карта: снимок скачан (1 раз) и показан", n1 == 1 and pg.locator('img[src^="blob:"]').count() >= 1, n1)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1200); reqs.clear(); pg.goto(B + "/#/map"); pg.wait_for_timeout(2500)
    ok("Карта второй раз — снимок с устройства, без скачивания", sum(1 for u in reqs if "/api/files/smap_cfg/" in u) == 0)
    pg.reload(); pg.wait_for_timeout(1500); reqs.clear(); pg.goto(B + "/#/map"); pg.wait_for_timeout(3000)
    ok("После перезагрузки страницы — тоже без скачивания (хранится на устройстве)", sum(1 for u in reqs if "/api/files/smap_cfg/" in u) == 0)
    br.close()
ok("Без JS-ошибок", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
