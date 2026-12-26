#!/usr/bin/env python3
# VELESSTROY 1.9.128 — чужие заявки: PID, поставщик, УПД из бланков (текст пакета «📎 Файлы для Claude» и «📄 Из PDF»),
# «🔎 Выдача по номеру» показывает PID/поставщика/УПД, выдано по факту → «⬇ Все заявки» (Excel: заказано / выдано / осталось).
# Фикстуры: zay_text_pkg.txt (17 заявок 6645–6663), zmix28.pdf. Ukrštanje: obični Excel-red bez PID-a, «Только завести», журнал Excel, ссылка.
import json, os, io, time, zipfile, re, urllib.request, urllib.error, urllib.parse, uuid
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
FX = os.environ.get("FX", "/home/claude/pbtest")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
def upload(tok, uid, path):
    bd = uuid.uuid4().hex; data = open(path, "rb").read()
    body = (f"--{bd}\r\nContent-Disposition: form-data; name=\"uploaded_by\"\r\n\r\n{uid}\r\n--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{os.path.basename(path)}\"\r\nContent-Type: application/pdf\r\n\r\n").encode() + data + f"\r\n--{bd}--\r\n".encode()
    r = urllib.request.Request(B + "/api/collections/request_ocr/records", data=body, method="POST", headers={"Authorization": tok, "Content-Type": "multipart/form-data; boundary=" + bd})
    return json.loads(urllib.request.urlopen(r, timeout=120).read())
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
KL = user("r128kl", "storekeeper"); KID = get("users", 'username = "r128kl"')[0]["id"]; VW = user("r128vw", "viewer")
# номера заявок в тесте — свои (чтобы не пересечься с другими тестами): 6645 → 6645-S
PKG = open(os.path.join(FX, "zay_text_pkg.txt"), encoding="utf-8-sig").read()

