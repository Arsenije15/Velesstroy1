#!/usr/bin/env python3
# VELESSTROY 1.9.105 — «📄 Из PDF» в быстром вводе чужих: склеенный PDF с несколькими заявками (3 разные формы) → строки;
# сканы — списком страниц; копии и «два числа в количестве» — предупреждения. Фикстуры: zmix43.pdf, zmix31.pdf, zmix28.pdf (FIXTURES.txt).
import json, os, io, time, urllib.request, urllib.error, urllib.parse, uuid
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
FX = os.environ.get("FX", "/home/claude/pbtest")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
def upload(tok, uid, path, name=None, ctype="application/pdf"):
    bd = uuid.uuid4().hex; data = open(path, "rb").read() if os.path.exists(path) else path
    body = (f"--{bd}\r\nContent-Disposition: form-data; name=\"uploaded_by\"\r\n\r\n{uid}\r\n--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name or os.path.basename(path)}\"\r\nContent-Type: {ctype}\r\n\r\n").encode() + data + f"\r\n--{bd}--\r\n".encode()
    r = urllib.request.Request(B + "/api/collections/request_ocr/records", data=body, method="POST", headers={"Authorization": tok, "Content-Type": "multipart/form-data; boundary=" + bd})
    return json.loads(urllib.request.urlopen(r, timeout=120).read())
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("r105kl", "storekeeper"); KID = get("users", 'username = "r105kl"')[0]["id"]
def pdf(f):
    up = upload(KL, KID, os.path.join(FX, f)); return api("POST", "/api/vs/foreign/quick/pdf", {"upload": up["id"]}, KL)
a = pdf("zmix43.pdf")
Z = {z["no"]: z for z in a.get("zayavki", [])}
ok("zmix43: 18 заявок, 7182 = 34 поз. (продолжение таблицы на след. страницах)", len(Z) == 18 and Z.get("7182", {}).get("rows") == 34, {k: v.get("rows") for k, v in Z.items()})
ok("zmix43: скан 7175 — в списке сканов (стр. 16)", any(s["page"] == 16 for s in a.get("scans", [])), a.get("scans"))
ok("zmix43: 7170 — предупреждение «копия 7168»", any("7168" in n for n in Z.get("7170", {}).get("notes", [])), Z.get("7170"))
ok("zmix43: «шт/кг 100/0,899» → 100 шт", "\t100\tшт\tУЭиЭТР — Козадеров А.Ю." in a.get("text", ""), a.get("text", "")[:300])
ok("zmix43: кому для Энергострой — мастер из строки «для»", "Энергострой — Пантелеев А.С." in a.get("text", ""))
b = pdf("zmix31.pdf"); Zb = {z["no"]: z for z in b.get("zayavki", [])}
ok("zmix31: 21 заявка по тексту (7215 — без позиций — уходит на проверку по скану, 1.9.106)", len(Zb) == 21 and "7215" not in Zb and any(g["no"] == "7215" for g in b.get("check", [])), list(Zb))
ok("zmix31: АХО-форма 7204 = 33 поз., кому «АХО — Климов С.В.»", Zb.get("7204", {}).get("rows") == 33 and "АХО — Климов С.В." in b.get("text", ""), Zb.get("7204"))
ok("zmix31: сканы стр. 19, 21–25", [s["page"] for s in b.get("scans", [])] == [19, 21, 22, 23, 24, 25], b.get("scans"))
c = pdf("zmix28.pdf"); Zc = {z["no"]: z for z in c.get("zayavki", [])}
ok("zmix28: 7262 — «два числа в количестве», взято 54", any("54 51,6" in n for n in Zc.get("7262", {}).get("notes", [])) and "Триокор РВС 9510 двухкомпонентная серая\t54\tл" in c.get("text", ""), Zc.get("7262"))
ok("zmix28: 7269 — «Перемещение с ВГ» не стало названием (Rockwool)", "Rockwool Фасад Баттс Оптима\t32,4\tм3" in c.get("text", ""))
exp = json.load(open(os.path.join(FX, "zmix_expected.json")))
E = {z["no"]: [(r[0], r[1].replace(" ", ""), r[2]) for r in z["rows"]] for z in exp}
got = {}
for t in (a, b, c):
    H = t.get("text", "").split("\n")[0].split("\t"); ix = {h: i for i, h in enumerate(H)}   # 1.9.128: колонки по шапке (добавились PID, поставщик, УПД…)
    for line in t.get("text", "").split("\n")[1:]:
        c = line.split("\t"); got.setdefault(c[0], []).append((c[ix["Материал"]], c[ix["Кол-во"]], c[ix["Ед."]]))
diff = [n for n in got if n in E and got[n] != E[n]]
ok("Все текстовые заявки совпадают с проверенными вручную (540 строк)", not diff and sum(len(v) for v in got.values()) == 540, (diff, sum(len(v) for v in got.values())))
pv = api("POST", "/api/vs/foreign/quick/preview", {"text": a["text"], "only": True}, KL)
ok("Ukrštanje: текст из PDF → быстрый ввод без ошибок (325 строк, 18 новых заявок)", pv.get("ok") == 325 and pv.get("bad") == 0 and pv.get("newReq") == 18, {k: pv.get(k) for k in ("ok", "bad", "newReq")})
png = io.BytesIO()
from PIL import Image
Image.new("RGB", (50, 50)).save(png, "PNG")
up = upload(KL, KID, png.getvalue(), "x.png", "image/png")
ok("Фото вместо PDF — понятный ответ", "Нужен PDF" in api("POST", "/api/vs/foreign/quick/pdf", {"upload": up["id"]}, KL).get("_body", ""))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "r105kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/foreign"); pg.wait_for_timeout(3000)
    pg.set_input_files("#fqpf", os.path.join(FX, "zmix28.pdf"))
    for _ in range(90):
        pg.wait_for_timeout(2000)
        if "Прочитано" in pg.inner_text("#fqpdf"): break
    t = pg.inner_text("#fqpdf")
    ok("Экран: «📄 Из PDF» → сводка, предупреждения, сканы", "Прочитано: заявок 20" in t and "54 51,6" in t and "Сканы — проверьте" in t, t[:400])
    ok("Текст встал в быстрый ввод и просмотр показан", pg.input_value("#fqt").startswith("№ заявки\tPID\tМатериал") and "7248" in pg.inner_text("#fqp"))   # 1.9.128: + колонка PID
    ok("Bez JS grešaka", not errs, errs)
    br.close()
print(f"\nИТОГ 1.9.105: {sum(1 for _, c in RES if c)} из {len(RES)}")
