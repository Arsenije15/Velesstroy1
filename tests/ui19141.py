#!/usr/bin/env python3
# VELESSTROY 1.9.141 — «⚡ Быстрый ввод» u postojeću zajavku (PID / artikl / 1С, slučaj 7234), «уже записано», «↩ Отменить весь ввод», 🔔 bez tuđih zajavki, «🔁 Перезапустить сервер».
import json, os, io, re, shutil, subprocess, tempfile, time, urllib.request, urllib.error, urllib.parse, zipfile
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); R = os.environ.get("R", "/home/claude/vs_snap"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:900]), flush=True)
def api(m, p, b=None, tok=None, base=None):
    r = urllib.request.Request((base or B) + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=180).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(c, f, s=""): return api("GET", f"/api/collections/{c}/records?perPage=500&filter={q(f)}&sort={s}", None, SU).get("items", [])
def user(un, role, base=None, su=None):
    api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, su or SU, base)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"}, None, base)["token"]
AD = user("a141" + S, "admin"); KL = user("k141" + S, "storekeeper"); K2 = user("z141" + S, "storekeeper")
H = "№ заявки\tPID\tМатериал\tКол-во\tЕд.\tКому\tНаименование в 1С\tКто выдал"
def txt(L): return "\n".join([H] + ["\t".join(str(x) for x in (r + [""] * 8)[:8]) for r in L])
def put(L, tok=KL, **k): return api("POST", "/api/vs/foreign/quick", {"text": txt(L), **k}, tok)
def prev(L, tok=KL, **k): return api("POST", "/api/vs/foreign/quick/preview", {"text": txt(L), **k}, tok)
def items(no): r = get("requests", f'number="{no}"')[0]; return sorted(get("request_items", f'request="{r["id"]}"'), key=lambda x: x["sort"])

# 1) slučaj 7234: zavedena BEZ PID-a, sa nazivima postavšika
N = "7234-" + S
SUP = [("500169, Узел терморегулирования КЭВ-УТМ- 4Н", 1, "шт"), ("233002, Тепловентилятор КЭВ-30Т3W3", 1, "шт"), ("Радиатор биметаллический SPL HEAT BM 350/90, 4 секции", 1, "компл"),
  ("065B2391R1 Универсальный регулирующий клапан Ридан VFG2R DN32, Kvs 16, PN25, Тmax 150 °С, фланцевый, материал корпуса - чугун", 1, "шт"), ("003G1391R Комплект импульсной трубки AF-R для гидравлических регуляторов", 2, "шт"),
  ("003G1014R Регулирующий блок перепада давления Ридан AFP-R PN25 с диапазоном настройки 1.0-6.0 бар, 80 см2, корпус диафрагмы углеродистая сталь", 1, "шт"), ("Питерфлоу РС Ду 20-12 кл. А расходомер эл- маг. F1=0 F2=1 (станд.настройки) сэндвич н/ж", 1, "шт"),
  ("Манометр ТМ 510Р.00 0,4МПа. М20х1,5. кл.т. 1,5", 2, "шт"), ("Термометр БТ-51.220 (0-120), d=100мм, L=64мм, G1/2, кл.т. 1,5 осевой", 2, "шт"), ("Airvent-R Воздухоотводчик PN10 DN15 Т от 0…+110С; материал корпуса латунь CW617N, 065B8323R", 13, "шт"),
  ("TR 9001 Ultra Термостатический элемент с присоединением М30х1,5, 013G9001R", 10, "шт"), ("TR-N Клапан терморегулирующий Ду15 Угловой, 013G7013R", 20, "шт"), ("BVR-R Кран шаровой РИДАН ГОСТ Р 59553 PN40 DN15 с внутренней резьбой; Т от -20С ...+120С; материал корпуса латунь, 065B8307RG", 24, "шт"),
  ("Комплект коллекторов FHF-2R set с кронштейнами и торцевыми секциями с автоматическими воздухоотводчиками, 2 контура, 088U0702R", 1, "компл"), ("LV Ду 15 Клапан запорный прямой никелированный, 003L0144R", 9, "шт")]
