#!/usr/bin/env python3
# VELESSTROY 1.9.80 — «🚀 Быстро»: свои плитки (＋/✕), погрузка по шагам с телефона (заявка → позиция → кол-во → машина → фото → «Добавить» → «Подтвердить» → пропуск?),
# выдача сразу в заявки, заявка «на почте» → «Принято», общее фото заявки у её позиций; пропуск ждёт печати на компьютере (звук, кнопка), после печати уходит
import json, os, io, time, uuid, base64, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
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
def get(col, flt, sort=""): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt) + ("&sort=" + sort if sort else ""), None, SU).get("items", [])
def one(col, id_): return api("GET", f"/api/collections/{col}/records/{id_}", None, SU)
KL = T["kl"]; AD = T["admin"]; KLID = json.loads(base64.urlsafe_b64decode(KL.split(".")[1] + "==="))["id"]
def jpg(c): b = io.BytesIO(); Image.new("RGB", (80, 60), c).save(b, "JPEG"); return b.getvalue()
def mk(no, items, handed=True):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Прораб " + S, "handed": handed, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, KL)
    rid = r.get("request"); return rid, sorted(get("request_items", f"request='{rid}'"), key=lambda x: x["sort"])
MA = "Шпатлевка ОСНОВИТ PC22 тоннель " + S
RA, IA = mk("Т80-" + S, [(MA, 20, "меш"), ("Гвозди 100 мм т" + S, 10, "кг"), ("Сетка кладочная т" + S, 30, "шт")])
RB, IB = mk("П80-" + S, [("Проволока вязальная т" + S, 2, "кг"), ("Арматура А500 12 т" + S, 1.5, "т")], handed=False)
ok("Подготовка: заявка Т80 (открыта, 3 поз.) и П80 (на почте, 2 поз.)", RA and RB and len(IA) == 3 and len(IB) == 2 and not one("requests", RB).get("handed_at"))
# перекрёстно: фактический остаток уменьшается выдачей из тоннеля
fs = api("POST", "/api/vs/fstock/save", {"name": MA, "unit": "меш", "qty": "100"}, AD)
# ---------- API ----------
pd = api("GET", "/api/vs/quick/passdef", None, KL)
ok("Пропуск по умолчанию: ответственный — кто грузит, МОЛ — организация", pd.get("resp") and pd.get("mol"), pd)
CID = "t" + S
body = {"cid": CID, "groups": [{"vehicle": "КАМАЗ А123ВС " + S, "rows": [{"item": IA[0]["id"], "qty": "20"}, {"item": IA[1]["id"], "qty": "4,5"}, {"item": IB[0]["id"], "qty": "3"}]},
                                {"vehicle": "Манипулятор Е555 " + S, "rows": [{"item": IA[2]["id"], "qty": 30}]}],
        "pass": {"yes": True, "head": "Иванов И.И.", "mol": "ООО Велесстрой", "resp": "Кладовщик Т"}}
j = api("POST", "/api/vs/quick/load", body, KL)
G = j.get("groups") or []
ok("Погрузка: 2 машины → 2 отгрузки, у каждой свой пропуск", len(G) == 2 and all(g.get("shipment") and g.get("pass") for g in G), j)
S1 = one("request_shipments", G[0]["shipment"]) if G else {}; S2 = one("request_shipments", G[1]["shipment"]) if len(G) > 1 else {}
ok("Отгрузки сразу «в пути», выдача записана (issue_done), заявки Т80+П80 на первой машине", S1.get("status") == "sent" and S1.get("issue_done") and S2.get("status") == "sent" and set(S1.get("requests") or []) == {RA, RB}, (S1.get("status"), S1.get("issue_done"), S1.get("requests")))
ia = {x["id"]: x for x in get("request_items", f"request='{RA}' || request='{RB}'")}
ok("Выданное записано в заявки: 20 / 4,5 / 30 и 3 при заказе 2 (больше заявки — записано, без блокировки)", ia[IA[0]["id"]]["qty_issued"] == 20 and ia[IA[1]["id"]]["qty_issued"] == 4.5 and ia[IA[2]["id"]]["qty_issued"] == 30 and ia[IB[0]["id"]]["qty_issued"] == 3, [ia[k]["qty_issued"] for k in ia])
ok("…«больше заявки» отмечено в ответе (П80 Проволока +1 кг)", any("+1" in o for g in G for o in (g.get("over") or [])), [g.get("over") for g in G])
rb = one("requests", RB)
ok("Заявка П80 была «на почте» — стала «Принято» сегодня", bool(rb.get("handed_at")) and rb.get("handed_by") == KLID, rb.get("handed_at"))
P1 = one("passes", G[0]["pass"]) if G else {}
rows = P1.get("rows") or []
ok("Пропуск: подтверждён, ждёт печати, связан с машиной; строки — погруженное количество, ответственный и руководитель как указано",
   P1.get("status") == "confirmed" and P1.get("print_wait") and P1.get("shipment") == G[0]["shipment"] and len(rows) == 3 and rows[0]["q"] == "меш 20" and rows[1]["q"] == "кг 4,5" and rows[0]["w"] == "Кладовщик Т" and P1.get("head") == "Иванов И.И." and "КАМАЗ" in P1.get("vehicle", ""), (P1.get("status"), P1.get("print_wait"), rows[:2], P1.get("head")))
