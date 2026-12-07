#!/usr/bin/env python3
# VELESSTROY 1.9.61 — ⚡ команды («пропуск 7015 первые две»), пропуск-черновик (сохраняется сам → «Подтвердить» → печать),
# ⚡ Пульт: квадраты «на почте / открытые / долг / приёмка / пропуска» с тем, чего не хватает; игры и сказка убраны
import json, os, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
def upload(col, fields, fname, data, ctype="image/png"):
    bd = "----vs" + S; body = b""
    for k, v in fields.items(): body += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += f'--{bd}\r\nContent-Disposition: form-data; name="file"; filename="{fname}"\r\nContent-Type: {ctype}\r\n\r\n'.encode() + data + f"\r\n--{bd}--\r\n".encode()
    r = urllib.request.Request(B + f"/api/collections/{col}/records", data=body, method="POST", headers={"Content-Type": "multipart/form-data; boundary=" + bd, "Authorization": SU})
    return json.loads(urllib.request.urlopen(r, timeout=60).read())
PNG = open(H + "shots/5_z_mobile.png", "rb").read()
NO = "П61-" + S
M = [f"Арматура А500 12 мм П{S}", f"Уголок 50х5 П{S}", f"Швеллер 16П П{S}"]
R1 = api("POST", "/api/vs/request/create", {"number": NO, "object": "Корпус 61", "recipient": "Прораб Иванов", "handed": True,
     "items": [{"material": M[0], "qty_ordered": "2,5", "unit": "т"}, {"material": M[1], "qty_ordered": "40", "unit": "м"}, {"material": M[2], "qty_ordered": "6", "unit": "шт"}]}, T["admin"])
RID = R1.get("request"); ok("Подготовка: открытая заявка " + NO, RID, R1)
R2 = api("POST", "/api/vs/request/create", {"number": "ПЧ-" + S, "object": "Корпус 62", "recipient": "Прораб Петров", "handed": False, "items": [{"material": "Труба " + S, "qty_ordered": "1", "unit": "шт"}]}, T["admin"]); RID2 = R2.get("request")
SH = api("POST", "/api/collections/request_shipments/records", {"request": RID, "status": "preparing", "vehicle": "Камаз 583 " + S}, SU)
RC = api("POST", "/api/vs/upd/check", {"upd": "Ю61-" + S, "supplier": "ООО Пульт " + S, "steps": True}, T["kl"]).get("receipt")

errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); c = br.new_context(viewport={"width": 1366, "height": 900}, locale="ru-RU")
    pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    ok("Меню: «Пульт» и кнопка ⚡", pg.locator('header nav a[data-n="pult"]').count() == 1 and pg.locator("#cmdb").count() == 1)
    # --- разбор команд (сербский и русский)
    r = pg.evaluate("""[cmdPos('prve dve'),cmdPos('первые три'),cmdPos('1,3'),cmdPos('1-3'),cmdPos('все'),cmdPos('dve pozicije'),cmdPos('prvu'),
      cmdParse('приёмка').tile,cmdParse('propusk 7015').kind,cmdParse('пропуска черновики').tile,cmdParse('otvorene zajavke').tile,cmdParse('zajavke u pošti').tile,cmdParse('заявка 7015').kind]""")
    ok("Разбор: «prve dve»/«первые три»/«1,3»/«1-3»/«все»/«dve pozicije»/«prvu»", r[:7] == [[1, 2], [1, 2, 3], [1, 3], [1, 2, 3], [], [1, 2], [1]], r[:7])
    ok("Разбор: приёмка/пропуск №/черновики/otvorene/u pošti/заявка №", r[7:] == ["rcp", "pass", "pass", "open", "mail", "req"], r[7:])
    # --- ⚡ «пропуск № первые две» → черновик, всё заполнено
    pg.click("#cmdb"); pg.wait_for_timeout(300); pg.fill("#cmdki", f"пропуск {NO} первые две"); pg.wait_for_timeout(200)
    ok("Подсказка «Понял: пропуск по заявке … позиции 1, 2»", "позиции 1, 2" in pg.inner_text("#cmdkh") and NO in pg.inner_text("#cmdkh"), pg.inner_text("#cmdkh"))
    pg.press("#cmdki", "Enter"); pg.wait_for_timeout(2000)
    P = get("passes", f"request='{RID}'")
    ok("Черновик сохранён сам: «Велесстрой склад — заявка № …», 2 позиции, МОЛ «Велесстрой склад»", len(P) == 1 and P[0]["status"] == "draft" and P[0]["title"] == f"Велесстрой склад — заявка № {NO}"
       and [x["n"] for x in P[0]["rows"]] == M[:2] and P[0]["mol"] == "Велесстрой склад" and P[0]["no"] == NO, P)
    # 1.9.62: «Ответственный» — кто делает пропуск (по просьбе Милоша), заявитель — отдельно, в скобках под материалом
    ok("Поля подставлены: остаток «т 2,5», заявитель — прораб, куда — объект, машина — из отгрузки", P and P[0]["rows"][0]["q"] == "т 2,5" and P[0]["rows"][0]["a"] == "Прораб Иванов" and P[0]["rows"][0]["w"] == P[0]["resp"] and P[0]["rows"][0]["d"] == "Корпус 61" and P[0]["vehicle"] == "Камаз 583 " + S, P[:1])
    t = pg.inner_text("#modal")
    hd = pg.input_value("#qph")
    ok("Окно пропуска: ЧЕРНОВИК; пустые поля — в жёлтой рамке, заполненные — нет", "ЧЕРНОВИК" in t and (("qneed" in (pg.get_attribute("#qph", "class") or "")) == (hd == "")) and "qneed" not in (pg.get_attribute("#qpv", "class") or ""), (t[:200], hd))
    pg.fill("#qph", ""); pg.wait_for_timeout(200); ok("Стёрли поле — жёлтая рамка появилась", "qneed" in (pg.get_attribute("#qph", "class") or ""))
    HEAD = "Начальник участка Петров " + S
    pg.fill("#qph", HEAD); pg.wait_for_timeout(1600)
    ok("Изменение сохраняется само (без кнопки)", get("passes", f"id='{P[0]['id']}'")[0]["head"] == HEAD and "сохранён" in pg.inner_text("#qpst"))
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    pg.keyboard.press("Control+k"); pg.wait_for_timeout(300); ok("Ctrl+K открывает команду", pg.locator("#cmdki").count() == 1)
    pg.fill("#cmdki", f"propusk {NO}"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(1500)
    P2 = get("passes", f"request='{RID}'")
    ok("Повторная команда — тот же черновик, правки не потеряны (не дубль)", len(P2) == 1 and P2[0]["head"] == HEAD and len(P2[0]["rows"]) == 2 and pg.input_value("#qph") == HEAD, P2)
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    pg.click("#cmdb"); pg.fill("#cmdki", f"пропуск {NO} 1,3"); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(1500)
    P3 = get("passes", f"request='{RID}'")
    ok("«пропуск № 1,3» — строки черновика заменены на позиции 1 и 3", len(P3) == 1 and [x["n"] for x in P3[0]["rows"]] == [M[0], M[2]] and P3[0]["head"] == HEAD, P3)
    # подтвердить → нельзя менять → печать с именем файла
    pg.click("#qpok"); pg.wait_for_timeout(1500)
    P4 = get("passes", f"request='{RID}'")[0]
    ok("«Подтвердить»: статус, кто подтвердил; поля закрыты; есть печать", P4["status"] == "confirmed" and P4["confirmed_by_name"] and "ПОДТВЕРЖДЁН" in pg.inner_text("#modal") and pg.is_disabled("#qph") and pg.locator("#qpp").count() == 1, P4)
    ok("Подтверждённый не меняется через API", api("POST", "/api/vs/pass/save", {"id": P4["id"], "head": "X"}, T["admin"]).get("_err") == 400)
    pg.click("#qpp"); pg.wait_for_timeout(1200)
    ok("Печать: имя PDF «Велесстрой склад — заявка № …», строки в пропуске", pg.evaluate("document.title") == f"Велесстрой склад — заявка № {NO}" and M[2] in pg.inner_text("#prt") and f"№ {NO}" in pg.inner_text("#prt"), pg.evaluate("document.title"))
    pg.click("#pfX"); pg.wait_for_timeout(300)
    ok("После закрытия печати — прежнее имя вкладки", "Велесстрой склад — заявка" not in pg.evaluate("document.title"))
    lg = get("activity_log", f"action='pass_confirm' && entity_id='{P4['id']}'")
    ok("Перекрёстно: «История» — пропуск подтверждён", len(lg) == 1 and NO in lg[0]["summary"], lg)
    # --- заявка: блок «Пропуска»
    pg.goto(B + f"/#/request/{RID}"); pg.wait_for_timeout(2500); t = pg.inner_text("#rqps")
    ok("Страница заявки: пропуск с отметкой «ПОДТВЕРЖДЁН»", f"заявка № {NO}" in t and "ПОДТВЕРЖДЁН" in t, t)
    pg.click("#rqpsNew"); pg.wait_for_timeout(1500)
    ok("Кнопка «Пропуск по заявке» — новый черновик (все 3 позиции)", len([x for x in get("passes", f"request='{RID}' && status='draft'") if len(x["rows"]) == 3]) == 1)
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # --- ⚡ Пульт
    pg.goto(B + "/#/pult"); pg.wait_for_timeout(3000)
    PU = api("GET", "/api/vs/pult", None, T["admin"])
    nOpen = len(get("requests", "status='open' && handed_at!=''")); nMail = len(get("requests", "status='open' && handed_at=''"))
    tiles = {k: pg.locator(f'[data-pt="{k}"] .n').inner_text() for k in ["mail", "open", "debt", "rcp", "pass"]}
    ok("Квадраты: числа совпадают с базой (на почте / открытые / черновики пропусков)", tiles["open"] == str(nOpen) and tiles["mail"] == str(nMail) and tiles["pass"] == str(PU["pass"]["n"]) and PU["pass"]["drafts"] == len(get("passes", "status='draft'")), (tiles, nOpen, nMail))
    pg.click('[data-pt="open"]'); pg.wait_for_timeout(500); pg.fill("#pultq", NO); pg.wait_for_timeout(600); t = pg.inner_text("#pultl")
    ok("Открытые: у заявки видно, чего нет — подписи, фото груза, телефон", "нет подписи: ОМТС" in t and "нет фото груза" in t and "Камаз 583" in t and "нет телефона" in t, t[:400])
    pg.click('[data-pt="mail"]'); pg.fill("#pultq", "ПЧ-" + S); pg.wait_for_timeout(600); t = pg.inner_text("#pultl")
    ok("На почте: «не передана на склад»", "не передана на склад" in t, t[:300])
    pg.click('[data-pt="rcp"]'); pg.fill("#pultq", "Ю61-" + S); pg.wait_for_timeout(600); t = pg.inner_text("#pultl")
    ok("Приёмка: нет фото УПД, фото груза, материалов, места выгрузки", all(x in t for x in ["нет фото УПД", "нет фото груза", "нет материалов", "не отмечено место выгрузки"]), t[:400])
    pg.click('[data-pt="pass"]'); pg.fill("#pultq", NO); pg.wait_for_timeout(600); pg.locator("#pultl [data-pass]").first.click(); pg.wait_for_timeout(1200)
    ok("Пропуска: черновик открывается из квадрата", "ЧЕРНОВИК" in pg.inner_text("#modal") and NO in pg.inner_text("#modal"))
    pg.click("#modal button[data-close]"); pg.wait_for_timeout(300)
    # перекрёстно: появилось фото груза — замечание ушло само
    import io, requests; from PIL import Image; b_ = io.BytesIO(); Image.new("RGB", (60, 40), (9, 9, 9)).save(b_, "JPEG")
    import base64; AID = json.loads(base64.urlsafe_b64decode(T["admin"].split(".")[1] + "==="))["id"]
    up = requests.post(B + "/api/collections/request_files/records", headers={"Authorization": SU}, proxies={"http": None}, data={"request": RID, "kind": "shipment", "shipment": SH["id"], "uploaded_by": AID}, files={"file": ("gruz.jpg", b_.getvalue(), "image/jpeg")})
    ok("Подготовка: фото груза загружено", up.status_code == 200, up.text[:200])
    pg.click('[data-pt="open"]'); pg.fill("#pultq", NO); pg.wait_for_timeout(4000); t = pg.inner_text("#pultl")
    ok("Перекрёстно: фото груза загрузили — «нет фото груза» ушло само (живое обновление)", "нет фото груза" not in t and "нет подписи" in t, t[:300])
    pg.fill("#pultq", ""); pg.check("#pultbad"); pg.wait_for_timeout(400)
    ok("«Только где чего-то нет»", pg.locator("#pultl .fxi").count() >= 1)
    # команды-переходы
    pg.fill("#pcmd", "на почте"); pg.press("#pcmd", "Enter"); pg.wait_for_timeout(800); ok("Команда «на почте» → квадрат «Заявки на почте»", pg.url.endswith("#/pult/mail"), pg.url)
    pg.click("#cmdb"); pg.fill("#cmdki", "заявка " + NO); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(1500); ok("Команда «заявка №» открывает заявку", pg.url.endswith("#/request/" + RID), pg.url)
    # игры и сказка убраны
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500)
    ok("Игры и сказка убраны из «Инструменты», калькулятор на месте", pg.locator("#tlGame,#tlTale,#tlVedma").count() == 0 and pg.locator("#calcbox").count() == 1)
    gh = urllib.request.urlopen(B + "/game.html").read().decode(); sk = urllib.request.urlopen(B + "/skazka.html").read().decode()
    ok("Страниц игры и сказки больше нет", "Прихлопни" not in gh and "Чернослав" not in sk)
    br.close()
# --- телефон: кнопка ⚡ внизу
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 390, "height": 844}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    ok("Телефон: круглая кнопка ⚡ видна", pg.locator("#cmdfab").is_visible())
    pg.click("#cmdfab"); pg.wait_for_timeout(300); pg.click('[data-cx="приёмка"]'); pg.press("#cmdki", "Enter"); pg.wait_for_timeout(2500)
    ok("Телефон: пример «приёмка» → квадрат «Приёмка»", pg.url.endswith("#/pult/rcp") and pg.locator('[data-pt="rcp"].on').count() == 1, pg.url)
    br.close()
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "skk1"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    ok("СКК: нет ⚡ и пульта", pg.locator("#cmdb,#cmdfab").count() == 0)
    br.close()
ok("СКК не делает пропуска и не видит пульт (API)", api("POST", "/api/vs/pass/draft", {"no": NO}, T["skk1"]).get("_err") == 403 and api("GET", "/api/vs/pult", None, T["skk1"]).get("_err") == 403)
ok("Без JS-ошибок", not errs, errs)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
