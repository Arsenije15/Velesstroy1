#!/usr/bin/env python3
# VELESSTROY 1.9.81 — «🤝 Чужие заявки»: заявка коллеги (поле «кладовщик»), выдача строкой «заявка позиция количество» (в ноль не обязательно, больше — с пометкой),
# фото груза и заявки, журнал с отменой, Excel (лист «Выдача» + «По кладовщикам»); фактический остаток и «на почте → Принято»
import json, os, io, time, uuid, base64, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from PIL import Image
from openpyxl import load_workbook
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
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:800]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, sort=""): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt) + ("&sort=" + sort if sort else ""), None, SU).get("items", [])
def one(col, id_): return api("GET", f"/api/collections/{col}/records/{id_}", None, SU)
KL = T["kl"]; AD = T["admin"]; KLID = json.loads(base64.urlsafe_b64decode(KL.split(".")[1] + "==="))["id"]
def jpg(c): b = io.BytesIO(); Image.new("RGB", (80, 60), c).save(b, "JPEG"); return b.getvalue()
def mk(no, items, handed=True, keeper=""):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Прораб " + S, "handed": handed, "keeper": keeper, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, KL)
    rid = r.get("request"); return rid, sorted(get("request_items", f"request='{rid}'"), key=lambda x: x["sort"])
