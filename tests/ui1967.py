#!/usr/bin/env python3
# VELESSTROY 1.9.67 — «Склад Велесстрой Монтаж»: заявка на проектный материал из свободного текста.
# «gipsokarton beli 150 m2 / профиль ПП 60х27 300 шт, раздел В2-АР1» → свободные позиции оперативки (PID, № УПД,
# статус поставлено / законтрактовано / отгружено, раздел, свободно = оперативка − заявлено) → выбираю сколько → обычная заявка «на почте» + форма
import json, os, time, threading, urllib.request, urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
P = "Г67" + S  # PID-префикс этого прогона
GKL = "Лист гипсокартонный ГКЛ 12,5х1200х2500 Кнауф"
def oper(pid, name, code, qty, stage, torg, unit="м2", sup="ООО Кнауф Юг"):
    return api("POST", "/api/collections/oper_rows/records", {"pid": pid, "name_1c": name, "name_proj": name, "code": code, "unit": unit, "qty": qty, "stage": stage, "torg": torg, "torg_date": "2026-11-01", "supplier": sup, "source": "t",
        "search_lc": (pid + " " + name + " " + code + " " + sup + " " + stage).lower().replace("ё", "е")}, SU)
for x in get("oper_rows", "pid~'Г67'"): api("DELETE", f"/api/collections/oper_rows/records/{x['id']}", None, SU)   # прошлые прогоны
oper(P + "-1", GKL, "ВС.24.П0-Э1.4-РД-В2-АР1", 120, "Поставлено", "УПД 555 от 01.11.2026; УПД 556 от 03.11.2026")
oper(P + "-2", GKL, "ВС.24.П0-Э1.4-РД-B2-AP1", 100, "Законтрактовано", "УПД 777")          # латиница в шифре
oper(P + "-3", GKL, "ВС.24.П0-Э1.4-РД-В1-АР1", 300, "Поставлено", "УПД 888")              # другой раздел
oper(P + "-4", GKL, "ВС.24.П0-Э1.4-РД-В2-АР1", 50, "Отгружено", "УПД 999")
oper(P + "-5", GKL, "ВС.24.П0-Э1.4-РД-В2-АР1", 200, "Поставлено", "")                     # нет УПД
oper(P + "-6", GKL, "ВС.24.П0-Э1.4-РД-В2-АР1", 200, "В производстве", "УПД 111")          # статус не тот
oper(P + "-7", GKL, "ВС.24.П0-Э1.4-РД-В2-АР1", 40, "Поставлено", "УПД 222")               # уже всё заявлено
oper(P + "-8", "Профиль потолочный ПП 60х27 3м Кнауф", "ВС.24.П0-Э1.4-РД-В2-АР1", 500, "Поставлено", "УПД 333", "шт")
api("POST", "/api/vs/request/create", {"number": "Ч67-" + S, "object": "ОП Марина", "recipient": "Иванов", "handed": True, "items": [{"material": GKL, "qty_ordered": "20", "unit": "м2", "rd": P + "-1"}, {"material": GKL, "qty_ordered": "40", "unit": "м2", "rd": P + "-7"}]}, T["admin"])
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Владица " + S}, T["admin"]); lv = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "view", "name": "Смотрит " + S}, T["admin"])
TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]; TV = api("POST", "/api/vs/pub/skk/" + lv["token"], {})["token"]
TXT = "gipsokarton beli 150 m2\nпрофиль ПП 60х27 300 шт\npo razdelu В2-АР1"
F = api("POST", "/api/vs/mz/zay/find", {"text": TXT}, TM)
L0 = (F.get("lines") or [{}])[0]; C0 = {c["pid"]: c for c in L0.get("cands", [])}
ok("Монтаж: «gipsokarton beli 150 m2 … po razdelu В2-АР1» → раздел понят, 2 строки, 150 м2", F.get("razdel") == "В2-АР1" and len(F.get("lines", [])) == 2 and L0.get("qty") == 150 and L0.get("unit") == "м2", F)
ok("Свободные позиции: поставлено (100 из 120 — 20 уже заявлено), законтрактовано (шифр латиницей), отгружено", set(c for c in C0 if not C0[c].get("no_upd")) == {P + "-1", P + "-2", P + "-4"} and C0[P + "-1"]["free"] == 100 and C0[P + "-1"]["used"] == 20 and C0[P + "-2"]["free"] == 100 and C0[P + "-4"]["free"] == 50, list(C0))
ok("Не попали: другой раздел (В1), статус «В производстве», всё заявлено; без № УПД — показан «нет УПД», выбрать нельзя (1.9.73)", not any(k in C0 for k in (P + "-3", P + "-6", P + "-7")) and C0.get(P + "-5", {}).get("no_upd") is True, C0.get(P + "-5"))
ok("Свободно всего 250 м2 ≥ 150 — хватает; у позиции два УПД на выбор", L0.get("free_total") == 250 and L0.get("enough") is True and C0[P + "-1"]["docs"] == ["555 от 01.11.2026", "556 от 03.11.2026"], (L0.get("free_total"), C0[P + "-1"].get("docs")))
L1 = F["lines"][1]
ok("Профиль ПП 60х27: 300 шт, одна позиция (свободно 500)", L1["qty"] == 300 and [c["pid"] for c in L1["cands"]] == [P + "-8"] and L1["cands"][0]["free"] == 500 and L1["cands"][0]["docs"] == ["333 от 01.11.2026"], L1)
ok("Просмотр по ссылке и обычный координатор — нельзя", api("POST", "/api/vs/mz/zay/find", {"text": TXT}, TV).get("_err") == 403 and api("POST", "/api/vs/mz/zay/find", {"text": TXT}, T["coord1"]).get("_err") == 403)
ok("Через ссылку Монтажа сами заявки склада не видны (изоляция осталась)", api("GET", "/api/collections/requests/records", None, TM).get("_err") == 403)
over = api("POST", "/api/vs/mz/zay/create", {"number": "ВМ67-" + S, "items": [{"pid": P + "-4", "qty": 60}]}, TM)
ok("Больше свободного (60 из 50) — сервер не даёт", over.get("_err") == 400 and "свободно 50" in over.get("_body", ""), over)
# помощник подключён: слова без количества → Yandex переписывает строками «наименование - количество единица» и раздел
class Y(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
        b = json.dumps({"choices": [{"message": {"role": "assistant", "content": "гипсокартон - 30 м2\nраздел: В2-АР1" if "gips" in body["messages"][-1]["content"] else "?"}}]}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = HTTPServer(("127.0.0.1", 8092), Y); threading.Thread(target=srv.serve_forever, daemon=True).start()
api("POST", "/api/vs/ai/config", {"folder": "b1gmz" + S + "abcde", "key": "AQVNmzKey_" + S + "_abcdefghijklmnopqrstu", "base": "http://127.0.0.1:8092/v1"}, T["admin"])
FA = api("POST", "/api/vs/mz/zay/find", {"text": "treba nam gips karton za drugu zgradu, malo"}, TM)
ok("Помощник подключён: «treba nam gips karton…» без количества → Yandex переписал → 30 м2, раздел В2-АР1, позиции найдены", FA.get("ai") == "yandex" and FA.get("razdel") == "В2-АР1" and FA["lines"][0]["qty"] == 30 and len(FA["lines"][0]["cands"]) >= 1, FA)
api("POST", "/api/vs/ai/config", {"off": True}, T["admin"]); srv.shutdown()
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 390, "height": 900}); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/?k=" + lk["token"] + "#/mzzay"); pg.wait_for_timeout(3000)
    ok("Меню Монтажа: «Заявки»; страница «Заявка на проектный материал»", "ЗАЯВКИ" in [x.strip() for x in pg.locator("nav.top a").all_inner_texts()] and "Заявка на проектный материал" in pg.inner_text("#main"))
    pg.fill("#mzzt", "gipsokarton beli 150 m2\nпрофиль ПП 60х27 300 шт"); pg.fill("#mzzr", "В2-АР1"); pg.click("#mzzf"); pg.wait_for_timeout(2500)
    ok("Найдено: по гипсокартону 3 позиции, по профилю 1", pg.locator('[data-zl="0"] [data-zq]').count() == 3 and pg.locator('[data-zl="1"] [data-zq]').count() == 1, pg.inner_text("#mzzres")[:400])
    pg.fill(f'[data-zq="0:{P}-1"]', "100"); pg.click(f'[data-zall="0:{P}-4"]'); pg.wait_for_timeout(200)
    ok("«все» у отгруженной — 50 (сколько не хватает до 150, не больше свободного); набрано 150 ✓", pg.input_value(f'[data-zq="0:{P}-4"]') == "50" and "Набрано: 150 из 150 м2 ✓" in pg.inner_text('[data-zsum="0"]'), pg.inner_text('[data-zsum="0"]'))
    pg.fill(f'[data-zq="1:{P}-8"]', "300"); pg.select_option(f'[data-zd="0:{P}-1"]', "556 от 03.11.2026")
    pg.fill("#zno", "ВМ67-" + S); pg.fill("#zmol", "Начальник склада Владица " + S); pg.fill("#zcn", "12/ВМ"); pg.click("#zok"); pg.wait_for_timeout(800)
    ok("«Проверить» → окно: 3 позиции, № заявки, МОЛ", "ВМ67-" + S in pg.inner_text("#modal") and pg.inner_text("#modal").count("PID") == 3)
    pg.click("#zgo"); pg.wait_for_timeout(3000)
    ok("Создано → открылась печатная форма «Заявка на выдачу ТМЦ» с позициями; колонки ОМТС (поставщик, УПД) пустые — их вписывает ОМТС (1.9.72)", pg.locator("#prt").count() == 1 and "Заявка на выдачу ТМЦ" in pg.inner_text("#prt") and f"{P}-8" in pg.inner_text("#prt") and "556" not in pg.inner_text("#prt"), pg.inner_text("#prt")[:400] if pg.locator("#prt").count() else "")
    pg.click("#pfX"); pg.wait_for_timeout(1500)
    ok("«Мои заявки»: № ВМ67 — 📬 на почте", "ВМ67-" + S in pg.inner_text("#mzzl") and "на почте" in pg.inner_text("#mzzl"), pg.inner_text("#mzzl")[:300])
    br.close()
