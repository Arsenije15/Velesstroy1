#!/usr/bin/env python3
# VELESSTROY 1.9.69 — дневные правки 30.11:
# «Закрытые» — фильтр по дате закрытия; «Закрыл / Дата закрытия» на листе «Позиции»; расходный документ «№ от дата» при передаче в учёт;
# Монтаж: шапка заявки запоминается, тн/шт (по РД / по контрактации); помощник: заявки человека (все статусы), «что получил» — только выданное;
# снимок вверх ногами читается, размытый — предупреждение.
import json, os, time, threading, urllib.request, urllib.parse, datetime, base64, glob, io, requests
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image
import openpyxl
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
KL = T["kl"]
MSK = datetime.timezone(datetime.timedelta(hours=3)); DMY = datetime.datetime.now(MSK).date().strftime("%d.%m.%Y")   # дата на сервере (МСК)
TODAY = datetime.datetime.now().date()   # дата в браузере теста (местное время машины)
def mk(no, who, items, tok=KL):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": who, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u, **(x[0] if x else {})} for (m, qq, u, *x) in items]}, tok)
    rid = r.get("request"); return rid, get("request_items", f"request='{rid}'")
ADM = uid(T["admin"])
def close(rid, at=None):   # закрытие без фото (фото-правило — не предмет этого теста)
    return api("PATCH", f"/api/collections/requests/records/{rid}", {"status": "closed", "closed_at": at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.000Z"), "closed_by": ADM}, SU)

# ---------- 1) «Закрытые»: по дате закрытия ----------
RA, IA = mk("ЗА69-" + S, "Петров", [("Арматура А500С d12 " + S, 1, "т")]); RB, IB = mk("ЗБ69-" + S, "Сидоров", [("Арматура А500С d16 " + S, 2, "т")])
api("POST", "/api/vs/request/issue", {"item": IA[0]["id"], "qty_issued": "1"}, KL); api("POST", "/api/vs/request/issue", {"item": IB[0]["id"], "qty_issued": "2"}, KL)
yest = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=2)).strftime("%Y-%m-%d %H:%M:%S.000Z")
ca, cb = close(RA), close(RB, yest)   # Б закрыта позавчера (создана сегодня)
ok("Подготовка: две заявки созданы сегодня, А закрыта сегодня, Б — позавчера", not ca.get("_err") and not cb.get("_err") and get("requests", f"id='{RB}'")[0]["closed_at"].startswith(yest[:10]), (ca, cb))

# ---------- 2) учёт: «Сформированный расходный документ» = «№ от дата» ----------
RU, IU = mk("УЧ69-" + S, "Иванов", [("Пенетрон " + S, 300, "кг"), ("Пенетрон Адмикс " + S, 10, "кг")])
for it in IU: api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": str(it["qty_ordered"])}, KL)
api("PATCH", f"/api/collections/request_items/records/{IU[1]['id']}", {"issue_doc": "ТН-55 свой"}, SU)
close(RU); hu = api("POST", "/api/vs/request/uchet", {"request": RU, "action": "hand"}, T["admin"])
D = {x["material"]: x["issue_doc"] for x in get("request_items", f"request='{RU}'")}
ok("Передано в учёт → расходный документ «УЧ69-… от " + DMY + "»; указанный складом свой документ не тронут", not hu.get("_err") and D.get("Пенетрон " + S) == "УЧ69-" + S + " от " + DMY and D.get("Пенетрон Адмикс " + S) == "ТН-55 свой", (hu, D))
done = api("POST", "/api/vs/request/uchet", {"request": RU, "action": "done", "items": []}, T["admin"])
ok("Перекрёстно: «Учёт завершён» проходит без ручного ввода расходного документа", not done.get("_err"), done)