put([[N, "", m, k, u, "Монтаж"] for m, k, u in SUP], only=True)
IN = [("61-03984", "Смесительный узел с насосом (к ВОА)", 1, "шт", "Узел смесительный Тепломаш УТ-КЭВ-4Н (500169)", 1), ("61-03982", "Тепловентилятор", 1, "шт", "Агрегат воздушного отопления жидкостный Тепломаш КЭВ-30Т3W3 (233002)", 2),
  ("61-03970", "Радиатор биметаллический, с боковым подключением, высотой 350 мм, 4 секции", 1, "компл", "Радиатор секционный биметаллический N 0,356 кВт SPL BMHeat 350.90/4", 3),
  ("61-06118", "Регулятор перепада давления, диапазон настройки 1,0-6,0, DN32, Kvs=16,0 м3/ч, PN16", 1, "шт", "Клапан регулирующий чугунный фланцевый ручного управления DN32-PN25-A-УХЛ4-Kv1,6 двухходовой Ридан VFG-2R (065B2391R1)", 4),
  ("61-06119", "Импульсная трубка для регулятора перепада давления VFG-2R с регулирующим блоком AFP-R", 2, "шт", "Трубка импульсная прямая петлевая медь L 1 500 мм Danfoss (003G1391/003G1391R)", 5),
  ("61-06120", "Регулирующий блок AFP-R 1,0-6,0 бар", 1, "шт", "Блок регулирующий Danfoss AFP/AFP-R (003G1014/003G1014R)", 6), ("61-04865", "Расходомер электромагнитный", 1, "шт", "Расходомер электромагнитный Термотроник Питерфлоу РС Ду 20-12 кл.A F1=0 F2=1", 7),
  ("61-04869", "Манометр", 2, "шт", "Манометр ТМ-510Р.00 D 100 мм P 0-0,4 МПа М20х1,5 КТ 1,5", 8), ("61-04870", "Термометр", 2, "шт", "Термометр БТ-51.220 D 100 мм T от 0°C до +120°C G1/2 КТ 1,5", 9),
  ("61-03994", "Воздухоотводчик автоматический", 13, "шт", "Воздухоотводчик латунный муфтовый автоматический DN15-PN10", 10), ("61-03976", "Головка термостатическая жидкостная", 10, "шт", "Термостатический элемент воздушный автоматический Ридан TR 9001 Ultra (013G9001R)", 11),
  ("61-03998", "Кран шаровый Ду 15", 24, "шт", "Кран запорный шаровой угловой латунный муфтовый DN15-PN10-A-У4 со штуцером", 13), ("61-04872", "Коллектор на 2 выхода", 1, "компл", "Коллектор распределительный отопления латунный 2-контурный Ридан FHF-2R 088U0702R", 14),
  ("61-06117", "Клапан запорный прямой, радиаторный, DN15, PN10", 9, "шт", "Клапан запорный латунный муфтовый DN15-PN10-A-У4 с накидной гайкой", 15)]
ROW = [[N, p, m, k, u, "Монтаж", c, "Тякин В.С."] for p, m, k, u, c, _ in IN]
v = prev(ROW); got = {o["pid"]: o.get("pos") for o in v["rows"]}
ok("7234 bez PID-a: svih 14 redova na svoju poziciju (4, 5, 10 ranije pogrešno)", got == {x[0]: x[5] for x in IN}, {k: (got.get(k), w) for k, w in {x[0]: x[5] for x in IN}.items() if got.get(k) != w})
ok("7234: nigde «больше заявки»", not any(o.get("over") for o in v["rows"]), [(o["pid"], o["over"]) for o in v["rows"] if o.get("over")])
w = put(ROW); it = items(N); ok("7234: izdato = traženo na svih 14, poz. 12 ostaje 0; PID upisan na pravu poziciju", [i["qty_issued"] for i in it] == [1, 1, 1, 1, 2, 1, 1, 2, 2, 13, 10, 0, 24, 1, 9] and it[3]["rd"] == "61-06118" and it[13]["rd"] == "61-04872", [(i["qty_issued"], i["rd"]) for i in it])

# 2) ponovno lepljenje → «уже записано», bez blokade
v = prev(ROW); ok("Isti tekst drugi put: svih 14 «уже записано»", v["dup"] == 14 and v["rows"][0]["dup"]["keeper"] == "Тякин В.С.", v["dup"])
v = prev(ROW, pick={str(o["line"]): "skip" for o in v["rows"]}); ok("«Не записывать» → 0 za upis", v["ok"] == 0 and v["dup"] == 0, (v["ok"], v["dup"]))

