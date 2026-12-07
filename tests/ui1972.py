#!/usr/bin/env python3
# VELESSTROY 1.9.72 — ОМТС: «барабан» PDF заявок Монтажа (PID → оперативка: поставщик, УПД, статус; вписать в PDF, № заявки, подпись);
# PDF Монтажа — без колонок ОМТС; поиск «25-60» = диапазон чисел (везде, и в заявке Монтажа)
import json, os, time, urllib.request, urllib.parse, base64, io, uuid, subprocess
os.environ["no_proxy"] = "*"
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
def up(data, name, tok):
    bnd = uuid.uuid4().hex; body = ("--%s\r\nContent-Disposition: form-data; name=\"f\"; filename=\"%s\"\r\nContent-Type: application/pdf\r\n\r\n" % (bnd, name)).encode() + data + ("\r\n--%s--\r\n" % bnd).encode()
    r = urllib.request.Request(B + "/api/vs/omts/pdf/upload", data=body, method="POST", headers={"Authorization": tok, "Content-Type": "multipart/form-data; boundary=" + bnd})
    try: return json.loads(urllib.request.urlopen(r, timeout=300).read())
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
def raw(p, tok):
    try: return urllib.request.urlopen(urllib.request.Request(B + p, headers={"Authorization": tok}), timeout=120).read()
    except urllib.error.HTTPError as e: return b""
S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def oper(pid, nm, u, q, st, torg, td, sup):
    return api("POST", "/api/collections/oper_rows/records", {"pid": pid, "name_1c": nm, "name_proj": nm, "code": "ВС.24.П0-Э1.2-РД-ЛОС-АТХ", "unit": u, "qty": q, "stage": st, "torg": torg, "torg_date": td,
               "supplier": sup, "source": "t", "search_lc": (pid + " " + nm + " ВС.24.П0-Э1.2-РД-ЛОС-АТХ " + sup).lower()}, SU)