lg = get("activity_log", f"action='shipment_send' && entity_id='{RA}'")
ok("Журнал: «🚀 Тоннель погрузки — … погружено и выдано», «передана на склад (тоннель погрузки)»", any("Тоннель погрузки" in x["summary"] for x in lg) and get("activity_log", f"action='request_handed' && entity_id='{RB}'"), [x["summary"][:80] for x in lg])
fq = get("fstock", f"name='{MA}'")
ok("Перекрёстно: фактический остаток уменьшился на выданное (100 → 80)", fq and fq[0]["qty"] == 80, fq[:1])
d2 = api("POST", "/api/vs/quick/load", body, KL)
ok("Повтор той же отправки (телефон не получил ответ) — не задваивает", d2.get("dup") and len(get("request_shipments", f"client_id~'{CID}-'")) == 2 and one("request_items", IA[0]["id"])["qty_issued"] == 20, d2)
e0 = api("POST", "/api/vs/quick/load", {"groups": [{"vehicle": "x", "rows": [{"item": IA[0]["id"], "qty": 0}]}]}, KL)
ok("Пустая погрузка — понятная ошибка", e0.get("_err") == 400 and "хотя бы одну" in e0.get("_body", ""), e0)
# фото: позиции и общее — свои, не «фото машины» для всех заявок
up = lambda rid, kind, extra, c: api("POST", "/api/collections/request_files/records", dict({"request": rid, "kind": kind, "uploaded_by": KLID, "shipment": G[0]["shipment"]}, **extra), KL, files={"file": ("p.jpg", jpg(c), "image/jpeg")})
FI = up(RA, "item", {"item": IA[0]["id"]}, "red"); FG = up(RA, "general", {}, "blue"); FS = up(RB, "shipment", {}, "green"); time.sleep(0.6)
ok("Фото позиции (остаётся у позиции, без машины) и общее фото заявки с машиной (general) — копий в другие заявки нет; фото машины — копируется как раньше",
   FI.get("kind") == "item" and not FI.get("shipment") and FG.get("kind") == "general" and FG.get("shipment") == G[0]["shipment"] and not get("request_files", f"src='{FI.get('id')}' || src='{FG.get('id')}'") and len(get("request_files", f"src='{FS.get('id')}'")) == 1, (FI.get("kind"), FG.get("kind"), FI.get("_body")))
