#!/usr/bin/env python3
# VELESSTROY 1.9.73 — задачи стропальщикам: штамп «ШАГ N · фото i из M» на фото по ссылке, фото к шагу из карточки, предупреждение «шаг без фото»;
# закрытие заявки по позициям (кол-во + фото + «проверено»), «к печати» закрытые заявки (одна и пакет); помощник: справочник (правится в программе),
# документы (MarkItDown) + docs_search, уроки 👍/👎, «Закрыта: дата» и шифр РД в ответе о выдаче, close_request / print_closed;
# ОМТС-барабан: контрагент коротко, № заявки только в имени файла, штамп ОМТС 4 строки, правка строк, ручная проверка в оперативке;
# Монтаж: проектное наименование первым, «нет УПД», «нет количества», поиск по словам человека; отчёт «НЕ ПРОЕКТ» в оперативку; УПД: спецификация, одинаковая цена = один материал
import json, os, time, threading, urllib.request, urllib.parse, datetime, base64, io, subprocess, requests
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
R = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
def form(p, tok, data=None, files=None):
    r = requests.post(B + p, headers={"Authorization": tok} if tok else {}, data=data or {}, files=files or [], proxies={"http": None, "https": None}, timeout=300)
    try: j = r.json()
    except Exception: j = {}
    if r.status_code >= 400: return {"_err": r.status_code, "_body": r.text[:600]}
    return j
def raw(p, tok=None):
    try:
        x = urllib.request.urlopen(urllib.request.Request(B + p, headers={"Authorization": tok} if tok else {}), timeout=120); return x.status, x.read(), dict(x.headers)
    except urllib.error.HTTPError as e: return e.code, b"", {}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
uid = lambda t: json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "==="))["id"]
KL = T["kl"]; ADM = uid(T["admin"])
MSK = datetime.timezone(datetime.timedelta(hours=3)); DMY = datetime.datetime.now(MSK).date().strftime("%d.%m.%Y")
def jpg(color, w=640, h=480):
    b = io.BytesIO(); Image.new("RGB", (w, h), color).save(b, "JPEG", quality=90); return b.getvalue()
J1, J2, J3 = jpg((40, 120, 200)), jpg((200, 60, 60)), jpg((60, 160, 60))
open("/tmp/u73a.jpg", "wb").write(J1); open("/tmp/u73b.jpg", "wb").write(J2)
def mk(no, who, items, tok=KL):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": who, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u, **(x[0] if x else {})} for (m, qq, u, *x) in items]}, tok)
    rid = r.get("request"); return rid, get("request_items", f"request='{rid}'")
def close(rid):
    return api("PATCH", f"/api/collections/requests/records/{rid}", {"status": "closed", "closed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.000Z"), "closed_by": ADM}, SU)

# ================= 1) задачи стропальщикам: штамп, фото к шагу =================
d = {"title": "Разгрузка " + S, "crew": "Бригада 7", "crane": "КС-45717", "place": "Корпус Б", "steps": [
    {"what": "Арматура d12 " + S, "qty": "2", "unit": "т", "from": "Машина", "to": "Площадка 3"}, {"what": "Сетка кладочная " + S, "qty": "40", "unit": "шт", "from": "Склад", "to": "Корпус Б"}]}
t1 = form("/api/vs/stask/save", KL, {"data": json.dumps(d, ensure_ascii=False)}, [("f0", ("a.jpg", J1, "image/jpeg")), ("f0", ("b.jpg", J2, "image/jpeg"))])
TID, TOK = t1.get("id"), t1.get("token")
ok("Задача: 2 шага, в первом 2 фото, во втором нет", t1.get("steps") and len(t1["steps"][0]["ph"]) == 2 and not t1["steps"][1]["ph"], t1)
n0 = t1["steps"][0]["ph"][1]
st, b0, _ = raw(f"/api/vs/pub/stask/{TOK}/photo/{n0}"); st1, b1, h1 = raw(f"/api/vs/pub/stask/{TOK}/photo/{n0}?st=1")
im0 = Image.open(io.BytesIO(b0)).convert("RGB") if b0 else None; im1 = Image.open(io.BytesIO(b1)).convert("RGB") if b1 else None
def orange(im, box):
    px = im.crop(box).getdata(); return sum(1 for p in px if p[0] > 220 and 130 < p[1] < 190 and p[2] < 60)
ok("Фото по ссылке бригады «?st=1»: со штампом — оранжевый «ШАГ 1» слева вверху и тёмная полоса с подписью внизу; оригинал чистый",
   st == 200 and st1 == 200 and "image/jpeg" in h1.get("Content-Type", "") and orange(im1, (0, 0, 220, 120)) > 300 and orange(im0, (0, 0, 220, 120)) == 0
   and sum(im1.crop((0, im1.height - 40, im1.width, im1.height)).convert("L").getdata()) / (40 * im1.width) < 90, (st, st1, h1.get("Content-Type")))
st2, b2, _ = raw(f"/api/vs/pub/stask/{TOK}/photo/{t1['steps'][0]['ph'][0]}?st=1")
ok("Штамп у каждого фото свой (фото 1 из 2 ≠ фото 2 из 2)", st2 == 200 and b2 != b1)
ok("Чужое фото со штампом — нет", raw(f"/api/vs/pub/stask/{TOK}/photo/nope.jpg?st=1")[0] == 404)
sid2 = t1["steps"][1]["sid"]
ap = form("/api/vs/stask/photo", KL, {"id": TID, "sid": sid2}, [("f", ("c.jpg", J3, "image/jpeg")), ("f", ("d.jpg", J1, "image/jpeg"))])
ok("Фото к шагу 2 из карточки: добавлено 2, у шага 1 по-прежнему 2", ap.get("steps") and len(ap["steps"][1]["ph"]) == 2 and len(ap["steps"][0]["ph"]) == 2, ap)
st3, b3, _ = raw(f"/api/vs/pub/stask/{TOK}/photo/{ap['steps'][1]['ph'][1]}?st=1")
ok("Перекрёстно: новое фото тоже со штампом (ШАГ 2)", st3 == 200 and orange(Image.open(io.BytesIO(b3)).convert("RGB"), (0, 0, 220, 120)) > 300)
ok("Без фото / чужой шаг / просмотр (viewer) — нельзя", form("/api/vs/stask/photo", KL, {"id": TID, "sid": sid2}).get("_err") == 400 and form("/api/vs/stask/photo", KL, {"id": TID, "sid": "zz"}, [("f", ("c.jpg", J3, "image/jpeg"))]).get("_err") == 400
   and form("/api/vs/stask/photo", T["skk1"], {"id": TID, "sid": sid2}, [("f", ("c.jpg", J3, "image/jpeg"))]).get("_err") in (403, 404))