P = "П72" + S
O1 = oper(P + "-1", "Винт самонарезающий 3,9х25 " + S, "шт", 500, "Поставлено (в полном объеме)", "51010720001", "2026-03-13", "Элком-Электро ООО")
O2 = oper(P + "-2", "Кабель ВВГнг-LS 3х2,5 " + S, "м", 300, "Законтрактовано", "УТ-881", "2026-04-02", "Кабельный завод АО")
O3 = oper(P + "-3", "Труба 57х3,5 " + S, "м", 40, "Отгружено", "№ 45 от 11.05.2026", "2026-05-11", "Трубный двор ООО")
for n, L_ in ((45, "3,9х45"), (60, "3,9х60"), (70, "3,9х70"), (32, "4,2х32")): oper(P + "-v%d" % n, "Винт самонарезающий " + L_ + " " + S, "шт", 100, "Поставлено (в полном объеме)", "ВН-%d" % n, "2026-03-13", "Элком-Электро ООО")
lk = api("POST", "/api/vs/skk/links/create", {"scope": "mz", "mode": "work", "name": "Монтаж 72 " + S}, T["admin"]); TM = api("POST", "/api/vs/pub/skk/" + lk["token"], {})["token"]
NO = "7" + S[-3:] + "-АР"
cr = api("POST", "/api/vs/mz/zay/create", {"number": NO, "razdel": "ЛОС-АТХ", "object": "ОП Марина", "items": [{"pid": P + "-1", "qty": 5, "unit": "шт"}, {"pid": P + "-2", "qty": 20, "unit": "м"}, {"pid": P + "-3", "qty": 6, "unit": "м"}]}, TM)
ok("Монтаж: заявка по PID создана", cr.get("items") == 3, cr)
# поиск-диапазон в заявке Монтажа: «винт 3,9 25-60»
F = api("POST", "/api/vs/mz/zay/find", {"text": "винт 3,9 25-60 " + S + " 10 шт", "razdel": "ЛОС-АТХ"}, TM)
names = sorted(c["name"] for l in F.get("lines", []) for c in l.get("cands", []))
ok("Монтаж: «винт 3,9 25-60» — винты 3,9х25, 3,9х45, 3,9х60 (не 70 и не 4,2х32)", any("3,9х25" in x for x in names) and any("3,9х45" in x for x in names) and any("3,9х60" in x for x in names) and not any("3,9х70" in x or "4,2х32" in x for x in names), names)
# OMTS по ссылке
LO = api("POST", "/api/vs/skk/links/create", {"name": "Абрамчук А.В. " + S, "scope": "omts", "mode": "view"}, T["admin"]); TO = api("POST", "/api/vs/pub/skk/" + LO["token"], {})["token"]
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    pm = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pm.on("pageerror", lambda e: errs.append(str(e)))
    pm.goto(B + "/?k=" + lk["token"] + "#/mzzay"); pm.wait_for_timeout(3000)
    def mkpdf(fn):
        pm.evaluate("(async()=>{const d=await api('GET','/api/vs/mz/zay/print/%s');%s})()" % (cr["request"], fn)); pm.wait_for_timeout(1500)
        pm.emulate_media(media="print"); b = pm.pdf(format="A4", landscape=True, print_background=True); pm.emulate_media(media="screen"); pm.evaluate("const x=document.getElementById('prt');if(x)x.remove()"); return b
    PDF = mkpdf("mzzPrint(d)"); PDF_FULL = mkpdf("printRequest(d.r,d.items)")
    open("/tmp/u72.pdf", "wb").write(PDF)
    txt = subprocess.run(["pdftotext", "-layout", "/tmp/u72.pdf", "-"], capture_output=True, text=True).stdout
    ok("PDF Монтажа: PID, наименование, количество есть; колонки ОМТС (поставщик, № и дата УПД) пустые", P + "-1" in txt and "Винт самонарезающий" in txt and "Элком" not in txt and "51010720001" not in txt, txt[:600])
    # меняем оперативку: кабель — УПД пока нет, труба — статус пустой
    api("PATCH", f"/api/collections/oper_rows/records/{O2['id']}", {"torg": "", "torg_date": ""}, SU); api("PATCH", f"/api/collections/oper_rows/records/{O3['id']}", {"torg": "", "torg_date": "", "stage": ""}, SU)
    j = up(PDF, NO + ".pdf", TO); d = (j.get("items") or [{}])[0]; st = {x["pid"]: x["st"] for x in d.get("rows", [])}
    ok("ОМТС (по ссылке): PDF в барабан → № заявки найден, 3 PID: винт ✅ (есть УПД), кабель ⏳ (законтрактовано, УПД нет), труба ⛔", d.get("number") == NO and st == {P + "-1": "ok", P + "-2": "wait", P + "-3": "no"}, d)
    r1 = [x for x in d.get("rows", []) if x["pid"] == P + "-1"]
    ok("По винту: поставщик, № УПД, дата из оперативки", r1 and r1[0]["sup"] == "Элком-Электро ООО" and r1[0]["upd"] == "51010720001" and r1[0]["date"] == "13.03.2026", r1)
    fl = api("POST", "/api/vs/omts/pdf/fill", {"id": d.get("id"), "number": "ОМТС-" + S}, TO)
    out = raw(f"/api/vs/omts/pdf/{d.get('id')}/out", TO); open("/tmp/u72o.pdf", "wb").write(out)
    ok("«Вписать и подписать»: вписано 3 клетки (только винт) + штамп ОМТС (1.9.73: № заявки в PDF не пишем); подписал — специалист ОМТС", fl.get("written") == 3 and fl.get("status") == "signed" and ("Абрамчук А.В. " + S) in fl.get("signed_by", "") and out[:4] == b"%PDF", fl)
    # где вписано: сравним картинки исходного и результата
    subprocess.run(["pdftoppm", "-r", "72", "-png", "-singlefile", "/tmp/u72.pdf", "/tmp/u72a"]); subprocess.run(["pdftoppm", "-r", "72", "-png", "-singlefile", "/tmp/u72o.pdf", "/tmp/u72b"])
    A, Bm = Image.open("/tmp/u72a.png").convert("L"), Image.open("/tmp/u72b.png").convert("L").resize(Image.open("/tmp/u72a.png").size)
    g = api("GET", f"/api/collections/omts_docs/records/{d.get('id')}", None, SU); geo = g.get("geom", {}); C = geo.get("cols", {}); rows = {x["pid"]: x for x in g.get("rows", [])}
    def dif(box): return ImageChops.difference(A.crop(box), Bm.crop(box)).point(lambda v: 255 if v > 90 else 0).getbbox() is not None   # растр 150 dpi — мелкие отличия сглаживания не считаем
    def changed(c, y, h=7): return dif((int(C[c][0]) + 3, int(y - h), int(C[c][1]) - 3, int(y + h)))
    ok("В PDF: у винта колонки 6–8 заполнены, у кабеля и трубы — пусто", all(changed(c, rows[P + "-1"]["y"]) for c in ("c6", "c7", "c8")) and not any(changed(c, rows[P + "-2"]["y"]) or changed(c, rows[P + "-3"]["y"]) for c in ("c6", "c7", "c8")), geo)
    sg = geo.get("sig") or {}
    ok("В PDF: штамп ОМТС на строке «ОМТС»; вверху справа номер НЕ вписан (1.9.73)", sg and dif((int(sg["x"]) + 170, int(sg["y"]) - 5, int(sg["x"]) + 420, int(sg["y"]) + 5)) and sum(1 for v in Bm.crop((A.size[0] - 160, 14, A.size[0] - 10, 40)).getdata() if v < 128) <= sum(1 for v in A.crop((A.size[0] - 160, 14, A.size[0] - 10, 40)).getdata() if v < 128) + 40, sg)   # номер дал бы +200 тёмных точек
    # оперативку обновили — «Проверить заново»
    api("PATCH", f"/api/collections/oper_rows/records/{O2['id']}", {"torg": "УТ-990", "torg_date": "2026-11-29"}, SU)
    rc = api("POST", "/api/vs/omts/pdf/recheck", {"id": d.get("id")}, TO)
    ok("Перекрёстно: оперативку обновили → «Проверить заново»: кабель стал ✅ (УТ-990 от 29.11.2026)", {x["pid"]: (x["st"], x["upd"], x["date"]) for x in rc.get("rows", [])}.get(P + "-2") == ("ok", "УТ-990", "29.11.2026"), rc.get("rows"))
    j2 = up(PDF_FULL, "full.pdf", TO); d2 = (j2.get("items") or [{}])[0]; f2 = api("POST", "/api/vs/omts/pdf/fill", {"id": d2.get("id")}, TO)
    ok("Если в PDF поставщик/УПД уже вписаны — не пишем поверх (только штамп)", f2.get("written") == 0, f2)
    bad = up(b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF", "bad.pdf", TO); b0 = (bad.get("items") or [{}])[0]
    ok("Не тот PDF — понятная ошибка, без падения", b0.get("status") == "error" and b0.get("err"), bad)
    ok("Барабан: СКК не видит, кладовщик видит", api("GET", "/api/vs/omts/pdf", None, T["skk1"]).get("_err") == 403 and len(api("GET", "/api/vs/omts/pdf", None, T["kl"]).get("items", [])) >= 3)
    # интерфейс ОМТС
    po = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU", accept_downloads=True).new_page(); po.on("pageerror", lambda e: errs.append(str(e))); po.on("dialog", lambda x: x.accept())
    po.goto(B + "/?k=" + LO["token"]); po.wait_for_timeout(3000)
    ok("ОМТС по ссылке: вверху «Барабан: PDF заявок Монтажа», ниже — согласование заявок", po.locator("#omtpdf").is_visible() and "Барабан" in po.locator("#omtpdf").inner_text() and "согласование заявок" in po.locator("#main").inner_text())
    po.locator("#omtf").set_input_files("/tmp/u72.pdf"); po.wait_for_timeout(4000)
    card = po.locator("[data-opd]").first; ct = card.inner_text()
    vals = card.locator("input[data-opk]").evaluate_all("L=>L.map(i=>i.value)")   # 1.9.73: PID, контрагент, УПД, дата — в полях (можно править)
    ok("Положил PDF → таблица: PID, поставщик, УПД, «можно выдавать» / «выдавать нельзя»", P + "-1" in vals and "можно выдавать" in ct and "выдавать нельзя" in ct and "Элком-Электро ООО" in vals, (ct[:300], vals[:8]))
    card.locator("[data-opn]").fill("ОМТС-UI-" + S)
    with po.expect_download() as dl: card.locator("[data-opg]").click()
    dl.value.save_as("/tmp/u72ui.pdf")
    ok("«✍ Вписать и подписать» → скачан PDF «ОМТС-UI-…_OMTS.pdf»", dl.value.suggested_filename.startswith("ОМТС-UI-" + S) and open("/tmp/u72ui.pdf", "rb").read(4) == b"%PDF", dl.value.suggested_filename)
    po.wait_for_timeout(1500)
    ok("После подписи: «✍ подписано» и кнопка «PDF с подписью»", "подписано" in po.locator("[data-opd]").first.inner_text() and po.locator("[data-opd]").first.locator("[data-opo]").count() == 1)
    # поиск-диапазон в программе (МПЗ / оперативка)
    pa = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pa.on("pageerror", lambda e: errs.append(str(e)))
    pa.goto(B + "/"); pa.fill("#li", "admin"); pa.fill("#lp", "Passw0rd1234"); pa.click("#lb"); pa.wait_for_timeout(2500)
    got = pa.evaluate("""async(q)=>{const j=await api('GET','/api/collections/oper_rows/records?perPage=200&filter='+encodeURIComponent(wfil(q)));return j.items.filter(x=>wmatch(q,x.search_lc)).map(x=>x.name_1c).sort()}""", "винт 3,9 25-60 " + S)
    ok("Оперативка: «винт 3,9 25-60» → 3,9х25, 3,9х45, 3,9х60", len(got) == 3 and all(any(k in x for x in got) for k in ("3,9х25", "3,9х45", "3,9х60")), got)
    pa.goto(B + "/#/oper"); pa.wait_for_timeout(2000)
    inp = pa.locator("#main input").first; inp.fill("винт 25-45 " + S); inp.press("Enter"); pa.wait_for_timeout(2500)
    tx = pa.locator("#main").inner_text()
    ok("Экран «Оперативка»: «винт 25-45» — 3,9х25, 4,2х32, 3,9х45; без 3,9х60 и 3,9х70", all(k in tx for k in ("3,9х25", "4,2х32", "3,9х45")) and "3,9х60" not in tx and "3,9х70" not in tx, tx[:500])
    br.close()
ok("UI: нет ошибок JavaScript", not errs, errs[:5])
print("ИТОГ UI 1.9.72: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
