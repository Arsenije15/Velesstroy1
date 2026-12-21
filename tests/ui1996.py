#!/usr/bin/env python3
# VELESSTROY 1.9.96 — «📝 Текст из файла» (PDF с текстом, скан, повёрнутое фото, Excel → текст; без нейросети) и уменьшение фото везде.
# Ukrštanje: «→ Заявка текстом» → папка «Заявки» → «Заявка текстом» (1.9.92) → «Ждут подтверждения»; после обновления страницы текст на месте;
# большое фото 4000 px → на сервере ≤ 1600 px и сообщение «уменьшено … → …».
import json, os, io, glob, time, uuid, base64, subprocess, tempfile, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; RES = []; S = str(int(time.time()))[-5:]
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
    try: x = urllib.request.urlopen(r, timeout=600).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:800]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL, VW = user("t96adm", "admin"), user("t96kl", "storekeeper"), user("t96vw", "viewer")

# ---------- файлы: настоящая заявка 7137 (PDF из Excel), скан (АОСР), фото страницы 7137 повёрнутое и большое (4000 px) ----------
UP = "/mnt/user-data/uploads/"
F7137 = (glob.glob(UP + "4635c867-*.pdf") + glob.glob(H + "7137*.pdf"))[0]
FSCAN = H + "aosr_sample.pdf"
TMP = tempfile.mkdtemp()
subprocess.run(["pdftoppm", "-r", "150", "-png", "-singlefile", F7137, TMP + "/p"], check=True)
import cv2
im = cv2.imread(TMP + "/p.png"); cv2.imwrite(TMP + "/rot.jpg", cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE))
h0, w0 = im.shape[:2]; k = 4000 / max(h0, w0); big = cv2.resize(im, (int(w0 * k), int(h0 * k))); cv2.imwrite(TMP + "/big.jpg", big, [cv2.IMWRITE_JPEG_QUALITY, 97])
BIG = open(TMP + "/big.jpg", "rb").read()
def up(path, name, ct, tok=KL): return api("POST", "/api/vs/totext", None, tok, files={"f": (name, open(path, "rb").read() if isinstance(path, str) else path, ct)})