# 3) PID je jači od naziva; tuđi PID se ne dira; ručni izbor
N2 = "7300-" + S; put([[N2, "66-001", "Кран шаровой DN15", 10, "шт", "А"], [N2, "66-002", "Кран шаровой DN15 ", 4, "шт", "А"], [N2, "66-003", "Заглушка", 5, "шт", "А"]], only=True)
ids = [i["id"] for i in items(N2)]
if len(ids) == 2: ids = ids   # isti naziv se spaja pri zavođenju
N3 = "7301-" + S; put([[N3, "66-001", "Кран шаровой DN15", 10, "шт", "А"], [N3, "66-002", "Кран шаровой DN20", 4, "шт", "А"], [N3, "66-003", "Заглушка", 5, "шт", "А"]], only=True); I3 = items(N3)
v = prev([[N3, "66-002", "Кран шаровой DN15", 3, "шт"]]); ok("PID jači od naziva (66-002 → poz. 2)", v["rows"][0]["pos"] == 2, v["rows"])
v = prev([[N3, "66-999", "Заглушка", 2, "шт"]]); ok("Drugi PID, isti naziv → nova pozicija, ne tuđa", v["rows"][0].get("newItem") == 1, v["rows"])
v = prev([[N3, "", "Заглушка", 2, "шт"]], pick={"2": I3[0]["id"]}); ok("Ručni izbor pozicije važi", v["rows"][0]["pos"] == 1, v["rows"])
put([[N3, "", "Заглушка", 2, "шт"]], pick={"2": "new"}); ok("«＋ новая позиция» → četvrta pozicija", len(items(N3)) == 4, len(items(N3)))
v = prev([[N3, "", "Труба", 1, "м"], [N3, "66-001", "Кран шаровой DN15", 2, "шт"], [N3, "66-001", "Кран шаровой DN15", 3, "шт"]]); ok("Dva ista reda → ista pozicija, sabira (2+3=5)", [o.get("after") for o in v["rows"]][1:] == [2, 5] and v["rows"][0].get("newItem"), v["rows"])

# 4) ↩ отменить весь ввод
N4, N5 = "7400-" + S, "7401-" + S; put([[N4, "1-001", "Труба 57х3,5", 100, "м", "А"]], only=True); put([[N4, "1-001", "Труба 57х3,5", 10, "м"]])
w = put([[N4, "1-001", "Труба 57х3,5", 30, "м"], [N4, "1-009", "Отвод 90-57х4", 6, "шт"], [N5, "1-010", "Фланец", 2, "шт", "Б"], [N5, "1-011", "Гайка М16", 20, "шт", "Б"]])
L = api("GET", "/api/vs/foreign/batches", None, KL)["batches"]; ok("Spisak unosa: poslednji prvi, 4 reda, 2 zajavke", L[0]["batch"] == w["batch"] and L[0]["n"] == 4 and sorted(L[0]["reqs"]) == sorted([N4, N5]), L[0])
ok("Tuđi unos kladovщik ne vidi i ne može da poništi (403)", not any(b["batch"] == w["batch"] for b in api("GET", "/api/vs/foreign/batches", None, K2)["batches"]) and api("POST", "/api/vs/foreign/undobatch", {"batch": w["batch"]}, K2).get("_err") == 403)
u = api("POST", "/api/vs/foreign/undobatch", {"batch": w["batch"]}, KL); it = items(N4)
ok("Poništeno: 4 reda; stara zajavka ostaje sa 10 м, nova pozicija i nova zajavka uklonjene", u.get("undone") == 4 and u["reqs"] == 1 and len(it) == 1 and it[0]["qty_issued"] == 10 and not get("requests", f'number="{N5}"'), (u, [(i["material"], i["qty_issued"]) for i in it]))
ok("Drugi put → jasna poruka", api("POST", "/api/vs/foreign/undobatch", {"batch": w["batch"]}, KL).get("_err") == 404)
w = put([[N5, "1-010", "Фланец", 2, "шт", "Б"]]); rid = w["requests"][0]["id"]; api("PATCH", f"/api/collections/requests/records/{rid}", {"status": "closed"}, SU)
u = api("POST", "/api/vs/foreign/undobatch", {"batch": w["batch"]}, KL); ok("Zatvorena zajavka se ne dira i piše se koja", u["closed"] == [N5] and u["undone"] == 0 and items(N5)[0]["qty_issued"] == 2, u)

