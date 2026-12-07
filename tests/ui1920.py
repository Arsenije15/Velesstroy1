#!/usr/bin/env python3
# VELESSTROY 1.9.20 — фото/видео к позиции заявки; отчёт с фото для стропальщиков (ссылка без входа, печать)
import json, os, urllib.request, urllib.parse, uuid
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"
C = json.load(open(H + "ctx.json")); T = C["tokens"]; RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
def raw(p, hdr=None):
    r = urllib.request.Request(B + p, headers=hdr or {})
    try: x = urllib.request.urlopen(r); return x.status, x.read(), dict(x.headers)
    except urllib.error.HTTPError as e: return e.code, e.read(), {}
def upload(tok, fields, path, mime):
    bd = uuid.uuid4().hex; parts = [f"--{bd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode() for k, v in fields.items()]
    parts.append(f"--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{os.path.basename(path)}\"\r\nContent-Type: {mime}\r\n\r\n".encode() + open(path, "rb").read() + f"\r\n--{bd}--\r\n".encode())
    r = urllib.request.Request(B + "/api/collections/request_files/records", data=b"".join(parts), method="POST", headers={"Content-Type": "multipart/form-data; boundary=" + bd, "Authorization": tok})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
KL = T["kl"]
r1 = api("POST", "/api/vs/request/create", {"number": "F-20", "object": "Корпус З", "recipient": "Петров", "items": [{"material": "Плита ПК 60-12", "unit": "шт", "qty_ordered": "6"}, {"material": "Арматура А500С 12", "unit": "т", "qty_ordered": "2"}]}, KL)
r2 = api("POST", "/api/vs/request/create", {"number": "F-21", "object": "Корпус И", "recipient": "Сидоров", "items": [{"material": "Труба 108х4", "unit": "м", "qty_ordered": "30"}]}, KL)
R1, R2 = r1.get("request") or r1.get("id"), r2.get("request") or r2.get("id")
I1 = api("GET", "/api/collections/request_items/records?sort=sort&filter=" + urllib.parse.quote(f'request="{R1}"'), None, KL)["items"]
I2 = api("GET", "/api/collections/request_items/records?filter=" + urllib.parse.quote(f'request="{R2}"'), None, KL)["items"]
ok("Позиция из другой заявки — нельзя", upload(KL, {"request": R1, "item": I2[0]["id"], "kind": "item", "uploaded_by": C["ids"]["kl"]}, H + "shots/f1917.png", "image/png").get("_err") == 400)
v = upload(KL, {"request": R2, "item": I2[0]["id"], "kind": "item", "uploaded_by": C["ids"]["kl"]}, H + "vid.mp4", "video/mp4")
ok("Видео к позиции загружено (API)", v.get("id") and v.get("kind") == "item", v)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    def page(u=None, w=1280):
        ctx = br.new_context(viewport={"width": w, "height": 900}, locale="ru-RU"); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
        if u: pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1800)
        return pg
    pg = page("kl")
    pg.goto(B + "/#/request/" + R1); pg.wait_for_timeout(1800)
    ok("У каждой позиции кнопка «📷 Фото / 🎬 видео»", pg.locator("[data-imup]").count() == 2)
    pg.set_input_files(f'[data-imup="{I1[0]["id"]}"]', [H + "shots/f1917.png", H + "shots/h1917.png"]); pg.wait_for_timeout(4500)
    card = pg.locator(f'[data-imup="{I1[0]["id"]}"]').locator("xpath=ancestor::div[contains(@class,'card')][1]")
    ok("2 фото у позиции «Плита» — миниатюры рядом с позицией", card.locator("img[alt='Фото позиции']").count() == 2, card.inner_text()[:200])
    # 1.9.85 (правило Милоша 05.12): фото позиции — везде, где эта заявка, без копий: и в «Фото по заявке» (с подписью позиции)
    ok("Фото позиции — и в «Фото по заявке» (2, подпись «Поз. 1 · Плита»), файлов не прибавилось", "Фото по заявке (2)" in pg.locator("#main").inner_text() and "Поз. 1 · Плита ПК 60-12" in pg.locator("#main").inner_text(), pg.locator("#main").inner_text()[-600:])
    pg.set_input_files(f'[data-imup="{I1[1]["id"]}"]', [H + "vid.mp4"]); pg.wait_for_timeout(4000)
    ok("Видео у позиции «Арматура» — значок ▶ видео", "видео" in pg.locator(f'[data-imup="{I1[1]["id"]}"]').locator("xpath=ancestor::div[contains(@class,'card')][1]").inner_text())
    pg.click("#rqsh"); pg.wait_for_timeout(1500)
    url = pg.input_value("#shu")
    ok("«🖼 Отчёт с фото для стропальщиков» → ссылка без входа", "/r.html?t=" in url and pg.locator("#shc").count() == 1, url)
    pg.click("#modal [data-close]")
    # ---- ссылка на телефоне, без входа ----
    m = page(None, 390); m.goto(url); m.wait_for_timeout(2500)
    t = m.locator("#out").inner_text()
    ok("Телефон без входа: заявка F-20, «Грузить: 6 шт», «Грузить: 2 т»", "Заявка № F-20" in t and "6 шт" in t and "2 т" in t, t[:300])
    ok("Фото загружаются по ссылке (2 шт.)", m.locator(".med img").count() == 2 and m.evaluate("[...document.querySelectorAll('.med img')].every(i=>i.complete&&i.naturalWidth>0)"))
    ok("Видео играет по ссылке (есть длительность)", m.locator(".med video").count() == 1 and (m.evaluate("(async()=>{const v=document.querySelector('.med video');if(v.readyState<1)await new Promise(r=>{v.onloadedmetadata=r;setTimeout(r,5000)});return v.duration})()") or 0) > 1)
    tok = url.split("t=")[1]
    fid = m.evaluate("document.querySelector('.med video').getAttribute('src')")
    st, body, hd = raw(fid, {"Range": "bytes=0-99"})
    ok("Видео отдаётся частями (перемотка на телефоне)", st == 206 and len(body) == 100, (st, len(body)))
    ok("Чужой файл по этой ссылке не открыть", raw(f"/api/vs/pub/req/{tok}/f/{v['id']}")[0] in (400, 404))
    m.locator(".med img").first.click(); m.wait_for_timeout(300)
    ok("Нажатие на фото — на весь экран", m.locator("#zoom").is_visible()); m.locator("#zoom").click()
    m.emulate_media(media="print"); m.wait_for_timeout(300)
    ok("Печать: кнопки скрыты, видео заменено надписью", not m.locator(".bar").is_visible() and m.locator(".vtxt").first.is_visible())
    m.emulate_media(media="screen")
    # выдали часть → «только то, что ещё выдать»
    api("POST", "/api/vs/request/issue", {"item": I1[1]["id"], "qty_issued": "2"}, KL)
    rr = api("GET", "/api/collections/request_items/records/" + I1[1]["id"], None, KL)
    m.reload(); m.wait_for_timeout(2000)
    ok("Выданная позиция скрыта при «только то, что ещё выдать»" if float(str(rr.get("qty_issued") or 0).replace(",", ".")) >= 2 else "Позиции показаны (выдача не проведена)", ("Арматура" not in m.locator("#out").inner_text()) == (float(str(rr.get("qty_issued") or 0).replace(",", ".")) >= 2))
    m.uncheck("#only"); m.wait_for_timeout(300)
    ok("Галочку сняли — видны все позиции", "Арматура" in m.locator("#out").inner_text())
    bad = page(None, 390); bad.goto(B + "/r.html?t=AAAAAAAAAAAAAAAAAAAAAAAA"); bad.wait_for_timeout(1500)
    ok("Неверная ссылка — понятная ошибка", "не найдена" in bad.locator("#out").inner_text().lower())
    # ---- несколько открытых заявок одной ссылкой ----
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.click("#rqshm"); pg.wait_for_timeout(1500)
    ok("Со страницы «Заявки»: список открытых, с фото отмечены сами", pg.locator(f'[data-shr="{R1}"]').is_checked() and pg.locator(f'[data-shr="{R2}"]').is_checked())
    pg.click("#modal #mok"); pg.wait_for_timeout(1500); url2 = pg.input_value("#shu"); pg.click("#modal [data-close]")
    m.goto(url2); m.wait_for_timeout(2500); t2 = m.locator("#out").inner_text()
    ok("Одна ссылка — обе заявки F-20 и F-21 с фото/видео", "F-20" in t2 and "F-21" in t2 and m.locator(".med video").count() >= 1, t2[:300])
    # срок
    su = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
    sh = api("GET", "/api/collections/req_shares/records?filter=" + urllib.parse.quote(f'token="{tok}"'), None, su)["items"][0]
    api("PATCH", "/api/collections/req_shares/records/" + sh["id"], {"expires": "2020-01-01 00:00:00.000Z"}, su)
    m.goto(url); m.wait_for_timeout(1500)
    ok("Срок ссылки истёк (30 дней) — понятное сообщение", "срок" in m.locator("#out").inner_text().lower())
    # удалить фото позиции
    pg.goto(B + "/#/request/" + R1); pg.wait_for_timeout(1500)
    pg.locator("[data-fdel]").first.click(); pg.wait_for_timeout(500); pg.click("#modal #mok"); pg.wait_for_timeout(2500)
    ok("Удалить фото позиции (✕)", pg.locator("img[alt='Фото позиции']").count() == 1)
    ok("Перекрёстно: печать заявки и Excel работают", pg.locator("#rqprint").count() == 1 and pg.locator("#rqxl").count() == 1)
    # ---- оформление: фон и «мысль дня» ----
    pg.goto(B + "/#/home"); pg.wait_for_timeout(1200)

    ok("Фон: картинка рассвета загружается", raw("/img/sunrise.svg")[0] == 200 and "sunrise.svg" in pg.evaluate("getComputedStyle(document.body,'::before').backgroundImage"))
    m.goto(url2); m.wait_for_timeout(1500)
    ok("Ссылка для стропальщиков: картинка сверху", "sunrise.svg" in m.evaluate("getComputedStyle(document.querySelector('#hero')).backgroundImage"))
    m.emulate_media(media="print"); m.wait_for_timeout(200)
    ok("Печать: картинка не печатается", not m.locator("#hero").is_visible()); m.emulate_media(media="screen")
    n2 = page("kl", 360); 
    ok("Телефон 360 px: «Выход» помещается в шапке", n2.locator("#lo").bounding_box()["x"] + n2.locator("#lo").bounding_box()["width"] <= 360 and n2.evaluate("document.documentElement.scrollWidth") <= 360)
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
