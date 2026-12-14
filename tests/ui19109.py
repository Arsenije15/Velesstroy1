#!/usr/bin/env python3
# VELESSTROY 1.9.109 — 📥 вечерний отчёт: строки «№ · поз · материал · выдано · ед · откуда · кто выдал · дата»;
# есть заявка → журнал «🤝 Чужие» с «Откуда»; нет → «⏳ Ждут заявки», запись сама после заведения; «—» не выдано; повтор не задваивает.
# Ukrštanje: ⚡ Быстрый ввод (заведение) → авто-запись, 🔎 по номеру видит выдачу, ✕ отмена, Excel «Откуда», журнал действий.
import json, os, time, zipfile, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, s="created"): return api("GET", f"/api/collections/{col}/records?perPage=500&sort={s}&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("r109kl", "storekeeper"); VW = user("r109vw", "viewer")
P = "95" + S[-2:]; NA, NB, NOWN = P + "1", P + "2", P + "3"
api("POST", "/api/vs/request/create", {"number": NOWN, "object": "Свой Т" + S, "recipient": "Петров", "handed": True, "items": [{"material": "Свой материал Т" + S, "qty_ordered": "5", "unit": "шт"}]}, KL)
w = api("POST", "/api/vs/foreign/quick", {"text": "\n".join([f"{NA}\tРевизия чугунная SML DN 200 Т{S}\t10\tшт\tДёмка", f"{NA}\tХомут стальной 38-46 Т{S}\t100\tшт\tДёмка", f"{NA}\tПереход чугунный DN150 Т{S}\t6\tшт\tДёмка"]), "only": True}, KL)
ok("Заготовка: чужая заявка NA с 3 позициями", w.get("made") == {"req": 1, "item": 3}, w)
T = "\n".join(["#ВЕЧЕРНИЙ ОТЧЁТ 12.12.2026", "№ заявки\tПоз.\tМатериал\tВыдано\tЕд.\tОткуда\tКто выдал\tДата\tЗаметка",
    f"{NA}\t1\tРевизия чугунная SML DN 200 мм\t4\tшт\tПЛ 8\tТрофимов Т{S}\t\t",
    f"{NA}\t2\tХомут стальной D 1 1/4\"\t144+72\tшт\t\t\t10.12.2026\tна листе 144+72",
    f"{NA}\t3\tПереход чугунный\t—\tшт\t\t\t\t",
    f"{NA}\t9\tЧто-то девятое\t5\tшт\tАнгар\t\t\t",
    f"{NB}\t1\tТройник чугунный Т{S}\t7\tшт\tНикита\t\t\t",
    f"{NB}\t2\tКлапан Т{S}\t3,5\tшт\t\t\t\t",
    f"{NOWN}\t1\tСвой материал\t2\tшт\t\t\t\t",
    f"{P}7\t1\tНепонятное\tабв\tшт\t\t\t\t",
    f"{NA} 3 1 Ангар",
    f"{NA}\t1\tСовсем другое изделие\t5\tкомпл\t\t\t\t"])   # 1.9.113: «выдано» = всего на листе → 5 после 4 = +1
pv = api("POST", "/api/vs/foreign/report/preview", {"text": T, "date": "2026-12-12"}, VW); s = pv.get("sum", {})
ok("Просмотр (наблюдатель может): ok 4, ждут 3, своя 1, «—» 1, ошибка 1", (s.get("ok"), s.get("wait"), s.get("own"), s.get("skip"), s.get("err")) == (4, 3, 1, 1, 1), s)
R = {(o.get("no"), o.get("pos"), o.get("qtyRaw")): o for o in pv.get("rows", [])}
o2 = R.get((NA, 2, "144+72"), {})
ok("«144+72» = 216, больше заявки на 116 — предупреждение, не запрет", o2.get("qty") == 216 and o2.get("over") == 116 and o2.get("st") == "ok", o2)
ok("Заголовок и «#…» пропущены, дата из строки 10.12 → 2026-12-10, пустая → дата отчёта", o2.get("date") == "2026-12-10" and R.get((NA, 1, "4"), {}).get("date") == "2026-12-12", (o2.get("date"), R.get((NA, 1, "4"))))
ok("Короткая строка «№ поз кол-во откуда» понята", R.get((NA, 3, "1"), {}).get("src") == "Ангар" and R.get((NA, 3, "1"), {}).get("st") == "ok", R.get((NA, 3, "1")))
o9 = R.get((NA, 9, "5"), {}); ob = R.get((NB, 1, "7"), {})
ok("Нет позиции 9 → ждёт («в заявке 3 поз.»), нет заявки NB → ждёт; список «завести» = только NB", o9.get("st") == "wait" and "3 поз" in o9.get("why", "") and ob.get("why") == "нет заявки" and s.get("need") == [{"no": NB, "lines": 2}], (o9, s.get("need")))
ox = R.get((NA, 1, "5"), {})
ok("Другой материал и ед. → ⚠ в строке (не запрет); 1.9.113: на листе 5, было 4 → +1", ox.get("st") == "ok" and ox.get("qty") == 1 and ox.get("base") == 4 and any("не похож" in x for x in ox.get("warn", [])) and any("ед." in x for x in ox.get("warn", [])), ox)
ok("Наблюдатель не записывает", api("POST", "/api/vs/foreign/report", {"text": T}, VW).get("_err") in (401, 403))
ap = api("POST", "/api/vs/foreign/report", {"text": T, "date": "2026-12-12"}, KL)
ok("Записано 4, ждут 3", ap.get("wrote") == 4 and ap.get("waited") == 3, {k: ap.get(k) for k in ("wrote", "waited", "_body")})
FI = get("foreign_issues", f"number='{NA}'", "created")
ok("Журнал: «Откуда» и кладовщик из отчёта, без кладовщика — кладовщик заявки", any(x["source"] == "ПЛ 8" and x["keeper"] == "Трофимов Т" + S for x in FI) and any(x["qty"] == 216 and x["keeper"] == "не указан" for x in FI), FI)
IA = get("request_items", f"request='{FI[0]['request']}'", "sort,created") if FI else []
ok("В заявке выдано: поз.1 = 5, поз.2 = 216, поз.3 = 1 («—» не записан)", [x["qty_issued"] for x in IA] == [5, 216, 1], [x["qty_issued"] for x in IA])
ap2 = api("POST", "/api/vs/foreign/report", {"text": T, "date": "2026-12-12"}, KL)
ok("Вставили отчёт второй раз — ничего не задвоилось (⚪ уже внесено 7)", ap2.get("wrote") == 0 and ap2.get("waited") == 0 and ap2.get("sum", {}).get("dup") == 7, ap2.get("sum"))
def mine(j): return {"rows": [x for x in j.get("rows", []) if x["number"].startswith(P)], "need": [x for x in j.get("need", []) if x["no"].startswith(P)]}
pl = mine(api("GET", "/api/vs/foreign/pending", None, VW))
ok("⏳ Ждут: 3 строки, завести NB (нет) и NA (есть, но нет поз. 9)", len(pl.get("rows", [])) == 3 and {(x["no"], x["has"]) for x in pl.get("need", [])} == {(NB, False), (NA, True)}, pl)
# ukrštanje: завели NB быстрым вводом → строки записались сами
w2 = api("POST", "/api/vs/foreign/quick", {"text": "\n".join([f"{NB}\tТройник чугунный Т{S}\t10\tшт\tДёмка", f"{NB}\tКлапан Т{S}\t3\tшт\tДёмка"]), "only": True}, KL)
time.sleep(1)
FB = get("foreign_issues", f"number='{NB}'", "created")
ok("Ukrštanje ⚡: NB заведена → 2 строки записаны сами, «Откуда» Никита, дата отчёта", w2.get("made") == {"req": 1, "item": 2} and len(FB) == 2 and FB[0]["source"] == "Никита" and FB[0]["date"].startswith("2026-12-12"), (w2, FB))
ok("Ukrštanje: больше заявки (3,5 из 3) — записано", any(x["qty"] == 3.5 and x["issued_after"] == 3.5 for x in FB), FB)
pl2 = mine(api("GET", "/api/vs/foreign/pending", None, KL))
ok("⏳ Осталась 1 строка (NA поз. 9)", [(x["number"], x["pos"]) for x in pl2.get("rows", [])] == [(NA, 9)], pl2)
gb = api("GET", "/api/vs/foreign/byno?no=" + NB, None, KL)
ok("Ukrštanje 🔎: по номеру видно выдано 7 и 3,5", [x["issued"] for x in gb.get("items", [])] == [7, 3.5], gb)
# удалить ждущую, retry
pid = pl2["rows"][0]["id"] if pl2.get("rows") else ""
ok("✕ убрать ждущую строку", api("POST", "/api/vs/foreign/pending/del", {"id": pid}, KL).get("ok") and not mine(api("GET", "/api/vs/foreign/pending", None, KL))["rows"])
ok("Наблюдатель не удаляет", api("POST", "/api/vs/foreign/pending/del", {"id": pid}, VW).get("_err") in (401, 403))
T3 = f"{P}8\t1\tТруба Т{S}\t12,5\tм\tАнгар\t\t11.12.2026\t"
api("POST", "/api/vs/foreign/report", {"text": T3}, KL)
rq = api("POST", "/api/vs/request/create", {"number": P + "8", "object": "Т" + S, "recipient": "X", "keeper": "Каримов", "handed": True, "items": [{"material": "Труба Т" + S, "qty_ordered": "20", "unit": "м"}]}, KL)
time.sleep(1)
F8 = get("foreign_issues", f"number='{P}8'")
ok("Ukrštanje ＋ форма заявки: заведена формой — строка записана сама", len(F8) == 1 and F8[0]["qty"] == 12.5 and F8[0]["source"] == "Ангар", (rq.get("_body"), F8))
rt = api("POST", "/api/vs/foreign/pending/retry", {}, KL)
ok("🔄 Проверить снова — без ошибок, наших ждущих 0", not rt.get("_err") and not mine(api("GET", "/api/vs/foreign/pending", None, KL))["rows"], rt)
# своя заявка не тронута
ownI = get("request_items", f"request='{get('requests', f'number={chr(39)}{NOWN}{chr(39)}')[0]['id']}'")
ok("Своя заявка не тронута", ownI[0]["qty_issued"] == 0, ownI)
# ✕ отмена записи из отчёта
fx = [x for x in FI if x["qty"] == 216][0]
u = api("POST", "/api/vs/foreign/undo", {"id": fx["id"]}, KL)
ok("Ukrštanje ✕: отмена записи из отчёта возвращает «выдано»", not u.get("_err") and get("request_items", f"id='{fx['item']}'")[0]["qty_issued"] == 0, u)
ok("Ukrštanje журнал действий: «📥 Вечерний отчёт: записано 4, ждут заявки 3»", any("Вечерний отчёт: записано 4" in x["summary"] for x in get("activity_log", "action='foreign_report'", "-created")))
ok("Ukrštanje 1.9.107: невозможно большое — ошибка строки, не запись", api("POST", "/api/vs/foreign/report/preview", {"text": f"{NA}\t1\tX\t99999999\tшт"}, KL).get("sum", {}).get("err") == 1)

if os.environ.get("NOUI") != "1":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
        pg.goto(B + "/"); pg.fill("#li", "r109kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
        pg.goto(B + "/#/foreign"); pg.wait_for_timeout(3000)
        ok("Экран: карточка «📥 Вечерний отчёт», дата = сегодня", pg.query_selector("#ercard") is not None and len(pg.input_value("#erd")) == 10)
        T4 = "\n".join([f"{NA}\t1\tРевизия\t7\tшт\tАнгар\t\t\t", f"{P}6\t1\tКран Т{S}\t4\tшт\tПЛ 8\t\t\t", f"{P}6\t2\tКран2 Т{S}\t—\tшт\t\t\t\t"])
        pg.fill("#ert", T4); pg.wait_for_timeout(1500); t = pg.inner_text("#erp")
        ok("Просмотр: 🟢 1, 🔴 ждут 1, «—» 1, «Заведите заявки: № …6»", "🟢" in t and "🔴" in t and (P + "6") in t and "Заведите" in t, t[:500])
        pg.click("#erok"); pg.wait_for_timeout(2500); t = pg.inner_text("#erres")
        ok("Разнесено: «записано 1 · ждут заявки 1», поле очищено", "записано 1" in t and "ждут заявки 1" in t and pg.input_value("#ert") == "", t[:400])
        t = pg.inner_text("#erw")
        ok("⏳ Ждут заявки на экране: № …6, кран, 4 шт, ПЛ 8", (P + "6") in t and "ПЛ 8" in t, t[:400])
        with pg.expect_download() as d: pg.click("#fgx")
        ss = zipfile.ZipFile(d.value.path()); xs = "".join(ss.read(n).decode() for n in ss.namelist() if n.endswith(".xml"))
        ok("Ukrštanje Excel: колонка «Откуда» и значения (Ангар, Никита)", "Откуда" in xs and "Никита" in xs and "Ангар" in xs)
        tl = pg.inner_text("#fgl"); ok("Журнал на экране: колонка «Откуда»", "откуда" in tl.lower() and "Никита" in tl, tl[:300])
        ok("Bez JS grešaka", not errs, errs)
        br.close()
print(f"\nИТОГ 1.9.109: {sum(1 for _, c in RES if c)} из {len(RES)}")