# 5) 🔔 tuđe zajavke ne opterećuju server; svoje i dalje rade (ukrštanje sa aktima)
U5 = user("p141" + S, "storekeeper"); uid = get("users", f'username="p141{S}"')[0]["id"]
api("POST", "/api/vs/foreign/quick", {"text": txt([[f"8{i:03d}-{S}", f"9-{j}", f"Материал пробный {i} {j} DN{j}", 5, "шт", "В", "", "Х"] for i in range(60) for j in range(5)])}, U5)
mine = api("POST", "/api/vs/request/create", {"number": "M141-" + S, "items": [{"material": "Сетка кладочная оцинкованная 50х50х3", "unit": "м2", "qty_ordered": 10}]}, U5)
for i in range(150): api("POST", "/api/collections/acts/records", {"row_key": f"T{S}-{i}", "act_no": f"T{S}-{i}", "material": f"Материал пробный {i % 60} {i % 5} DN{i % 5}", "supplier": "П", "open": True, "reason": "х", "act_date": "2026-12-29"}, SU)
api("POST", "/api/collections/acts/records", {"row_key": f"T{S}-x", "act_no": f"T{S}-x", "material": "Сетка кладочная оцинкованная 50х50х3", "supplier": "П", "open": True, "reason": "ржавая", "act_date": "2026-12-29"}, SU)
t0 = time.time(); a = api("GET", "/api/vs/request/actalerts", None, U5); dt = time.time() - t0
ok("🔔 akti: samo svoja zajavka (1), 60 tuđih se ne računa, < 1 s", "_err" not in mine and [x["act_no"] for x in a.get("alerts", [])] == [f"T{S}-x"] and dt < 1, (mine.get("_body"), [x["number"] for x in a.get("alerts", [])][:5], dt))
t0 = time.time(); a = api("GET", "/api/vs/request/flagalerts", None, U5); ok("🔔 flažići: odgovara, < 1 s", "_err" not in a and time.time() - t0 < 1, a)

# 6) 🔁 restart: pravi proces na posebnom portu, «služba» = petlja koja ga ponovo diže
ok("Restart: samo admin (403 za kladovщika)", api("POST", "/api/vs/admin/restart", {}, KL).get("_err") == 403 and api("GET", "/api/vs/admin/restart", None, KL).get("_err") == 403)
r = api("POST", "/api/vs/admin/restart", {}, AD); ok("Program nije služba → ne gasi se, nego kaže zašto", r.get("_err") == 400 and "Termius" in r["_body"] and api("GET", "/api/health").get("code") == 200, r)
T = tempfile.mkdtemp(); PB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pocketbase"); PB = PB if os.path.exists(PB) else "/home/claude/pbtest/pocketbase"; C = "http://127.0.0.1:8097"
arg = ["--dir", T + "/pb", "--hooksDir", R + "/pb_hooks", "--migrationsDir", R + "/pb_migrations"]
subprocess.run([PB, "migrate", "up"] + arg, capture_output=True); subprocess.run([PB, "superuser", "upsert", "root@t.local", "Passw0rd1234", "--dir", T + "/pb"], capture_output=True)
loop = subprocess.Popen(["bash", "-c", 'while [ ! -e "$0/stop" ]; do "$@" >/dev/null 2>&1; sleep 1; done', T, PB, "serve", "--http", "127.0.0.1:8097", "--publicDir", R + "/pb_public"] + arg, env={**os.environ, "VS_RESTART_TEST": "1"}, start_new_session=True)
def up(n=40):
    for _ in range(n):
        try:
            if api("GET", "/api/health", base=C).get("code") == 200: return True
        except Exception: pass
        time.sleep(0.5)
    return False
up(); SU2 = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"}, None, C)["token"]; AD2 = user("r141", "admin", C, SU2)
from playwright.sync_api import sync_playwright
def login(pg, base, un):
    pg.goto(base + "/"); pg.wait_for_selector("#li"); pg.fill("#li", un); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
