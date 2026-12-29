#!/usr/bin/env python3
# VELESSTROY 1.9.139 — «📂 Приёмка из папки»: više postavšika (red = postavšik), čitanje redom, praćenje šifara + 🔔; № spec. i prodavac sa skena (9010);
# spojene ćelije u spec. (266); zajavka 7636 — 7. pozicija na 2. strani. Fiksture: ts_9010.pdf, ts_266.xlsx, zay_7636.pdf, kr_* u pbtest.
import json, os, shutil, time, subprocess, base64, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); S = str(int(time.time()))[-5:]; R = os.environ.get("R", "/home/claude/vs_snap")
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:1200]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
q = urllib.parse.quote; py = lambda s, *a: json.loads(subprocess.run(["python3", f"{R}/pb_hooks/{s}.py", *a], capture_output=True, text=True, timeout=300).stdout)
# ---------- čitači ----------
z = py("zay_multi", FX + "/zay_7636.pdf"); r = z["zayavki"][0]["rows"]
ok("7636 «📄 Из PDF»: 7 pozicija, 5000 nije broj zajavke", len(z["zayavki"]) == 1 and len(r) == 7 and r[6][0].startswith("Фиксатор") and r[6][1:] == ["5000", "кг"] and z["groups"] == [], z)
l = py("zay_layout", FX + "/zay_7636.pdf", "1-2")["zayavki"][0]["rows"]
ok("7636 raspored: PID, dobavljač i 3 УПД sa svojim datumima i u redu na 2. strani", len(l) == 7 and l[6]["pid"] == "124695" and l[6]["sup"] == "Технопласт" and l[6]["doc"] == "774 от 14.04.2026; 911 от 28.04.2026; 1104 от 15.05.2026", l[-1])
o = py("ocr_zayavka", FX + "/zay_7636.pdf"); it = o["items"]
ok("7636 «＋ Заявка»: 7 pozicija, bez lažnog upozorenja", len(it) == 7 and it[6]["rd"] == "124695" and it[6]["qty"] == 5000 and it[6]["supplier"] == "Технопласт" and not o.get("warning"), (len(it), o.get("warning")))
ok("7636 poz. 2: dobavljač nije pomešan, 5 УПД u paru sa datumom", it[1]["supplier"] == "УфаСтройСнаб" and it[1]["supply_doc"].startswith("3000410 от 24.03.2026; 3000449 от 25.03.2026") and it[1]["supply_doc"].count(" от ") == 5, it[1])
u = py("ocr_upd", FX + "/ts_9010.pdf"); h = u["header"]
ok("Sken 9010: spec. 266 (ispod tabele na 2. listu) i prodavac", h.get("spec") == "№266 от 27.10.2026" and "ТЕХНОСОНУС" in h.get("seller", "") and len(u["items"]) == 2, h)
# ---------- server ----------
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def user(n, role): api("POST", "/api/collections/users/records", {"username": n, "email": n + "@m.local", "name": n, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
def login(n):
    for _ in range(8):
        t = api("POST", "/api/collections/users/auth-with-password", {"identity": n, "password": "Passw0rd1234"}).get("token")
        if t: return t
        time.sleep(3)
U, V, W = "i139" + S, "j139" + S, "w139" + S; user(U, "admin"); user(V, "storekeeper"); user(W, "viewer"); time.sleep(1); TK, TV, TW = login(U), login(V), login(W)
j = api("POST", "/api/vs/watch", {"items": [" вс.24.п1–ов-01 ", "BC.24.П1-OB-01", "А2-ВК", "а", ""]}, TK)
ok("Spisak: duplikat latinica/ćirilica i prekratko otpadaju", j["items"] == ["вс.24.п1–ов-01", "А2-ВК"], j)
ck = lambda upd, rows, t=TK: api("POST", "/api/vs/watch/check", {"upd": upd, "supplier": "ООО \"Т\"", "spec": "1", "rows": rows}, t)
a = ck("A" + S, [{"material": "Труба", "qty": 5, "unit": "м", "shifrs": ["ВС.24.П1-Э1.3-РД-A2-BK", "Х-1"]}, {"material": "Кабель", "qty": 1, "unit": "м", "shifrs": ["ЭОМ-5"]}])
ok("Deo šifre, latinica = ćirilica → jedan pogodak, samo ta šifra", len(a["hits"]) == 1 and a["fresh"] == 1 and a["hits"][0]["i"] == 0 and a["hits"][0]["shifr"].endswith("A2-BK"), a)
b = ck("A" + S, [{"material": "Труба", "qty": 5, "unit": "м", "shifrs": ["ВС.24.П1-Э1.3-РД-А2-ВК"]}]); ok("Isti УПД ponovo: prikazuje se, ali nova dojava ne", len(b["hits"]) == 1 and b["fresh"] == 0, b)
ok("Dojava samo onome ko prati; drugi korisnik — svoj, prazan spisak", ck("A" + S, [{"material": "Труба", "qty": 5, "shifrs": ["А2-ВК"]}], TV)["hits"] == [] and api("GET", "/api/vs/watch", None, TV) == {"items": [], "hits": []})
ok("Prava: просмотр 403, bez prijave 401", api("GET", "/api/vs/watch", None, TW).get("_err") == 403 and api("GET", "/api/vs/watch").get("_err") == 401)
api("POST", "/api/vs/watch", {"items": []}, TK)
for x in api("GET", "/api/collections/receipts/records?perPage=200&filter=" + q('upd_number="9010" || upd_number="577"'), None, SU).get("items", []): api("DELETE", f"/api/collections/receipts/records/{x['id']}", None, SU)
# ---------- ekran ----------
D = "/tmp/fold139"; shutil.rmtree(D, ignore_errors=True)
def put(src, dst): os.makedirs(os.path.dirname(f"{D}/{dst}"), exist_ok=True); shutil.copy(f"{FX}/{src}", f"{D}/{dst}")
put("ts_9010.pdf", "ТехноСонус/266 от 27.10.2026 Нартоков 413651 ООМ/отгрузка/9010 13.11.2026.pdf"); put("ts_266.xlsx", "ТехноСонус/266 от 27.10.2026 Нартоков 413651 ООМ/266_от_27.10.2026_Нартоков_413651_ООМ.xlsx")
put("cert1.pdf", "ТехноСонус/270 от 20.11.2026/Сертификат.pdf"); put("kr_upd_577.pdf", "Корпорация Технологий/1338 от 20.08/УПД №577.pdf"); put("kr_spec_1338.pdf", "Корпорация Технологий/1338 от 20.08/спец 1338.pdf"); put("kr_upd_577.pdf", "Чужой/9999.pdf")
OPFS = """async(L)=>{const r=await navigator.storage.getDirectory();const top=await r.getDirectoryHandle('Отгрузки',{create:true});for(const [p,b] of L){let d=top;const a=p.split('/');for(const x of a.slice(0,-1))d=await d.getDirectoryHandle(x,{create:true});const f=await d.getFileHandle(a.at(-1),{create:true});const w=await f.createWritable();await w.write(Uint8Array.from(atob(b),c=>c.charCodeAt(0)));await w.close()}window.showDirectoryPicker=async()=>top;return 1}"""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1100, "height": 900}).new_page(); errs = []; pg.on("dialog", lambda d: d.accept()); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li"); pg.fill("#li", U); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/fold"); pg.wait_for_selector("#fdwi")
    lots = lambda t: pg.evaluate("t=>fdLots(t).map(x=>[x.words.join(' '),x.nos.join(',')])", t)
    ok("Red = postavšik; duplikati se spajaju", lots("Техносонус 9010, 10309\nТерминал-Строй 253, 39\nТехносонус 9010 10310") == [["Техносонус", "9010,10309,10310"], ["Терминал-Строй", "253,39"]], lots("Техносонус 9010, 10309\nТерминал-Строй 253, 39\nТехносонус 9010 10310"))
    ok("Poruka iz grupe u više redova: brojevi idu dobavljaču iznad / ispod", lots("Выгружено профиль Техносонус\n10310\n10309") [0][1] == "10310,10309" and lots("577\nКорпорация") == [["Корпорация", "577"]], (lots("Выгружено профиль Техносонус\n10310\n10309"), lots("577\nКорпорация")))
    # šifre
    pg.fill("#fdwi", "В1-МОК2, V1-V6"); pg.click("#fdwa"); pg.wait_for_function("FD.watch.items.length===2"); ok("«＋ Добавить» — dve šifre odjednom, čuvaju se na serveru", api("GET", "/api/vs/watch", None, TK)["items"] == ["В1-МОК2", "V1-V6"])
    L = [[os.path.relpath(os.path.join(a, f), D), base64.b64encode(open(os.path.join(a, f), "rb").read()).decode()] for a, _, fs in os.walk(D) for f in fs]
    pg.evaluate(OPFS, L); pg.fill("#fdq", "Техносонус 9010, 88888\nНеттакого 1\nКорпорация 577"); pg.click("#fdpk"); pg.wait_for_function("FD.rows.length===4", timeout=60000)
    seq = pg.evaluate("(async()=>{let mx=0;while(FD.busy){mx=Math.max(mx,FD.rows.filter(g=>g.st==='busy'||g.st==='spec').length);await new Promise(r=>setTimeout(r,60))}return mx})()")
    pg.wait_for_timeout(500); r = pg.evaluate("FD.rows.map(g=>({no:g.no,st:g.st,sel:g.doc&&g.doc.seller,sp:g.doc&&g.doc.specNo,f:g.file&&g.file.rel,sf:g.sfile&&g.sfile.name,k:(g.cmp||[]).map(x=>x.k+' '+x.t),sh:(g.cmp||[]).map(x=>x.sh||[]),h:(g.hits||[]).map(h=>h.watch),err:g.lot.err,n:g.lot.files.length}))")
    ok("Čita se jedan po jedan (nikad dva odjednom)", seq == 1, seq)
    ok("9010: iz svoje fascikle, spec. 266 sama nađena (Excel)", r[0]["st"] == "ok" and r[0]["sp"] == "266" and r[0]["sf"].startswith("266_от") and "ТЕХНОСОНУС" in r[0]["sel"], r[0])
    ok("9010 ↔ 266: obe pozicije «есть, всё»", r[0]["k"] == ["g есть, всё", "g есть, всё"], r[0]["k"])
    ok("Spojene ćelije: Звукоизол ima OBE šifre (V1-V6 ranije ispadala)", r[0]["sh"][0] == ["ВС.24.П1-Э1.4-РД-В1-МОК2.АР", "ВС.24.П1-Э1.5-РД-V1-V6-МОК2.АР"], r[0]["sh"])
    ok("Neuspeh ne zaustavlja ostale: 88888 i «Неттакого» ⚠, 577 pročitan", r[1]["st"] == r[2]["st"] == "none" and "нет папки поставщика" in r[2]["err"] and r[3]["st"] == "ok" and r[3]["sp"] == "1338", r[1:])
    ok("Svaki traži samo u svojoj fascikli", r[0]["n"] == 3 and r[3]["n"] == 2, [x["n"] for x in r])
    ok("Praćene šifre: 2 pogotka kod 9010, 577 nema", len(r[0]["h"]) == 2 and r[0]["h"][0] == ["В1-МОК2", "V1-V6"] and r[3]["h"] == [], (r[0]["h"], r[3]["h"]))
    t = pg.inner_text("#fdl"); ok("9010: spec. pročitana iz samog skena, ne iz imena foldera", pg.evaluate("FD.rows[0].from") == [], pg.evaluate("FD.rows[0].from")); ok("Zbir gore (1.9.140): «Прочитано 2 из 4», нет папки 1, не найдено 1, 🔔; kartica «Найден ваш шифр»", "Прочитано 2 из 4" in t and "не найдено 1" in t and "нет папки: 1" in t and "Найден ваш шифр" in t and "Полотно" in t, t[:600])
    c = pg.evaluate("(()=>{const e=document.querySelector('.fd-y'),b=e.querySelector('b')||e;return [getComputedStyle(b).color,getComputedStyle(e).backgroundColor,getComputedStyle(b).opacity,document.documentElement.dataset.th]})()"); lum = lambda s: (lambda v: sum(w * ((x / 255 / 12.92) if x <= 10 else ((x / 255 + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), v)))([float(x) for x in s[s.index("(") + 1:-1].split(",")[:3]])
    a_, b_ = sorted((lum(c[0]), lum(c[1])), reverse=True); ok("Žuta traka čitljiva na tamnoj temi (kontrast ≥ 7)", (a_ + .05) / (b_ + .05) >= 7, c)
    pg.screenshot(path="/tmp/i139_fold.png", full_page=True)
    pg.wait_for_function("NTF.items.some(e=>e.wh)", timeout=20000); pg.evaluate("ntfOpen()"); pg.wait_for_timeout(500); t = pg.inner_text("#modal"); ok("Ukrštanje 🔔: «Шифр … — УПД № 9010» sa materijalom i količinom", "УПД № 9010" in t and "20 рул" in t, t[:500]); pg.evaluate("closeModal()")
    pg.fill("[data-fp='0']", "1/2 Ангар"); pg.click("[data-fa='0']"); pg.wait_for_function("FD.rows[0].done", timeout=60000)
    rc = api("GET", "/api/collections/receipts/records?filter=" + q('upd_number="9010"') + "&sort=-created", None, SU)["items"][0]; ok("Ukrštanje «Принять»: prijem sa dobavljačem i spec. 266", "ТЕХНОСОНУС" in rc["supplier"].upper() and "Спецификация № 266" in rc["notes"], (rc["supplier"], rc["notes"]))
    # podaci iz putanje kad УПД ne kaže
    P = lambda rel, w: pg.evaluate("([r,w])=>{const x=fdPath({rel:r},w);return [x.sup,x.spec]}", [rel, w])
    ok("Iz imena foldera: dobavljač i № spec.; datum nije broj spec.", P("ТехноСонус/266 от 27.10.2026 Нартоков 413651 ООМ/отгрузка/9010 13.11.2026.pdf", ["Техносонус"]) == ["ТехноСонус", "266"] and P("Отгрузки/Ромашка/13.11.2026/5.pdf", ["Ромашка"]) == ["Ромашка", ""] and P("Ромашка/Спец № 45/5.pdf", ["Ромашка"]) == ["Ромашка", "45"], P("Отгрузки/Ромашка/13.11.2026/5.pdf", ["Ромашка"]))
    g = pg.evaluate("(async()=>{const g=FD.rows[0],d=g.doc;g.doc=Object.assign({},d,{seller:'',specNo:''});await fdSpec(g);return [g.doc.seller,g.doc.specNo,g.from,!!g.spec,document.querySelector('#fdl').innerText.includes('Взято из имени папки')]})()")
    ok("УПД bez dobavljača i spec. → uzeto iz foldera, piše odakle, spec. nađena", g == ["ТехноСонус", "266", ["поставщик", "спецификация № 266"], True, True], g)
    n = pg.evaluate("(async()=>{const g=FD.rows[0];g.spec=null;await fdCmp(g);await fdWatch(g);fdPaint();return document.querySelector('#fdl').innerText})()"); ok("Nema spec. → jasno «шифры здесь НЕ проверены»", "НЕ проверены" in n)
    # prevlačenje/izbor foldera sa više postavšika
    pg.fill("#fdq", "Корпорация 577\nЧужой 577"); pg.set_input_files("#fdin", D); pg.wait_for_function("FD.busy===0&&FD.rows.length===2&&FD.rows.every(g=>g.st==='ok'||g.st==='none')", timeout=200000)
    r = pg.evaluate("FD.rows.map(g=>[g.st,g.file&&g.file.rel])"); ok("Izabran folder: svaki postavšik samo svoje («Чужой» ne uzima tuđ 577)", r[0][0] == "ok" and "Корпорация" in r[0][1] and r[1][0] == "none", r)
    pg.click("[data-wx='0']"); pg.wait_for_function("FD.watch.items.length===1"); ok("✕ uklanja šifru", api("GET", "/api/vs/watch", None, TK)["items"] == ["V1-V6"])
    pg.goto(B + "/#/home"); pg.wait_for_timeout(800); pg.goto(B + "/#/fold"); pg.wait_for_selector("#fdwi", state="attached"); pg.wait_for_timeout(500); ok("Povratak na ekran: spisak i rezultati ostaju", "Чужой 577" in pg.input_value("#fdq") and pg.locator("[data-fg]").count() == 2)
    pg.set_viewport_size({"width": 400, "height": 850}); pg.wait_for_timeout(300); ok("Telefon: ništa ne viri u stranu", pg.evaluate("document.documentElement.scrollWidth") <= 402, pg.evaluate("document.documentElement.scrollWidth")); pg.screenshot(path="/tmp/i139_tel.png")
    # ukrštanje УПД → ЖВК: ista spec. sa spojenim ćelijama
    zz = pg.context.new_page(); zz.on("pageerror", lambda e: errs.append(str(e))); zz.goto(B + "/zhvk.html"); zz.wait_for_selector("#updz"); zz.set_input_files("#specf", [FX + "/ts_266.xlsx"]); zz.wait_for_function("ZH.ST.specs.length===1&&!ZH.ST.busy", timeout=60000)
    zz.set_input_files("#updf", [FX + "/ts_9010.pdf"]); zz.wait_for_function("ZH.ST.docs.length===1&&!ZH.ST.busy", timeout=180000); x = zz.evaluate("ZH.ST.rows.map(x=>x.shifr)")
    ok("Ukrštanje «УПД → ЖВК»: u ćeliji obe šifre", x[0] == "ВС.24.П1-Э1.4-РД-В1-МОК2.АР, ВС.24.П1-Э1.5-РД-V1-V6-МОК2.АР" and x[1] == "ВС.24.П1-Э1.4-РД-В1-МОК2.АР" and "общее" in zz.inner_text("#res"), x)
    ok("Bez JS grešaka", not errs, errs[:4]); br.close()
print("\nИТОГ 1.9.139: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
