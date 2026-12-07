#!/usr/bin/env python3
# VELESSTROY 1.9.79 — фото с машины (отгрузки) в каждой заявке этой машины: у каждой позиции, которая на машине, и в «Фото по заявке»;
# без копирования файлов (показывается фото отгрузки, одно на снимок); удалили до «Доставлено» — пропадает везде; печать — фото у позиций
import json, os, io, time, uuid, base64, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None, files=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if files:
        bnd = uuid.uuid4().hex; parts = []
        for k, v in (b or {}).items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (bnd, k, v)).encode())
        for k, (fn, content, ct) in files.items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (bnd, k, fn, ct)).encode() + content + b"\r\n")
        parts.append(("--%s--\r\n" % bnd).encode()); data = b"".join(parts); h["Content-Type"] = "multipart/form-data; boundary=" + bnd
    elif b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
KL = T["kl"]; KLID = json.loads(base64.urlsafe_b64decode(KL.split(".")[1] + "==="))["id"]
def jpg(c): b = io.BytesIO(); Image.new("RGB", (80, 60), c).save(b, "JPEG"); return b.getvalue()
def mk(no, items):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Получатель " + S, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, KL)
    rid = r.get("request"); return rid, sorted(get("request_items", f"request='{rid}'"), key=lambda x: x["sort"])