with sync_playwright() as p:
    br = p.chromium.launch(); errs = []
    pg = br.new_context(viewport={"width": 1150, "height": 900}).new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    login(pg, C, "r141"); b0 = api("GET", "/api/vs/admin/restart", None, AD2, C)["boot"]
    pg.goto(C + "/#/tools"); pg.wait_for_selector("#tlSpd"); pg.click("#tlSpd"); pg.wait_for_selector("#sprst"); pg.screenshot(path="/tmp/i141_speed.png"); pg.click("#sprst")
    pg.wait_for_function("document.querySelector('#rsst')&&document.querySelector('#rsst').innerText.includes('Готово')", timeout=90000); pg.screenshot(path="/tmp/i141_done.png")
    b1 = api("GET", "/api/vs/admin/restart", None, AD2, C)["boot"]; ok("🔁 iz «⏱ Скорость»: proces je novi, prijava i podaci ostali, piše «Готово»", b1 and b1 != b0, (b0, b1))
    ok("U dnevniku akcija: «Перезапуск сервера»", any("Перезапуск сервера" in x.get("summary", "") for x in api("GET", "/api/collections/activity_log/records?perPage=50&sort=-created", None, SU2, C).get("items", [])))
    pg.goto(C + "/#/users"); pg.wait_for_selector("#urst"); ok("Dugme i u «Пользователи»", pg.is_visible("#urst")); pg.screenshot(path="/tmp/i141_users.png")
    # ekran brzog unosa
    pg = br.new_context(viewport={"width": 1150, "height": 1000}).new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept()); login(pg, B, "k141" + S)
    pg.goto(B + "/#/foreign"); pg.wait_for_selector("#fqt"); pg.uncheck("#fqonly"); pg.fill("#fqt", txt(ROW[:6])); pg.wait_for_selector("#fqdup"); pg.locator("#fqdup").scroll_into_view_if_needed(); pg.wait_for_timeout(300)
    ok("Ekran: crvena poruka «Уже записано раньше: строк 6» i izbor pozicije u redu", "строк 6" in pg.inner_text("#fqdup") and pg.locator("[data-fqp]").count() == 6); pg.screenshot(path="/tmp/i141_dup.png")
    pg.click("#fqdz"); pg.wait_for_function("document.querySelector('#fqp').innerText.includes('0 строк к записи')"); ok("«Не записывать эти строки» → 0 строк к записи", not pg.is_visible("#fqdup"))
    s = [i["qty_issued"] for i in items(N)]; pg.select_option('[data-fqp="2"]', label=next(o for o in pg.locator('[data-fqp="2"] option').all_inner_texts() if o.startswith("12."))); pg.wait_for_function("document.querySelector('#fqp').innerText.includes('1 строк к записи')")
    pg.click("#fqok"); pg.wait_for_function("document.querySelector('#fqt').value===''"); e = [i["qty_issued"] for i in items(N)]; ok("Ručno izabrana poz. 12: upisan samo taj red", e[11] == s[11] + 1 and e[:11] == s[:11] and e[12:] == s[12:], (s, e))
    pg.click("#fgub"); pg.wait_for_selector("[data-ub]"); pg.screenshot(path="/tmp/i141_undo.png"); pg.locator("[data-ub]").first.click(); pg.wait_for_selector("[data-ub]", state="detached"); pg.wait_for_timeout(600)
    ok("«↩ Отменить весь ввод» na ekranu vraća stanje", [i["qty_issued"] for i in items(N)] == s)
    with pg.expect_download() as d: pg.click("#fgall")
    d.value.save_as("/tmp/v141.xlsx"); X = "".join(zipfile.ZipFile("/tmp/v141.xlsx").read(n).decode("utf8", "ignore") for n in zipfile.ZipFile("/tmp/v141.xlsx").namelist() if n.endswith(".xml"))
    ok("Ukrštanje: «⬇ Все заявки» (Excel) ima 7234 sa PID-ovima", N in X and "61-06118" in X)
    pg.fill("#fqt", txt(ROW[:3])); pg.wait_for_selector("#fqdup"); pg.set_viewport_size({"width": 400, "height": 850}); pg.wait_for_timeout(400); ok("Telefon: ništa ne viri u stranu", pg.evaluate("document.documentElement.scrollWidth") <= 402, pg.evaluate("document.documentElement.scrollWidth"))
    ok("Bez JS grešaka", not errs, errs[:4]); br.close()
open(T + "/stop", "w").close(); subprocess.run(["pkill", "-f", "127.0.0.1:8097"]); time.sleep(1); shutil.rmtree(T, ignore_errors=True)
print("\nИТОГ 1.9.141: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
