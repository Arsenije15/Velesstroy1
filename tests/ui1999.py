#!/usr/bin/env python3
# VELESSTROY 1.9.99 — 🕳 «Незакрытое» (12 pravila, svako svoje, odloži / ne podsećaj, 🔔, večernji Excel) + 🧠 «Дневник мыслей» (samo autor, linkovi, 📌 → Незакрытое, «Для Claude», Excel).
import json, os, io, time, uuid, urllib.request, urllib.error, urllib.parse, datetime
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None, files=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if files is not None:
        bnd = uuid.uuid4().hex; parts = []
        for k, v in (b or {}).items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (bnd, k, v)).encode())
        for k, (fn, content, ct) in files.items(): parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (bnd, k, fn, ct)).encode() + content + b"\r\n")
        parts.append(("--%s--\r\n" % bnd).encode()); data = b"".join(parts); h["Content-Type"] = "multipart/form-data; boundary=" + bnd
    elif b is not None: data = json.dumps(b).encode(); h["Content-Type"] = "application/json"
    r = urllib.request.Request(B + p, data=data, method=m, headers=h)
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def mk(col, d): return api("POST", f"/api/collections/{col}/records", d, SU)
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un.upper(), "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL, KL2 = user("h99adm", "admin"), user("h99kl", "storekeeper"), user("h99kl2", "storekeeper")
UKL = get("users", 'username = "h99kl"')[0]["id"]; UKL2 = get("users", 'username = "h99kl2"')[0]["id"]
NOW = lambda m=0: (datetime.datetime.utcnow() - datetime.timedelta(minutes=m)).strftime("%Y-%m-%d %H:%M:%S.000Z")

# podešavanja: pragovi 0 h — da se vidi odmah (u radu: 2 h, 24 h, 7 dana)
c0 = api("GET", "/api/vs/holes/cfg", None, ADM)
ok("Podešavanja: 14 pravila (12 + «Чужие» i «📌»), 9–19 h, na 2 h", len(c0.get("rules", {})) == 14 and c0.get("from") == 9 and c0.get("to") == 19 and c0.get("every") == 2, c0)
ok("Kladovщik ne menja podešavanja", api("POST", "/api/vs/holes/cfg", {"on": False}, KL).get("_err") == 403)
api("POST", "/api/vs/holes/cfg", {"rules": {k: {"h": 0} for k in c0["rules"]}}, ADM)

def req(no, items, issue, tok=KL):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина " + S, "recipient": "Петров", "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, tok)
    rid = r.get("request"); its = sorted(get("request_items", f"request='{rid}'"), key=lambda x: x["sort"])
    for it, qv in zip(its, issue):
        if qv: api("POST", "/api/vs/request/issue", {"item": it["id"], "qty_issued": str(qv)}, tok)
    return rid, its