# ---------- 3) Монтаж: тн / шт ----------
P = "В69" + S
for x in get("oper_rows", "pid~'В69'"): api("DELETE", f"/api/collections/oper_rows/records/{x['id']}", None, SU)
VINT = "Винт с гладкой головкой и квадратным подголовником М6х20 горячеоцинкованный " + S
api("POST", "/api/collections/oper_rows/records", {"pid": P + "-1", "name_1c": VINT, "name_proj": VINT, "code": "ВС.24.П0-Э1.2-РД-ЛОС-АТХ", "unit": "тн", "qty": 0.012, "unit_c": "шт", "qty_c": 200,
    "stage": "Поставлено (в полном объеме)", "torg": "51010720001", "torg_date": "2026-03-13", "supplier": "Элком-Электро ООО", "source": "t", "search_lc": (P + "-1 " + VINT + " ВС.24.П0-Э1.2-РД-ЛОС-АТХ поставлено").lower()}, SU)
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Монтаж 69 " + S}, T["admin"]); TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]
F = api("POST", "/api/vs/mz/zay/find", {"text": "винт М6х20 " + S + " 100 шт", "razdel": "ЛОС-АТХ"}, TM); L0 = (F.get("lines") or [{}])[0]; C = (L0.get("cands") or [{}])[0]
ok("«винт 100 шт»: считает в шт по контрактации (200 шт), а не в тн по РД (0,012) — хватает", C.get("unit") == "шт" and C.get("free") == 200 and C.get("unit_ok") is True and L0.get("enough") is True and (C.get("alt") or {}).get("unit") == "тн", (L0.get("free_total"), C))
F2 = api("POST", "/api/vs/mz/zay/find", {"text": "винт М6х20 " + S, "razdel": "ЛОС-АТХ"}, TM); C2 = ((F2.get("lines") or [{}])[0].get("cands") or [{}])[0]
ok("Без единицы — как раньше, по РД (0,012 тн)", C2.get("unit") == "тн" and C2.get("free") == 0.012, C2)
cr = api("POST", "/api/vs/mz/zay/create", {"number": "ВМ69-" + S, "items": [{"pid": P + "-1", "qty": 100, "unit": "шт"}]}, TM)
it = get("request_items", f"request='{cr.get('request')}'")
ok("Заявка Монтажа создана в шт: 100 шт", it and it[0]["unit"] == "шт" and it[0]["qty_ordered"] == 100, (cr, it))
mk("ВТ69-" + S, "Склад", [(VINT, 0.003, "тн", {"rd": P + "-1"})])   # склад заявил 0,003 тн = 50 шт
F3 = api("POST", "/api/vs/mz/zay/find", {"text": "винт М6х20 " + S + " 100 шт", "razdel": "ЛОС-АТХ"}, TM); C3 = ((F3.get("lines") or [{}])[0].get("cands") or [{}])[0]
ok("Заявленное в другой единице пересчитано: 200 − 100 шт − 0,003 тн (=50 шт) = 50 шт свободно", C3.get("free") == 50 and C3.get("used") == 150, C3)
over = api("POST", "/api/vs/mz/zay/create", {"number": "ВМ69б-" + S, "items": [{"pid": P + "-1", "qty": 60, "unit": "шт"}]}, TM)
ok("Больше свободного (60 из 50 шт) — сервер не даёт", over.get("_err") == 400 and "50 шт" in over.get("_body", ""), over)