lg = get("activity_log", f"action='stask_edit' && entity_id='{TID}'")
ok("В журнале: «к шагу 2 добавлено фото: 2»", any("к шагу 2 добавлено фото: 2" in x.get("summary", "") for x in lg), [x.get("summary") for x in lg][:3])

# ================= 2) помощник: справочник, документы, уроки, выдача =================
FOLDER = "b1g73" + S + "abcde"; KEY = "AQVN73Key_" + S + "_abcdefghijklmnopqrstu"; CALLS = []; TOOLRES = []; PLAN = {}
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, o): b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"); CALLS.append(body)
        msgs = body.get("messages", []); last = msgs[-1]; user = [m for m in msgs if m["role"] == "user"][-1]["content"]
        if last["role"] == "tool": TOOLRES.append(json.loads(last["content"])); return self._send({"choices": [{"message": {"role": "assistant", "content": "готово"}}]})
        if "Перепиши запрос" in (msgs[0].get("content") or ""): return self._send({"choices": [{"message": {"role": "assistant", "content": PLAN.get("rewrite", "?")}}]})
        for k, v in PLAN.items():
            if k == "rewrite": continue
            name, args = v
            if k in user:
                return self._send({"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}}]})
        return self._send({"choices": [{"message": {"role": "assistant", "content": "не понял"}}]})
srv = HTTPServer(("127.0.0.1", 8095), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": FOLDER, "key": KEY, "base": "http://127.0.0.1:8095/v1"}, T["admin"])
def ask(txt, tok=None):
    n = len(TOOLRES); a = api("POST", "/api/vs/ai/ask", {"text": txt}, tok or T["admin"]); return a, (TOOLRES[-1] if len(TOOLRES) > n else {})
# справочник
dl = api("GET", "/api/vs/ai/docs", None, T["admin"]); gd = [x for x in dl.get("items", []) if x.get("kind") == "guide"]
g = api("GET", "/api/vs/ai/docs/guide", None, T["admin"])
ok("Справочник помощника есть в программе (из файла разработчика): разделы «## Заявки», «## Учёт»…", gd and "## Заявки" in g.get("text", "") and "## Учёт" in g.get("text", ""), (gd, g.get("text", "")[:200]))
G0 = g.get("text", "")
ed = api("POST", "/api/vs/ai/docs/set", {"id": "guide", "text": G0 + "\n\n## Пропуск на кран " + S + "\nключи: кран" + S + ", пропуск\nПропуск на кран выписывает прораб участка, бланк у охраны " + S + ".\n"}, T["admin"])
PLAN["вызови app_help"] = ("app_help", {"topic": "пропуск кран" + S})
a1, r1 = ask("вызови app_help: как получить пропуск на кран")
ok("Справочник поправили в программе → помощник (app_help) отвечает новым разделом", a1.get("used") == ["app_help"] and ("бланк у охраны " + S) in json.dumps(r1, ensure_ascii=False), (a1, r1))
ok("Справочник правят админ, руководитель, кладовщик; СКК и просмотр — нет", api("POST", "/api/vs/ai/docs/set", {"id": "guide", "text": "x"}, T["skk1"]).get("_err") == 403 and api("GET", "/api/vs/ai/docs", None, T["skk1"]).get("_err") == 403)
rs = api("POST", "/api/vs/ai/docs/set", {"id": "guide", "reset": True}, T["admin"])
ok("«↩ Вернуть исходный» — справочник как у разработчика; удалить справочник нельзя", api("GET", "/api/vs/ai/docs/guide", None, T["admin"]).get("text", "").strip() == G0.strip()
   and api("POST", "/api/vs/ai/docs/set", {"id": "guide", "del": True}, T["admin"]).get("_err") == 400)
# документы: Word → текст (MarkItDown) → docs_search
import docx as _docx
dd = _docx.Document(); dd.add_heading("Регламент приёмки бетона " + S, 1); dd.add_paragraph("Бетон принимать при температуре воздуха не ниже плюс пяти градусов. Код регламента РБ-" + S + ".")
t = dd.add_table(rows=2, cols=2); t.cell(0, 0).text = "Марка"; t.cell(0, 1).text = "Осадка конуса"; t.cell(1, 0).text = "B25"; t.cell(1, 1).text = "П4 " + S
bio = io.BytesIO(); dd.save(bio)
up = form("/api/vs/ai/docs/upload", T["admin"], {}, [("f", ("Регламент_" + S + ".docx", bio.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
                                                       ("f", ("памятка_" + S + ".txt", ("Памятка: ключи от склада ГСМ у дежурного " + S + ".").encode(), "text/plain"))])
UD = up.get("items") or []
dw = [x for x in UD if x.get("fname", "").endswith(".docx")]
full = api("GET", "/api/vs/ai/docs/" + dw[0]["id"], None, T["admin"]) if dw else {}
ok("Word загружен → текст (MarkItDown): заголовок, абзац и таблица (B25 | П4)", len(UD) == 2 and "плюс пяти градусов" in full.get("text", "") and "B25" in full.get("text", "") and ("П4 " + S) in full.get("text", ""), (up, full.get("text", "")[:300]))
PLAN["вызови docs_search"] = ("docs_search", {"query": "приёмка бетона температура " + S})
a2, r2 = ask("вызови docs_search: при какой температуре принимать бетон")
ok("docs_search: находит фрагмент регламента с названием документа", a2.get("used") == ["docs_search"] and "плюс пяти" in json.dumps(r2, ensure_ascii=False) and ("Регламент_" + S) in json.dumps(r2, ensure_ascii=False), r2)
api("POST", "/api/vs/ai/docs/set", {"id": dw[0]["id"] if dw else "x", "active": False}, T["admin"])
a3, r3 = ask("вызови docs_search: при какой температуре принимать бетон")
ok("Перекрёстно: документ выключен → в поиске его нет", "плюс пяти" not in json.dumps(r3, ensure_ascii=False), r3)
api("POST", "/api/vs/ai/docs/set", {"id": dw[0]["id"] if dw else "x", "del": True}, T["admin"])
ok("Документ удалён", api("GET", "/api/vs/ai/docs/" + (dw[0]["id"] if dw else "x"), None, T["admin"]).get("_err") == 404)
# уроки 👍/👎
fb = api("POST", "/api/vs/ai/feedback", {"q": "как закрыть заявку " + S, "a": "нажмите закрыть", "good": False, "fix": "Сначала по каждой позиции фото и проверка количества " + S, "tools": ["app_help"]}, KL)
CALLS.clear(); ask("вопрос про закрытие " + S)
sysm = (CALLS[0]["messages"][0]["content"] if CALLS else "")
ok("👎 с исправлением → урок попадает в подсказку модели («УРОКИ ОТ СКЛАДА»)", fb.get("id") and "УРОКИ" in sysm and ("фото и проверка количества " + S) in sysm, sysm[-600:])
ls = api("GET", "/api/vs/ai/lessons", None, T["admin"]).get("items", []); me = [x for x in ls if ("проверка количества " + S) in x.get("fix", "")]
api("POST", "/api/vs/ai/lessons/set", {"id": me[0]["id"] if me else "x", "active": False}, T["admin"])
CALLS.clear(); ask("ещё вопрос " + S)
ok("Урок выключен в «🧠 Уроки помощника» → в подсказке его нет", me and CALLS and ("проверка количества " + S) not in CALLS[0]["messages"][0]["content"])
# выдача: «Закрыта: дата» и шифр РД
api("POST", "/api/collections/oper_rows/records", {"pid": "Ш73-" + S, "name_proj": "Пенетрон " + S, "code": "ВС.24.П0-Э1.3-РД-КЖ-" + S, "unit": "кг", "qty": 100, "stage": "Поставлено", "torg": "УПД 1", "source": "t", "search_lc": ("ш73-" + S + " пенетрон " + S).lower()}, SU)
RI, II = mk("Ш73-" + S, "Петров", [("Пенетрон " + S, 50, "кг", {"rd": "Ш73-" + S}), ("Гидроизоляция Пенетрон Адмикс " + S, 10, "кг", {"objcode": "КЖ-СВОЙ-" + S})])
for it in II: api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": str(it["qty_ordered"])}, KL)
close(RI)
PLAN["вызови material_issues"] = ("material_issues", {"query": "пенетрон " + S})
a4, r4 = ask("вызови material_issues сколько выдано пенетрона")
rq = [x for x in r4.get("requests", []) if x.get("no") == "Ш73-" + S]
im = " | ".join(rq[0].get("issued_materials", [])) if rq else ""
ok("Ответ о выдаче: у заявки «закрыта: дата», у материала шифр РД (из позиции; если нет — из оперативки по PID)", rq and rq[0].get("closed") == DMY and ("шифр ВС.24.П0-Э1.3-РД-КЖ-" + S) in im and ("шифр КЖ-СВОЙ-" + S) in im, (rq, im))
ok("Подсказка модели: писать «Закрыта: дата» и шифр", "Закрыта: дата" in sysm and "шифр" in sysm)
# close_request / print_closed
RC, IC = mk("ЗК73-" + S, "Иванов", [("Уголок 50х5 " + S, 4, "шт")])
PLAN["вызови close_request"] = ("close_request", {"number": "ЗК73-" + S})
a5, r5 = ask("вызови close_request: закрой заявку ЗК73")
ok("«закрой заявку №…» → кнопка «✅ Закрыть по шагам» (close_req), 1 позиция", any(x.get("type") == "close_req" and x.get("id") == RC for x in a5.get("actions", [])) and r5.get("positions") == 1, (a5, r5))
PLAN["вызови print_closed"] = ("print_closed", {"day": "today"})
a6, r6 = ask("вызови print_closed: распечатай закрытые сегодня")
pa = [x for x in a6.get("actions", []) if x.get("type") == "print_closed"]
ok("«распечатай закрытые сегодня» → print_closed: в списке закрытая сегодня Ш73", pa and RI in pa[0].get("ids", []) and ("Ш73-" + S) in r6.get("numbers", []), (a6, r6))

# ================= 3) Монтаж: проектное наименование, «нет УПД», слова человека =================
RZ = "РД-АР9-" + S
def oper(pid, np, n1, ns, qty, stage, torg, unit="м2"):
    return api("POST", "/api/collections/oper_rows/records", {"pid": pid, "name_proj": np, "name_1c": n1, "name_supp": ns, "code": "ВС.24-" + RZ, "unit": unit, "qty": qty, "stage": stage, "torg": torg, "torg_date": "2026-11-01",
        "supplier": "ООО Ромашка", "source": "t", "search_lc": (pid + " " + np + " " + n1 + " " + ns + " ВС.24-" + RZ).lower().replace("ё", "е")}, SU)
P = "М73" + S
oper(P + "-1", "Сетка штукатурная ЦПВС " + S, "Сетка металлическая " + S, "Сетка ЦПВС 5х5 рулон " + S, 100, "Поставлено", "УПД 701")
oper(P + "-2", "Сетка штукатурная ЦПВС " + S, "Сетка металлическая " + S, "Сетка ЦПВС 5х5 рулон " + S, 60, "Законтрактовано", "")
oper(P + "-3", "Сетка штукатурная ЦПВС " + S, "Сетка металлическая " + S, "", 0, "Поставлено", "УПД 703")
oper(P + "-4", "Штукатурка АкустикГипс " + S, "Акустик гипс 1С " + S, "", 50, "Поставлено", "УПД 704", "кг")
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Монтаж 73 " + S}, T["admin"]); TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]
F = api("POST", "/api/vs/mz/zay/find", {"text": "сетка штукатурная " + S + " 30 м2", "razdel": RZ, "ai": False}, TM); L0 = (F.get("lines") or [{}])[0]; C = {c["pid"]: c for c in L0.get("cands", [])}
ok("Монтаж: главное имя — проектное («Сетка штукатурная ЦПВС»), под ним поставщика, 1С — отдельно", C.get(P + "-1", {}).get("name") == "Сетка штукатурная ЦПВС " + S and C[P + "-1"].get("name_supp") == "Сетка ЦПВС 5х5 рулон " + S and C[P + "-1"].get("name_1c") == "Сетка металлическая " + S, C.get(P + "-1"))
ok("Законтрактовано без УПД — показано «нет УПД» (выбрать нельзя); без количества — «нет количества»; свободно всего — только с УПД (100)",
   C.get(P + "-2", {}).get("no_upd") is True and C.get(P + "-3", {}).get("no_qty") is True and L0.get("free_total") == 100 and [c["pid"] for c in L0["cands"]][0] == P + "-1", ([(c["pid"], c.get("no_upd"), c.get("no_qty")) for c in L0.get("cands", [])], L0.get("free_total")))
ok("Сервер не даёт заявить позицию без УПД", api("POST", "/api/vs/mz/zay/create", {"number": "МН73-" + S, "items": [{"pid": P + "-2", "qty": 5}]}, TM).get("_err") == 400)
cr = api("POST", "/api/vs/mz/zay/create", {"number": "М73-" + S, "items": [{"pid": P + "-1", "qty": 30, "unit": "м2"}]}, TM)
itc = get("request_items", f"request='{cr.get('request')}'")
ok("Перекрёстно: в заявке материал = проектное наименование (не «Сетка металлическая» из 1С)", itc and itc[0]["material"] == "Сетка штукатурная ЦПВС " + S and itc[0]["name1c"] == "Сетка металлическая " + S, itc[:1])
PLAN["rewrite"] = "Акустический гипс " + S + " - 20 кг"
FA = api("POST", "/api/vs/mz/zay/find", {"text": "nužan akustikgips " + S, "razdel": RZ}, TM); LA = (FA.get("lines") or [{}])[0]
ok("Слова человека первыми: «akustikgips» (помощник переписал в «Акустический гипс») → найдено «АкустикГипс», кол-во 20 кг от помощника",
   FA.get("ai") == "yandex" and any(c["pid"] == P + "-4" for c in LA.get("cands", [])) and LA.get("qty") == 20 and LA.get("orig"), (FA.get("ai"), LA))
# ================= 4) ОМТС: формат, правка строк, оперативка =================
PDF455 = (subprocess.run("ls /mnt/user-data/uploads/3df435ef-455-*.pdf 2>/dev/null", shell=True, capture_output=True, text=True).stdout.split() or [""])[0]
LO = api("POST", "/api/vs/skk/links/create", {"name": "Абрамчук А.В. " + S, "scope": "omts", "mode": "view"}, T["admin"]); TO = api("POST", "/api/vs/pub/skk/" + LO["token"], {})["token"]
node = lambda js: subprocess.run(["node", "-e", "const s=require('fs').readFileSync('" + R + "/pb_hooks/lib1972.js','utf8');const i=s.indexOf('const LEGAL');const j=s.indexOf('\\nfunction fill');const dmy=x=>x;eval(s.slice(i,j));" + js], capture_output=True, text=True).stdout.strip()
ok("Контрагент коротко: «ООО «Пенетрон-Юг», АО Стройсервис» → «ПЕНЕТРОН-ЮГ, СТРОЙСЕРВИС»; № УПД без «УПД»", node("console.log(supShort('ООО «Пенетрон-Юг», АО Стройсервис')+'|'+torgParse('УПД 5512 от 01.11.2026; УПД 5590 от 12.11.2026','').no)") == "ПЕНЕТРОН-ЮГ, СТРОЙСЕРВИС|5512, 5590",
   node("console.log(supShort('ООО «Пенетрон-Юг», АО Стройсервис')+'|'+torgParse('УПД 5512 от 01.11.2026; УПД 5590 от 12.11.2026','').no)"))
if PDF455:
    api("POST", "/api/collections/oper_rows/records", {"pid": "14-04252", "name_proj": "Проникающая гидроизоляция Пенетрон", "unit": "кг", "qty": 300, "stage": "Поставлено (в полном объеме)", "torg": "000199 24.06.2026",
        "torg_date": "2026-06-24", "supplier": "ООО «Пенетрон-Юг»", "source": "t", "search_lc": "14-04252 проникающая гидроизоляция пенетрон"}, SU)
    bnd = form("/api/vs/omts/pdf/upload", TO, {}, [("f", ("455.pdf", open(PDF455, "rb").read(), "application/pdf"))]); D0 = (bnd.get("items") or [{}])[0]
    ok("ОМТС: настоящий PDF 455 — PID 14-04252 найден, можно выдавать", any(x["pid"] == "14-04252" and x["st"] == "ok" for x in D0.get("rows", [])), D0)
    SIG = io.BytesIO(); im_ = Image.new("RGB", (300, 100), "white"); from PIL import ImageDraw; ImageDraw.Draw(im_).line([(10, 80), (80, 20), (150, 70), (290, 25)], fill=(10, 10, 120), width=6); im_.save(SIG, "PNG")
    rows_ = [{"write": True, "pid": "14-04252", "sup": "ООО «Тест-Юг " + S + "»", "upd": "000777", "date": "02.12.2026"}]
    fl = api("POST", "/api/vs/omts/pdf/fill", {"id": D0.get("id"), "number": "7256", "rows": rows_, "sign": {"pos": "Вед. специалист ОМТС", "org": "ООО «Велесстрой»", "obj": "Геленджик Марина", "fio": "Абрамчук А.В."},
                                              "sign_img": "data:image/png;base64," + base64.b64encode(SIG.getvalue()).decode()}, TO)
    st_, out, hd = raw(f"/api/vs/omts/pdf/{D0.get('id')}/out", TO); open("/tmp/u73o.pdf", "wb").write(out)
    ok("№ заявки — только в имени файла «7256_OMTS.pdf»; подписал — штамп из 4 строк", "7256_OMTS.pdf" in hd.get("Content-Disposition", "") and fl.get("signed_by") == "Вед. специалист ОМТС · ООО «Велесстрой» · Геленджик Марина · Абрамчук А.В." and fl.get("written") == 3, (hd.get("Content-Disposition"), fl.get("signed_by"), fl.get("written")))
    g_ = api("GET", f"/api/collections/omts_docs/records/{D0.get('id')}", None, SU); r0 = [x for x in g_.get("rows", []) if x["pid"] == "14-04252"][0]
    ok("Правка строки сохранена (контрагент, № УПД, дата) — исходное из оперативки не потеряно", (r0.get("edit") or {}).get("sup") == "ООО «Тест-Юг " + S + "»" and r0["edit"].get("upd") == "000777" and r0["edit"].get("date") == "02.12.2026" and r0.get("written") is True, r0)
    subprocess.run(["pdftoppm", "-r", "72", "-png", "-singlefile", PDF455, "/tmp/u73a"]); subprocess.run(["pdftoppm", "-r", "72", "-png", "-singlefile", "/tmp/u73o.pdf", "/tmp/u73b"])
    A_, B_ = Image.open("/tmp/u73a.png").convert("L"), Image.open("/tmp/u73b.png").convert("L").resize(Image.open("/tmp/u73a.png").size)
    dif = lambda box: ImageChops.difference(A_.crop(box), B_.crop(box)).point(lambda v: 255 if v > 90 else 0).getbbox() is not None
    sg = g_.get("geom", {}).get("sig") or {}
    ok("В PDF: вверху справа (номер заявки) ничего не вписано; штамп в строке «ОМТС»; скан подписи правее штампа", sg and sum(1 for v in B_.crop((A_.size[0] - 150, 26, A_.size[0] - 10, 40)).getdata() if v < 128) < 5 and dif((int(sg["x"]) + 175, int(sg["y"]) - 8, int(sg["x"]) + 260, int(sg["y"]) + 14))
       and dif((int(sg["x"]) + 275, int(sg["y"]) - 6, int(sg["x"]) + 340, int(sg["y"]) + 14)), sg)
    rc = api("POST", "/api/vs/omts/pdf/recheck", {"id": D0.get("id")}, TO); rr = [x for x in rc.get("rows", []) if x["pid"] == "14-04252"]
    ok("Перекрёстно: «Проверить заново» — ручная правка строки остаётся", rr and (rr[0].get("edit") or {}).get("upd") == "000777", rr)
    of = api("GET", "/api/vs/omts/oper?q=" + q("14-04252"), None, TO).get("items", [])
    ok("🔎 Оперативка из строки: по PID — поставщик и № УПД без «УПД»", any(x["pid"] == "14-04252" and x["upd"] == "000199" and x["date"] == "24.06.2026" for x in of), of[:3])
    ok("Оперативку из барабана СКК не видит", api("GET", "/api/vs/omts/oper?q=x", None, T["skk1"]).get("_err") == 403)
else:
    ok("ОМТС на настоящем PDF (нет файла — пропуск)", True)

# ================= 5) УПД: спецификация и «одна цена = один материал» =================
SUP = "ООО Огнезащита " + S
api("POST", "/api/collections/oper_rows/records", {"pid": "О73-" + S, "name_proj": "Огнезащитный чехол ОЧ-СФ-ЛП 700/200-210", "unit": "шт", "qty": 2, "stage": "Поставлено", "supplier": SUP, "supplier_key": ("огнезащита" + S),
    "contract": "Спец. №3/" + S + " от 04.05.2026", "torg": "000199 24.06.2026", "upd_keys": "|000199|199|", "source": "t", "search_lc": ("о73-" + S + " огнезащитный чехол").lower()}, SU)
U = api("POST", "/api/collections/upd_docs/records", {"status": "new", "number": "", "supplier": SUP, "supplier_key": "огнезащита" + S, "spec": "3/" + S + " от 04.05.2026", "uploaded_by": ADM,
    "items": [{"name": "Огнезащитный чехол ОЧ-СФ-ЛП 700/200-210", "unit": "шт", "qty": 2}]}, SU)
m = api("GET", "/api/vs/upd/match/" + U.get("id", "x"), None, T["admin"])
c0 = ((m.get("items") or [{}])[0].get("candidates") or [{}])[0]
ok("УПД без номера: найдено по «Спецификация №3 от 04.05.2026» в оперативке («Номер договора/спецификации»)", m.get("spec") == "№3/" + S + " от 04.05.2026" and m.get("spec_rows") == 1 and c0.get("pid") == "О73-" + S and "спецификация" in c0.get("why", ""), m)
U2 = api("POST", "/api/collections/upd_docs/records", {"status": "new", "number": "", "supplier": "", "supplier_key": "", "spec": "", "basis": "Договор №12 от 01.02.2026, Спецификация №3/" + S + " от 4.5.2026", "uploaded_by": ADM,
    "items": [{"name": "Чехол огнезащитный ОЧ-СФ-ЛП", "unit": "шт", "qty": 2}]}, SU)
m2 = api("GET", "/api/vs/upd/match/" + U2.get("id", "x"), None, T["admin"])
ok("Перекрёстно: поставщик не прочитан, спецификация — в «Основании» (4.5.2026) → всё равно находит", m2.get("spec_rows") == 1 and ((m2.get("items") or [{}])[0].get("candidates") or [{}])[0].get("pid") == "О73-" + S, m2)
OCR = {"header": {"number": "", "date": "2026-06-24", "seller": SUP, "spec": "№3 от 04.05.2026", "buyer_ok": True}, "items": [
    {"no": 1, "name": "Лента монтажная 50 мм", "unit": "шт", "qty": 5, "price": 120.5, "warn": []},
    {"no": 2, "name": "Огнезащитный чехол ОЧ-СФ-ЛП 700/200-210", "unit": "шт", "qty": 1, "price": 484426.23, "warn": []},
    {"no": 3, "name": "ОЧ-СФ-ЛП 700/200-210 чехол огнезащитный", "unit": "шт", "qty": 1, "price": 484426.23, "warn": []},
    {"no": 4, "name": "Труба 20", "unit": "м", "qty": 5, "price": 100, "warn": []}, {"no": 5, "name": "Труба 25", "unit": "м", "qty": 5, "price": 100, "warn": []}], "check": {}, "pages": 1, "pages_read": 1, "ms": 1000}
DR = api("POST", "/api/collections/upd_docs/records", {"status": "draft", "uploaded_by": ADM, "ocr": OCR}, SU)

# ================= 6) браузер =================
errs = []; NPX = "/tmp/np/np.xlsx"; NPF = "/tmp/Отчет_по_заявкам_т73.xlsx"
if os.path.exists(NPX): open(NPF, "wb").write(open(NPX, "rb").read())
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    pg = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", accept_downloads=True).new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    # --- задача: шаг без фото, фото из карточки
    t4 = form("/api/vs/stask/save", KL, {"data": json.dumps({"title": "Без фото " + S, "steps": [{"what": "Плиты " + S}, {"what": "Блоки " + S}]}, ensure_ascii=False)}, [("f0", ("a.jpg", J1, "image/jpeg"))])
    pg.goto(B + "/#/stask/" + t4["id"]); pg.wait_for_timeout(2000)
    tx = pg.locator("#main").inner_text()
    ok("Карточка задачи: у шага 2 «нет фото» — предупреждение; у шага 1 фото со штампом (?st=1)", "фото" in tx and pg.locator(".sts").nth(1).locator(".banner").count() == 1 and "?st=1" in (pg.locator(".sts").first.locator("img").first.get_attribute("src") or ""), tx[:400])
    pg.locator(".sts").nth(1).locator("input[data-sap][multiple]").set_input_files(["/tmp/u73a.jpg", "/tmp/u73b.jpg"]); pg.wait_for_timeout(2500)
    ok("«🖼 Из галереи (можно несколько)» у шага 2 → 2 фото, предупреждение ушло", pg.locator(".sts").nth(1).locator("img").count() == 2 and pg.locator(".sts").nth(1).locator(".banner").count() == 0)
    pc = br.new_context(viewport={"width": 390, "height": 800}, locale="ru-RU").new_page(); pc.on("pageerror", lambda e: errs.append(str(e)))
    pc.goto(B + "/t.html?t=" + t4["token"]); pc.wait_for_timeout(2500)
    imgs = pc.evaluate("[...document.querySelectorAll('img')].map(i=>[i.getAttribute('src'),i.naturalWidth])")
    ok("Ссылка для бригады (телефон): фото со штампом загрузились (3 шт.)", len(imgs) == 3 and all("st=1" in (s or "") and w > 0 for s, w in imgs), imgs)
    pc.close()
    # --- ОМТС по ссылке: правка строки, «🔎 Оперативка», подпись один раз
    if PDF455:
        po = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", accept_downloads=True).new_page(); po.on("pageerror", lambda e: errs.append(str(e))); po.on("dialog", lambda x: x.accept())
        po.goto(B + "/?k=" + LO["token"]); po.wait_for_timeout(3500)
        card = po.locator(f'[data-opd="{D0["id"]}"]')
        ok("Барабан: в строке можно править PID, контрагента, № УПД, дату; кнопка «🔎 Оперативка»", card.count() == 1 and card.locator('[data-opk="sup"]').count() >= 1 and card.locator("[data-opf]").count() >= 1)
        po.locator("#omtpdf details summary").first.click(); po.fill("#osf", "Тестов Т.Т. " + S); po.click("#oss"); po.wait_for_timeout(1200)
        card = po.locator(f'[data-opd="{D0["id"]}"]')
        card.locator("[data-opf]").first.click(); po.wait_for_timeout(2500)
        ok("«🔎 Оперативка» → окно ручной проверки, «Взять в строку»", po.locator("#modal [data-oot]").count() >= 1, po.locator("#modal").inner_text()[:300] if po.locator("#modal").count() else "")
        if po.locator("#modal [data-oot]").count(): po.locator("#modal [data-oot]").first.click(); po.wait_for_timeout(300)
        ok("Взято в строку: № УПД и дата из оперативки (без «УПД»)", card.locator('[data-opk="upd"]').first.input_value() not in ("", "000777") and "УПД" not in card.locator('[data-opk="upd"]').first.input_value() and card.locator('[data-opk="date"]').first.input_value() != "")
        card.locator("[data-opn]").fill("7256-UI" + S)
        with po.expect_download() as dl: card.locator("[data-opg]").click()
        ok("«✍ Вписать и подписать» из окна → файл «7256-UI…_OMTS.pdf», подпись — из настройки (Тестов Т.Т.)", dl.value.suggested_filename == "7256-UI" + S + "_OMTS.pdf" and ("Тестов Т.Т. " + S) in api("GET", f"/api/collections/omts_docs/records/{D0['id']}", None, SU).get("signed_by", ""), dl.value.suggested_filename)
        po.close()
    # --- закрытие по позициям
    RW, IW = mk("ЗП73-" + S, "Сидоров", [("Профиль ПН 50 " + S, 10, "шт"), ("Профиль ПС 50 " + S, 5, "шт")])
    iA = [x for x in IW if "ПН" in x["material"]][0]; iB = [x for x in IW if "ПС" in x["material"]][0]
    api("POST", "/api/vs/request/issue", {"item": iA["id"], "qty_issued": "10"}, KL); api("POST", "/api/vs/request/issue", {"item": iB["id"], "qty_issued": "3"}, KL)
    pg.goto(B + "/#/request/" + RW); pg.wait_for_timeout(2500)
    if pg.locator("#oldok").count(): pg.click("#oldok"); pg.wait_for_timeout(300)
    pg.click("#rqclose"); pg.wait_for_timeout(900); pg.click("#tunok"); pg.wait_for_timeout(700)
    h = pg.locator("#tun h1").inner_text()
    ok("Закрытие: после «Что выдано» — «Позиция 1 из 2»: количество, фото, «✔ проверено»", "Позиция 1 из 2" in h and pg.locator("[data-tqi]").count() == 1 and pg.locator("[data-tok]").count() == 1, h)
    pg.click("#tunok"); pg.wait_for_timeout(500)
    ok("Без фото и отметки дальше не пускает", "Позиция 1 из 2" in pg.locator("#tun h1").inner_text())
    pg.set_input_files("#tip0f", "/tmp/u73a.jpg"); pg.wait_for_timeout(300); pg.check("[data-tok]"); pg.click("#tunok"); pg.wait_for_timeout(600)
    ok("Позиция 2 из 2 (ПС 50: выдано 3 из 5)", "Позиция 2 из 2" in pg.locator("#tun h1").inner_text() and pg.input_value("[data-tqi]") == "3")
    pg.fill("[data-tqi]", "7"); pg.set_input_files("#tip1f", "/tmp/u73b.jpg"); pg.wait_for_timeout(300); pg.check("[data-tok]"); pg.click("#tunok"); pg.wait_for_timeout(500)
    ok("Больше заказанного (7 из 5) — нельзя", "Позиция 2 из 2" in pg.locator("#tun h1").inner_text())
    pg.fill("[data-tqi]", "4"); pg.click("#tunok"); pg.wait_for_timeout(700)
    ok("Исправили на 4 → дальше «Невыданное» (осталось 1)", "Невыданное" in pg.locator("#tun h1").inner_text(), pg.locator("#tun h1").inner_text())
    pg.fill("#tcm", "1 шт заберут завтра"); pg.click("#tunok"); pg.wait_for_timeout(700)
    pg.click("#tunok"); pg.wait_for_timeout(600)   # подписи
    pg.set_input_files("#tcpf", "/tmp/u73b.jpg"); pg.wait_for_timeout(300); pg.click("#tunok"); pg.wait_for_timeout(600)
    pg.click("#tunok"); pg.wait_for_timeout(4000)
    rw = api("GET", "/api/collections/requests/records/" + RW, None, SU); iB2 = api("GET", "/api/collections/request_items/records/" + iB["id"], None, SU)
    fi = get("request_files", f"request='{RW}' && kind='item'")
    ok("Закрыта: ПС 50 выдано 4 (исправлено в шаге), у каждой позиции своё фото", rw.get("status") == "closed" and iB2.get("qty_issued") == 4 and {x["item"] for x in fi} == {iA["id"], iB["id"]}, (rw.get("status"), iB2.get("qty_issued"), [x["item"] for x in fi]))
    # 1.9.93: после закрытия сначала «📦 Ном. № и откуда взято» (можно пропустить), потом — окно печати
    ok("После закрытия — сначала «📦 Ном. № и откуда взято», «Пропустить»", pg.locator("#ciok").count() == 1 and pg.locator("#cisk").count() == 1, pg.locator("#modal").inner_text()[:200] if pg.locator("#modal").count() else "")
    if pg.locator("#cisk").count(): pg.click("#cisk"); pg.wait_for_timeout(800)
    ok("После закрытия — окно «🖨 Подготовить к печати / PDF»", pg.locator("#modal #mok").count() == 1 and "закрыта" in pg.locator("#modal").inner_text())
    pg.click("#modal #mok"); pg.wait_for_timeout(4000)
    pt = pg.locator("#prt").inner_text() if pg.locator("#prt").count() else ""
    ok("К печати: форма заявки + страница фото: «1. Профиль ПН 50 — выдано 10 из 10», «2. … выдано 4 из 5», подписанная заявка", pg.locator("#prt .pfpage").count() == 2 and "выдано 10 из 10" in pt and "выдано 4 из 5" in pt and "Подписанная заявка" in pt
       and pg.locator("#prt img").count() >= 3, pt[-500:])
    pg.evaluate("const x=document.getElementById('prt');if(x)x.remove()")
    # пакет на печать
    close(RI)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1800); pg.click('[data-rs="closed"]'); pg.wait_for_timeout(1500)
    ok("«Закрытые»: кнопка «🖨 Пакет на печать»", pg.locator("#rqpack").count() == 1)
    pg.click("#rqpack"); pg.wait_for_timeout(1500)
    ck = pg.locator(f'#modal [data-pk="{RW}"]')
    ok("Пакет: закрытые сегодня отмечены сами", ck.count() == 1 and ck.is_checked())
    pg.locator("#modal [data-pk]").evaluate_all("(L,ids)=>L.forEach(c=>c.checked=ids.includes(c.dataset.pk))", [RW, RI]); pg.click("#modal #mok"); pg.wait_for_timeout(6000)
    pt2 = pg.locator("#prt").inner_text() if pg.locator("#prt").count() else ""
    ok("Пакет из 2 заявок: 2 формы + страницы фото (Ш73 без фото — только форма)", pg.locator("#prt .pfpage").count() == 3 and ("ЗП73-" + S) in pt2 and ("Ш73-" + S) in pt2, (pg.locator("#prt .pfpage").count(), pt2[:300]))
    pg.evaluate("const x=document.getElementById('prt');if(x)x.remove()")
    # --- помощник: 👍/👎 в чате, «Уроки», «Документы»
    pa_ = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pa_.on("pageerror", lambda e: errs.append(str(e))); pa_.on("dialog", lambda x: x.accept())
    pa_.goto(B + "/"); pa_.fill("#li", "admin"); pa_.fill("#lp", "Passw0rd1234"); pa_.click("#lb"); pa_.wait_for_timeout(2500)
    if pa_.locator("#tun").count(): pa_.click("#tunx"); pa_.wait_for_timeout(300)
    pa_.goto(B + "/#/aidocs"); pa_.wait_for_timeout(2000)
    tx = pa_.locator("#main").inner_text()
    ok("«📚 Документы для помощника»: справочник с кнопками «✏ Править» и «↩ Вернуть исходный»; загрузка файлов", "Справочник" in tx and "Править" in tx and "Вернуть исходный" in tx and pa_.locator('#main input[type="file"]').count() >= 1, tx[:400])
    pa_.goto(B + "/#/tables"); pa_.wait_for_timeout(1500)
    ok("Перекрёстно: в «Таблицах» есть «Документы для помощника»", pa_.locator('#main a[href="#/aidocs"]').count() >= 1)
    # --- оперативка: отчёт «НЕ ПРОЕКТ»
    if os.path.exists(NPF):
        pa_.goto(B + "/#/oper"); pa_.wait_for_timeout(2000)
        pa_.set_input_files("#opf", NPF); pa_.wait_for_function("()=>/Готово/.test(document.querySelector('#main').innerText)||/Something went wrong|Не нашёл|Must be/.test(document.body.innerText)", timeout=300000); pa_.wait_for_timeout(1000)
        nr = api("GET", "/api/collections/oper_rows/records?perPage=1&filter=" + q("source='Отчет_по_заявкам_т73.xlsx' && sheet='НЕ ПРОЕКТ'"), None, SU)
        ok("Отчёт по заявкам (без PID) загружен в оперативку: лист «НЕ ПРОЕКТ» ~6100 строк", nr.get("totalItems", 0) > 5000, nr.get("totalItems"))
        x1 = get("oper_rows", "source='Отчет_по_заявкам_т73.xlsx' && order_no='103139'")
        ok("Строка «НЕ ПРОЕКТ»: № заявки 103139, СИП-2А, поставщик Элком-электро, ТН 11012980110, спецификация «№473-ОЭ от 10.10.2024»",
           x1 and x1[0]["supplier"] == "Элком-электро" and x1[0]["torg"] == "11012980110" and "СИП-2А" in x1[0]["name_proj"] and x1[0]["spec"] == "Спец. №473-ОЭ от 10.10.2024" and x1[0]["pid"] == "", x1[:1])
        of2 = api("GET", "/api/vs/omts/oper?q=" + q("103139 сип"), None, TO).get("items", [])
        ok("Поиск по № заявки (ОМТС → оперативка): 103139 → поставщик и ТН", any(x["sup"] == "Элком-электро" and x["upd"] == "11012980110" for x in of2), of2[:2])
        PLAN["вызови search_material"] = ("search_material", {"query": "СИП-2А 4х120"})
        a7, r7 = ask("вызови search_material: кто поставщик сип-2а и какой УПД")
        o7 = [x for x in r7.get("operativka", []) if x.get("request_no") == "103139"]
        ok("Помощник: материал из «НЕ ПРОЕКТ» → № заявки, поставщик, ТН", o7 and o7[0]["supplier"] == "Элком-электро" and o7[0]["torg"] == "11012980110", r7.get("operativka", [])[:2])
        F2 = api("POST", "/api/vs/mz/zay/find", {"text": "провод сип-2а 4х120 10 м", "ai": False}, TM)
        ok("Перекрёстно: строки без PID в заявку Монтажа не попадают", not any(c.get("pid", "") == "" for l in F2.get("lines", []) for c in l.get("cands", [])))
        api("POST", "/api/vs/oper/delete_source", {"source": "Отчет_по_заявкам_т73.xlsx"}, T["admin"])
    else:
        ok("Отчёт «НЕ ПРОЕКТ» (нет файла — пропуск)", True)
    # --- УПД: объединение одинаковой цены и «разъединить»
    pa_.goto(B + "/#/updedit/" + DR["id"]); pa_.wait_for_timeout(2500)
    nrow = pa_.locator("#uerows tr").count(); mt = pa_.locator("#uerows").inner_text()
    ok("Черновик УПД: строки 2 и 3 (одна цена 484 426,23, похожее название) объединены → 2 шт; трубы 20 и 25 (одна цена) — нет", nrow == 4 and "объединено: строки 2 + 3" in mt and pa_.locator("#uerows tr").nth(1).locator('[data-k="qty"]').input_value() == "2", (nrow, mt[:400]))
    ok("Спецификация с документа подставлена: «3 от 04.05.2026»", pa_.input_value("#uespec") == "3 от 04.05.2026" and "Спецификация из «Основания передачи»" in pa_.locator("#ueform").inner_text())
    pa_.click("[data-unm]"); pa_.wait_for_timeout(500)
    ok("«↩ Разъединить» → снова 5 строк (1 + 1 шт)", pa_.locator("#uerows tr").count() == 5 and [pa_.locator("#uerows tr").nth(i).locator('[data-k="qty"]').input_value() for i in (1, 2)] == ["1", "1"])
    br.close()
api("POST", "/api/vs/ai/config", {"off": True}, T["admin"]); srv.shutdown()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.73: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