RA, IA = mk("Ф18-" + S, [("Шпатлевка цементная ОСНОВИТ PC22 H мешок " + S, 20, "меш"), ("Шпатлевка цементная ОСНОВИТ PC22 H поддон " + S, 1, "под"), ("Гвозди 100 мм " + S, 5, "кг")])
RB, IB = mk("Ф77-" + S, [("Сетка 4Вр1 100х100 мм " + S, 30, "шт"), ("Проволока вязальная " + S, 2, "кг")])
sh = api("POST", "/api/vs/shipment/create", {"request": "", "lines": [{"item": IA[0]["id"], "qty": "20"}, {"item": IA[1]["id"], "qty": "1"}, {"item": IB[0]["id"], "qty": "30"}], "steps": ["Погрузка"], "vehicle": "177 Камаз " + S, "driver": "Йованович А."}, KL)
SID = sh.get("shipment") or sh.get("id")
ok("Сборная машина: заявки Ф18 (2 поз. из 3) и Ф77 (1 из 2)", SID and len(IA) == 3 and len(IB) == 2, sh)
up = lambda rid, c, n: api("POST", "/api/collections/request_files/records", {"request": rid, "kind": "shipment", "uploaded_by": KLID, "shipment": SID}, KL, files={"file": (n, jpg(c), "image/jpeg")})
P1 = up(RA, "red", "gruz1.jpg"); time.sleep(0.4); P2 = up(RB, "blue", "gruz2.jpg"); time.sleep(0.6)
cp = get("request_files", f"src='{P1.get('id')}' || src='{P2.get('id')}'")
ok("Фото погрузки: 2 снимка; копия в другую заявку машины — как в 1.9.70 (по одной), новых копий файлов нет", P1.get("id") and P2.get("id") and len(cp) == 2 and all(x["kind"] == "shipment" for x in cp), [(x["kind"], x["request"] == RB) for x in cp])
errs = []
def card_info(pg, rid):
    pg.goto(B + "/#/request/" + rid); pg.wait_for_timeout(2500)
    return pg.evaluate("""()=>{const its=[...document.querySelectorAll('#main .card.res')].filter(c=>c.querySelector('[data-mfl]'));
      const per=its.map(c=>{const b=c.querySelector('.shph');return b?b.querySelectorAll('img').length:0});
      const h=[...document.querySelectorAll('#main h2')].find(x=>x.textContent.startsWith('Фото по заявке'));const gen=h?h.nextElementSibling.querySelectorAll('.shph img').length:-1;
      const shc=[...document.querySelectorAll('#main .card')].find(c=>c.textContent.includes('Камаз')&&c.querySelector('[data-shpto],.photos'));const shn=shc?shc.querySelectorAll('.photos img').length:-1;
      return {per,gen,head:h?h.textContent:'',shn,txt:its.map(c=>(c.querySelector('.shph .muted')||{}).textContent||'')}}""")
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    a = card_info(pg, RA)
    ok("Заявка Ф18: у обеих позиций с машины — «🚚 Фото погрузки этой позиции (2)», у «Гвоздей» (не на машине) — нет", a["per"] == [2, 2, 0] and "Фото погрузки этой позиции (2)" in a["txt"][0], a)
    ok("Ф18: «Фото по заявке (2)» — блок «🚚 Фото погрузки — с машин этой заявки» (2)", a["gen"] == 2 and a["head"].startswith("Фото по заявке (2)"), a)
    ok("Ф18: в карточке машины — 2 фото (копия и оригинал не задваиваются)", a["shn"] == 2, a)
    b = card_info(pg, RB)
    ok("Заявка Ф77: «Сетка 4Вр1» (на машине) — 2 фото, «Проволока» — нет; в «Фото по заявке» — 2; в машине — 2 (раньше было 3: копия + оригинал)", b["per"] == [2, 0] and b["gen"] == 2 and b["shn"] == 2, b)
    # печать: фото погрузки у позиций
    pg.evaluate(f"printClosed(['{RA}'])"); pg.wait_for_timeout(2500)
    pr = pg.evaluate("document.querySelector('#prt')?document.querySelector('#prt').innerHTML:''")
    ok("🖨 Печать заявки с фото: фото погрузки — у позиций с машины", (P1.get("id", "x") in pr) and (P2.get("id", "x") in pr), len(pr))
    pg.evaluate("document.querySelector('#prt')&&document.querySelector('#prt').remove()")
    # удалить фото с машины до «Доставлено» — пропадает везде
    d = api("POST", "/api/vs/request/file_delete", {"file": P1["id"]}, KL); time.sleep(0.4)
    ok("Удалили фото 1 с машины (не доставлена) — копия в Ф77 тоже удалена", not d.get("_err") and not get("request_files", f"src='{P1['id']}'"), d)
    a = card_info(pg, RA); b = card_info(pg, RB)
    ok("…в обеих заявках у позиций и в «Фото по заявке» — осталось 1 фото", a["per"] == [1, 1, 0] and a["gen"] == 1 and b["per"] == [1, 0] and b["gen"] == 1, (a, b))
    lg = get("activity_log", f"action='request_file_delete' && entity_id='{RA}'")
    ok("Журнал: «… (и копии в других заявках машины: 1)»", any("копии в других заявках машины: 1" in x["summary"] for x in lg), [x["summary"] for x in lg])
    # после «Доставлено»: удалили оригинал — копия в другой заявке остаётся
    P3 = up(RB, "green", "gruz3.jpg"); time.sleep(0.6)
    api("POST", "/api/vs/request/shipment/action", {"shipment": SID, "action": "send"}, KL)
    dl = api("POST", "/api/vs/request/shipment/action", {"shipment": SID, "action": "deliver", "issue": [{"item": IA[0]["id"], "qty": 20}, {"item": IA[1]["id"], "qty": 1}, {"item": IB[0]["id"], "qty": 30}]}, KL)
    d3 = api("POST", "/api/vs/request/file_delete", {"file": P3.get("id", "x")}, KL); time.sleep(0.4)
    c3 = get("request_files", f"src='{P3.get('id','x')}'")
    ok("После «Доставлено»: удалили фото в Ф77 — копия в Ф18 осталась", not dl.get("_err") and not d3.get("_err") and len(c3) == 1 and c3[0]["request"] == RA, (dl, d3, c3))
    a = card_info(pg, RA)
    ok("…Ф18 по-прежнему видит это фото у позиций (2 фото: фото 2 и копия фото 3)", a["per"][:2] == [2, 2] and a["gen"] == 2, a)
    # перекрёстно: фото позиции (своё) и фото по заявке (своё) — как раньше, отдельно от фото машины
    own = api("POST", "/api/collections/request_files/records", {"request": RA, "kind": "item", "item": IA[2]["id"], "uploaded_by": KLID}, KL, files={"file": ("gv.jpg", jpg("gray"), "image/jpeg")})
    oth = api("POST", "/api/collections/request_files/records", {"request": RA, "kind": "other", "uploaded_by": KLID}, KL, files={"file": ("o.jpg", jpg("white"), "image/jpeg")})
    a = card_info(pg, RA)
    ok("Перекрёстно: своё фото у «Гвоздей» и «Прочее» в заявке — на месте; фото машины у Гвоздей не появилось", own.get("id") and oth.get("id") and a["per"] == [2, 2, 0] and a["head"].startswith("Фото по заявке (4)"), a)   # 1.9.85: фото позиции «Гвоздей» тоже в «Фото по заявке» (3 + 1)
    # телефон
    pm = br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU", is_mobile=True, has_touch=True).new_page(); pm.on("pageerror", lambda e: errs.append(str(e)))
    pm.goto(B + "/"); pm.fill("#li", "kl"); pm.fill("#lp", "Passw0rd1234"); pm.click("#lb"); pm.wait_for_timeout(2500)
    if pm.locator("#tun").count() and pm.locator("#tunx").count(): pm.click("#tunx")
    m = card_info(pm, RB)
    ok("Телефон: в Ф77 у «Сетки» фото погрузки видны, страница без горизонтальной прокрутки", m["per"][0] >= 1 and pm.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), m)
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.79: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
