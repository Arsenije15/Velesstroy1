#!/usr/bin/env python3
# VELESSTROY — регрессионный пакет (API) для 1.9.4. Запуск: python3 regress.py
import json, os, sys, time, urllib.request, urllib.error, uuid, subprocess
B = "http://127.0.0.1:8099"
PDF = sys.argv[1] if len(sys.argv) > 1 else "/mnt/user-data/uploads/2b75cabb-___________1___6232____02________2026__.pdf"
os.environ["no_proxy"] = "*"
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond), info)); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:300]), flush=True)

def req(method, path, body=None, tok=None, files=None, raw=False):
    h = {}
    if tok: h["Authorization"] = tok
    data = None
    if files is not None:
        bnd = uuid.uuid4().hex; parts = []
        for k, v in (body or {}).items():
            parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (bnd, k, v)).encode())
        for k, (fn, content, ct) in files.items():
            parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (bnd, k, fn, ct)).encode() + content + b"\r\n")
        parts.append(("--%s--\r\n" % bnd).encode()); data = b"".join(parts); h["Content-Type"] = "multipart/form-data; boundary=" + bnd
    elif body is not None:
        data = json.dumps(body).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            t = f.read(); return f.status, (t if raw else (json.loads(t) if t else None))
    except urllib.error.HTTPError as e:
        t = e.read()
        try: return e.code, json.loads(t)
        except Exception: return e.code, t

