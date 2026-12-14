#!/usr/bin/env python3
# VELESSTROY 1.9.111 — 💬 «пропуск 7401 поз 1,2» → черновик пропуска; ✨ очистить фото / PDF из чата (копия рядом, поворот);
# «📤 Для Claude» за день; сканы: несколько заявок в одной пачке фото → каждая своей группой (до 20 стр.), ⟲ ⟳ у картинки страницы.
# Ukrštanje: пропуск (passes, «Открыть»), очередь распознавания (ocr_clean.py через обёртку), ⚡ «Из PDF», журнал действий, Excel чата.
import json, os, time, zipfile, uuid, io, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]; FX = os.environ.get("FX", "/home/claude/pbtest")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=900).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
def form(p, fields, files, tok):
    bd = uuid.uuid4().hex; body = b""
    for k, v in fields.items(): body += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (fn, ct, data) in files: body += f'--{bd}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n'.encode() + data + b"\r\n"
    body += f"--{bd}--\r\n".encode()
    r = urllib.request.Request(B + p, data=body, method="POST", headers={"Authorization": tok, "Content-Type": "multipart/form-data; boundary=" + bd})
    try: return json.loads(urllib.request.urlopen(r, timeout=900).read())
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt, s="created"): return api("GET", f"/api/collections/{col}/records?perPage=500&sort={s}&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("c111kl", "storekeeper"); VW = user("c111vw", "viewer"); KID = get("users", 'username = "c111kl"')[0]["id"]
P = "97" + S[-2:]; N1, N2 = P + "1", P + "2"
for n in (N1, N2):
    api("POST", "/api/vs/request/create", {"number": n, "object": "Т" + S, "recipient": "Петров", "handed": True, "items": [{"material": f"Материал {k} Т{S}", "qty_ordered": "10", "unit": "шт"} for k in (1, 2, 3)]}, KL)
ok("Заготовка: 2 заявки по 3 позиции", len(get("request_items", f"request.number = '{N1}' || request.number = '{N2}'")) == 6)
# --- 🎫 пропуск из чата ---
T = "\n".join([f"[14.12.2026, 08:00] Арса{S}: пропуск {N1} поз 1,2", f"[14.12.2026, 08:01] Арса{S}: propusk za {N1} {N2}", f"[14.12.2026, 08:02] Арса{S}: пропуск 8{S} срочно", f"[14.12.2026, 08:03] Арса{S}: нужен пропуск на завтра"])
pv = api("POST", "/api/vs/chat/preview", {"text": T}, KL); M = pv.get("msgs", [])
ok("Разбор: 3 × 🎫 пропуск, «нужен пропуск» без номера — не пропуск", [m["kind"] for m in M][:3] == ["pass"] * 3 and M[3]["kind"] != "pass" and pv["sum"].get("pass") == 3, [(m["kind"], m.get("pass")) for m in M])
ok("Позиции: «поз 1,2» → [1,2]; две заявки → все позиции", M[0]["pass"]["pos"] == [1, 2] and M[1]["pass"]["nos"] == [N1, N2] and M[1]["pass"]["pos"] == [], (M[0].get("pass"), M[1].get("pass")))
sv = form("/api/vs/chat/save", {"text": T, "mode": "paste", "apply": "1"}, [], KL)
ok("Отправлено: пропусков 2 (третий — заявки нет)", sv.get("passes") == 2 and sv.get("saved") == 4, sv)
CM = {m["text"]: m for m in get("chat_msgs", f"author = 'Арса{S}'")}
m1 = CM.get(f"пропуск {N1} поз 1,2", {}); m2 = CM.get(f"propusk za {N1} {N2}", {}); m3 = CM.get(f"пропуск 8{S} срочно", {})
P1 = get("passes", f"id = '{(m1.get('result') or {}).get('pass', '-')}'")
ok("Ukrštanje 🎫: черновик пропуска по заявке, 2 строки, «draft»", m1.get("status") == "done" and P1 and P1[0]["status"] == "draft" and len(P1[0]["rows"]) == 2 and N1 in P1[0]["request_nos"], (m1, P1))
P2 = get("passes", f"id = '{(m2.get('result') or {}).get('pass', '-')}'")
ok("Две заявки — один пропуск, 6 строк", P2 and len(P2[0]["rows"]) == 6 and N2 in P2[0]["request_nos"], P2)
ok("1.9.112: пропуск из чата ждёт печати на компьютере («🖨 Ждёт печати», src=chat)", P1 and P1[0]["print_wait"] and P1[0]["src"] == "chat" and P2[0]["print_wait"], (P1 and (P1[0]["print_wait"], P1[0]["src"])))
ok("Нет заявки — не сделан, причина в сообщении", m3.get("status") == "" and "err" in (m3.get("result") or {}), m3)
ok("«🎫 Сделать пропуск» позже — понятная ошибка", api("POST", "/api/vs/chat/apply", {"id": m3.get("id", "")}, KL).get("_err") == 400)
T2 = f"[14.12.2026, 08:10] Арса{S}: пропуск {N2} без 3"
sv2 = form("/api/vs/chat/save", {"text": T2, "apply": "1"}, [], VW)
m4 = get("chat_msgs", f"text = 'пропуск {N2} без 3'")
ok("Наблюдатель пишет, пропуск не делается", sv2.get("passes") is None and m4 and m4[0]["status"] == "", (sv2, m4))
ap = api("POST", "/api/vs/chat/apply", {"id": m4[0]["id"]}, KL) if m4 else {}
P4 = get("passes", f"id = '{(ap.get('result') or {}).get('pass', '-')}'")
ok("Кладовщик позже: «без 3» → позиции 1 и 2", P4 and len(P4[0]["rows"]) == 2, (ap, P4))
# --- ✨ очистить ---
from PIL import Image, ImageDraw
im = Image.new("RGB", (900, 1200), (120, 110, 100)); d = ImageDraw.Draw(im); d.rectangle([100, 120, 800, 1080], fill=(235, 235, 230))
for y in range(200, 1000, 60): d.line([150, y, 750, y], fill=(40, 40, 40), width=3)
for x in range(100, 800): d.line([x, 120, x, 1080], fill=(235 - (x - 100) // 6,) * 3) if x % 2 else None
for y in range(200, 1000, 60): d.line([150, y, 750, y], fill=(40, 40, 40), width=3)
b1 = io.BytesIO(); im.save(b1, "JPEG"); b2 = io.BytesIO(); im.save(b2, "PDF", resolution=100)
sv3 = form("/api/vs/chat/save", {"text": f"фото Т{S}", "apply": "1"}, [("f", ("photo.jpg", "image/jpeg", b1.getvalue())), ("f", ("scan.pdf", "application/pdf", b2.getvalue()))], KL)
ok("Отправлено сообщение с фото и PDF", sv3.get("saved") == 1 and sv3.get("files") == 2, sv3)
mf = get("chat_msgs", f"text = 'фото Т{S}'")[0]; fj = [f for f in mf["files"] if f.endswith(".jpg")][0]; fp = [f for f in mf["files"] if f.endswith(".pdf")][0]
ok("Наблюдатель не чистит", api("POST", "/api/vs/chat/clean", {"id": mf["id"], "file": fj}, VW).get("_err") in (401, 403))
c1 = api("POST", "/api/vs/chat/clean", {"id": mf["id"], "file": fj, "rot": 90}, KL)
ok("✨ фото: копия «чисто_photo_90…jpg» рядом, оригинал остался", c1.get("ok") and c1["name"].startswith("чисто_photo_90") and fj in get("chat_msgs", f"id='{mf['id']}'")[0]["files"], c1)
c2 = api("POST", "/api/vs/chat/clean", {"id": mf["id"], "file": fp}, KL)
ft = api("POST", "/api/files/token", {}, KL).get("token", "")
raw = urllib.request.urlopen(B + f"/api/files/chat_msgs/{mf['id']}/{q(c2.get('name', 'x'))}?token={ft}", timeout=60).read() if c2.get("ok") else b""
ok("✨ PDF: копия-PDF, страниц 1", c2.get("ok") and c2.get("pages") == 1 and raw[:4] == b"%PDF", (c2, raw[:8]))
raw1 = urllib.request.urlopen(B + f"/api/files/chat_msgs/{mf['id']}/{q(c1.get('name', 'x'))}?token={ft}", timeout=60).read() if c1.get("ok") else b""
img1 = Image.open(io.BytesIO(raw1)) if raw1 else None
ok("✨ лист обрезан по краям и повёрнут на 90° (ширина > высоты)", img1 is not None and img1.size[0] > img1.size[1] and img1.size[0] < 1200, img1 and img1.size)
ok("✨ только фото / PDF — понятная ошибка", api("POST", "/api/vs/chat/clean", {"id": mf["id"], "file": "nema.txt"}, KL).get("_err") == 400)
ok("Ukrštanje журнал действий: «✨ очищенная копия»", any("очищенная копия" in x["summary"] for x in get("activity_log", "action='chat'", "-created")))
L14 = api("GET", "/api/vs/chat/list?day=2026-12-14&q=" + q("Арса" + S), None, KL); L13 = api("GET", "/api/vs/chat/list?day=2026-12-13&q=" + q("Арса" + S), None, KL)
ok("Список за один день (для «📤 Для Claude»)", len(L14.get("rows", [])) == 5 and not L13.get("rows"), (len(L14.get("rows", [])), L13.get("rows")))
# --- сканы: две заявки в одной пачке ---
TW = os.path.join(FX, "ztwoscan.pdf")
if os.path.exists(TW):
    bd = uuid.uuid4().hex; body = (f"--{bd}\r\nContent-Disposition: form-data; name=\"uploaded_by\"\r\n\r\n{KID}\r\n--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"z.pdf\"\r\nContent-Type: application/pdf\r\n\r\n").encode() + open(TW, "rb").read() + f"\r\n--{bd}--\r\n".encode()
    up = json.loads(urllib.request.urlopen(urllib.request.Request(B + "/api/collections/request_ocr/records", data=body, method="POST", headers={"Authorization": KL, "Content-Type": "multipart/form-data; boundary=" + bd}), timeout=120).read())
    t0 = time.time(); j = api("POST", "/api/vs/foreign/quick/pdf", {"upload": up["id"]}, KL); sec = int(time.time() - t0)
    G = j.get("check", [])
    ok(f"Сканы: 2 заявки в одной пачке → 2 группы (7262 стр.1, 7227 стр.2–6), {sec} с", [(g["no"], g["pages"]) for g in G] == [("7262", [1]), ("7227", [2, 3, 4, 5, 6])], [(g.get("no"), g.get("pages"), len(g.get("rows", []))) for g in G] or j)
    ok("Строки распределены по своим заявкам (7262: 5, 7227: ≥30)", len(G) == 2 and len(G[0]["rows"]) == 5 and len(G[1]["rows"]) >= 30, [len(g.get("rows", [])) for g in G])
else:
    print("SKIP: нет " + TW)

if os.environ.get("NOUI") != "1":
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
        pg.goto(B + "/"); pg.fill("#li", "c111kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3000)
        pg.goto(B + "/#/chat"); pg.wait_for_timeout(2500); pg.fill("#chq", "Арса" + S); pg.wait_for_timeout(1500); t = pg.inner_text("#chl")
        ok("Лента: «🎫 … строк 2» и кнопка «Открыть»", "строк 2" in t and pg.query_selector("[data-chpass]") is not None, t[:300])
        pg.click("[data-chpass]"); pg.wait_for_timeout(2000)
        ok("Ukrštanje: «Открыть» открывает пропуск (окно пропуска)", N1 in pg.inner_text("body") and pg.query_selector(".modal, #modal, [role=dialog]") is not None)
        pg.evaluate("closeModal()"); pg.goto(B + "/#/home"); pg.wait_for_timeout(800); pg.goto(B + "/#/chat"); pg.wait_for_timeout(2000)
        pg.fill("#chq", "фото Т" + S); pg.wait_for_timeout(1500)
        n0 = len(get("chat_msgs", f"text = 'фото Т{S}'")[0]["files"])
        b = pg.query_selector("[data-chcl]"); b.click(); pg.wait_for_timeout(600); pg.click("[data-rot='180']"); pg.wait_for_timeout(4000)
        ok("UI ✨: «↕ Вверх ногами» → ещё одна копия в сообщении", len(get("chat_msgs", f"text = 'фото Т{S}'")[0]["files"]) == n0 + 1 and "чисто_" in pg.inner_text("#chl"))
        pg.click("#chcl"); pg.wait_for_timeout(600); pg.fill("#chcd", "2026-12-14"); pg.click("#chcgo"); pg.wait_for_timeout(2000); tx = pg.input_value("#chct")
        ok("📤 Для Claude: заголовок, задача для проверки, сообщения с типом и результатом, «Ждут заявки»", "Чат склада за 14.12.2026" in tx and "Задача: проверь разбор" in tx and "ПРОПУСК · черновик" in tx and "Ждут заявки сейчас" in tx, tx[:600])
        pg.evaluate("closeModal()"); pg.wait_for_timeout(300)
        pg.goto(B + "/#/foreign"); pg.wait_for_timeout(3000)
        pg.evaluate("""document.querySelector("#fqpdf").innerHTML='<div id="fqchk"></div>';fqCheck([{no:'',who:'',pages:[1],rows:[],previews:['/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCAABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AKp//2Q==']}])""")
        pg.wait_for_timeout(500); bt = pg.query_selector("[data-rotp='90']")
        if bt: bt.click(); pg.wait_for_timeout(400)
        ok("Скан не распознан — ⟳ поворачивает картинку страницы", bt is not None and "rotate(90deg)" in (pg.get_attribute("#fqchk img[data-rimg]", "style") or ""))
        ok("Bez JS grešaka", not errs, errs)
        br.close()
print(f"\nИТОГ 1.9.111: {sum(1 for _, c in RES if c)} из {len(RES)}")