N1, N2, N3 = "81" + S, "Ч81-" + S, "З81-" + S
M2 = "Шпатлевка Чужая " + S
R1, I1 = mk(N1, [("Кирпич Ч" + S, 500, "шт"), (M2, 10, "меш"), ("Сетка Ч" + S, 50, "шт")], handed=False, keeper="Йованович А.")
R2, I2 = mk(N2, [("Цемент Ч" + S, 20, "меш"), ("Песок Ч" + S, 5, "т")])
R3, I3 = mk(N3, [("Гвозди Ч" + S, 5, "кг")])
cz = api("POST", "/api/vs/request/status", {"request": R3, "action": "close", "comment": "тест", "override": "тест закрытия"}, AD)
r1 = one("requests", R1)
ok("Подготовка: заявка З81 закрыта (для проверки «закрыта»)", one("requests", R3).get("status") == "closed", cz)
ok("Чужая заявка: поле «кладовщик» сохранено, заявка «на почте»", r1.get("keeper") == "Йованович А." and not r1.get("handed_at"), (r1.get("keeper"), r1.get("handed_at")))
ok("Кладовщик запомнился в подсказках", any(x["value"] == "Йованович А." for x in get("suggestions", "field='keeper'")), "")
fs = api("POST", "/api/vs/fstock/save", {"name": M2, "unit": "меш", "qty": "50"}, AD)
# предпросмотр
txt = f"{N1} 2 5\n{N1},3,60\nЯЯЯ-{S} 1 1\n{N1} 9 1\n{N2} 1 1\n{N3} 1 1\nабв"
pv = api("POST", "/api/vs/foreign/preview", {"text": txt}, KL)
rows = pv.get("rows", [])
ok("Предпросмотр: 3 строки верные, 4 с понятной ошибкой (не найдена / нет позиции 9 / закрыта / не понял)", pv.get("ok") == 3 and pv.get("bad") == 4 and "не найдена" in rows[2]["err"] and "нет позиции 9" in rows[3]["err"] and "закрыта" in rows[5]["err"] and "Не понял" in rows[6]["err"], [(o.get("line"), o.get("err")) for o in rows])
ok("…«7015,3,60» понят; больше заявки — пометка +10; «в ноль не обязательно» — останется 5", rows[1].get("pos") == 3 and rows[1].get("qty") == 60 and rows[1].get("over") == 10 and rows[0].get("left") == 5, (rows[0], rows[1]))
bad = api("POST", "/api/vs/foreign/issue", {"text": txt, "keeper": "Петров К."}, KL)
ok("С ошибками — не записывает, перечисляет строки", bad.get("_err") == 400 and "строка 3" in bad.get("_body", "") and one("request_items", I1[1]["id"])["qty_issued"] == 0, bad)
good = f"{N1} 2 5\n{N1} 3 60\n{N2} 1 1"
j = api("POST", "/api/vs/foreign/issue", {"text": good, "keeper": "Петров К.", "date": time.strftime("%Y-%m-%d"), "note": "тест чужих"}, KL)
ok("Записано: 3 строки по 2 заявкам", len(j.get("rows", [])) == 3 and len(j.get("requests", [])) == 2, j)
it = {x["id"]: x for x in get("request_items", f"request='{R1}' || request='{R2}'")}
ok("Вычтено из заявок: Шпатлевка 5 из 10 (остаток 5), Сетка 60 из 50 (больше — записано), Цемент 1 из 20", it[I1[1]["id"]]["qty_issued"] == 5 and it[I1[2]["id"]]["qty_issued"] == 60 and it[I2[0]["id"]]["qty_issued"] == 1, [it[k]["qty_issued"] for k in it])
r1 = one("requests", R1); r2 = one("requests", R2)
ok("Чужая заявка «на почте» → «Принято»; кладовщик заявки не перезаписан, у своей (без кладовщика) — появился", r1.get("handed_at") and r1.get("keeper") == "Йованович А." and r2.get("keeper") == "Петров К.", (r1.get("handed_at"), r1.get("keeper"), r2.get("keeper")))
FI = get("foreign_issues", f"batch='{j.get('batch')}'", "created")
ok("Журнал: 3 записи — дата, кладовщик, позиция, количество, «выдано всего», заказано, кто внёс", len(FI) == 3 and all(x["keeper"] == "Петров К." and x["date"] == time.strftime("%Y-%m-%d") and x["by"] == KLID for x in FI) and FI[1]["pos"] == 3 and FI[1]["issued_after"] == 60 and FI[1]["ordered"] == 50, [(x["number"], x["pos"], x["qty"], x["issued_after"]) for x in FI])
lg = get("activity_log", f"action='request_issue' && entity_id='{R1}'")
ok("Журнал действий: «🤝 чужая заявка, кладовщик Петров К.»", any("чужая заявка" in x["summary"] and "Петров К." in x["summary"] for x in lg), [x["summary"][:120] for x in lg])
fq = get("fstock", f"name='{M2}'")
ok("Перекрёстно: фактический остаток уменьшился (50 → 45)", fq and fq[0]["qty"] == 45, fq[:1])
ph = api("POST", "/api/vs/foreign/photos", {"batch": j.get("batch"), "per": {R1: {"cargo": 2, "doc": 1}}}, KL)
FI = get("foreign_issues", f"batch='{j.get('batch')}'", "created")
ok("Фото: счёт фото груза и заявки — в журнале по заявке", FI[0]["ph_cargo"] == 2 and FI[0]["ph_doc"] == 1 and FI[2]["ph_cargo"] == 0, [(x["ph_cargo"], x["ph_doc"]) for x in FI])
u = api("POST", "/api/vs/foreign/undo", {"id": FI[2]["id"]}, KL)
ok("✕ Отменить запись — выданное вернулось (Цемент 0), запись удалена", not u.get("_err") and one("request_items", I2[0]["id"])["qty_issued"] == 0 and not get("foreign_issues", f"id='{FI[2]['id']}'"), u)
aj = api("POST", "/api/vs/foreign/issue", {"text": f"{N2} 2 1", "keeper": "Админов"}, AD)
ub = api("POST", "/api/vs/foreign/undo", {"id": (aj.get("rows") or [{}])[0].get("id", "x")}, KL)
ua = api("POST", "/api/vs/foreign/undo", {"id": (aj.get("rows") or [{}])[0].get("id", "x")}, AD)
ok("Чужую запись (админа) кладовщик не отменит — только свою; руководитель/админ — любую", ub.get("_err") == 403 and not ua.get("_err") and one("request_items", I2[1]["id"])["qty_issued"] == 0, (ub, ua))
up = api("POST", "/api/vs/request/update", {"request": R2, "keeper": ""}, KL)
ok("Изменить заявку: кладовщик стёрт — снова своя, в журнале «было → стало»", not up.get("_err") and not one("requests", R2).get("keeper") and any("Чужая заявка" in x["summary"] for x in get("activity_log", f"entity_id='{R2}' && action='request_update'")), up)
# перекрёстно с 1.9.80: машина из погрузки «в пути» (выдача уже записана) — заявку закрыть не мешает
tl = api("POST", "/api/vs/quick/load", {"cid": "c" + S, "groups": [{"vehicle": "Закрытие " + S, "rows": [{"item": I2[1]["id"], "qty": "5"}]}]}, KL)
api("POST", "/api/collections/request_files/records", {"request": R2, "kind": "close", "uploaded_by": KLID}, KL, files={"file": ("cl.jpg", jpg("gray"), "image/jpeg")})
cl = api("POST", "/api/vs/request/status", {"request": R2, "action": "close", "comment": "тест: цемент не весь"}, KL)
ok("Перекрёстно 1.9.80: машина из погрузки «в пути» (выдача записана) — заявка закрывается без «незавершённой отгрузки»", (tl.get("groups") or [{}])[0].get("shipment") and not cl.get("_err") and one("requests", R2).get("status") == "closed", cl)
# ---------- UI ----------
errs = []
with sync_playwright() as p:
    br = p.chromium.launch()
    def login(ctx):
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
        pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
        if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
        return pg
    pc = login(br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", accept_downloads=True))
    pc.goto(B + "/#/requests"); pc.wait_for_timeout(2000)
    pc.click('[data-rs="fgn"]'); pc.wait_for_timeout(2000)   # 1.9.102: вместо галочки — вкладка «🤝 Чужие»
    lst = pc.inner_text("#rql")
    ok("Заявки: вкладка «🤝 Чужие» — видна чужая заявка со значком 🤝 кладовщика, своя — нет", ("№ " + N1) in lst and "🤝 Йованович А." in lst and N2 not in lst, lst[:300])
    pc.click('[data-rs="open"]'); pc.wait_for_timeout(800)
    pc.goto(B + "/#/request/" + R1); pc.wait_for_timeout(2500)
    ok("Заявка: «🤝 Кладовщик — Йованович А. — чужая заявка»", "Йованович А." in pc.inner_text("#main") and "чужая заявка" in pc.inner_text("#main"), "")
    pc.goto(B + "/#/quick"); pc.wait_for_timeout(1800)
    ok("«🚀 Быстро»: плитка «🤝 Чужие заявки»", pc.locator('[data-qk="foreign"]').count() == 1, pc.evaluate("[...document.querySelectorAll('#qkg [data-qk]')].map(x=>x.dataset.qk)"))
    pc.click('[data-qk="foreign"]'); pc.wait_for_timeout(2500)
    ok("→ раздел «🤝 Чужие заявки»: строки, журнал, открытые чужие", pc.locator("#fgt").count() == 1 and pc.locator("#fgl table").count() == 1 and ("№ " + N1) in pc.inner_text("#fgo"), pc.inner_text("#main")[:300])
    pc.fill("#fgt", f"{N1} 1 120\n{N1} 9 1"); pc.wait_for_timeout(1800)
    pt = pc.inner_text("#fgp")
    ok("Предпросмотр на экране: строка «Кирпич 0 → 120», ошибка «нет позиции 9»; кладовщик подставился", "Кирпич" in pt and "нет позиции 9" in pt and pc.input_value("#fgk") == "Йованович А.", (pt[:300], pc.input_value("#fgk")))
    pc.click("#fgok"); pc.wait_for_timeout(1500)
    ok("С ошибкой — не записано, сообщение со строкой", one("request_items", I1[0]["id"])["qty_issued"] == 0 and "строка 2" in pc.inner_text("#toast"), pc.inner_text("#toast")[:200])
    pc.fill("#fgt", f"{N1} 1 120"); pc.wait_for_timeout(1800)
    pc.set_input_files("#fgc", files=[{"name": "c.jpg", "mimeType": "image/jpeg", "buffer": jpg("red")}])
    pc.set_input_files(f'[data-fgdoc="{R1}"]', files=[{"name": "z.jpg", "mimeType": "image/jpeg", "buffer": jpg("white")}]); pc.wait_for_timeout(400)
    ok("📷 Фото груза и 📷 Фото заявки № … — миниатюры", pc.locator("#fgct img").count() == 1 and pc.locator("#fgdocs img").count() == 1, "")
    pc.click("#fgok"); pc.wait_for_timeout(3500)
    ok("✅ Записано: Кирпич 120 из 500; поле очищено", one("request_items", I1[0]["id"])["qty_issued"] == 120 and pc.input_value("#fgt") == "", pc.inner_text("#toast")[:200])
    fl = get("request_files", f"request='{R1}'")
    ok("Фото в заявке: груз (Прочее) и заявка (Подписи) с подписью «🤝 … кладовщик Йованович А.»", any(f["kind"] == "other" and "Фото груза" in f["comment"] for f in fl) and any(f["kind"] == "signed" and "Йованович А." in f["comment"] for f in fl), [(f["kind"], f["comment"]) for f in fl])
    lastf = get("foreign_issues", f"request='{R1}' && pos=1")
    ok("В журнале: фото 🚚 1 📄 1", lastf and lastf[0]["ph_cargo"] == 1 and lastf[0]["ph_doc"] == 1 and "🚚 1" in pc.inner_text("#fgl"), lastf[:1])
    with pc.expect_download() as dl: pc.click("#fgx2")
    pth = "/tmp/fg81.xlsx"; dl.value.save_as(pth); wb = load_workbook(pth)
    ws = wb["Выдача"]; hd = [c.value for c in ws[4]]
    rows_x = [[c.value for c in r] for r in ws.iter_rows(min_row=5)]
    ok("Excel: лист «Выдача» — заголовок, дата, кладовщик, заявка, позиция, выдано, всего, остаток, фото; шапка цветная", ws["A1"].value == "ВЫДАЧА ПО ЧУЖИМ ЗАЯВКАМ" and hd[:3] == ["Дата", "Кладовщик", "№ заявки"] and "Фото груза" in hd and ws["A4"].fill.fgColor.rgb not in (None, "00000000", "FFFFFFFF") and any(r[2] == N1 and r[6] and "Кирпич" in r[6] for r in rows_x), (hd, ws["A4"].fill.fgColor.rgb, rows_x[:2]))
    ok("Excel: лист «По кладовщикам» — Петров К. и Йованович А.", "По кладовщикам" in wb.sheetnames and {r[0].value for r in wb["По кладовщикам"].iter_rows(min_row=5)} >= {"Петров К.", "Йованович А."}, [r[0].value for r in wb["По кладовщикам"].iter_rows(min_row=5)])
    pc.fill("#fgkf", "Петров"); pc.wait_for_timeout(1500)
    ok("Фильтр журнала по кладовщику", "Петров К." in pc.inner_text("#fgl") and "Йованович" not in pc.inner_text("#fgl"), pc.inner_text("#fgl")[:200])
    pc.fill("#fgkf", ""); pc.wait_for_timeout(800)
    pc.click("#fgNew"); pc.wait_for_timeout(1500)
    ok("«＋ Чужая заявка» — форма заявки (PDF/фото) с полем «🤝 Кладовщик», уже заполненным", pc.locator("#modal #rk").count() == 1 and pc.input_value("#rk") != "" and pc.locator("#modal #ocrf").count() == 1, pc.locator("#modal #rk").count())
    pc.click("#modal [data-close]") if pc.locator("#modal [data-close]").count() else None
    ph_ = login(br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU", is_mobile=True, has_touch=True))
    ph_.goto(B + "/#/foreign"); ph_.wait_for_timeout(2500)
    ok("Телефон: «Чужие заявки» без горизонтальной прокрутки страницы", ph_.evaluate("document.documentElement.scrollWidth<=innerWidth+1") and ph_.locator("#fgt").count() == 1, ph_.evaluate("document.documentElement.scrollWidth"))
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.81: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