# 1) текст пакета → строки
t = api("POST", "/api/vs/foreign/quick/text", {"text": PKG}, KL)
Z = {z["no"]: z for z in t.get("zayavki", [])}
ok("Tekst paketa: 17 zajavki 6645–6663, 70+ redova", len(Z) == 17 and sum(z["rows"] for z in Z.values()) >= 70, {k: v["rows"] for k, v in Z.items()} if Z else t)
tx = t.get("text", "")
ok("Kolone: № · PID · Материал · Кол-во · Ед. · Кому · Поставщик · УПД · 1С", tx.split("\n")[0] == "№ заявки\tPID\tМатериал\tКол-во\tЕд.\tКому\tПоставщик\tУПД\tНаименование в 1С\tДата заявки", tx[:200])
L = {(l.split("\t")[0], l.split("\t")[2][:20]): l.split("\t") for l in tx.split("\n")[1:]}
r1 = next((v for k, v in L.items() if k[0] == "6652" and v[1] == "75-01969"), None)
ok("6652: PID 75-01969, 9 шт, АктивСпецПром, УПД 460 от 09.09.2026", r1 and r1[3] in ("9,00", "9") and r1[4] == "шт" and "АктивСпецПром" in r1[6] and r1[7] == "460 от 09.09.2026", r1)
r2 = next((v for k, v in L.items() if k[0] == "6645"), None)
ok("6645: kome «Велесстрой Монтаж — Дёмка А.Е.», УПД ЦБ-703", r2 and r2[5] == "Велесстрой Монтаж — Дёмка А.Е." and "ЦБ-703" in r2[7], r2)
ok("Datumi zajavki (ne datum ugovora 2024)", Z.get("6652", {}).get("date") == "02.11.2026" and Z.get("6645", {}).get("date") == "31.10.2026", {k: v.get("date") for k, v in Z.items()})
ok("Sumnjivi redovi (НЭЛТ 6663) — na spisku «проверьте»", any("6663" in c for c in t.get("check", [])) or any(z["notes"] for z in Z.values()), t.get("check", [])[:5])
ok("Prazan tekst → jasna poruka", api("POST", "/api/vs/foreign/quick/text", {"text": "привет"}, KL).get("_err") == 400)
ok("Gledalac (viewer) ne može da uvozi tekst", api("POST", "/api/vs/foreign/quick/text", {"text": PKG}, VW).get("_err") in (401, 403))
# свои номера для записи — чтобы тест можно было гонять повторно
txt2 = "\n".join([tx.split("\n")[0]] + [l.replace(l.split("\t")[0], l.split("\t")[0] + "-" + S, 1) for l in tx.split("\n")[1:] if l.split("\t")[0] in ("6652", "6645", "6656")])
pv = api("POST", "/api/vs/foreign/quick/preview", {"text": txt2, "only": True}, KL)
ok("Pregled: redovi bez grešaka", pv.get("bad") == 0 and pv.get("ok", 0) >= 24, {k: pv.get(k) for k in ("ok", "bad", "newReq")})
p0 = (pv.get("rows") or [{}])[0]
ok("Pregled: red ima jedinicu, kome, PID, dobavljača", p0.get("unit") and p0.get("recipient") and p0.get("pid") and p0.get("supplier"), p0)
w = api("POST", "/api/vs/foreign/quick", {"text": txt2, "only": True, "keeper": "Тест Кладовщик"}, KL)
ok("«Только завести»: 3 zajavke napravljene", w.get("made", {}).get("req") == 3, w)
R52 = get("requests", f'number = "6652-{S}"')
its = get("request_items", f'request = "{R52[0]["id"]}"') if R52 else []
it3 = next((x for x in its if x["rd"] == "75-01969"), None)
ok("Zajavka pamti datum sa blanka (02.11.2026)", R52 and R52[0]["req_date"].startswith("2026-11-02"), R52[:1] and R52[0]["req_date"])
ok("Pozicija pamti PID / dobavljača / УПД / 1С", it3 and it3["supplier"] == "АктивСпецПром ООО" and it3["supply_doc"] == "460 от 09.09.2026" and "ОНК-1400" in it3.get("name1c", ""), it3)
# 2) выдача по факту
bn = api("GET", "/api/vs/foreign/byno?no=" + q("6652-" + S), None, KL)
b3 = next((x for x in bn.get("items", []) if x["pid"] == "75-01969"), None)
ok("«🔎 Выдача по номеру» vraća PID / dobavljača / УПД", b3 and b3["supplier"] == "АктивСпецПром ООО" and b3["doc"] == "460 от 09.09.2026", b3)
# 3) PDF: обогащение
up = upload(KL, KID, os.path.join(FX, "zmix28.pdf")); a = api("POST", "/api/vs/foreign/quick/pdf", {"upload": up["id"]}, KL)
ok("«📄 Из PDF»: PID / dobavljač / УПД za većinu redova", a.get("enriched", 0) >= 60 and a.get("text", "").startswith("№ заявки\tPID\t"), {"enriched": a.get("enriched"), "head": a.get("text", "")[:80]})
l7255 = [l.split("\t") for l in a.get("text", "").split("\n") if l.startswith("7255\t")]
ok("zmix28 7255: PID 77-11228П, БЛОК-ЮГ, ЦБ-2519", l7255 and l7255[0][1] == "77-11228П" and "БЛОК-ЮГ" in l7255[0][6] and "ЦБ-2519" in l7255[0][7], l7255[:1])
ok("Ukrštanje 1.9.105: broj redova iz PDF isti kao ranije (zmix28: 7270 = 8)", next((z["rows"] for z in a.get("zayavki", []) if z["no"] == "7270"), 0) == 8, [(z["no"], z["rows"]) for z in a.get("zayavki", [])][:6])
pn = api("POST", "/api/vs/foreign/quick/preview", {"text": "7998-" + S + "\tЦемент\t\tмеш\tПетров", "only": True}, KL)
ok("Red bez količine → pregled javlja grešku (ranije prazan odgovor)", pn.get("bad") == 1 and "больше нуля" in json.dumps(pn, ensure_ascii=False), pn)
# 4) обычная строка из Excel без PID — как раньше
pe = api("POST", "/api/vs/foreign/quick", {"text": "7999-" + S + "\tЦемент М500\t40\tмеш\tПетров", "only": True}, KL)
ok("Ukrštanje: obična Excel-linija bez PID-a radi kao ranije", pe.get("made", {}).get("req") == 1, pe)

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1300, "height": 1000}, accept_downloads=True); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "r128kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/foreign"); pg.wait_for_selector("#fqt", timeout=15000)
    pg.evaluate("t=>{const x=document.getElementById('fqt');x.value=t;x.dispatchEvent(new Event('input'))}", PKG)
    pg.wait_for_function("()=>/Из текста: заявок/.test((document.getElementById('fqp')||{}).innerText||'')", timeout=60000); pg.wait_for_timeout(1500)
    tp = pg.inner_text("#fqp"); tv = pg.input_value("#fqt")
    ok("Prozor: zalepljen paket → «📄 Из текста: заявок 17» + provera redova", "заявок 17" in tp and tv.startswith("№ заявки\tPID"), tp[:300])
    ok("Prozor: sumnjivi redovi «⚠ Проверьте глазами»", "Проверьте глазами" in tp)
    ok("Prozor: u pregledu ispod materijala PID · dobavljač · УПД", "PID 61-05281 · Энергонефтегаз-комплекс ООО · УПД ЦБ-703 от 14.10.2026" in tp, tp[600:1200])
    # выдача по факту
    pg.fill("#fbn", "6652-" + S); pg.click("#fbgo"); pg.wait_for_selector("[data-fbq]", timeout=15000)
    ok("«🔎 Выдача по номеру»: PID / dobavljač / УПД ispod pozicije", "PID 75-01969 · АктивСпецПром ООО · УПД 460 от 09.09.2026" in pg.inner_text("#fbl"), pg.inner_text("#fbl")[:400])
    iid = it3["id"]; pg.fill(f'[data-fbq="{iid}"]', "4"); pg.fill("#fbk", "Трофимов Ю.М."); pg.click("#fbok"); pg.wait_for_timeout(2500)
    ok("Izdato po faktu upisano (4 od 9)", get("request_items", f'id = "{iid}"')[0]["qty_issued"] == 4)
    # Excel все заявки
    with pg.expect_download(timeout=60000) as dl: pg.click("#fgall")
    pth = dl.value.path(); zf = zipfile.ZipFile(pth); names = zf.namelist()
    sx = zf.read("xl/sharedStrings.xml").decode() if "xl/sharedStrings.xml" in names else ""
    sheets = [n for n in names if n.startswith("xl/worksheets/sheet")]
    allx = sx + "".join(zf.read(n).decode() for n in sheets)
    ok("«⬇ Все заявки»: 2 lista, kolone «Выдано по факту», «Осталось», «Поставщик», «Документ поставки (УПД)»", len(sheets) == 2 and all(h in allx for h in ("Выдано по факту", "Осталось", "Поставщик", "Документ поставки (УПД)")), (sheets, allx[:300]))
    ok("Excel: 6652 poz. sa PID 75-01969 i dobavljačem", ("6652-" + S) in allx and "75-01969" in allx and "АктивСпецПром" in allx and "частично" in allx)
    with pg.expect_download(timeout=30000) as dl2: pg.click("#fgx")
    ok("Ukrštanje: «⬇ Excel» журнала skida fajl", dl2.value.suggested_filename.endswith(".xlsx"), dl2.value.suggested_filename)
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()
R = os.environ.get("R", "/home/claude/vs_snap")
mods = sorted(f[:-3] for f in os.listdir(R + "/pb_public/m") if f.endswith(".js"))
ok("31 dela u pb_public/m (+ fgx, 1.9.134: + myday, 1.9.136: + etk, 1.9.137: + fold)", len(mods) == 31 and "fgx" in mods and "myday" in mods, mods)
ok("index.html manji od 1,2 MB", os.path.getsize(R + "/pb_public/index.html") < 1200000)
ok("Priručnik: «PID, поставщик, УПД»", "PID, поставщик, УПД и «⬇ Все заявки» (1.9.128)" in open(R + "/pb_hooks/ai_guide.md", encoding="utf-8").read())
print("\nИТОГ 1.9.128: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