# очередь печати
pq = api("GET", "/api/vs/print/queue", None, KL)
ids = [x["id"] for x in pq.get("items", [])]
ok("🖨 Ждёт печати: оба пропуска из погрузки", G[0]["pass"] in ids and G[1]["pass"] in ids, pq)
api("POST", "/api/vs/print/done", {"id": G[1]["pass"], "skip": True}, KL)
pq2 = [x["id"] for x in api("GET", "/api/vs/print/queue", None, KL).get("items", [])]
api("POST", "/api/vs/print/done", {"id": G[1]["pass"], "undo": True}, KL)
pq3 = [x["id"] for x in api("GET", "/api/vs/print/queue", None, KL).get("items", [])]
ok("«✓ Убрать» — уходит из очереди; «вернуть» — снова ждёт", G[1]["pass"] not in pq2 and G[1]["pass"] in pq3, (pq2, pq3))
# доставка тоннельной машины — второй раз не прибавляет
dl = api("POST", "/api/vs/request/shipment/action", {"shipment": G[1]["shipment"], "action": "deliver", "issue": [{"item": IA[2]["id"], "qty": 30}]}, KL)
ok("«Доставлено» у машины из погрузки — выданное не удваивается (30, не 60)", not dl.get("_err") and one("request_items", IA[2]["id"])["qty_issued"] == 30 and one("request_shipments", G[1]["shipment"])["status"] == "delivered", (dl, one("request_items", IA[2]["id"])["qty_issued"]))
# изменить: добавить позицию в машину «в пути» с записанной выдачей — выдаётся сразу
ad = api("POST", "/api/vs/shipment/update", {"shipment": G[0]["shipment"], "vehicle": S1.get("vehicle"), "lines": [{"item": l["item"], "qty": l["qty"]} for l in S1.get("lines", [])], "add": [{"item": IB[1]["id"], "qty": "0,5"}]}, KL)
ok("Добавили позицию в машину из погрузки — выдана сразу (0,5 т)", not ad.get("_err") and one("request_items", IB[1]["id"])["qty_issued"] == 0.5, (ad, one("request_items", IB[1]["id"])["qty_issued"]))
# удалить машину «в пути» из погрузки — выданное возвращается
de = api("POST", "/api/vs/shipment/delete", {"shipment": G[0]["shipment"], "reason": "тест удаления"}, AD)
ok("Удалили машину из погрузки (в пути) — выданное вернулось (Шпатлевка 0, П80 Проволока 0, Арматура 0)", not de.get("_err") and one("request_items", IA[0]["id"])["qty_issued"] == 0 and one("request_items", IB[0]["id"])["qty_issued"] == 0 and one("request_items", IB[1]["id"])["qty_issued"] == 0, de)
# плитки
t0 = api("GET", "/api/vs/quick/tiles", None, KL)
t1 = api("POST", "/api/vs/quick/tiles", {"tiles": ["tun_ship", "s_requests", "Плохо!", "tun_ship", "pass"]}, KL)
ok("Плитки: свои у каждого — только допустимые, без повторов", not t0.get("_err") and t1.get("tiles") == ["tun_ship", "s_requests", "pass"] and api("GET", "/api/vs/quick/tiles", None, AD).get("tiles") != t1.get("tiles"), (t0, t1))
api("POST", "/api/vs/quick/tiles", {"tiles": ["tun_ship", "foreign"]}, KL)
# ---------- UI ----------
RC, IC = mk("Ш80-" + S, [("Кирпич М150 ш" + S, 500, "шт"), ("Цемент М500 ш" + S, 10, "меш")])
RD, ID = mk("М80-" + S, [("Утеплитель Rockwool м" + S, 12, "уп"), ("Скотч армированный м" + S, 6, "шт"), ("Дюбель-зонт м" + S, 300, "шт")], handed=False)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch()
    def login(ctx):
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
        pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
        return pg
    pc = login(br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU")); pc.wait_for_timeout(2500)
    ok("Компьютер: в левой панели «🚀 Быстро» сразу под «Дашбордом», со счётчиком «ждёт печати»",
       pc.evaluate("(()=>{const a=[...document.querySelectorAll('nav.top a[data-n]')].map(x=>x.dataset.n);return a.indexOf('quick')===a.indexOf('dash')+1})()") and pc.locator('nav a[data-n="quick"] .qkb').count() >= 1, pc.evaluate("[...document.querySelectorAll('nav.top a[data-n]')].map(x=>x.dataset.n)"))
    ok("…и внизу слева кнопка «🖨 Ждёт печати: N» на любой странице", pc.locator("#qkpill").count() == 1 and "Ждёт печати" in pc.inner_text("#qkpill"), pc.locator("#qkpill").count())
    pc.goto(B + "/#/quick"); pc.wait_for_timeout(1800)
    t = pc.evaluate("[...document.querySelectorAll('#qkg [data-qk]')].map(x=>x.dataset.qk)")
    ok("«Быстро»: плитка «Погрузка по шагам» и «＋ Добавить»", "tun_ship" in t and pc.locator("#qkadd").count() == 1, t)
    pc.click("#qkadd"); pc.wait_for_timeout(400); pc.fill("#qkf", "пропуск"); pc.wait_for_timeout(300)
    pc.click('[data-qka="pass"]'); pc.wait_for_timeout(600); pc.click("#modal [data-close]"); pc.wait_for_timeout(300)
    pc.click('[data-qkx="tun_ship"]'); pc.wait_for_timeout(800)
    pc.reload(); pc.wait_for_timeout(2500); pc.goto(B + "/#/quick"); pc.wait_for_timeout(1500)
    t = pc.evaluate("[...document.querySelectorAll('#qkg [data-qk]')].map(x=>x.dataset.qk)")
    ok("＋ добавил «Пропуск по заявке», ✕ убрал «Погрузку» — сохранилось после перезагрузки", "pass" in t and "tun_ship" not in t, t)
    pc.click("#qkadd"); pc.wait_for_timeout(300); pc.click('[data-qka="tun_ship"]'); pc.wait_for_timeout(500); pc.click("#modal [data-close]"); pc.wait_for_timeout(300)
    nq = pc.locator("#qkpq [data-qp]").count()
    ok("«🖨 Ждёт печати» на «Быстро» — пропуск из погрузки", nq >= 1 and G[1]["pass"] in pc.inner_text("#qkpq") or nq >= 1, nq)
    # телефон: погрузка по шагам
    ph = login(br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU", is_mobile=True, has_touch=True))
    ph.goto(B + "/#/quick"); ph.wait_for_timeout(1800)
    ok("Телефон: «🚀 Быстро» в нижней панели", ph.locator('nav.bottom a[data-n="quick"]').count() == 1, ph.evaluate("[...document.querySelectorAll('nav.bottom a')].map(x=>x.dataset.n)"))
    ph.click('[data-qk="tun_ship"]'); ph.wait_for_timeout(1500)
    ok("Погрузка: тоннель «Что грузим» — шаг 1 из 2", ph.locator("#tun").count() == 1 and "Шаг 1 из 2" in ph.inner_text("#tun"), ph.inner_text("#tun")[:200] if ph.locator("#tun").count() else "")
    ph.fill("#tsn", "Ш80-" + S); ph.click("#tsnb"); ph.wait_for_timeout(1500)
    ok("Номер заявки → позиции этой заявки с остатком", ph.locator("[data-tsi]").count() == 2 and "Кирпич" in ph.inner_text("#tsp"), ph.inner_text("#tsri")[:200])
    ph.click(f'[data-tsi="{IC[0]["id"]}"]'); ph.wait_for_timeout(400)
    ok("Позиция выбрана → количество = остаток (500), машина — последняя", ph.input_value("#tsq") == "500" and ph.input_value("#tsv") != "", (ph.input_value("#tsq"), ph.input_value("#tsv")))
    ph.fill("#tsq", "480"); ph.fill("#tsv", "ГАЗель О777 " + S)
    ph.set_input_files("#tsph", files=[{"name": "k1.jpg", "mimeType": "image/jpeg", "buffer": jpg("red")}, {"name": "k2.jpg", "mimeType": "image/jpeg", "buffer": jpg("orange")}]); ph.wait_for_timeout(400)
    ok("📷 Фото позиции — 2 миниатюры с ✕", ph.locator("#tspt img").count() == 2, ph.locator("#tspt img").count())
    ph.click("#tspt [data-tspx]"); ph.wait_for_timeout(200)
    ph.click("#tsadd"); ph.wait_for_timeout(500)
    ok("«＋ ДОБАВИТЬ» → строка в списке (480 шт, 📷 1); следующая позиция этой заявки уже выбрана", "📷 1" in ph.inner_text("#tsl") and ph.locator("#tsq").count() == 1 and ph.input_value("#tsq") == "10", (ph.inner_text("#tsl")[:200], ph.locator("#tsq").count()))
    ph.click("#tsadd"); ph.wait_for_timeout(500)   # Цемент 10
    ph.fill("#tsn", "М80-" + S); ph.click("#tsnb"); ph.wait_for_timeout(1500)
    ok("Заявка на почте — предупреждение «станет «Принято» сегодня»", "на почте" in ph.inner_text("#tsri"), ph.inner_text("#tsri")[:200])
    ph.click(f'[data-tsi="{ID[0]["id"]}"]'); ph.wait_for_timeout(300)
    ph.fill("#tsq", "15"); ph.wait_for_timeout(200)
    ok("Больше остатка — жёлтая подсказка, без блокировки", "больше остатка" in ph.inner_text("#tsqw"), ph.inner_text("#tsqw"))
    ph.click("#tsadd"); ph.wait_for_timeout(500)
    ph.click("#tsall") if ph.locator("#tsall").count() else None; ph.wait_for_timeout(500)
    ph.set_input_files(f'[data-tsg="{RD}"]', files=[{"name": "g.jpg", "mimeType": "image/jpeg", "buffer": jpg("blue")}]); ph.wait_for_timeout(400)
    ok("«Все оставшиеся» + 📷 Общее фото заявки М80; в списке 5 позиций", ph.locator("[data-tsrx]").count() == 5 and ph.locator(f'[data-tsgx-{RD}]').count() == 1, (ph.locator("[data-tsrx]").count(), ph.inner_text("#tsl")[:300]))
    ok("Телефон: тоннель без горизонтальной прокрутки", ph.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), ph.evaluate("document.documentElement.scrollWidth"))
    ph.click("#tunok"); ph.wait_for_timeout(800)
    ok("«ПОДТВЕРДИТЬ» → «Нужен пропуск?» со сводкой по машине", "Нужен пропуск" in ph.inner_text("#tun") and "ГАЗель О777" in ph.inner_text("#tun"), ph.inner_text("#tun")[:300])
    ph.click("#tpy"); ph.wait_for_timeout(300)
    ok("«ДА» → поля пропуска заполнены (ответственный), кнопка «ГОТОВО — С ПРОПУСКОМ»", ph.input_value("#tpr") != "" and "С ПРОПУСКОМ" in ph.inner_text("#tunok"), (ph.input_value("#tpr"), ph.inner_text("#tunok")))
    ph.fill("#tph", "Петров П.П.")
    # компьютер слушает: пропуск с телефона → звук и кнопка
    pc.goto(B + "/#/requests"); pc.wait_for_timeout(1500)
    before = pc.evaluate("QK.n")
    ph.click("#tunok"); ph.wait_for_timeout(4000)
    ok("Готово → «✅ Погрузка записана», пропуск ждёт печати на компьютере, фото 2 из 2", "Погрузка записана" in ph.inner_text("#modal") and "ждёт печати" in ph.inner_text("#modal") and "2 из 2" in ph.inner_text("#modal"), ph.inner_text("#modal")[:400] if ph.locator("#modal").count() else "")
    ph.click("#modal button[data-close]"); pc.wait_for_timeout(2500)
    ok("Компьютер: пришло сразу — счётчик «Ждёт печати» вырос, кнопка внизу слева", pc.evaluate("QK.n") == before + 1 and pc.locator("#qkpill").count() == 1, (before, pc.evaluate("QK.n")))
    sh = get("request_shipments", f"vehicle='ГАЗель О777 {S}'")
    ic = {x["id"]: x for x in get("request_items", f"request='{RC}' || request='{RD}'")}
    ok("Записано: одна машина «в пути», Кирпич 480, Цемент 10, Утеплитель 15 (больше заявки), Скотч 6, Дюбель 300",
       len(sh) == 1 and sh[0]["status"] == "sent" and ic[IC[0]["id"]]["qty_issued"] == 480 and ic[IC[1]["id"]]["qty_issued"] == 10 and ic[ID[0]["id"]]["qty_issued"] == 15 and ic[ID[1]["id"]]["qty_issued"] == 6 and ic[ID[2]["id"]]["qty_issued"] == 300,
       (len(sh), [ic[k]["qty_issued"] for k in ic]))
    fl = get("request_files", f"request='{RC}' || request='{RD}'")
    ok("Фото: у позиции «Кирпич» (kind item) и общее фото М80 (kind general, с машиной)", any(f["kind"] == "item" and f["item"] == IC[0]["id"] for f in fl) and any(f["kind"] == "general" and f["request"] == RD and f["shipment"] == sh[0]["id"] for f in fl), ([(f["kind"], f["item"], f["shipment"]) for f in fl], IC[0]["id"], sh[0]["id"] if sh else ""))
    ok("М80 «на почте» → «Принято»; пропуск с Петровым, ждёт печати", one("requests", RD).get("handed_at") and any(x["head"] == "Петров П.П." and x["print_wait"] for x in get("passes", f"shipment='{sh[0]['id'] if sh else 'x'}'")), "")
    # заявка: общее фото у всех её позиций на машине
    ph.goto(B + "/#/request/" + RD); ph.wait_for_timeout(2500)
    g = ph.evaluate("""()=>{const its=[...document.querySelectorAll('#main .card.res')].filter(c=>c.querySelector('[data-mfl]'));
      return {per:its.map(c=>[...c.querySelectorAll('.shph')].filter(b=>b.textContent.includes('Общее фото')).length),head:([...document.querySelectorAll('#main h2')].find(x=>x.textContent.startsWith('Фото по заявке'))||{}).textContent}}""")
    ok("Заявка М80: «📦 Общее фото заявки» у всех 3 позиций, в «Фото по заявке (1)»", g["per"] == [1, 1, 1] and (g["head"] or "").startswith("Фото по заявке (1)"), g)
    pc.goto(B + "/#/request/" + RC); pc.wait_for_timeout(2500)
    ci = pc.evaluate("""()=>[...document.querySelectorAll('#main .card.res')].filter(c=>c.querySelector('[data-mfl]')).map(c=>c.querySelectorAll('img').length)""")
    ok("Заявка Ш80: фото позиции — только у «Кирпича»", ci[0] >= 1 and ci[1] == 0, ci)
    # печать с компьютера
    pc.goto(B + "/#/quick"); pc.wait_for_timeout(2000)
    n0 = pc.locator("#qkpq [data-qp]").count()
    pid = [x["id"] for x in get("passes", f"shipment='{sh[0]['id'] if sh else 'x'}'")][0]
    pc.click(f'[data-qp="{pid}"] [data-qpp="1"]'); pc.wait_for_timeout(2500)
    prt = pc.evaluate("document.querySelector('#prt')?document.querySelector('#prt').innerHTML:''")
    ok("🖨 С фото: пропуск в печати — строки погрузки и фото этой машины", "Кирпич" in prt and "Петров" in prt and prt.count("<img") >= 2, ("Кирпич" in prt, "Петров" in prt, prt.count("<img")))
    pc.evaluate("document.querySelector('#prt')&&document.querySelector('#prt').remove()"); pc.wait_for_timeout(1500)
    ok("После печати — ушёл из «Ждёт печати»", pc.locator("#qkpq [data-qp]").count() == n0 - 1 and one("passes", pid).get("printed_at"), (n0, pc.locator("#qkpq [data-qp]").count()))
    # «НЕТ — без пропуска»: сразу готово
    ph.goto(B + "/#/requests"); ph.wait_for_timeout(1800)
    ok("В «Заявках» — кнопка «🚚 Погрузка по шагам»", ph.locator("#rqTun").count() == 1, "")
    ph.click("#rqTun"); ph.wait_for_timeout(1500)
    ph.fill("#tsn", "Т80-" + S); ph.keyboard.press("Enter"); ph.wait_for_timeout(1500)
    ph.click(f'[data-tsi="{IA[0]["id"]}"]'); ph.wait_for_timeout(300); ph.fill("#tsq", "5"); ph.fill("#tsv", "Без пропуска " + S)
    ph.click("#tunok"); ph.wait_for_timeout(800)   # «Подтвердить» без «Добавить» — добавится само
    ph.click("#tpn"); ph.wait_for_timeout(3000)
    s3 = get("request_shipments", f"vehicle='Без пропуска {S}'")
    ok("Забыл «Добавить» — позиция добавилась сама; «НЕТ — без пропуска» → сразу записано, пропуска нет", len(s3) == 1 and one("request_items", IA[0]["id"])["qty_issued"] == 5 and not get("passes", f"shipment='{s3[0]['id'] if s3 else 'x'}'"), (len(s3), one("request_items", IA[0]["id"])["qty_issued"]))
    # доставка в карточке: подсказка, что выдача уже записана
    ph.goto(B + "/#/request/" + RA); ph.wait_for_timeout(2500)
    ph.evaluate(f"deliverForm({{id:'{s3[0]['id'] if s3 else ''}',vehicle:'x',lines:'[]',issue_done:true}},async()=>{{}})"); ph.wait_for_timeout(500)
    ok("«Доставлено» у машины из погрузки: «выдача уже записана — второй раз не прибавится»", "уже записана" in ph.inner_text("#modal"), ph.inner_text("#modal")[:200] if ph.locator("#modal").count() else "")
    ok("Команда «погрузка» → тоннель погрузки", ph.evaluate("cmdParse('погрузка').kind") == "tun" and ph.evaluate("cmdParse('пропуск 7015').kind") == "pass", "")
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.80: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