RA, _ = req("91" + S, [("Арматура d12", 1, "т")], [1])                               # sve izdato
RB, _ = req("92" + S, [("Цемент", 10, "меш"), ("Песок", 3, "т")], [10, 0])            # ostala 1 pozicija
RC, _ = req("93" + S, [("Щебень", 5, "т")], [0])                                      # stara (prag 0)
RN, IN = req("94" + S, [("Кабель ВВГ", 100, "м")], [100])                             # zatvorena bez ном. №
api("PATCH", f"/api/collections/requests/records/{RN}", {"status": "closed", "closed_at": NOW(), "closed_by": UKL}, SU)
mk("request_shipments", {"request": RC, "status": "preparing", "created_by": UKL, "vehicle": "Камаз " + S})
mk("passes", {"status": "draft", "no": "П" + S, "request_no": "93" + S, "created_by": UKL, "title": "x"})
mk("upd_docs", {"status": "new", "number": "U9" + S, "supplier": "ООО Тест", "uploaded_by": UKL})
mk("upd_docs", {"status": "draft", "number": "D9" + S, "uploaded_by": UKL})
mk("receipts", {"status": "completed", "finished_at": NOW(), "upd_number": "R9" + S, "storekeeper": UKL, "supplier": "x"})
mk("foreign_issues", {"number": "70" + S, "ph_cargo": 0, "ph_doc": 0, "batch": "b" + S, "by": UKL, "qty": 1})
mk("fstock", {"name": "Труба ПНД " + S, "qty": -5, "unit": "м"})
mk("skk_acts", {"status": "open", "number": "СКК-" + S, "created_by": UKL})
inb = api("POST", "/api/collections/inbox_files/records", {"kind": "upd", "status": "ready", "number": "IN" + S, "read_at": NOW(5), "uploaded_by": UKL, "name": "IN" + S + ".pdf"}, SU, files={"file": ("IN" + S + ".pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")})
api("PATCH", f"/api/collections/inbox_files/records/{inb.get('id')}", {"status": "ready", "read_at": NOW(5), "number": "IN" + S}, SU)   # hook pri kreiranju stavlja «new»
from PIL import Image
_b = io.BytesIO(); Image.new("RGB", (800, 600), (200, 200, 200)).save(_b, "JPEG"); JPG = _b.getvalue()
d1 = api("POST", "/api/vs/diary/save", {"text": "позвонить в КСК про УПД 2105 и З-91" + S, "cat": "todo"}, KL, files={})
d2 = api("POST", "/api/vs/diary/save", {"text": "кран опять ждали 40 мин " + S, "cat": "problem"}, KL, files={"f": ("p.jpg", JPG, "image/jpeg")})
ok("Dnevnik: zapis 📌 i zapis sa fotografijom", d1.get("id") and d1.get("cat") == "todo" and d2.get("photo"), (d1, d2))
ok("Prazan zapis — jasna poruka", api("POST", "/api/vs/diary/save", {"text": " "}, KL, files={}).get("_err") == 400)

H = api("GET", "/api/vs/holes", None, KL); L = H.get("items", []); R = {x["r"] for x in L if S in x["text"] or x["r"] in ("fneg", "todo")}
need = ["ship", "pass", "req_full", "req_one", "req_old", "nom", "rcp", "inbox", "fgn", "fneg", "skk", "draft", "todo"]
ok("Kladovщik vidi rupu za svako pravilo (13 vrsta)", all(k in R for k in need), sorted(set(need) - R))
f = lambda r, s=S: [x for x in L if x["r"] == r and s in x["text"]]
ok("Zahtevi: «всё выдано» A ima dugme ⚡ Закрыть, B «осталась 1 позиция», C stara", f("req_full", "91" + S) and f("req_full", "91" + S)[0]["act"]["type"] == "qclose" and f("req_one", "92" + S) and f("req_old", "93" + S), [x["text"] for x in L if x["r"].startswith("req")][:6])
ok("Ном. №: zatvoren zahtev bez ном. № → dugme «📦 Ном. № и приход»", f("nom", "94" + S) and f("nom", "94" + S)[0]["act"]["type"] == "closeinfo")
ok("Sistem (kopije / disk) kladovщik NE vidi", not any(x["r"] == "sys" for x in L))
HA = api("GET", "/api/vs/holes", None, ADM).get("items", [])
api("POST", "/api/vs/holes/cfg", {"disk": 50}, ADM); import shutil as _sh; _du = _sh.disk_usage("/home/claude/pbtest"); _pct = 100 * _du.used / _du.total
HA = api("GET", "/api/vs/holes", None, ADM).get("items", [])
ok("Administrator vidi sve (i tuđu otpremu); sistem: disk preko praga → red «Диск сервера…» samo adminu", any(x["r"] == "ship" and S in x["text"] for x in HA) and (any(x["r"] == "sys" for x in HA) or _pct < 50), (_pct, [x["text"] for x in HA if x["r"] == "sys"]))
api("POST", "/api/vs/holes/cfg", {"disk": 80}, ADM)
H2 = api("GET", "/api/vs/holes", None, KL2).get("items", [])
ok("Drugi kladovщik ne vidi tuđe (otpremu, propusk, 📌 iz tuđeg dnevnika), ali vidi zajedničko (фактический остаток)", not any(S in x["text"] and x["r"] in ("ship", "pass", "req_full") for x in H2) and not any(x["r"] == "todo" for x in H2) and any(x["r"] == "fneg" and S in x["text"] for x in H2), [x["text"] for x in H2][:5])