# ---------- 1) чтение ----------
r = up(F7137, "7137_НЭЛТ1.pdf", "application/pdf")
ok("PDF заявки 7137 (из Excel) → «текст из PDF», 1 стр., в тексте 7137 и «Заявка»", r.get("how") == "текст из PDF" and r.get("pages") == 1 and "7137" in r.get("text", "") and "Заявка" in r.get("text", ""), {k: v for k, v in r.items() if k != "text"})
r = up(FSCAN, "АОСР скан.pdf", "application/pdf")
ok("Скан (PDF без текста) → «распознано», 2 стр., текст по-русски", r.get("how") == "распознано" and r.get("pages") == 2 and len(r.get("text", "")) > 300 and "стр. 2" in r.get("text", ""), {k: v for k, v in r.items() if k != "text"})
r = up(TMP + "/rot.jpg", "фото боком.jpg", "image/jpeg")
ok("Фото, повёрнутое на 90° → повёрнуто само, распознано «Заявка» и 7137", r.get("how") == "распознано" and "повёрн" in r.get("warn", "") and "Заявка" in r.get("text", "") and "7137" in r.get("text", ""), {k: v for k, v in r.items() if k != "text"})
X = (glob.glob(H + "m49.xlsx") + glob.glob(H + "*.xlsx"))[0]
r = up(X, "таблица.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
ok("Excel → «текст из файла» (тот же разбор, что документы помощника)", r.get("how") == "текст из файла" and len(r.get("text", "")) > 20, {k: v for k, v in r.items() if k != "text"})
r = up(b"", "pusto.txt", "text/plain")
ok("Пустой файл — понятное предупреждение, не падает", r.get("_err") == 400 or bool(r.get("warn")), r)
ok("Зритель (viewer) не может читать файлы", up(F7137, "x.pdf", "application/pdf", VW).get("_err") == 403)
last = api("GET", "/api/vs/totext/last", None, KL).get("item") or {}
ok("Последний файл пользователя — на сервере (после обновления страницы текст на месте)", last.get("fname") == "pusto.txt" or last.get("fname") == "таблица.xlsx", last.get("fname"))
for i in range(31): up(("строка %d" % i).encode(), "t%d.txt" % i, "text/plain")
n_tj = len(get("totext_jobs", "id != ''")); n_f = len(get("totext_jobs", "file != ''"))
ok("Текст хранится дольше (до 200), исходный файл — ровно у последних 30 (1.9.127)", 30 < n_tj <= 200 and n_f == 30, (n_tj, n_f))
lg = get("activity_log", 'action = "totext"')
ok("Журнал действий: «📝 Текст из файла: …»", any("7137_НЭЛТ1.pdf" in x["summary"] and "текст из PDF" in x["summary"] for x in lg), [x["summary"][:100] for x in lg[:3]])

# ---------- 2) ukrštanje: «→ Заявка текстом» → папка → «Ждут подтверждения» ----------
ZT = f"Заявка № 96{S}\n№ | PID | Проектное наименование | Наименование в 1С | Объект | Ед. изм. | Кол-во\n1 | 61-04545 | Арматура ф12 | Арматура А500С d12 | К2 | т | 1,5\n2 | 61-04546 | Сетка 50х50 | Сетка сварная 50×50 | К2 | м2 | 120"
z = api("POST", "/api/vs/totext/zay", {"text": ZT}, KL)
ok("«→ Заявка текстом»: файл в папке «Заявки», № из текста, в очереди", z.get("id") and z.get("number") == "96" + S, z)
for _ in range(15):
    api("POST", "/api/vs/inbox/next", {}, KL); it = api("GET", "/api/vs/inbox/item/" + z["id"], None, KL)
    if it.get("status") in ("ready", "error"): break
    time.sleep(1)
res = it.get("result") or {}
ok("ukrštanje 1.9.92: прочитано «Заявка текстом» → «Ждут подтверждения», 2 позиции, оба наименования", it.get("status") == "ready" and len(res.get("items", [])) == 2 and res["items"][0].get("name1c") == "Арматура А500С d12", it.get("status"))
ok("…в папке видно «📝 Текст из файла»", "📝 Текст из файла" in (it.get("note") or ""), it.get("note"))
ok("Без текста — понятная ошибка", api("POST", "/api/vs/totext/zay", {"text": " "}, KL).get("_err") == 400)

# ---------- 3) UI ----------
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "t96kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500)
    ok("UI «Инструменты»: кнопка «📝 Текст из файла» у кладовщика", pg.is_visible("#tlTxt"))
    pg.click("#tlTxt"); pg.wait_for_timeout(1200)
    pg.set_input_files("#txf", F7137); pg.wait_for_function("document.querySelector('#txt') && document.querySelector('#txt').value.includes('7137')", timeout=120000)
    inf = pg.inner_text("#txi")
    ok("UI: выбран PDF → текст в поле, строка «имя · страниц: 1 · текст из PDF»", "страниц: 1" in inf and "текст из PDF" in inf, inf)
    pg.fill("#txt", pg.input_value("#txt") + "\nМОЯ ПРАВКА " + S)
    with pg.expect_download() as dl: pg.click("#txdl")
    d = dl.value; txt = open(d.path(), encoding="utf-8-sig").read()
    ok("UI: «⬇ Скачать .txt» — файл .txt с текстом и правкой", d.suggested_filename.endswith(".txt") and "МОЯ ПРАВКА " + S in txt and "7137" in txt, d.suggested_filename)
    pg.reload(); pg.wait_for_timeout(2500); pg.goto(B + "/#/tools"); pg.wait_for_timeout(1500); pg.click("#tlTxt"); pg.wait_for_timeout(1500)
    ok("ukrštanje обновление страницы: после F5 текст и правка на месте", "МОЯ ПРАВКА " + S in pg.input_value("#txt") and "7137" in pg.input_value("#txt"), pg.input_value("#txt")[:200])
    pg.fill("#txt", ZT.replace("96" + S, "97" + S)); pg.click("#txz")
    pg.wait_for_selector("#rn", timeout=90000); pg.wait_for_timeout(1500)
    ok("UI «→ Заявка текстом» → открылась форма заявки с № и позициями из текста", pg.input_value("#rn") == "97" + S and "Арматура" in pg.evaluate("[...document.querySelectorAll('#modal input,#modal textarea')].map(x=>x.value).join(' ')+document.querySelector('#modal').innerText"), pg.input_value("#rn"))
    zi = [x for x in get("inbox_files", f'number = "97{S}"')]
    ok("…а в папке «Заявки» она в «Ждут подтверждения» (если закрыть форму — не потеряется)", zi and zi[0]["status"] == "ready", [(x["number"], x["status"]) for x in zi])
    pg.evaluate("closeModal()")
    # уменьшение фото: большое фото 4000 px в заявку → на сервере ≤ 1600 px + сообщение «уменьшено»
    rq = api("POST", "/api/vs/request/create", {"number": "98" + S, "object": "ОП Марина", "recipient": "Прораб", "handed": True, "items": [{"material": "Цемент", "qty_ordered": "1", "unit": "меш"}]}, KL)
    rid = rq.get("request"); b64 = base64.b64encode(BIG).decode()
    pg.evaluate("""async ([rid,b64])=>{const b=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));await uploadReqFiles(rid,[new File([b],'big.jpg',{type:'image/jpeg'})],'other')}""", [rid, b64])
    pg.wait_for_timeout(1500); ts = pg.inner_text("#toast")
    ok("Сообщение «Фото загружено · уменьшено … МБ → … МБ»", "Фото загружено · уменьшено" in ts and "МБ →" in ts, ts)
    RF = get("request_files", f"request = '{rid}'")
    ft = api("POST", "/api/files/token", None, SU).get("token", "")
    raw = urllib.request.urlopen(f"{B}/api/files/request_files/{RF[0]['id']}/{RF[0]['file']}?token={ft}").read() if RF else b""
    imr = cv2.imdecode(__import__("numpy").frombuffer(raw, "uint8"), 1) if raw else None
    ok("Большое фото 4000 px (%d КБ) → на сервере ≤ 1600 px (%s, %d КБ)" % (len(BIG) // 1024, None if imr is None else "x".join(map(str, imr.shape[:2][::-1])), len(raw) // 1024),
       imr is not None and max(imr.shape[:2]) <= 1600 and len(raw) < len(BIG), "")
    small = cv2.imencode(".jpg", cv2.resize(im, (300, 200)))[1].tobytes()
    pg.evaluate("""async ([rid,b64])=>{document.querySelector('#toast').innerHTML='';const b=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));await uploadReqFiles(rid,[new File([b],'small.jpg',{type:'image/jpeg'})],'other')}""", [rid, base64.b64encode(small).decode()])
    pg.wait_for_timeout(1500)
    ok("Маленькое фото не уменьшается — сообщения «уменьшено» нет", "уменьшено" not in pg.inner_text("#toast"), pg.inner_text("#toast"))
    pdfb = open(F7137, "rb").read()
    pg.evaluate("""async ([rid,b64])=>{const b=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));await uploadReqFiles(rid,[new File([b],'z.pdf',{type:'application/pdf'})],'other')}""", [rid, base64.b64encode(pdfb).decode()])
    pg.wait_for_timeout(1200); RF = get("request_files", f"request = '{rid}'"); pf = [x for x in RF if x["file"].endswith(".pdf")]
    raw2 = urllib.request.urlopen(f"{B}/api/files/request_files/{pf[0]['id']}/{pf[0]['file']}?token={ft}").read() if pf else b""
    ok("PDF не меняется (байт в байт)", raw2 == pdfb, len(raw2))
    ok("UI: без ошибок JavaScript", not errs, errs)
    br.close()
print("\nИТОГ 1.9.96: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
