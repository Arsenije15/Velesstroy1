#!/usr/bin/env python3
# VELESSTROY 1.9.137 — (1) «Как набралось»: svako izdavanje po poziciji + poređenje sa potvrđenim propuscima, 🔔 posle sat vremena;
# (2) «📂 Приёмка из папки»: поставщик + brojevi УПД → УПД i spec. (PDF i Excel) iz foldera sa bilo kakvim rasporedom → poređenje → «✅ Принять»;
# (3) УПД iz 1С (Excel, zaglavlje «А 1 1 1 2 2 3») — pozicije se čitaju. Fiksture: kr_*.pdf/xls/xlsx u pbtest.
import json, os, shutil, sqlite3, time, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:1200]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(n, role): api("POST", "/api/collections/users/records", {"username": n, "email": n + "@m.local", "name": n, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
def login(n):
    for _ in range(8):
        t = api("POST", "/api/collections/users/auth-with-password", {"identity": n, "password": "Passw0rd1234"}).get("token")
        if t: return t
        time.sleep(3)
U, W = "h137" + S, "w137" + S; user(U, "admin"); user(W, "viewer"); time.sleep(1); TK, TW = login(U), login(W); UID = get("users", f'username="{U}"')[0]["id"]
def req(no, items, **k):
    r = api("POST", "/api/collections/requests/records", {"number": no, "number_norm": no, "status": "open", "object": "Корпус 1", "recipient": "Монтаж", "created_by": UID, "handed_at": "2026-12-26 08:00:00.000Z", **k}, SU)
    return r["id"], [api("POST", "/api/collections/request_items/records", {"request": r["id"], "material": m, "qty_ordered": o, "qty_issued": 0, "unit": u, "sort": i}, SU)["id"] for i, (m, o, u) in enumerate(items)]
issue = lambda it, v: api("POST", "/api/vs/request/issue", {"item": it, "qty_issued": str(v)}, TK)
steps = lambda r: api("GET", "/api/vs/issue/steps?request=" + r, None, TK)
def mkpass(r, rows, confirm=True):
    p = api("POST", "/api/vs/pass/draft", {"request": r}, TK)["pass"]; api("POST", "/api/vs/pass/save", {"id": p["id"], "rows": rows}, TK)
    if confirm: api("POST", "/api/vs/pass/confirm", {"id": p["id"]}, TK)
    return p["id"]
R1, (A, M2, Z) = req("95" + S, [("Труба 57", 100, "шт"), ("Геотекстиль " + S, 50, "м2"), ("Без движения", 5, "шт")])
issue(A, 20); mkpass(R1, [{"n": "Труба 57", "q": "шт 20", "item": A}]); issue(A, 50); mkpass(R1, [{"n": "Труба 57", "q": "30 шт", "item": A}])
d = steps(R1)["items"][A]
ok("Dva dodavanja: +20 i +30, svako sa svojim propuskom, slaže se", [x["q"] for x in d["steps"]] == [20, 30] and [x["pass"]["q"] for x in d["steps"]] == [20, 30] and d["diff"] == 0 and d["pass"] == 50, d)
issue(A, 60); d = steps(R1)["items"][A]
ok("Ručno +10 bez propuska → razlika 10, taj red je bez propuska", d["diff"] == 10 and d["steps"][-1]["q"] == 10 and "pass" not in d["steps"][-1] and d["steps"][-1]["how"] == "вручную", d)
issue(M2, 12.5); mkpass(R1, [{"n": "Геотекстиль " + S, "q": "м2 12,5"}, {"n": "Чужой материал", "q": "шт 3"}]); j = steps(R1)
ok("Jedinica «м2» ne kvari količinu (12,5), red bez id se nalazi po nazivu", j["items"][M2]["diff"] == 0 and j["items"][M2]["pass"] == 12.5, j["items"][M2])
ok("Red propuska kog nema u zajavci → «не нашёл», ne ulazi u zbir", [x["n"] for x in j["lost"]] == ["Чужой материал"], j["lost"])
mkpass(R1, [{"n": "Труба 57", "q": "шт 10", "item": A}], confirm=False)
ok("Nacrt propuska se ne računa", steps(R1)["items"][A]["diff"] == 10)
api("PATCH", f"/api/collections/request_items/records/{A}", {"qty_issued": 55}, SU); d = steps(R1)["items"][A]
ok("Količina promenjena bez zapisa → poseban red «правка» −5, zbir uvek = izdato", d["steps"][-1]["how"] == "правка" and d["steps"][-1]["q"] == -5 and abs(sum(x["q"] for x in d["steps"]) - d["iss"]) < 1e-6, d["steps"])
api("PATCH", f"/api/collections/request_items/records/{A}", {"qty_issued": 60}, SU)
R2, (F1,) = req("96" + S, [("Кабель", 10, "м")], keeper="Коллега"); issue(F1, 4); j = steps(R2)
ok("Tuđa zajavka: samo spisak, bez upozorenja", j["foreign"] and j["items"][F1]["diff"] == 0 and len(j["items"][F1]["steps"]) == 1)
R3, (N1,) = req("97" + S, [("Кабель", 10, "м")]); issue(N1, 4)
ok("Nijedan propusk u programu → nema lažne uzbune", steps(R3)["items"][N1]["diff"] == 0 and steps(R3)["passes"] == 0)
ok("Prava: «просмотр» 403, bez prijave 401", api("GET", "/api/vs/issue/steps?request=" + R1, None, TW).get("_err") == 403 and api("GET", "/api/vs/issue/alerts").get("_err") == 401)
al = lambda: [x for x in api("GET", "/api/vs/issue/alerts", None, TK).get("items", []) if x["id"] in (R1, R2, R3)]
ok("🔔: prvih sat vremena ćuti", al() == [], al())
def shift(h):   # vreme unazad — samo u probnoj bazi
    t = time.strftime("%Y-%m-%d %H:%M:%S.000Z", time.gmtime(time.time() - h * 3600)); c = sqlite3.connect(os.environ.get("DB", "/home/claude/pbtest/pb_data/data.db"), timeout=30)
    c.execute("update activity_log set created=? where entity_id=?", (t, R1)); c.execute("update passes set confirmed_at=? where request=?", (t, R1)); c.commit(); c.close()
shift(2); x = al(); ok("🔔: posle 2 sata — samo ta zajavka (60 / 50)", len(x) == 1 and x[0]["id"] == R1 and x[0]["iss"] == 60 and x[0]["pass"] == 50, x)
shift(100); ok("🔔: starije od 3 dana ne iskače", al() == [], al()); shift(2)
# ---------- folder: svaki dobavljač drugačiji raspored + mamci ----------
D = "/tmp/fold137"; shutil.rmtree(D, ignore_errors=True)
def put(src, dst): os.makedirs(os.path.dirname(f"{D}/{dst}"), exist_ok=True); shutil.copy(f"{FX}/{src}", f"{D}/{dst}")
K, E = "Корпорация Технологий", "ЭЛЕКТРОТЕХНОЛОГИИ ООО"
put("kr_upd_577.pdf", f"{K}/1338 от 20.08/разное/декабрь/2-я машина/УПД №577 от 04.12.2026 подпис.pdf"); put("kr_spec_1338.pdf", f"{K}/1338 от 20.08/Печатная форма спец 1338.pdf")
put("cert1.pdf", f"{K}/1338 от 20.08/Сертификат 577.pdf"); put("kr_spec_2915.pdf", f"{K}/1338 от 20.08/1577.pdf"); put("kr_upd_590.xlsx", f"{K}/1425/счет 590.xlsx")
put("kr_upd_016_33549.pdf", f"{E}/1338/016_33549.pdf"); put("kr_spec_2915_excel.xls", f"{E}/2915/док/2915.xls"); put("kr_spec_2915.pdf", f"{E}/2915/док/2915.pdf")
from playwright.sync_api import sync_playwright
def enter(pg, u):
    pg.goto(B + "/"); pg.wait_for_selector("#li"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
done = lambda pg: pg.wait_for_function("FD.busy===0&&FD.rows.length&&FD.rows.every(g=>g.st==='ok'||g.st==='none')", timeout=300000)
OPFS = """async(L)=>{const r=await navigator.storage.getDirectory();const top=await r.getDirectoryHandle('Отгрузки',{create:true});for(const [p,b] of L){let d=top;const a=p.split('/');for(const x of a.slice(0,-1))d=await d.getDirectoryHandle(x,{create:true});const f=await d.getFileHandle(a.at(-1),{create:true});const w=await f.createWritable();await w.write(Uint8Array.from(atob(b),c=>c.charCodeAt(0)));await w.close()}window.showDirectoryPicker=async()=>top}"""
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 420, "height": 900}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    enter(pg, U); pg.goto(B + "/#/request/" + R1); pg.wait_for_selector(f"[data-nab='{A}'] .nabbad", timeout=15000); t = pg.inner_text(f"[data-nab='{A}']")
    card = t
    ok("Kartica: «Не сходится на 10 шт», vide se +20, +30, +10 bez klika", "Не сходится на 10 шт" in t and all(x in t for x in ("+20 шт", "+30 шт", "+10 шт")) and "⛔ нет" in t, t)
    ok("Kartica: red propuska koji nije nađen se prikazuje; pozicija bez izdavanja — prazno", "Чужой материал" in pg.inner_text("#nablost") and pg.inner_text(f"[data-nab='{Z}']") == "")
    pg.locator(f"[data-nab='{A}']").scroll_into_view_if_needed(); pg.screenshot(path="/tmp/h137_card.png")
    pg.wait_for_function("(NTF.nab||[]).length>0", timeout=20000); pg.evaluate("ntfOpen()"); pg.wait_for_timeout(500); t = pg.inner_text("#modal")
    ok("🔔: «выдано и пропуска не сходятся» za tu zajavku", "95" + S in t and "не сходятся" in t, t[:400]); pg.evaluate("closeModal()")
    # ukrštanje: propusk odštampan iz отгрузке ostaje u programu, bez duplikata
    sh = api("POST", "/api/collections/request_shipments/records", {"request": R3, "requests": [R3], "vehicle": "А111", "status": "sent", "lines": [{"item": N1, "request": R3, "number": "97" + S, "material": "Кабель", "unit": "м", "qty": 4}]}, SU)
    pr = lambda n: api("POST", "/api/vs/pass/printed", {"shipment": sh["id"], "no": "1", "vehicle": "А111", "rows": [{"n": "Кабель", "q": "м " + n}]}, TK)
    a, b = pr("4"), pr("3"); d = steps(R3)
    ok("Ukrštanje «Пропуск из отгрузки»: štampa ostaje upisana, druga štampa ispravlja istu (3 od 4 → razlika 1)", a.get("isNew") and b.get("id") == a.get("id") and d["passes"] == 1 and d["items"][N1]["diff"] == 1, (a, b, d))
    # ---------- 📂 ----------
    pg.goto(B + "/#/fold"); pg.wait_for_selector("#fdq")
    ok("Čitanje unosa: poruka, datumi, «016/33549», duplikati", pg.evaluate("[fdParse('Выгружено на складе профиль Техносонус УПД № 10310, 10309 от 24.12.2026 10310').nos,fdParse('Электро 016/33549').nos]") == [["10310", "10309"], ["016/33549"]])
    ok("Jednocifren broj radi, ali ne smeta kad ima pravog", pg.evaluate("[fdParse('Ромашка 5').nos,fdParse('Ромашка 2 паллеты УПД 10310').nos]") == [["5"], ["10310"]])
    ok("Datum i vreme izdavanja nisu odsečeni", __import__("re").search(r"\d\d\.\d\d, \d\d:\d\d", card) is not None, card)
    ok("Broj se traži ceo: 577 ≠ 1577 ≠ 5770, 016/33549 = 016_33549", pg.evaluate("['УПД 577.pdf','1577.pdf','5770.pdf','УПД№0577-1.pdf'].map(n=>fdRx('577').test(fdLat(n))).concat(fdRx('016/33549').test('016_33549.PDF'))") == [True, False, False, True, True])
    pg.fill("#fdq", "Корпорация 577, 590, 99999"); pg.fill("#fdacc", "Кладовщик " + S); pg.set_input_files("#fdin", f"{D}/{K}"); done(pg)
    r = pg.evaluate("FD.rows.map(g=>({st:g.st,f:g.file&&g.file.name,no:g.doc&&g.doc.no,sf:g.sfile&&g.sfile.name,sn:g.spec&&g.spec.no,n:(g.cmp||[]).length,k:(g.cmp||[]).map(x=>x.k),t:(g.cmp||[]).map(x=>x.t),sw:g.sw,dw:g.dw}))")
    ok("577: pravi УПД u 5. podfolderu (ne Сертификат 577, ne 1577) + spec. 1338, svih 7 poz. upoređeno", r[0]["f"].startswith("УПД №577") and r[0]["sn"] == "1338" and r[0]["n"] == 7 and all(r[0]["k"]), r[0])
    ok("590 (Excel iz 1С): pozicija pročitana; spec. 1425 nema → jasno piše, prijem moguć", r[1]["no"] == "590" and r[1]["n"] == 1 and "1425" in (r[1]["sw"] or "") and pg.locator("[data-fa='1']").count() == 1, r[1])
    ok("99999: «Не нашёл» + najnoviji fajlovi / fotografija", r[2]["st"] == "none" and pg.locator("[data-ff='2:upd']").count() == 1, r[2])
    ok("Čitaju se samo potrebni fajlovi (ne ceo folder)", pg.evaluate("FD.cache.size") <= 4, pg.evaluate("[...FD.cache.keys()]"))
    pg.screenshot(path="/tmp/h137_fold.png", full_page=True); print("   577:", list(zip(r[0]["k"], r[0]["t"])))
    pg.click("[data-fr='2']"); pg.wait_for_selector("[data-fn='2:0']"); ok("«Самые новые файлы» — spisak sa dugmetom", pg.locator("[data-fn^='2:']").count() >= 3)
    pg.fill("[data-fp='0']", "1/2 Ангар"); pg.click("[data-fa='0']"); pg.wait_for_function("FD.rows[0].done", timeout=60000)
    rc = get("receipts", 'upd_number="577"')[-1]; it = rc["upd_items"] if isinstance(rc["upd_items"], list) else json.loads(rc["upd_items"])
    ok("«Принять»: prijem završen, 7 poz., mesto, ko je primio, spec. u napomeni, PDF priložen", rc["status"].startswith("completed") and len(it) == 7 and all(x in rc["notes"] for x in ("1/2 Ангар", "Кладовщик " + S, "Спецификация № 1338")) and len(get("attachments", f'receipt="{rc["id"]}"')) == 1, (rc["status"], rc["notes"]))
    ok("Zapis kaže odakle: «Приёмка из папки», ne «УПД за день»", any("Приёмка из папки" in x["summary"] for x in get("activity_log", f'entity_id="{rc["id"]}"')) and not any("УПД за день" in x["summary"] for x in get("activity_log", f'entity_id="{rc["id"]}"')))
    pv = api("GET", "/api/vs/fold/prev?spec=1338&upd=590&supplier=" + q('ООО "КОРПОРАЦИЯ ТЕХНОЛОГИЙ"'), None, TK)["items"]
    ok("Ranije primljeno po istoj spec. se sabira; drugi dobavljač i spec. 133 — ne", len(pv) == 7 and api("GET", "/api/vs/fold/prev?spec=133&upd=1", None, TK)["items"] == [] and api("GET", "/api/vs/fold/prev?spec=1338&upd=1&supplier=" + q("Электротехнологии"), None, TK)["items"] == [])
    ok("Isti УПД ponovo: «уже есть в приёмке» i raniji isti УПД se ne broji dvaput", (pg.evaluate("(async()=>{const g=FD.rows[0];g.done='';await fdSpec(g);return [!!g.was,g.cmp.every(x=>!x.pr)]})()")) == [True, True])
    # poređenje: višak / jedinica / nema u spec. / dva reda istog materijala
    c = pg.evaluate("""(async()=>{const g=FD.rows[0],s=g.spec.rows.find(r=>r.name2&&r.qty>0&&g.spec.rows.filter(q=>q.name2===r.name2).length===1);const mk=async L=>{const h={doc:{no:'X1',specNo:'',items:L,seller:''},spec:g.spec,no:'X1'};await fdCmp(h);return h.cmp.map(x=>[x.k,x.t])};
      const n=s.name2;return [await mk([{name:n,qty:s.qty,unit:s.unit}]),await mk([{name:n,qty:s.qty+10,unit:s.unit}]),await mk([{name:n,qty:1,unit:'тонна'}]),await mk([{name:'Бетон М300 с доставкой миксером',qty:1,unit:'м3'}]),await mk([{name:n,qty:s.qty,unit:s.unit},{name:n,qty:5,unit:s.unit}])]})()""")
    ok("Poređenje: tačno → есть; +10 → «больше на 10»; druga jedinica; nema u spec.; dva reda se sabiraju", c[0][0][0] == "g" and c[1][0] == ["r", "больше на 10"] and "единицы разные" in c[2][0][1] and c[3][0][1] == "нет в спецификации" and c[4][1] == ["r", "больше на 5"], c)
    # общая папка (zapamćena) — bez prevlačenja; 2 dobavljača
    import base64
    L = [[os.path.relpath(os.path.join(a, f), D), base64.b64encode(open(os.path.join(a, f), "rb").read()).decode()] for a, _, fs in os.walk(D) for f in fs]
    pg.evaluate(OPFS, L); pg.fill("#fdq", "Электротехнологии 016/33549"); pg.click("#fdpk"); pg.wait_for_function("FD.rows.length===1", timeout=60000); done(pg)
    g = pg.evaluate("(()=>{const g=FD.rows[0];return {src:FD.src,f:g.file&&g.file.name,sf:g.sfile&&g.sfile.name,dw:g.dw,n:(g.cmp||[]).length}})()")
    ok("Opšti folder: sam ulazi samo u dobavljača; spec. iz Excela (.xls) pre PDF-a", g["src"] == E and g["f"] == "016_33549.pdf" and g["sf"] == "2915.xls" and g["n"] == 7, g)
    ok("УПД u folderu pogrešne spec. (1338, a unutra 2915) → upozorenje", "1338" in g["dw"] and "2915" in g["dw"], g)
    pg.fill("#fdq", "Корпорация 577"); pg.click("#fdgo"); pg.wait_for_function("FD.rows.length&&FD.rows[0].no==='577'", timeout=60000); done(pg)
    ok("Drugi put bez izbora foldera — «Найти в …»", pg.evaluate("FD.src") == K and pg.evaluate("FD.rows[0].st") == "ok")
    # перетаскивание
    pg.fill("#fdq", "Электротехнологии 33549")
    pg.evaluate("""async()=>{const F=FD.files;const wrap=async(h)=>{const E=[];for await(const [n,x] of h.entries())E.push(x.kind==='file'?{isFile:true,name:n,file:(ok)=>x.getFile().then(ok)}:await wrap(x));return {isDirectory:true,name:h.name,createReader:()=>{let d=0;return {readEntries:ok=>ok(d++?[]:E)}}}};
      const top=await showDirectoryPicker();const en=await wrap(await top.getDirectoryHandle('ЭЛЕКТРОТЕХНОЛОГИИ ООО'));const ev=new Event('drop',{cancelable:true});ev.dataTransfer={items:[{webkitGetAsEntry:()=>en}]};document.querySelector('#fdz').dispatchEvent(ev)}""")
    pg.wait_for_function("FD.rows.length&&FD.rows[0].no==='33549'", timeout=60000); done(pg)
    ok("Prevlačenje foldera; ukucan samo deo «33549» → nađen 016/33549", pg.evaluate("FD.rows[0].doc&&FD.rows[0].doc.no") == "016/33549")
    pg.fill("#fdq", "Неттакого 577"); pg.click("#fdgo"); pg.wait_for_timeout(1500); ok("Dobavljača nema u folderu → jasna poruka, ne uzima 577 od drugog", "нет папки поставщика" in pg.inner_text("body") and pg.evaluate("FD.rows[0].no") == "33549")
    # фото УПД
    import subprocess; subprocess.run(["pdftoppm", "-r", "200", "-jpeg", "-f", "1", "-l", "1", "-singlefile", f"{FX}/kr_upd_577.pdf", "/tmp/f577"], check=True)
    pg.fill("#fdq", "Электротехнологии 88888"); pg.click("#fdgo"); pg.wait_for_function("FD.rows.length&&FD.rows[0].no==='88888'&&FD.rows[0].st==='none'", timeout=60000)
    pg.set_input_files("[data-ff='0:upd']", ["/tmp/f577.jpg"]); pg.wait_for_function("FD.rows[0].st==='ok'", timeout=300000)
    ok("Fotografija УПД umesto fajla — čita se", len(pg.evaluate("FD.rows[0].doc.items")) >= 1, pg.evaluate("FD.rows[0].doc"))
    ok("Bez JS grešaka", not errs, errs[:4])
    t = pg.context.new_page(); t.goto(B + "/#/receive"); t.wait_for_selector("#rcFold", timeout=15000); ok("Ulaz: dugme «📂 Из папки» na «Приёмка»", True)
    br.close()
for r in (R1, R2, R3): api("DELETE", f"/api/collections/requests/records/{r}", None, SU)
print("\nИТОГ 1.9.137: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