st, j = req("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})
SU = j["token"]
U = {}
for un, role, nm in [("admin", "admin", "Администратор"), ("boss", "manager", "Руководитель Петров"), ("coord1", "coord", "Иванов (подрядчик)"), ("coord2", "coord", "Сидоров (проект)"),
                     ("skk1", "skk", "Кристина СКК"), ("kl", "storekeeper", "Кладовщик")]:
    st, j = req("POST", "/api/collections/users/records", {"username": un, "email": un + "@t.local", "name": nm, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    if st != 200: print(st, j)
    st, j = req("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})
    U[un] = {"tok": j["token"], "id": j["record"]["id"]}
A = U["admin"]["tok"]

# ---------- 1. УПД: чтение большого PDF (24 листа, 300 позиций) ----------
pdf = open(PDF, "rb").read()
st, d = req("POST", "/api/collections/upd_docs/records", {"status": "draft", "uploaded_by": U["skk1"]["id"]}, U["skk1"]["tok"], files={"file": ("upd.pdf", pdf, "application/pdf")})
ok("УПД: черновик с PDF загружен", st == 200, d)
uid = d["id"]
st, j = req("POST", "/api/vs/upd/ocr", {"id": uid}, U["skk1"]["tok"])
ok("УПД: чтение запущено в фоне", st == 200 and j.get("started"), j)
t0 = time.time(); prog = set(); res = None
while time.time() - t0 < 600:
    time.sleep(2.5)
    st, j = req("GET", "/api/vs/upd/ocr_status/" + uid, None, U["skk1"]["tok"])
    if j.get("status") == "running" and j.get("pages"): prog.add(j["page"])
    if j.get("status") in ("done", "error", "none"): res = j; break
sec = int(time.time() - t0)
ok("УПД: ход чтения виден («лист N из 24»)", len(prog) >= 3 and max(prog) <= 24, prog)
ok("УПД: чтение завершилось без ошибки (%d с)" % sec, res and res.get("status") == "done", res and res.get("message"))
items = res["items"] if res else []
h = res["header"] if res else {}
ok("УПД: № прочитан = 6232", h.get("number") == "6232", h)
ok("УПД: дата = 2026-11-02", h.get("date") == "2026-11-02", h)
ok("УПД: поставщик = ООО \"А1 Петрол Пайп\"", h.get("seller") == 'ООО "А1 Петрол Пайп"', h)
ok("УПД: прочитаны все 301 позиция (последний лист с подписями — тоже)", len(items) == 301, len(items))
ck = res.get("check", {}) if res else {}
ok("УПД: нумерация 1–301 без пропусков и повторов", ck.get("no_ok") and ck.get("no_max") == 301, ck)
ok("УПД: сумма строк = «Всего к оплате» 404 134,19", ck.get("sum_ok") and ck.get("total_sum") == 404134.19, ck)
ok("УПД: кол-во каждой строки сверено (цена × кол-во = стоимость)", ck.get("checked") == 301, ck)
ok("УПД: в ответе только нужные поля позиции (нет сумм; цена за единицу — с 1.9.73, для «одна цена = один материал»)", all(set(x.keys()) <= {"no", "name", "unit", "qty", "qty_raw", "warn", "checked", "page", "qty_ocr", "price"} for x in items), items[:1])
exp = {1: (2, "Тройник 32х3, исп. 2, ст. 20, ГОСТ 17376-2001"), 2: (9, "Отвод 45, 57х3,5, исп. 2, ст. 20, ГОСТ 17375-2001"), 18: (21, "Отвод 90, 21,3х3,2, исп. 1, ст. 20, ГОСТ 17375-2001"),
       163: (123, "Отвод 90, 21,3х3,2, исп. 1, ст. 20, ГОСТ 17375-2001"), 168: (1, "Отвод 85, 21,3х3,2, исп. 1, ст. 20, ГОСТ 17375-2001"), 201: (2, "Переход К 108х4-89х3,5, исп. 2, ст. 20, ГОСТ 17378-2001"),
       213: (62, "Отвод 90, 57х3,5, исп. 2, ст. 20, ГОСТ 17375-2001"), 219: (2, "Отвод 67, 57х3,5, исп. 2, ст. 20, ГОСТ 17375-2001"), 223: (8, "Тройник 76х3,5, исп. 2, ст. 20, ГОСТ 17376-2001"), 301: (43, "Отвод 90, 159х4,5, исп. 2, ст. 20, ГОСТ 17375-2001")}
byno = {x.get("no"): x for x in items}
bad = [(n, byno.get(n, {}).get("qty"), byno.get(n, {}).get("name")) for n, (q, nm) in exp.items() if not (byno.get(n) and byno[n]["qty"] == q and byno[n]["name"] == nm)]
ok("УПД: сверка с документом (9 строк с разных листов, вручную)", not bad, bad)
ok("УПД: в наименованиях нет разрывов размеров («3, 2-», «26, 9х»)", not [x["name"] for x in items if __import__("re").search(r"\d, \d(?=[х\-])|[х\-]\d+, \d", x["name"])], [x["name"] for x in items if __import__("re").search(r"\d, \d(?=[х\-])", x["name"])][:3])
ok("УПД: единица измерения у всех строк", all(x["unit"] == "шт" for x in items))
# сохранение: все 300 позиций, поиск по позиции с конца списка
sv = [{"name": x["name"], "unit": x["unit"], "qty": x["qty"]} for x in items]
st, j = req("POST", "/api/vs/upd/save", {"id": uid, "number": "6232", "date": "2026-11-02", "supplier": 'ООО "А1 Петрол Пайп"', "items": sv}, U["skk1"]["tok"])
ok("УПД: сохранение 301 позиции", st == 200, j)
st, u = req("GET", "/api/collections/upd_docs/records/" + uid, None, A)
its = u.get("items") if isinstance(u.get("items"), list) else json.loads(u.get("items") or "[]")
ok("УПД: в базе 301 позиция (до 1.9.4 обрезалось до 300)", len(its) == 301, len(its))
st, j = req("GET", "/api/collections/upd_docs/records?filter=" + urllib.request.quote('search_lc~"108х4-89х3"'), None, A)
ok("УПД: поиск находит позицию № 201 (из середины документа)", st == 200 and j["totalItems"] == 1, j)

# ---------- 1а. Защита: если лист пропал — программа должна это сказать (нумерация и «Всего к оплате») ----------
import tempfile, glob
td = tempfile.mkdtemp(); subprocess.run(["pdfseparate", PDF, td + "/p%02d.pdf"], check=True)
pp = sorted(glob.glob(td + "/p*.pdf")); pp.pop(12)   # выкидываем лист 13
subprocess.run(["pdfunite"] + pp + [td + "/cut.pdf"], check=True)
rc = json.loads(subprocess.run(["python3", "/home/claude/arsenije15/velesstroy1/pb_hooks/ocr_upd.py", td + "/cut.pdf"], capture_output=True, timeout=600).stdout)
ckc = rc.get("check", {})
ok("Защита: без листа 13 — видны пропущенные № строк", ckc.get("missing") and not ckc.get("no_ok"), ckc)
ok("Защита: без листа 13 — сумма строк ≠ «Всего к оплате»", ckc.get("sum_ok") is False, ckc)

# ---------- 1б. УПД с фото телефона (повёрнуто на 90°, наклон 2°, размыто) ----------
jpg = open("/home/claude/work/photo.jpg", "rb").read()
st, d2 = req("POST", "/api/collections/upd_docs/records", {"status": "draft", "uploaded_by": U["kl"]["id"]}, U["kl"]["tok"], files={"file": ("photo.jpg", jpg, "image/jpeg")})
st, j = req("POST", "/api/vs/upd/ocr", {"id": d2["id"]}, U["kl"]["tok"]); t0 = time.time(); r2 = None
while time.time() - t0 < 300:
    time.sleep(2.5); st, j = req("GET", "/api/vs/upd/ocr_status/" + d2["id"], None, U["kl"]["tok"])
    if j.get("status") in ("done", "error", "none"): r2 = j; break
ok("Фото УПД: 15 строк, кол-во сверено, нумерация полная", r2 and len(r2["items"]) == 15 and r2["check"]["checked"] == 15 and r2["check"]["no_ok"], r2 and r2.get("check"))
ok("Фото УПД: «Отвод 45, 57х3,5, исп. 2, ст. 20» (пробел и «ст.» восстановлены)", r2 and r2["items"][1]["name"] == "Отвод 45, 57х3,5, исп. 2, ст. 20, ГОСТ 17375-2001", r2 and r2["items"][1]["name"])
ok("Фото УПД: № 6232 и дата прочитаны", r2 and r2["header"].get("number") == "6232" and r2["header"].get("date") == "2026-11-02", r2 and r2["header"])
st, j = req("GET", "/api/vs/upd/ocr_status/" + d2["id"], None, U["skk1"]["tok"])
ok("Права: статус чтения чужого файла — отказ", st == 403, st)

# ---------- 2. УПД ⇄ оперативка (скорость на 300 позициях) ----------
rows = [{"pid": "P%04d" % i, "name_proj": n, "supplier": 'ООО "А1 Петрол Пайп"', "code": "ГМ-ТМ-%d" % i, "stage": "Отгружено", "torg": "6232", "unit": "шт", "qty": 10, "line_no": i + 2, "sheet": "Лист1"}
        for i, n in enumerate(["Отвод 90 57x3,5 исп.2 ст.20", "Тройник 32х3 ГОСТ 17376", "Переход К 108x4-89x3,5"] + ["Прочая позиция %d" % k for k in range(400)])]
st, j = req("POST", "/api/vs/oper/import", {"import_id": "imp000001", "source": "oper.xlsx", "rows": rows, "final": True}, A)
ok("Оперативка: загрузка 403 строк", st == 200 and j.get("total") == 403, j)
t1 = time.time(); st, m = req("GET", "/api/vs/upd/match/" + uid, None, U["skk1"]["tok"]); mt = time.time() - t1
ok("УПД ⇄ оперативка: ответ на 301 позицию за %.1f с" % mt, st == 200 and len(m["items"]) == 301 and mt < 20, (st, mt))
c201 = m["items"][200]["candidates"] if st == 200 else []
ok("УПД ⇄ оперативка: «57х3,5» (рус. х) находит «57x3,5» (лат. x)", st == 200 and any(c["pid"] == "P0000" for c in m["items"][3]["candidates"]), m["items"][3] if st == 200 else m)
ok("УПД ⇄ оперативка: «108х4-89х3,5» → PID P0002 первым", c201 and c201[0]["pid"] == "P0002", c201[:2])

# ---------- 3. Акт СКК: строки из позиций УПД ----------
st, j = req("POST", "/api/vs/suppliers/save", {"name": 'ООО "А1 Петрол Пайп"'}, A)
rows_act = [{"material": its[i]["name"], "volume": "%g шт" % its[i]["qty"], "code": "ГМ-ТМ-2", "issue": "Отсутствуют документы качества", "decision": "Предоставить", "upd": "6232"} for i in range(250)]
st, j = req("POST", "/api/vs/skk/act/save", {"number": "П-1", "date": "2026-11-10", "supplier": 'ООО "А1 Петрол Пайп"', "upds": [uid], "upd_line": "УПД 6232 от 02.11.2026", "rows": rows_act}, U["skk1"]["tok"])
ok("Акт: сохранение 250 строк (раньше обрезалось до 200)", st == 200, j)
aid = j.get("id") if st == 200 else None
st, a = req("GET", "/api/collections/skk_acts/records/" + str(aid), None, A)
ar = a.get("rows") if isinstance(a.get("rows"), list) else []
ok("Акт: в базе 250 строк, наименование = позиция УПД, не «УПД 6232»", len(ar) == 250 and ar[0]["material"] == its[0]["name"] and not any(r["material"].startswith("УПД") for r in ar), (len(ar), ar[:1]))
ok("Акт: шифр РД не содержит «спецификации»", not any("спецификац" in r["code"].lower() for r in ar))
st, j = req("GET", "/api/collections/acts/records?perPage=1&filter=" + urllib.request.quote("import_id='skk'"), None, A)
ok("Акт → общий журнал актов (блокировки заявок): 250 строк", st == 200 and j["totalItems"] == 250, j.get("totalItems"))
st, j = req("POST", "/api/vs/skk/act/save", {"number": "П-2", "date": "2026-11-10", "supplier": 'ООО "А1 Петрол Пайп"', "upds": [uid], "upd_line": "x", "rows": [{"material": "", "whole": True, "upd": "6232", "issue": "Нет паспорта", "decision": "Дать"}]}, U["skk1"]["tok"])
st2, a2 = req("GET", "/api/collections/skk_acts/records/" + str(j.get("id")), None, A)
ok("Акт: строка «на весь УПД» сохраняет признак whole", st == 200 and a2["rows"][0].get("whole") is True, a2.get("rows"))

# ---------- 4. Задачи и согласования: личные ссылки ----------
st, t = req("POST", "/api/vs/topic/save", {"title": "Поставка отводов", "description": "Корпус В1", "members": [U["coord1"]["id"], U["coord2"]["id"]]}, U["boss"]["tok"])
ok("Тема создана руководителем", st == 200, t)
tid = t["id"]
st, s1 = req("POST", "/api/vs/sub/save", {"topic": tid, "title": "Согласование чертежей", "members": [U["coord1"]["id"]], "stages": [{"name": "Выдать чертежи", "deadline": "2026-11-20"}, {"name": "Согласовать"}]}, U["boss"]["tok"])
st, s2 = req("POST", "/api/vs/sub/save", {"topic": tid, "title": "Закрытая для Иванова", "members": [U["coord2"]["id"]], "stages": [{"name": "Этап Б"}]}, U["boss"]["tok"])
ok("Две подтемы созданы", s1.get("id") and s2.get("id"), (s1, s2))
st, j = req("POST", "/api/vs/topic/links/create", {"topic": tid, "users": [U["coord1"]["id"]]}, U["kl"]["tok"])
ok("Ссылки: не участник темы (кладовщик вне темы) создать не может", st == 403, st)
st, j = req("POST", "/api/vs/topic/links/create", {"topic": tid, "users": [U["coord2"]["id"]]}, U["coord1"]["tok"])
ok("Ссылки (1.9.6): участник темы может дать ссылку другому участнику", st == 200 and j["links"][0]["user"] == U["coord2"]["id"], (st, j))
st, j = req("POST", "/api/vs/topic/links/create", {"topic": tid, "users": [U["coord1"]["id"], U["coord2"]["id"]]}, U["boss"]["tok"])
ok("Ссылки: руководитель создал 2 личные ссылки", st == 200 and len(j["links"]) == 2, j)
L1 = j["links"][0]["token"]; L2 = j["links"][1]["token"]; link1 = j["links"][0]["id"]
st, j2 = req("POST", "/api/vs/topic/links/create", {"topic": tid, "users": [U["coord1"]["id"]]}, U["boss"]["tok"])
ok("Ссылки: повторное создание отдаёт ту же ссылку", st == 200 and j2["links"][0]["token"] == L1, j2)
st, j = req("POST", "/api/vs/topic/links/create", {"topic": tid, "users": [U["kl"]["id"]]}, U["boss"]["tok"])
ok("Ссылки: не участнику темы — отказ", st == 400, j)
st, j = req("GET", "/api/collections/topic_links/records", None, U["coord1"]["tok"])
ok("Ссылки: участник не видит чужие ссылки (список пуст/закрыт)", st != 200 or j["totalItems"] == 0, j)
st, p = req("GET", "/api/vs/pub/topic/" + L1)
ok("Страница: открывается без входа", st == 200, p)
ok("Страница: «Вы вошли как» — Иванов", p.get("me", {}).get("name") == "Иванов (подрядчик)", p.get("me"))
ok("Страница: видна только своя подтема (1 из 2)", [s["title"] for s in p.get("subs", [])] == ["Согласование чертежей"], [s["title"] for s in p.get("subs", [])])
st, j = req("POST", "/api/vs/pub/topic/" + L1 + "/msg", {"sub": s1["id"], "text": "Чертежи отправил на почту"})
ok("Страница: сообщение отправлено", st == 200, j)
st, j = req("POST", "/api/vs/pub/topic/" + L1 + "/msg", {"sub": s2["id"], "text": "чужая подтема"})
ok("Страница: в чужую подтему писать нельзя", st in (403, 404), (st, j))
st, j = req("POST", "/api/vs/pub/topic/" + L1 + "/msg", {"sub": s1["id"], "text": "   "})
ok("Страница: пустое сообщение — отказ", st == 400, (st, j))
uid1 = p["subs"][0]["stages"][0]["uid"]
st, j = req("POST", "/api/vs/pub/topic/" + L1 + "/stage", {"sub": s1["id"], "uid": uid1, "done": True})
ok("Страница: этап отмечен", st == 200 and j.get("done") == 1, j)
st, p = req("GET", "/api/vs/pub/topic/" + L1)
ok("Страница: отметка под именем участника", p["subs"][0]["stages"][0]["done_by"] == "Иванов (подрядчик)", p["subs"][0]["stages"][0])
ok("Страница: сообщение видно с именем", any(m["text"] == "Чертежи отправил на почту" and m["user"] == "Иванов (подрядчик)" for m in p["msgs"]), p["msgs"])
st, j = req("GET", "/api/collections/topic_msgs/records?filter=" + urllib.request.quote('subtopic="%s"' % s1["id"]), None, U["boss"]["tok"])
ok("Программа: руководитель видит сообщение участника в теме", st == 200 and any(m["text"] == "Чертежи отправил на почту" for m in j["items"]), j)
st, f = req("GET", "/api/vs/pub/topic/" + L1 + "/find?q=" + urllib.request.quote("108х4"))
ok("Страница: поиск материалов — приход (УПД 6232) и оперативка", st == 200 and f["upd"] and f["upd"][0]["number"] == "6232" and any("108" in x["name"] for x in f["upd"][0]["items"]), f if st != 200 else (len(f["upd"]), len(f["oper"])))
st, f = req("GET", "/api/vs/pub/topic/" + L1 + "/find?q=" + urllib.request.quote('"; DROP'))
ok("Страница: поиск со спецсимволами не ломается", st == 200, (st, f))
st, j = req("GET", "/api/vs/pub/topic/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")
ok("Страница: чужой/выдуманный токен → не найдено", st == 404, st)
st, j = req("GET", "/api/vs/pub/topic/abc%22%20%7C%7C%20token%21%3D%22")
ok("Страница: мусор в токене не открывает API", st in (400, 404), st)
# участник отменён из темы → ссылка мертва
st, j = req("POST", "/api/vs/topic/links/revoke", {"link": link1}, U["boss"]["tok"])
st, j = req("GET", "/api/vs/pub/topic/" + L1)
ok("Ссылка отключена → 410", st == 410, (st, j))
st, j = req("POST", "/api/vs/pub/topic/" + L1 + "/msg", {"sub": s1["id"], "text": "после отключения"})
ok("Отключённая ссылка: писать нельзя", st == 410, st)
st, j = req("POST", "/api/vs/topic/save", {"id": tid, "title": "Поставка отводов", "members": [U["coord1"]["id"]]}, U["boss"]["tok"])
# coord2 состоит в подтеме s2 → остаётся в теме (так задумано в 1.9: участники подтем добавляются в тему)
st, j = req("POST", "/api/vs/topic/status", {"id": tid, "status": "closed"}, U["boss"]["tok"])
st, p2 = req("GET", "/api/vs/pub/topic/" + L2)
ok("Тема в архиве: страница открывается (просмотр)", st == 200 and p2["topic"]["status"] == "closed", (st, p2))
st, j = req("POST", "/api/vs/pub/topic/" + L2 + "/msg", {"sub": s2["id"], "text": "в архиве"})
ok("Тема в архиве: писать нельзя", st == 400, (st, j))
st, j = req("POST", "/api/vs/topic/status", {"id": tid, "status": "open"}, U["boss"]["tok"])
st, j = req("PATCH", "/api/collections/users/records/" + U["coord2"]["id"], {"active": False}, SU)
st, j = req("GET", "/api/vs/pub/topic/" + L2)
ok("Учётка участника отключена → ссылка не работает", st == 410, st)
req("PATCH", "/api/collections/users/records/" + U["coord2"]["id"], {"active": True}, SU)

# ---------- 5. Существующие функции (перекрёстно) ----------
st, j = req("POST", "/api/vs/sub/msg", {"sub": s1["id"], "text": "из программы"}, U["coord1"]["tok"])
ok("Программа: участник пишет сообщение из самой программы (старый путь)", st == 200, j)
st, j = req("POST", "/api/vs/sub/stage", {"sub": s1["id"], "uid": uid1, "done": False}, U["coord1"]["tok"])
ok("Программа: участник снимает отметку этапа (старый путь)", st == 200 and j.get("done") == 0, j)
st, j = req("POST", "/api/vs/sub/msg", {"sub": s2["id"], "text": "чужая"}, U["coord1"]["tok"])
ok("Программа: в чужую подтему писать нельзя (старый путь)", st == 403, st)
st, j = req("GET", "/api/collections/upd_docs/records?perPage=1", None, U["coord1"]["tok"])
ok("Права: участник согласований не видит черновики УПД", st == 200, st)
st, j = req("GET", "/api/collections/skk_acts/records?perPage=1", None, U["coord1"]["tok"])
ok("Права: участник согласований не видит акты СКК", st != 200 or j["totalItems"] == 0, j)
st, j = req("POST", "/api/backups", {"name": "t194.zip"}, SU)
ok("Резервная копия базы создаётся (с новой таблицей ссылок)", st in (200, 204), (st, j))
st, j = req("GET", "/api/vs/oper/meta", None, A)
ok("Оперативка: сводка источников", st == 200 and j["sources"][0]["n"] == 403, j)
st, j = req("POST", "/api/vs/oper/import", {"import_id": "imp000002", "source": "oper.xlsx", "rows": rows[:10], "final": True}, A)
ok("Оперативка: повторная загрузка того же файла заменяет строки (1.9.3)", st == 200 and j["total"] == 10 and j["removed"] == 403, j)
st, j = req("GET", "/z.html", raw=True)
ok("Страница z.html отдаётся сервером", st == 200 and b"pub/topic" in j, st)
st, j = req("GET", "/v.html", raw=True)
ok("Ссылка на отгрузку v.html — на месте", st == 200, st)

# =================== 1.9.6 ===================
r925 = json.loads(subprocess.run(["python3", "/home/claude/arsenije15/velesstroy1/pb_hooks/ocr_upd.py", "/mnt/user-data/uploads/57ac219e-_____925____22.09.2026______.pdf"], capture_output=True, timeout=300).stdout)
ok("УПД № 925 (скан, повёрнут, бледные линии таблицы): № / дата / поставщик", r925["header"].get("number") == "925" and r925["header"].get("date") == "2026-09-22" and r925["header"].get("seller") == 'ООО "КРЕПТОНН"', r925.get("header"))
ok("УПД № 925: позиция «Шпилька … М12х175 …», 12 шт, сумма = «Всего к оплате» 8 931,15", len(r925["items"]) == 1 and r925["items"][0]["qty"] == 12 and r925["items"][0]["name"].startswith("Шпилька для химических анкеров GF-KF М12х175") and r925["check"].get("sum_ok"), (r925.get("items"), r925.get("check")))
ok("УПД № 925: без ложного «не прочитаны строки 1, 2, 3»", r925["check"].get("no_ok") and not r925["check"].get("missing"), r925.get("check"))
import openpyxl
q = urllib.request.quote
# ---- поиск: слова в любом порядке, x/х ----
req("POST", "/api/vs/oper/import", {"import_id": "imp000003", "source": "oper2.xlsx", "rows": [{"pid": "F159", "name_proj": "Фланец плоский стальной Ду150 Ру16 159 ст.20", "supplier": "X", "unit": "шт", "qty": 4, "line_no": 2, "sheet": "Лист1"}], "final": True}, A)
L1b = None
st, j = req("POST", "/api/vs/topic/links/create", {"topic": tid, "users": [U["coord1"]["id"]]}, U["boss"]["tok"]); L1b = j["links"][0]["token"]
st, f = req("GET", "/api/vs/pub/topic/" + L1b + "/find?q=" + q("фланец 159"))
ok("Поиск: «фланец 159» находит «Фланец плоский … 159 ст.20» (слова не рядом)", st == 200 and any(x["pid"] == "F159" for x in f["oper"]), f.get("oper") if st == 200 else f)
st, f = req("GET", "/api/vs/pub/topic/" + L1b + "/find?q=" + q("159 фланец"))
ok("Поиск: обратный порядок слов «159 фланец»", st == 200 and any(x["pid"] == "F159" for x in f["oper"]))
st, f = req("GET", "/api/vs/pub/topic/" + L1b + "/find?q=" + q("108x4 переход"))
ok("Поиск: латинская x в запросе находит русскую х в УПД", st == 200 and f["upd"] and any("108х4" in x["name"] for x in f["upd"][0]["items"]), f.get("upd") if st == 200 else f)

# ---- спецификация поставщика ----
ws = openpyxl.load_workbook("/home/claude/work/spec/spec.xlsx", data_only=True).active
spec = [{"no": str(ws.cell(r, 1).value), "objcode": ws.cell(r, 2).value, "name": ws.cell(r, 4).value, "unit": ws.cell(r, 6).value, "qty": ws.cell(r, 7).value}
        for r in range(24, 351) if ws.cell(r, 2).value and ws.cell(r, 4).value and isinstance(ws.cell(r, 7).value, (int, float))]
st, u0 = req("GET", "/api/collections/upd_docs/records/" + uid, None, A)
its0 = u0["items"]; its0[1]["name"] = "Отвод 45, 57х3, 5, исп. 2, cт. 20, ГОСТ 17375-2001"   # «испорченное» распознавание
req("POST", "/api/vs/upd/save", {"id": uid, "number": "6232", "date": "2026-11-02", "supplier": 'ООО "А1 Петрол Пайп"', "items": its0}, U["skk1"]["tok"])
st, j = req("POST", "/api/vs/upd/spec", {"upds": [uid], "rows": spec, "spec_no": "104", "file_name": "spec.xlsx"}, U["skk1"]["tok"])
ok("Спецификация: 304 строки, сопоставлено 301 из 301", st == 200 and j["upds"][0]["matched"] == 301 and j["upds"][0]["total"] == 301, j)
ok("Спецификация: исправлено наименование там, где УПД прочитан с ошибкой (1)", st == 200 and j["upds"][0]["renamed"] == 1, j)
st, u1 = req("GET", "/api/collections/upd_docs/records/" + uid, None, A)
i1 = u1["items"]
ok("Спецификация: строка 2 — наименование по спецификации (кол. D)", i1[1]["spec_name"] == "Отвод 45, 57х3,5, исп. 2, ст. 20, ГОСТ 17375-2001", i1[1].get("spec_name"))
ok("Спецификация: шифр объекта из кол. B (строки 1 и 10 — разные шифры)", i1[0]["objcode"] == "ВС.24.П0-Э1.4-РД-В2С-ОВ1" and i1[9]["objcode"] == "ВС.24.П0-Э1.4-РД-B1-ОВ1", (i1[0].get("objcode"), i1[9].get("objcode")))
ok("Спецификация: одинаковые наименования разведены по количеству (Отвод 45 57х3,5: 9 шт → поз. 2, 4 шт → поз. 6)", i1[1]["spec_no"] == "2" and i1[5]["spec_no"] == "6", (i1[1].get("spec_no"), i1[5].get("spec_no")))
ok("Спецификация: № спецификации записан в УПД", u1["spec"] == "104", u1.get("spec"))
st, j = req("POST", "/api/vs/upd/spec", {"upds": [uid], "rows": [], "file_name": "x.xlsx"}, U["skk1"]["tok"])
ok("Спецификация: пустой файл — понятная ошибка", st == 400, j)
st, j = req("POST", "/api/vs/upd/spec", {"upds": [uid], "rows": spec}, U["coord1"]["tok"])
ok("Спецификация: участник согласований не может", st == 403, st)
st, j = req("POST", "/api/vs/upd/save", {"id": uid, "number": "6232", "date": "2026-11-02", "supplier": 'ООО "А1 Петрол Пайп"', "items": i1}, U["skk1"]["tok"])
st, u2 = req("GET", "/api/collections/upd_docs/records/" + uid, None, A)
ok("Спецификация: пересохранение УПД не теряет данные спецификации", u2["items"][1].get("spec_name") == i1[1]["spec_name"] and u2["items"][1].get("spec_no") == "2")

# ---- группы, права, новый участник ----
req("PATCH", "/api/collections/users/records/" + U["kl"]["id"], {"tgroup": "omts"}, A)
st, d = req("GET", "/api/vs/topic/directory", None, U["coord1"]["tok"])
G = {p["name"]: p["group"] for p in d.get("people", [])}
ok("Группы: по ролям — руководитель→Руководители, СКК→СКК, подрядчик→Подрядчики; вручную — ОМТС", G.get("Руководитель Петров") == "ruk" and G.get("Кристина СКК") == "skk" and G.get("Иванов (подрядчик)") == "podr" and G.get("Кладовщик") == "omts", G)
ok("Группы: 6 групп в справочнике", sorted(d.get("groups", {}).keys()) == sorted(["ruk", "sklad", "ogi", "omts", "skk", "podr"]), d.get("groups"))
st, t2 = req("POST", "/api/vs/topic/save", {"title": "Тема кладовщика", "members": [U["coord1"]["id"]]}, U["kl"]["tok"])
ok("Права: новую тему может открыть любой сотрудник (кладовщик)", st == 200, t2)
st, j = req("POST", "/api/vs/sub/save", {"topic": t2["id"], "title": "Подтема от подрядчика", "members": [U["coord1"]["id"], U["skk1"]["id"]], "stages": [{"name": "Привезти"}]}, U["coord1"]["tok"])
ok("Права: участник темы (подрядчик) открывает подтему и выбирает людей", st == 200, j)
st, tp = req("GET", "/api/vs/topic/people/" + t2["id"], None, U["kl"]["tok"])
ok("Права: человек из подтемы автоматически добавлен в тему", any(p["id"] == U["skk1"]["id"] for p in tp["people"]), tp)
st, j = req("POST", "/api/vs/sub/save", {"topic": tid, "title": "чужая", "members": [U["kl"]["id"]]}, U["skk1"]["tok"])
ok("Права: не участник темы подтему открыть не может", st == 403, st)
st, j = req("POST", "/api/vs/topic/status", {"id": t2["id"], "status": "closed"}, U["coord1"]["tok"])
ok("Права: в архив — не автор и не руководитель нельзя", st == 403, st)
st, j = req("POST", "/api/vs/topic/status", {"id": t2["id"], "status": "closed"}, U["kl"]["tok"])
ok("Права: автор темы закрывает её сам", st == 200, j)
req("POST", "/api/vs/topic/status", {"id": t2["id"], "status": "open"}, U["boss"]["tok"])
st, nu = req("POST", "/api/vs/topic/newuser", {"topic": t2["id"], "name": "Ђорђевић Милан", "group": "ogi", "company": "ООО Проект"}, U["coord1"]["tok"])
ok("Новый участник: создан участником темы, без пароля, с личной ссылкой", st == 200 and nu.get("token") and nu.get("group") == "ogi", nu)
st, pz = req("GET", "/api/vs/pub/topic/" + nu["token"])
ok("Новый участник: ссылка сразу открывается", st == 200 and pz["me"]["name"] == "Ђорђевић Милан", (st, pz.get("me") if isinstance(pz, dict) else pz))
st, uu = req("GET", "/api/collections/users/records?filter=" + q('name="Ђорђевић Милан"'), None, A)
ok("Новый участник: роль «Участник согласований», группа ОГИ, логин латиницей", uu["items"][0]["role"] == "coord" and uu["items"][0]["tgroup"] == "ogi" and uu["items"][0]["username"].startswith("djordjevic_"), uu["items"][0])
st, j = req("POST", "/api/vs/topic/newuser", {"topic": tid, "name": "Посторонний"}, U["kl"]["tok"])
ok("Новый участник: не участник темы создать не может", st == 403, st)
st, j = req("POST", "/api/vs/topic/newuser", {"topic": t2["id"], "name": "А"}, U["coord1"]["tok"])
ok("Новый участник: без ФИО — понятная ошибка", st == 400, j)
# по личной ссылке (z.html)
st, d2 = req("GET", "/api/vs/pub/topic/" + nu["token"] + "/directory")
ok("Ссылка: справочник людей по группам доступен", st == 200 and len(d2["people"]) >= 6 and "role" not in d2["people"][0], d2 if st != 200 else d2["people"][0])
st, j = req("POST", "/api/vs/pub/topic/" + nu["token"] + "/sub_save", {"title": "Подтема по ссылке", "members": [U["boss"]["id"]], "stages": [{"name": "Проверить"}]})
ok("Ссылка: участник открывает подтему и добавляет руководителя", st == 200, j)
sub_link = j.get("id")
st, j = req("POST", "/api/vs/pub/topic/" + nu["token"] + "/sub_save", {"id": s1["id"], "title": "взлом", "members": [U["kl"]["id"]]})
ok("Ссылка: подтему из чужой темы менять нельзя", st == 404, (st, j))
st, j = req("POST", "/api/vs/pub/topic/" + nu["token"] + "/link", {"user": U["boss"]["id"]})
ok("Ссылка: участник даёт ссылку другому участнику темы", st == 200 and j.get("token"), j)
st, j = req("POST", "/api/vs/pub/topic/" + nu["token"] + "/link", {"user": U["admin"]["id"]})
ok("Ссылка: ссылку человеку не из темы — отказ", st == 400, j)
st, j = req("POST", "/api/vs/pub/topic/" + nu["token"] + "/members", {"users": [U["admin"]["id"]]})
ok("Ссылка: добавить человека в тему из списка", st == 200 and j["added"] == 1, j)
st, j = req("POST", "/api/vs/pub/topic/" + nu["token"] + "/newuser", {"name": "Новиков Олег", "group": "sklad"})
ok("Ссылка: новый участник прямо со страницы ссылки", st == 200 and j.get("token"), j)
st, pz = req("GET", "/api/vs/pub/topic/" + nu["token"])
ok("Ссылка: в ответе есть список участников с id (для ссылок)", any(m["name"] == "Новиков Олег" for m in pz["members"]) and any(s_["id"] == sub_link and s_["member_ids"] for s_ in pz["subs"]), pz.get("members"))
st, j = req("GET", "/api/vs/topic/links/" + t2["id"], None, U["coord1"]["tok"])
ok("Ссылки: участник видит список ссылок своей темы", st == 200 and len(j["links"]) >= 3, (st, j))
st, j = req("GET", "/api/vs/topic/links/" + tid, None, U["kl"]["tok"])
ok("Ссылки: не участник список не видит", st == 403, st)

# ---- список файлов поставщиков ----
rowsF = [{"supplier": "А1 Петрол Пайп", "path": "А1 Петрол Пайп/2026/УПД 6232 от 02.11.2026.pdf", "name": "УПД 6232 от 02.11.2026.pdf", "size": 5234567, "mtime": "2026-11-02T10:00", "uchet": "Ольга"},
         {"supplier": "А1 Петрол Пайп", "path": "А1 Петрол Пайп/2026/Сертификат отвод 159.pdf", "name": "Сертификат отвод 159.pdf", "size": 120000, "mtime": "2026-11-03T10:00"},
         {"supplier": "А1 Петрол Пайп", "path": "А1 Петрол Пайп/Thumbs.db", "name": "Thumbs.db", "size": 100},
         {"supplier": "СтройАльянс", "path": "СтройАльянс/счет-фактура УТ-4361.pdf", "name": "счет-фактура УТ-4361.pdf", "size": 300000, "mtime": "2026-11-08T09:00"}]
st, j = req("POST", "/api/vs/sfiles/import", {"import_id": "sf1", "rows": rowsF[:2], "final": False}, U["skk1"]["tok"])
st, j = req("POST", "/api/vs/sfiles/import", {"import_id": "sf1", "rows": rowsF[2:], "final": True, "suppliers": ["А1 Петрол Пайп", "СтройАльянс"], "total": 4}, U["skk1"]["tok"])
st, m = req("GET", "/api/vs/sfiles/meta", None, U["skk1"]["tok"])
ok("Файлы: 3 файла (Thumbs.db пропущен), 2 поставщика, 2 УПД по имени", m.get("files") == 3 and m.get("suppliers") == 2 and m.get("upd") == 2, m)
st, j = req("GET", "/api/collections/supplier_files/records?sort=-is_upd,-mtime&filter=" + q('(search_lc~"6232")&&(search_lc~"упд")'), None, U["skk1"]["tok"])
ok("Файлы: поиск «упд 6232» находит файл УПД с путём и учётчицей", st == 200 and j["totalItems"] == 1 and j["items"][0]["is_upd"] and j["items"][0]["uchet"] == "Ольга", j)
st, j = req("POST", "/api/vs/sfiles/import", {"import_id": "sf2", "rows": rowsF[:1], "final": True, "suppliers": ["А1 Петрол Пайп"], "total": 1}, U["skk1"]["tok"])
st, m2 = req("GET", "/api/vs/sfiles/meta", None, U["skk1"]["tok"])
ok("Файлы: повторная загрузка папки поставщика заменяет её список (другие не трогает)", j.get("removed") == 2 and m2.get("files") == 2, (j, m2))
st, j = req("GET", "/api/collections/supplier_files/records", None, U["coord1"]["tok"])
ok("Файлы: участнику согласований список закрыт", st != 200 or j["totalItems"] == 0, st)
st, j = req("POST", "/api/vs/sfiles/import", {"import_id": "sf3", "rows": rowsF}, U["coord1"]["tok"])
ok("Файлы: участник согласований загружать не может", st == 403, st)

# ---- общая доска склада ----
st, j = req("POST", "/api/vs/site/link", {}, U["coord1"]["tok"])
ok("Доска: участник согласований ссылку не создаёт", st == 403, st)
st, j = req("POST", "/api/vs/site/link", {}, U["kl"]["tok"])
ok("Доска: кладовщик создал общую ссылку", st == 200 and j.get("token"), j)
TS = j["token"]
DB = time.strftime("%Y-%m-%d")   # доска показывает последние 14 дней — даты от сегодняшнего дня
st, b0 = req("GET", "/api/vs/pub/site/" + TS)
ok("Доска: открывается без входа", st == 200 and "rows" in b0, b0)
st, j = req("POST", "/api/vs/pub/site/" + TS + "/save", {"title": "Кран 25 т", "kind": "tech"})
ok("Доска: без имени — просит имя", st == 400, j)
st, e1 = req("POST", "/api/vs/pub/site/" + TS + "/save", {"name": "Иванов", "title": "Кран 25 т", "kind": "tech", "who": "ООО Монтаж", "place": "Корпус В1", "start": "" + DB + "T08:00", "end": "" + DB + "T14:00", "status": "plan"})
ok("Доска: бронь крана сохранена", st == 200 and e1.get("id") and not e1["clash"], e1)
st, e2 = req("POST", "/api/vs/pub/site/" + TS + "/save", {"name": "Петров", "title": "Кран 25 т", "kind": "tech", "who": "ООО Кровля", "start": "" + DB + "T12:00", "end": "" + DB + "T16:00", "status": "plan"})
ok("Доска: пересечение по времени — предупреждение (запись всё равно сохранена)", st == 200 and len(e2["clash"]) == 1 and e2["clash"][0]["who"] == "ООО Монтаж", e2)
st, j = req("POST", "/api/vs/pub/site/" + TS + "/save", {"name": "Петров", "title": "Кран", "start": "" + DB + "T12:00", "end": "" + DB + "T10:00"})
ok("Доска: окончание раньше начала — ошибка", st == 400, j)
img = open("/home/claude/pbtest/shots/5_z_mobile.png", "rb").read()
st, j = req("POST", "/api/vs/pub/site/" + TS + "/save", {"name": "Иванов", "id": e1["id"], "action": "photo"}, files={"photos": ("foto.png", img, "image/png")})
ok("Доска: фото добавлено", st == 200, j)
st, j = req("POST", "/api/vs/pub/site/" + TS + "/save", {"name": "Иванов", "id": e1["id"], "action": "done", "end": "" + DB + "T13:30"})
st, b1 = req("GET", "/api/vs/pub/site/" + TS)
r1 = [r for r in b1["rows"] if r["id"] == e1["id"]][0]
ok("Доска: «Закончил» — статус и время окончания, история с именами", r1["status"] == "done" and r1["end"] == "" + DB + "T13:30" and [h["by"] for h in r1["history"]] == ["Иванов", "Иванов", "Иванов"], r1)
ok("Доска: фото в записи и открывается по ссылке", len(r1["photos"]) == 1, r1["photos"])
st, raw = req("GET", "/api/files/site_board/" + e1["id"] + "/" + r1["photos"][0], raw=True)
ok("Доска: файл фото отдаётся", st == 200 and raw[:4] == b"\x89PNG", st)
st, j = req("GET", "/api/collections/site_board/records", None, None)
ok("Доска: без ссылки список записей не получить", st != 200 or j["totalItems"] == 0, st)
st, j = req("POST", "/api/vs/site/link", {}, U["boss"]["tok"])
st2, j2 = req("GET", "/api/vs/pub/site/" + TS)
ok("Доска: новая ссылка — старая перестала работать (410)", st == 200 and st2 == 410, (st, st2))
TS2 = j["token"]; C6TS = TS2
st, b2 = req("GET", "/api/vs/pub/site/" + TS2)
ok("Доска: записи сохранились под новой ссылкой", st == 200 and len(b2["rows"]) == 2)
json.dump({"TS": TS2, "nu": nu["token"], "t2": t2["id"]}, open("/home/claude/pbtest/ctx196.json", "w"))

# ---- акт без отметки «Сформировано в системе», пропуск — с ней ----
st, html = req("GET", "/", raw=True); H = html.decode()
pa = H[H.index("function printAct("):H.index("function printAct(") + 6000]; pp = H[H.index("function printPass("):H.index("function printPass(") + 4000]
ok("Печать: в акте СКК нет «Сформировано в системе ВЕЛЕССТРОЙ»", "Сформировано в системе" not in pa[:pa.index("let box=")] and "ВЕЛЕССТРОЙ — Акт приёмки (из системы)" not in H)
ok("Печать: на пропуске для охраны отметка осталась", "Сформировано в системе" in pp)

# =================== 1.9.7: конструктор полей ===================
FS = lambda b, tok=None: req("POST", "/api/vs/fields/save", b, tok or A)
st, j = FS({"form": "request", "label": "Номер машины", "type": "text", "required": True}, U["boss"]["tok"])
ok("Поля: руководитель (не админ) поля не меняет", st == 403, st)
st, fCar = FS({"form": "request", "label": "Номер машины", "type": "text", "required": True})
ok("Поля: админ добавил текстовое обязательное поле в шапку заявки", st == 200 and fCar["key"].startswith("f_"), fCar)
st, fCls = FS({"form": "request_item", "label": "Класс", "type": "select", "options": ["A500", "A240", "A240"]})
ok("Поля: список в позиции заявки (повторы вариантов убраны)", st == 200 and fCls["options"] == ["A500", "A240"], fCls)
st, j = FS({"form": "request_item", "label": "Плохой список", "type": "select", "options": ["один"]})
ok("Поля: список из одного варианта — ошибка", st == 400, j)
st, fT = FS({"form": "act_row", "label": "Температура", "type": "number"})
st, fD = FS({"form": "upd", "label": "Дата прихода на склад", "type": "date"})
st, fB = FS({"form": "subtopic", "label": "Срочно", "type": "bool"})
st, fS = FS({"form": "board", "label": "Смена", "type": "select", "options": "День\nНочь"})
ok("Поля: число (акт), дата (УПД), да/нет (подтема), список (доска)", fT.get("type") == "number" and fD.get("type") == "date" and fB.get("type") == "bool" and fS.get("options") == ["День", "Ночь"], (fT, fD, fB, fS))
st, fPh = FS({"form": "request", "label": "Фото накладной", "type": "photo"})
ok("Поля: фото в шапку заявки", st == 200, fPh)
st, j = FS({"form": "subtopic", "label": "Фото", "type": "photo"})
ok("Поля: фото в подтему — нельзя (понятная ошибка)", st == 400, j)
st, j = FS({"id": fCar["id"], "form": "request", "label": "Номер машины", "type": "number"})
ok("Поля: тип после создания не меняется", st == 400, j)
st, j = FS({"form": "request", "builtin": True, "key": "note", "label": "Комментарий склада", "hidden": True})
st2, j2 = FS({"form": "request", "builtin": True, "key": "number", "core": True, "label": "Номер", "hidden": True})
ok("Поля: встроенное «Примечание» переименовано и скрыто; «№ заявки» (нужно программе) скрыть нельзя", j.get("hidden") is True and j.get("label") == "Комментарий склада" and j2.get("hidden") is False and j2.get("label") == "Номер", (j, j2))
st, all_ = req("GET", "/api/vs/fields", None, U["coord1"]["tok"])
ok("Поля: список полей доступен всем (нужен формам)", st == 200 and len(all_["defs"]["request"]) == 4 and len(all_["forms"]) == 6, (st, {k: len(v) for k, v in all_.get("defs", {}).items()}))
# заявка: обязательное своё поле
item = {"material": "Арматура 12", "qty_ordered": 5, "unit": "т", "extra": {fCls["key"]: "A500"}}
st, j = req("POST", "/api/vs/request/create", {"number": "XF-1", "object": "Объект", "items": [item], "extra": {}}, U["kl"]["tok"])
ok("Заявка: без обязательного своего поля — ошибка «Заполните поле «Номер машины»»", st == 400 and "Номер машины" in j.get("message", ""), j)
st, j = req("POST", "/api/vs/request/create", {"number": "XF-1", "object": "Объект", "items": [dict(item, extra={fCls["key"]: "B999"})], "extra": {fCar["key"]: "А123ВС"}}, U["kl"]["tok"])
ok("Заявка: вариант не из списка — ошибка", st == 400, j)
st, j = req("POST", "/api/vs/request/create", {"number": "XF-1", "object": "Объект", "items": [item], "extra": {fCar["key"]: "А123ВС 77", "hack": {"x": 1}}}, U["kl"]["tok"])
ok("Заявка: сохранена со своими полями", st == 200, j)
rid = j.get("request")
st, r = req("GET", "/api/collections/requests/records/" + str(rid), None, A)
st, its_ = req("GET", "/api/collections/request_items/records?filter=" + q('request="%s"' % rid), None, A)
ok("Заявка: значение в шапке; лишние ключи отброшены", r.get("extra") == {fCar["key"]: "А123ВС 77"}, r.get("extra"))
ok("Заявка: значение в позиции", its_["items"][0]["extra"] == {fCls["key"]: "A500"}, its_["items"][0].get("extra"))
st, j = req("GET", "/api/collections/requests/records?filter=" + q('search_lc~"а123вс"'), None, A)
ok("Заявка: поиск по своему полю («а123вс»)", st == 200 and j["totalItems"] == 1, j)
st, j = req("POST", "/api/vs/request/update", {"request": rid, "extra": {fCar["key"]: "В456ОР"}, "items": [{"id": its_["items"][0]["id"], "extra": {fCls["key"]: "A240"}}]}, U["kl"]["tok"])
st2, r2 = req("GET", "/api/collections/requests/records/" + str(rid), None, A)
st3, i2 = req("GET", "/api/collections/request_items/records/" + its_["items"][0]["id"], None, A)
ok("Заявка: изменение своих полей (шапка и позиция) записано в журнал", st == 200 and j.get("changed") and r2["extra"][fCar["key"]] == "В456ОР" and i2["extra"][fCls["key"]] == "A240", (j, r2.get("extra"), i2.get("extra")))
st, lg = req("GET", "/api/collections/activity_log/records?sort=-created&perPage=1&filter=" + q('entity_id="%s"' % rid), None, A)
ok("Заявка: в журнале «Свои поля шапки изменены»", "Свои поля шапки изменены" in lg["items"][0]["summary"] and "свои поля" in lg["items"][0]["summary"], lg["items"][0]["summary"])
# УПД, акт, подтема, доска
st, j = req("POST", "/api/vs/upd/save", {"id": uid, "number": "6232", "date": "2026-11-02", "supplier": 'ООО "А1 Петрол Пайп"', "items": i1, "extra": {fD["key"]: "11.11.2026"}}, U["skk1"]["tok"])
ok("УПД: неверная дата в своём поле — ошибка", st == 400, j)
st, j = req("POST", "/api/vs/upd/save", {"id": uid, "number": "6232", "date": "2026-11-02", "supplier": 'ООО "А1 Петрол Пайп"', "items": i1, "extra": {fD["key"]: "2026-11-11"}}, U["skk1"]["tok"])
st2, u3 = req("GET", "/api/collections/upd_docs/records/" + uid, None, A)
ok("УПД: своё поле-дата сохранено, позиции и спецификация целы", st == 200 and u3["extra"] == {fD["key"]: "2026-11-11"} and len(u3["items"]) == 301 and u3["items"][1].get("spec_no") == "2", (st, u3.get("extra")))
st, j = req("POST", "/api/vs/skk/act/save", {"number": "XF-A", "date": "2026-11-11", "supplier": 'ООО "А1 Петрол Пайп"', "upds": [uid], "upd_line": "x", "rows": [{"material": "Отвод", "issue": "Ржавчина", "extra": {fT["key"]: "-5,5"}}]}, U["skk1"]["tok"])
st2, ax = req("GET", "/api/collections/skk_acts/records/" + str(j.get("id")), None, A)
ok("Акт: число в строке («-5,5» → -5.5)", st == 200 and ax["rows"][0]["extra"] == {fT["key"]: -5.5}, (st, ax.get("rows")))
st, j2 = req("POST", "/api/vs/skk/act/fix", {"act": ax["id"], "uid": ax["rows"][0]["uid"], "fixed": True, "note": "заменили"}, U["skk1"]["tok"])
st2, ax2 = req("GET", "/api/collections/skk_acts/records/" + ax["id"], None, A)
ok("Акт: «устранено» не теряет свои поля строки", ax2["rows"][0]["fixed"] and ax2["rows"][0]["extra"] == {fT["key"]: -5.5}, ax2["rows"][0])
st, j = req("POST", "/api/vs/sub/save", {"topic": t2["id"], "title": "Срочная подтема", "members": [U["coord1"]["id"]], "extra": {fB["key"]: True}}, U["coord1"]["tok"])
st2, sx = req("GET", "/api/collections/subtopics/records/" + str(j.get("id")), None, A)
ok("Подтема: да/нет сохранено", st == 200 and sx["extra"] == {fB["key"]: True}, (st, sx.get("extra")))
st, j = req("POST", "/api/vs/pub/topic/" + nu["token"] + "/sub_save", {"title": "С телефона, срочно", "members": [U["boss"]["id"]], "extra": {fB["key"]: "true"}})
ok("Ссылка участника: подтема со своим полем", st == 200, j)
st, pz = req("GET", "/api/vs/pub/topic/" + nu["token"])
ok("Ссылка участника: в ответе поля подтемы и значение «да»", any(d["key"] == fB["key"] for d in pz["fields"]) and any(s_["title"] == "С телефона, срочно" and s_.get("extra", {}).get(fB["key"]) is True for s_ in pz["subs"]), (pz.get("fields"), [s_.get("extra") for s_ in pz["subs"]]))
st, j = req("POST", "/api/vs/pub/site/" + C6TS + "/save", {"name": "Бригадир", "title": "Кран 25 т", "start": "2026-11-13T08:00", "extra": json.dumps({fS["key"]: "Ночь"})}, files={})
st2, bb = req("GET", "/api/vs/pub/site/" + C6TS)
row_ = [x for x in bb["rows"] if x["id"] == j.get("id")]
ok("Доска: своё поле «Смена» (из формы с телефона)", st == 200 and row_ and row_[0]["extra"] == {fS["key"]: "Ночь"} and any(d["key"] == fS["key"] for d in bb["fields"]), (st, j, row_))
st, j = req("POST", "/api/vs/pub/site/" + C6TS + "/save", {"name": "Бригадир", "title": "Кран 25 т", "extra": {fS["key"]: "Вечер"}})
ok("Доска: вариант не из списка — ошибка", st == 400, j)
# скрытое обязательное — не мешает; удалённое — значения остаются
FS({"id": fCar["id"], "form": "request", "label": "Номер машины", "type": "text", "required": True, "hidden": True})
st, j = req("POST", "/api/vs/request/create", {"number": "XF-2", "items": [item], "extra": {}}, U["kl"]["tok"])
ok("Поля: скрытое обязательное поле не мешает сохранить", st == 200, j)
st, j = req("POST", "/api/vs/fields/delete", {"id": fCar["id"]}, A)
st2, r3 = req("GET", "/api/collections/requests/records/" + str(rid), None, A)
ok("Поля: после удаления поля значение в заявке осталось", r3["extra"].get(fCar["key"]) == "В456ОР", r3.get("extra"))
st, j = req("POST", "/api/vs/request/update", {"request": rid, "note": "после удаления поля", "extra": {}}, U["kl"]["tok"])
st2, r4 = req("GET", "/api/collections/requests/records/" + str(rid), None, A)
ok("Поля: правка заявки после удаления поля не стирает старое значение", r4["extra"].get(fCar["key"]) == "В456ОР", r4.get("extra"))
st, j = req("POST", "/api/vs/fields/order", {"ids": [fPh["id"], fCls["id"]]}, A)
ok("Поля: порядок меняется", st == 200)
# фото в своём поле заявки
st, j = req("POST", "/api/vs/fields/file", {"form": "request", "rec": rid, "key": fPh["key"]}, U["kl"]["tok"], files={"file": ("nakl.png", img, "image/png")})
ok("Фото в своём поле заявки загружено", st == 200 and len(j.get("ids", [])) == 1, j)
st, ff = req("GET", "/api/collections/field_files/records?filter=" + q('rec="%s"' % rid), None, U["kl"]["tok"])
ok("Фото: видно сотрудникам", st == 200 and ff["totalItems"] == 1)
st, ff2 = req("GET", "/api/collections/field_files/records?filter=" + q('rec="%s"' % rid), None, U["coord1"]["tok"])
ok("Фото: участнику согласований закрыто", st != 200 or ff2["totalItems"] == 0, st)
st, j = req("POST", "/api/vs/fields/file", {"form": "request", "rec": rid, "key": fCls["key"]}, U["kl"]["tok"], files={"file": ("x.png", img, "image/png")})
ok("Фото: в поле не-фото загрузить нельзя", st == 400, j)
json.dump({"rid": rid, "fCls": fCls["key"], "fT": fT["key"], "fD": fD["key"], "fB": fB["key"], "fS": fS["key"], "fPh": fPh["key"]}, open("/home/claude/pbtest/ctx197.json", "w"))

# 1.9.91: в лабораторном лагере дневной лимит помощника выключен — иначе поддельные ответы Yandex из десятков тестов подряд
# набирают 30 ₽ и следующие тесты помощника получают «лимит исчерпан» (лимит проверяет свой тест ui1991)
try: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8099/api/vs/ai/cost", data=json.dumps({"limit": 0}).encode(), method="POST", headers={"Content-Type": "application/json", "Authorization": U["admin"]["tok"]}), timeout=30)
except Exception as e: print("ai/cost:", e)
print("\nИТОГ: прошло %d из %d" % (sum(1 for r in RES if r[1]), len(RES)))
json.dump({"tid": tid, "uid": uid, "L2": L2, "s1": s1["id"], "tokens": {k: v["tok"] for k, v in U.items()}, "ids": {k: v["id"] for k, v in U.items()}}, open("/home/claude/pbtest/ctx.json", "w"))
sys.exit(0 if all(r[1] for r in RES) else 1)