R = get("requests", f"number='ВМ67-{S}'")
its = get("request_items", f"request='{R[0]['id']}'") if R else []
IT = {x["rd"]: x for x in its}
ok("У склада Велесстрой: заявка ВМ67 «на почте» (не передана), проектная, МОЛ и договор из шапки", len(R) == 1 and not R[0].get("handed_at") and R[0]["tmc_kind"] == "проектные" and R[0]["recipient"] == "Начальник склада Владица " + S and R[0]["contract_no"] == "12/ВМ" and "Велесстрой Монтаж" in R[0]["note"], R[:1])
ok("Позиции: PID, шифр, поставщик, выбранный УПД, количество", len(its) == 3 and IT.get(P + "-1", {}).get("qty_ordered") == 100 and IT[P + "-1"]["supply_doc"] == "556 от 03.11.2026" and IT[P + "-1"]["objcode"] == "ВС.24.П0-Э1.4-РД-В2-АР1" and IT[P + "-4"]["qty_ordered"] == 50 and IT[P + "-8"]["unit"] == "шт" and IT[P + "-1"]["supplier"] == "ООО Кнауф Юг", its[:2])
F2 = api("POST", "/api/vs/mz/zay/find", {"text": "гипсокартон 10 м2", "razdel": "В2-АР1"}, TM)
c2 = {c["pid"]: c["free"] for c in F2["lines"][0]["cands"] if not c.get("no_upd")}   # 1.9.73: позиции без УПД видны («нет УПД»), но заявить нельзя
ok("Перекрёстно: после заявки свободно меньше — PID-1 0 (пропал), отгруженная 0 (пропала), законтрактованная 100", c2 == {P + "-2": 100}, c2)
lg = get("activity_log", f"action='request_create' && entity_id='{R[0]['id']}'") if R else []
ok("«История» склада: «Новая заявка … от «Склад Велесстрой Монтаж» — на почте»", lg and "Склад Велесстрой Монтаж" in lg[0]["summary"], lg[:1])
PU = api("GET", "/api/vs/pult", None, T["admin"])
ok("Перекрёстно: на пульте склада «Заявки на почте» есть ВМ67", any(x.get("no") == "ВМ67-" + S for x in PU.get("mail", {}).get("items", [])), [x.get("no") for x in PU.get("mail", {}).get("items", [])][:10])
ok("Повторный № — нельзя", api("POST", "/api/vs/mz/zay/create", {"number": "ВМ67-" + S, "items": [{"pid": P + "-2", "qty": 1}]}, TM).get("_err") == 400)
ok("Без JS-ошибок", not errs, errs)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