# raspored: prvo pokretanje → novo; bez promena → nema novog
r1 = api("POST", "/api/vs/holes/run", {}, ADM); s1 = api("GET", "/api/vs/holes/snap", None, KL)
ok("Provera za sve: kladovщik ima N rupa, sve nove", r1.get("ok") and s1.get("n", 0) >= 13 and s1.get("new_n") == s1.get("n"), (r1.get("users"), s1))
time.sleep(1); api("POST", "/api/vs/holes/run", {}, ADM); s2 = api("GET", "/api/vs/holes/snap", None, KL)
ok("Bez promena: nova provera — 0 novih (nema obaveštenja)", s2.get("new_n") == 0 and s2.get("n") == s1.get("n"), s2)
# zatvaranje → nestaje, «закрыто сегодня»
api("PATCH", f"/api/collections/requests/records/{RA}", {"status": "closed", "closed_at": NOW(), "closed_by": UKL}, SU)
H = api("GET", "/api/vs/holes", None, KL); L = H.get("items", [])
ok("Zatvoren A → nestaje iz «всё выдано»", not f("req_full", "91" + S))
ok("…i stoji u «✅ Закрыто сегодня» (večernji pregled)", any(("91" + S) in t for t in H.get("day", {}).get("done", [])), H.get("day"))
# odloži / ne podsećaj
kb = f("req_one", "92" + S)[0]; kc = f("req_old", "93" + S)[0]
api("POST", "/api/vs/holes/mark", {"key": kb["key"], "kind": "snooze", "hours": 2, "text": kb["text"]}, KL)
api("POST", "/api/vs/holes/mark", {"key": kc["key"], "kind": "mute", "reason": "ждём поставщика " + S, "text": kc["text"]}, KL)
L = api("GET", "/api/vs/holes", None, KL).get("items", [])
ok("«Отложить 2 ч» i «Не напоминать» → skriveno", not f("req_one", "92" + S) and not f("req_old", "93" + S))
ok("«Не напоминать» upisano u dnevnik radnji sa razlogom", any("ждём поставщика " + S in x["summary"] for x in get("activity_log", 'action = "holes_mute"')))
ok("…a drugom korisniku (admin) i dalje vidljivo — odlaganje je lično", any(x["r"] == "req_one" and ("92" + S) in x["text"] for x in api("GET", "/api/vs/holes", None, ADM).get("items", [])))
# 📌 štikliran → nestaje
api("POST", "/api/vs/diary/done", {"id": d1["id"], "done": True}, KL)
ok("📌 štiklirano «сделано» → nestaje iz Незакрытое", not any(x["r"] == "todo" and x["key"].endswith(d1["id"]) for x in api("GET", "/api/vs/holes", None, KL).get("items", [])))
# pravilo isključeno
api("POST", "/api/vs/holes/cfg", {"rules": {"fneg": {"on": False}}}, ADM)
ok("Pravilo isključeno u podešavanjima → nema tih rupa", not any(x["r"] == "fneg" for x in api("GET", "/api/vs/holes", None, KL).get("items", [])))
api("POST", "/api/vs/holes/cfg", {"rules": {"fneg": {"on": True}}}, ADM)

# dnevnik: privatnost, isti dan, Claude
ok("Drugi korisnik ne vidi tuđi dnevnik (lista prazna, zapis 404)", api("GET", "/api/collections/diary/records?filter=" + q(f'id="{d1["id"]}"'), None, KL2).get("items") == [] and api("GET", f"/api/collections/diary/records/{d1['id']}", None, KL2).get("_err") == 404)
ok("Tuđi zapis se ne menja i ne briše", api("POST", "/api/vs/diary/del", {"id": d1["id"]}, KL2).get("_err") == 403)
ok("Izmena istog dana — radi", api("POST", "/api/vs/diary/save", {"id": d2["id"], "text": "кран ждали 50 мин " + S}, KL, files={}).get("text", "").startswith("кран ждали 50"))
cl = api("GET", "/api/vs/diary/claude?days=1", None, KL); t = cl.get("text", "")
ok("«📤 Для Claude»: tri dela — записи, действия в программе, открыто сейчас", "🧠 ЗАПИСИ" in t and "⚙ ДЕЙСТВИЯ В ПРОГРАММЕ" in t and "🕳 ОТКРЫТО СЕЙЧАС" in t and "кран ждали 50 мин " + S in t and ("Заявка № 92" + S) in t and cl.get("n_holes", 0) > 0, t[:600])
ok("…bez AI i bez slanja (samo tekst); za nedelju takođe", "последние 7 дней" in api("GET", "/api/vs/diary/claude?days=7", None, KL).get("text", ""))

