#!/usr/bin/env python3
# VELESSTROY 1.9.106 — «📄 Из PDF»: сканы распознаются бесплатно на сервере и показываются НА ПРОВЕРКУ: у каждой строки картинка со скана,
# зачёркнутая строка без галочки, пустое количество подсвечено; в быстрый ввод — только проверенное. Фикстура: z7227scan.pdf (FIXTURES.txt).
import json, os, time, urllib.request, urllib.error, urllib.parse, uuid
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=900).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
def upload(tok, uid, path):
    bd = uuid.uuid4().hex; data = open(path, "rb").read()
    body = (f"--{bd}\r\nContent-Disposition: form-data; name=\"uploaded_by\"\r\n\r\n{uid}\r\n--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"z.pdf\"\r\nContent-Type: application/pdf\r\n\r\n").encode() + data + f"\r\n--{bd}--\r\n".encode()
    return json.loads(urllib.request.urlopen(urllib.request.Request(B + "/api/collections/request_ocr/records", data=body, method="POST", headers={"Authorization": tok, "Content-Type": "multipart/form-data; boundary=" + bd}), timeout=120).read())
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
if not get("users", 'username = "r106kl"'):
    api("POST", "/api/collections/users/records", {"username": "r106kl", "email": "r106kl@m.local", "name": "R106", "role": "storekeeper", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
KL = api("POST", "/api/collections/users/auth-with-password", {"identity": "r106kl", "password": "Passw0rd1234"})["token"]; KID = get("users", 'username = "r106kl"')[0]["id"]
PDF = os.path.join(FX, "z7227scan.pdf")
if not os.path.exists(PDF):
    print("SKIP: нет " + PDF); print("\nИТОГ 1.9.106: 0 из 0"); raise SystemExit
t0 = time.time(); j = api("POST", "/api/vs/foreign/quick/pdf", {"upload": upload(KL, KID, PDF)["id"]}, KL); sec = time.time() - t0
C = j.get("check", [])
ok("7227 (скан с текстом ОМТС): по тексту позиций нет — уходит на проверку", not j.get("zayavki") and len(C) == 1, {k: j.get(k) for k in ("zayavki", "scans")})
g = C[0] if C else {"rows": []}; R = g.get("rows", [])
ok("Проверка: № 7227, кому «Участок вспомогательных работ — Тучков Р.О.», стр. 1–5", g.get("no") == "7227" and g.get("who") == "Участок вспомогательных работ — Тучков Р.О." and g.get("pages") == [1, 2, 3, 4, 5], {k: g.get(k) for k in ("no", "who", "pages")})
ok("37 строк, у каждой картинка со скана", len(R) == 37 and all(r.get("crop") for r in R), len(R))
ok("Поз. 25 (зачёркнута красным) — признак «зачёркнуто»", len(R) >= 25 and R[24].get("struck") and sum(1 for r in R if r.get("struck")) == 1, [i + 1 for i, r in enumerate(R) if r.get("struck")])
ok("Пустые количества видны как пустые (не выдуманы)", any(r.get("qty") == "" for r in R))
ok(f"Время распознавания разумное ({int(sec)} с)", sec < 400, sec)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "r106kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
    pg.goto(B + "/#/foreign"); pg.wait_for_timeout(3000)
    pg.set_input_files("#fqpf", PDF)
    for _ in range(200):
        pg.wait_for_timeout(2000)
        if pg.query_selector("#ckok"): break
    ok("Экран: панель «🖼 Сканы — проверьте глазами» с картинками строк", pg.query_selector("#ckok") is not None and len(pg.query_selector_all("#fqchk img")) >= 37)
    rows = pg.query_selector_all("[data-ck]")
    ok("Зачёркнутая строка без галочки, остальные с галочкой (кроме мусора)", len(rows) == 37 and not rows[24].query_selector("[data-cku]").is_checked() and rows[0].query_selector("[data-cku]").is_checked())
    pg.click("#ckok"); pg.wait_for_timeout(500)
    ok("Пустое количество у отмеченной строки → подсказка, ничего не добавлено", "впишите материал и количество" in pg.inner_text("#ckerr") and "7227" not in pg.input_value("#fqt"), pg.inner_text("#ckerr"))
    for r in rows:   # проверка «глазами»: впишем пустые, поправим поз. 2 (на скане 7)
        qi = r.query_selector("[data-ckq]")
        if r.query_selector("[data-cku]").is_checked() and not qi.input_value().strip(): qi.fill("1")
    rows[1].query_selector("[data-ckq]").fill("7")
    pg.click("#ckok"); pg.wait_for_timeout(2500)
    t = pg.input_value("#fqt"); n = sum(1 for l in t.split("\n") if l.startswith("7227\t"))
    L7 = [l.split("\t") for l in t.split("\n") if l.startswith("7227\t")]; H = t.split("\n")[0].split("\t")   # 1.9.128: колонки по шапке
    qi, ki = (H.index("Кол-во"), H.index("Кому")) if "Кол-во" in H else (2, 4)
    ok("Проверенное добавлено в быстрый ввод (36 строк, без зачёркнутой), поз. 2 = 7", n == 36 and L7[1][qi] == "7", (n, L7[:2]))
    ok("Кому из шапки скана в каждой строке", all(r[ki] == "Участок вспомогательных работ — Тучков Р.О." for r in L7))
    pg.wait_for_timeout(1500)
    if not pg.is_checked("#fqonly"): pg.check("#fqonly")
    pg.click("#fqok"); pg.wait_for_timeout(4000)
    rq = get("requests", "number='7227'")
    its = get("request_items", f"request='{rq[0]['id']}'") if rq else []
    ok("Ukrštanje: «Завести» — заявка 7227 чужая, позиции заведены без выдачи", len(rq) == 1 and rq[0]["keeper"] and len(its) >= 30 and all(i["qty_issued"] == 0 for i in its), (rq, len(its)))
    ok("Ukrštanje: 🔎 по номеру 7227 показывает позиции", api("GET", "/api/vs/foreign/byno?no=7227", None, KL).get("request", {}).get("number") == "7227")
    ok("Bez JS grešaka", not errs, errs)
    br.close()
print(f"\nИТОГ 1.9.106: {sum(1 for _, c in RES if c)} из {len(RES)}")