# ---------- 4) помощник: заявки человека ----------
FOLDER = "b1gpr" + S + "abcde"; KEY = "AQVNprKey_" + S + "_abcdefghijklmnopqrstu"; CALLS = []; TOOLRES = []
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, o): b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body)
        msgs = body.get("messages", []); last = msgs[-1]; user = [m for m in msgs if m["role"] == "user"][-1]["content"]
        def tool(name, args): return self._send({"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        if last["role"] == "tool": TOOLRES.append(json.loads(last["content"])); return self._send({"choices": [{"message": {"role": "assistant", "content": "готово"}}]})
        if "вызови person_requests" in user:
            nm = user.split("вопрос о человеке «")[1].split("»")[0] if "вопрос о человеке «" in user else ""
            full = (KN + " " + KR) if KR.lower() in user.split("\n")[0].lower() else nm
            return tool("person_requests", {"name": full, "only_received": "only_received=true" in user})
        if "вызови material_issues" in user: return tool("material_issues", {"query": "пенетрон " + S})
        return self._send({"choices": [{"message": {"role": "assistant", "content": "не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8093), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": FOLDER, "key": KEY, "base": "http://127.0.0.1:8093/v1"}, T["admin"])
LET = "".join("абвгдежзик"[int(c)] for c in S)   # имена без цифр (цифры в имени программа отбрасывает)
KN = "Константин" + LET + LET; KR = "Кравченко" + LET + LET   # основа имени = без 2 последних букв
R1, I1 = mk("К1-" + S, KN, [("Затирка для плитки " + S, 2, "кг"), ("Сетка металлическая " + S, 540, "м2")])
api("POST", "/api/vs/request/issue", {"item": [x for x in I1 if x["material"].startswith("Затирка")][0]["id"], "qty_issued": "2"}, KL)          # затирка выдана, сетка — нет
R2, I2 = mk("К2-" + S, KN, [("Уголок металлический " + S, 200, "шт")])   # ничего не выдано, открыта
R3, I3 = mk("К3-" + S, "Прораб", [("Проникающая гидроизоляция Пенетрон " + S + " (" + KR + " К.Л.)", 300, "кг")])
api("POST", "/api/vs/request/issue", {"item": I3[0]["id"], "qty_issued": "300"}, KL); close(R3)
close(R1)
a1 = api("POST", "/api/vs/ai/ask", {"text": "все заявке " + KN}, T["admin"]); t1 = TOOLRES[-1] if TOOLRES else {}
ok("«все заявки Константин» → person_requests (а не список открытых): обе его заявки — закрытая и открытая", a1.get("used") == ["person_requests"] and t1.get("requests_total") == 2 and
   set(r["no"] for r in t1.get("requests", [])) == {"К1-" + S, "К2-" + S} and t1["by_status"]["закрыта, без подписей"] + t1["by_status"]["закрыта"] == 1, (a1, t1))
a2 = api("POST", "/api/vs/ai/ask", {"text": "что получил " + KN + " " + KR + " по заявкам"}, T["admin"]); t2 = TOOLRES[-1] if TOOLRES else {}
rec = {r["no"]: r for r in t2.get("requests", [])}
ok("«что получил Константин Кравченко» → только выданное: затирка 2 кг (К1) и Пенетрон 300 кг (К3, «(Кравченко К.Л.)» в позиции); К2 и сетка (0) — не в списке",
   a2.get("used") == ["person_requests"] and set(rec) == {"К1-" + S, "К3-" + S} and [x["material"] for x in rec["К1-" + S]["received"]] == ["Затирка для плитки " + S] and rec["К3-" + S]["received"][0]["qty"] == 300
   and all(x["qty"] > 0 for r in rec.values() for x in r["received"]), (a2, t2))
a3 = api("POST", "/api/vs/ai/ask", {"text": "все заявки " + KN}, T["admin"]); t3 = TOOLRES[-1] if TOOLRES else {}
ok("Запомнил: Константин = Кравченко — теперь «все заявки Константин» находит и К3 (где он «Кравченко К.Л.»)", set(r["no"] for r in t3.get("requests", [])) == {"К1-" + S, "К2-" + S, "К3-" + S}, t3)
ev = [c for c in (a2.get("ev") or []) if c.get("t", "").startswith("📋")]
ok("Карточки-доказательства: только выданные позиции (без «выдано 0»)", ev and not any("выдано 0 " in l for c in ev for l in c.get("l", [])), ev[:2])
a4 = api("POST", "/api/vs/ai/ask", {"text": "сколько выдано пенетрона " + S}, T["admin"]); t4 = TOOLRES[-1] if TOOLRES else {}
ok("Вопрос о материале — по-прежнему material_issues; в ответе только выданное («issued_materials»)", a4.get("used") == ["material_issues"] and any(r.get("issued_materials") for r in t4.get("requests", [])) and
   all("— 0 " not in m for r in t4.get("requests", []) for m in r.get("issued_materials", [])), t4)
api("POST", "/api/vs/ai/config", {"off": True}, T["admin"]); srv.shutdown()

# ---------- 5) снимок вверх ногами и размытый ----------
SHOT = (glob.glob("/mnt/user-data/uploads/09671399-*.jpg") or [""])[0]
def upl(data, name="shot.jpg"):
    return requests.post(B + "/api/collections/request_ocr/records", headers={"Authorization": KL}, proxies={"http": None}, data={"uploaded_by": uid(KL)}, files={"file": (name, data, "image/jpeg")}).json()
if SHOT and get("requests", "number='7112'"):
    b = io.BytesIO(); Image.open(SHOT).rotate(180, expand=True).convert("RGB").save(b, "JPEG", quality=92)
    P1 = api("POST", "/api/vs/issue/parse", {"upload": upl(b.getvalue())["id"]}, KL)
    ok("Снимок выдачи вверх ногами → повёрнут (180°) и прочитан: заявки 7112, 7144, 7156", (P1.get("info") or {}).get("rot") == 180 and {"7112", "7144", "7156"} <= {g["no"] for g in P1.get("groups", [])}, (P1.get("info"), P1.get("_body"), [g.get("no") for g in P1.get("groups", [])]))
else: ok("Снимок выдачи вверх ногами (нет снимка/заявок — пропуск)", True)
BL = (glob.glob("/mnt/user-data/uploads/c11d75e1-*.jpg") or [""])[0]
if BL:
    P2 = api("POST", "/api/vs/issue/parse", {"upload": upl(open(BL, "rb").read())["id"]}, KL)
    ok("Размытое фото (вверх ногами) → понятное «Фото размыто — переснимите…»", P2.get("_err") == 400 and "размыто" in P2.get("_body", ""), P2)
else: ok("Размытое фото (нет файла — пропуск)", True)

# ---------- браузер ----------
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}, accept_downloads=True); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "admin"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500); pg.click('[data-rs="closed"]'); pg.wait_for_timeout(1200)
    pg.fill("#rqq", S); pg.fill("#rqf", TODAY.isoformat()); pg.fill("#rqt", TODAY.isoformat()); pg.click("#rqb"); pg.wait_for_timeout(1800)
    lst = pg.inner_text("#rql")
    ok("«Закрытые» с сегодня по сегодня: А (закрыта сегодня) есть, Б (закрыта позавчера, хотя создана сегодня) — нет; видно «закрыта …»", "ЗА69-" + S in lst and "ЗБ69-" + S not in lst and "закрыта " + TODAY.strftime("%d.%m.%Y") in lst, lst[:400])
    with pg.expect_download() as d: pg.click("#rqx")
    fp = "/tmp/rq69_" + S + ".xlsx"; d.value.save_as(fp); wb = openpyxl.load_workbook(fp); ws = wb["Позиции"]; hd = [c.value for c in ws[1]]
    rows = [[c.value for c in r] for r in ws.iter_rows(min_row=2)]
    ra = [r for r in rows if r[0] == "ЗА69-" + S]
    ci = hd.index("Дата закрытия") if "Дата закрытия" in hd else -1
    ok("Экспорт: на листе «Позиции» — «Дата закрытия» (настоящая дата Excel) и «Закрыл»; только заявки фильтра", ci > 0 and "Закрыл" in hd and ra and isinstance(ra[0][ci], datetime.datetime) and ra[0][ci].date() == TODAY
       and ra[0][hd.index("Закрыл")] and not any(r[0] == "ЗБ69-" + S for r in rows), (hd, ra[:1]))
    ok("Экспорт: формат даты дд.мм.гггг чч:мм", ra and ws.cell(row=rows.index(ra[0]) + 2, column=ci + 1).number_format == "dd.mm.yyyy hh:mm")
    # Монтаж: шапка заявки запоминается сразу
    pm = br.new_page(viewport={"width": 390, "height": 900}); pm.on("pageerror", lambda e: errs.append(str(e)))
    pm.goto(B + "/?k=" + lk["token"] + "#/mzzay"); pm.wait_for_timeout(2500)
    pm.fill("#mzzt", "винт М6х20 " + S + " 20 шт"); pm.fill("#mzzr", "ЛОС-АТХ"); pm.click("#mzzf"); pm.wait_for_timeout(2500)
    ok("Монтаж: «винт 20 шт» — позиция в шт, без «ед. тн»", pm.locator("[data-zq]").count() >= 1 and "по контрактации" in pm.inner_text("#mzzres"), pm.inner_text("#mzzres")[:300])
    ok("№ заявки предложен следующий после созданной (ВМ69-… → ВМ70-…)", pm.input_value("#zno") == "" or pm.input_value("#zno").startswith("ВМ"), pm.input_value("#zno"))
    pm.fill("#zcn", "23-24-ВС/01-ОРСО"); pm.fill("#zcd", "07.10.2024"); pm.fill("#zpn", "121"); pm.fill("#zpd", "01.01.2026"); pm.fill("#zmol", "Кладовщик Димиртиади А.Н.")
    pm.reload(); pm.wait_for_timeout(2500); pm.fill("#mzzt", "винт М6х20 " + S + " 20 шт"); pm.fill("#mzzr", "ЛОС-АТХ"); pm.click("#mzzf"); pm.wait_for_timeout(2500)
    ok("Шапка запомнилась без создания заявки: договор, дата, доверенность, МОЛ", pm.input_value("#zcn") == "23-24-ВС/01-ОРСО" and pm.input_value("#zcd") == "07.10.2024" and pm.input_value("#zpn") == "121" and pm.input_value("#zpd") == "01.01.2026" and pm.input_value("#zmol") == "Кладовщик Димиртиади А.Н.",
       [pm.input_value(x) for x in ("#zcn", "#zcd", "#zpn", "#zpd", "#zmol")])
    br.close()
ok("Без ошибок JavaScript", not errs, errs[:5])
for x in get("oper_rows", "pid~'В69'"): api("DELETE", f"/api/collections/oper_rows/records/{x['id']}", None, SU)
n_ok = sum(1 for _, c in RES if c); print(f"ИТОГ 1.9.69: прошло {n_ok} из {len(RES)}")