# ---------- UI ----------
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    ctx.add_init_script("window.SpeechRecognition=class{constructor(){this.lang=''}start(){setTimeout(()=>{this.onresult&&this.onresult({results:[[{transcript:'голосом записал'}]]});this.onend&&this.onend()},50)}}")
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "h99kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    ok("UI: dugme 🧠 u gornjoj traci", pg.is_visible("#diab"))
    pg.click("#diab"); pg.wait_for_timeout(600); pg.fill("#dit", "идея: склад Б под навес " + S); pg.click('[data-dc="idea"]'); pg.click("#dimic"); pg.wait_for_timeout(400)
    ok("UI: 🎤 diktiranje dopisuje tekst (lažni SpeechRecognition)", "голосом записал" in pg.input_value("#dit"))
    pg.click("#mok"); pg.wait_for_timeout(1500)
    ok("UI: brzi zapis sačuvan sa kategorijom «💡 идея»", any(x["cat"] == "idea" and ("склад Б под навес " + S) in x["text"] for x in get("diary", f"user='{UKL}'")))
    pg.goto(B + "/#/diary"); pg.wait_for_timeout(2500); t = pg.inner_text("#dil")
    ok("UI dnevnik: zapisi po danima, «💡 идея», fotografija, ✏ 🗑 za današnje", "склад Б под навес" in t and "💡 идея" in t and pg.query_selector("#dil img") is not None and pg.query_selector("[data-de]") is not None, t[:300])
    ok("UI: «З-91…» je link", pg.query_selector(f'#dil a[data-dv="91{S}"]') is not None)
    pg.click('[data-df="problem"]'); pg.wait_for_timeout(1200)
    ok("UI filter po kategoriji «🕳 проблема»", "кран ждали" in pg.inner_text("#dil") and "склад Б" not in pg.inner_text("#dil"))
    pg.click('[data-df=""]'); pg.wait_for_timeout(800)
    pg.click("#dicl1"); pg.wait_for_timeout(1200)
    ok("UI «📤 Для Claude»: tekst u prozoru + «Копировать»", "🧠 ЗАПИСИ" in pg.input_value("#dct") and pg.is_visible("#mok"))
    pg.evaluate("closeModal()")
    with pg.expect_download() as dl: pg.click("#dix")
    import openpyxl, shutil; shutil.copy(dl.value.path(), "/tmp/dn99.xlsx"); wb = openpyxl.load_workbook("/tmp/dn99.xlsx"); ws = wb.active
    vals = " ".join(str(c.value) for r in ws.iter_rows() for c in r if c.value)
    ok("Excel «Дневник» u boji: kategorije, tekst, linkovi", "ДНЕВНИК" in vals and "💡 идея" in vals and ("З-91" + S) in vals and ws.cell(row=4, column=1).fill.fgColor.rgb not in (None, "00000000"), vals[:200])
    pg.reload(); pg.wait_for_timeout(2500)
    ok("Osvežavanje: dnevnik i dalje tu", "склад Б под навес" in pg.inner_text("#dil"))
    pg.click(f'#dil a[data-dv="91{S}"]'); pg.wait_for_timeout(2500)
    ok("Klik na «З-91…» otvara zahtev", f"#/request/{RA}" in pg.url, pg.url)
    # Незакрытое
    pg.goto(B + "/#/holes"); pg.wait_for_timeout(3000); t = pg.inner_text("#hlw")
    ok("UI «🕳 Незакрытое»: grupe sa nazivima, «Открыть», «Отложить 2 ч», «Не напоминать»", "Отгрузка начата" in t and "Акт СКК" in t and pg.query_selector("[data-hs]") and pg.query_selector("[data-hm]"), t[:300])
    ok("UI: «✅ Закрыто сегодня» — zatvoren A", ("91" + S) in pg.inner_text("#hlw"))
    with pg.expect_download() as dl: pg.click("#hlx")
    shutil.copy(dl.value.path(), "/tmp/hl99.xlsx"); wb = openpyxl.load_workbook("/tmp/hl99.xlsx"); vals = " ".join(str(c.value) for r in wb.active.iter_rows() for c in r if c.value)
    ok("Excel «Незакрытое за день»: открыто + закрыто сегодня, u boji", "НЕЗАКРЫТОЕ ЗА ДЕНЬ" in vals and "закрыто сегодня" in vals and "открыто" in vals, vals[:200])
    # ⚡ Закрыть iz Незакрытое → brzo zatvaranje
    RD, _ = req("95" + S, [("Гвозди", 2, "кг")], [2])
    pg.click("#hlre"); pg.wait_for_timeout(2500)
    btn = pg.query_selector(f'[data-hq="95{S}"]')
    ok("Nova rupa posle «↻ Проверить сейчас» sa «⚡ Закрыть»", btn is not None)
    if btn:
        btn.click(); pg.wait_for_selector("#qcok", timeout=20000)
        ok("ukrštanje 1.9.98: «⚡ Закрыть» otvara brzo zatvaranje za taj zahtev", f"Закрыть № 95{S}" in pg.inner_text("#modal"))
        pg.click("#qcsk"); pg.wait_for_timeout(1200); pg.evaluate("closeModal()")
    # 🔔: nova rupa između dve provere → prozor
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(2000); pg.evaluate("ntfLoad()"); pg.wait_for_timeout(1500)
    mk("fstock", {"name": "Новая дыра " + S, "qty": -1, "unit": "шт"}); time.sleep(1); api("POST", "/api/vs/holes/run", {}, ADM)
    pg.evaluate("document.querySelector('#toast').innerHTML='';ntfLoad()"); pg.wait_for_timeout(2000)
    ok("🔔: posle provere sa novim rupama — prozor «🕳 Незакрытое: N (новых: M)» i dugme «Открыть»", "Незакрытое" in pg.inner_text("#toast") and "новых:" in pg.inner_text("#toast") and "Открыть" in pg.inner_text("#toast"), pg.inner_text("#toast"))
    pg.click("#ntfb"); pg.wait_for_timeout(800)
    ok("🔔 spisak: red «🕳 Незакрытое: N»", "🕳 Незакрытое" in pg.inner_text("#modal"))
    pg.evaluate("closeModal()")
    ok("UI: bez grešaka JavaScript", not errs, errs)
    # admin: alati i dashboard kartica
    ctx2 = br.new_context(viewport={"width": 1280, "height": 900}); pa = ctx2.new_page(); pa.goto(B + "/")
    pa.fill("#li", "h99adm"); pa.fill("#lp", "Passw0rd1234"); pa.click("#lb"); pa.wait_for_timeout(2500)
    pa.goto(B + "/#/dash"); pa.wait_for_timeout(3000)
    ok("Dashboard: kartica «🕳 Незакрытое: N»", "Незакрытое" in (pa.inner_text("#dholes") if pa.query_selector("#dholes") else ""), "")
    pa.goto(B + "/#/tools"); pa.wait_for_timeout(1500); pa.click("#tlHoles"); pa.wait_for_timeout(1200)
    ok("«Инструменты» → «🕳 Незакрытое»: pravila sa nazivom i pragom se menjaju u aplikaciji", len(pa.query_selector_all("[data-hr]")) == 14 and pa.is_visible("#hcrun"))
    pa.fill('[data-hr="skk"] [data-ht]', "🧾 Акт СКК висит " + S); pa.click("#mok"); pa.wait_for_timeout(1500)
    ok("Naziv pravila promenjen u aplikaciji", api("GET", "/api/vs/holes/cfg", None, ADM)["rules"]["skk"]["t"] == "🧾 Акт СКК висит " + S)
    br.close()
print("\nИТОГ 1.9.99: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
