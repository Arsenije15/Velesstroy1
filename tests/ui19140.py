#!/usr/bin/env python3
# VELESSTROY 1.9.140 — «📂 Приёмка из папки»: prevučene fascikle se sabiraju i PAMTE, imena (ООО ПК, Промкомплет/Промкомплект), jedna kartica po postavšiku.
# Osnova: Arsin spisak od 8 postavšika 29.12 (16 od 16 «не найден»). Fascikle = OPFS (prave FileSystemHandle, čuvaju se u IndexedDB).
import json, os, shutil, time, base64, urllib.request
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; FX = os.environ.get("FX", "/home/claude/pbtest"); S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:1200]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]; U = "k140" + S
api("POST", "/api/collections/users/records", {"username": U, "email": U + "@m.local", "name": U, "role": "admin", "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
b64 = lambda f: base64.b64encode(open(FX + "/" + f, "rb").read()).decode()
UPD, SPEC, TS, TSS = b64("kr_upd_577.pdf"), b64("kr_spec_1338.pdf"), b64("ts_9010.pdf"), b64("ts_266.xlsx")
FILES = [["Корпорация Технологий/1338 от 20.08/УПД №577.pdf", UPD], ["Корпорация Технологий/1338 от 20.08/спец 1338.pdf", SPEC], ["ТехноСонус/266 от 27.10.2026/отгрузка/9010 13.11.2026.pdf", TS], ["ТехноСонус/266 от 27.10.2026/266.xlsx", TSS],
         ["Промкомплект/133.pdf", UPD], ["Кровтех ООО ПК/21122601.pdf", UPD], ["Стройиндустрия Маркет/358026.pdf", UPD], ["ООО РУТЕК/ТР-1.pdf", UPD]]
MK = """async(L)=>{const r=await navigator.storage.getDirectory();for(const n of ['Отгрузки','Склад'])try{await r.removeEntry(n,{recursive:true})}catch(_){}
  for(const base of ['Отгрузки','Склад']){const top=await r.getDirectoryHandle(base,{create:true});for(const [p,b] of L){let d=top;const a=p.split('/');for(const x of a.slice(0,-1))d=await d.getDirectoryHandle(x,{create:true});const f=await d.getFileHandle(a.at(-1),{create:true});const w=await f.createWritable();await w.write(Uint8Array.from(atob(b),c=>c.charCodeAt(0)));await w.close()}}return 1}"""
DROP = """async(names)=>{const r=await navigator.storage.getDirectory(),t=await r.getDirectoryHandle('Склад');const H=[];for(const n of names)H.push(n==='Отгрузки'?await r.getDirectoryHandle(n):await t.getDirectoryHandle(n));
  const ev=new Event('drop',{cancelable:true});ev.dataTransfer={items:H.map(h=>({webkitGetAsEntry:()=>null,getAsFileSystemHandle:()=>Promise.resolve(h)}))};document.querySelector('#fdz').dispatchEvent(ev)}"""
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1100, "height": 900}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li"); pg.fill("#li", U); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/fold"); pg.wait_for_selector("#fdq"); pg.evaluate(MK, FILES)
    lots = lambda t: pg.evaluate("t=>fdLots(t).map(x=>[x.words.join(' '),x.nos.join(',')])", t); hit = lambda w, n: pg.evaluate("([w,n])=>fdHit(w.split(' '),n)", [w, n])
    A = "Новосталь маркет 358026\nУфастройснаб 12000556\nООО ПК 21122601\nОгнеборец Ф26122300014\nПромкомплет 133\nПик 1316\nРутек ТР-20805 ТР-21393 ТР-21580 ТР-21262 ТР-21261 ТР-21260 ТР-21252 ТР-21248 ТР-21246\nКурортострой 1622"; r = lots(A)
    ok("Arsin spisak: 8 postavšika, «ООО ПК» ne ide Уфастройснабu", [x[0] for x in r] == ["Новосталь маркет", "Уфастройснаб", "ПК", "Огнеборец", "Промкомплет", "Пик", "Рутек", "Курортострой"] and r[1][1] == "12000556" and r[2][1] == "21122601", r)
    ok("«Полипласт», «Наяда» — ime, a ne reč «по»/«на»; samo «ООО 777» ne ide gore", lots("Полипласт 55\nНаяда 12") == [["Полипласт", "55"], ["Наяда", "12"]] and lots("Рутек 555\nООО 777") == [["Рутек", "555"], ["", "777"]], (lots("Полипласт 55\nНаяда 12"), lots("Рутек 555\nООО 777")))
    ok("Imena: Рутек=ООО РУТЕК, Пик≠Пикассо, «маркет» sam ne bira tuđu fasciklu", hit("Рутек", "ООО РУТЕК") == 3 and hit("Пик", "Пикассо") == 0 and hit("Новосталь маркет", "Стройиндустрия Маркет") == 1 and hit("Уфастройснаб", "Уфа Строй Снаб") == 3)
    ok("Na početku nema «Найти» i ništa nije zapamćeno", not pg.is_visible("#fdgo") and pg.inner_text("#fdm") == "")
    # bez spiska: samo zapamti
    pg.evaluate(DROP, ["Корпорация Технологий"]); pg.wait_for_function("FD.mem.length===1"); pg.wait_for_timeout(300)
    ok("Prevučena fascikla bez spiska → samo se zapamti, bez greške", "Корпорация Технологий" in pg.inner_text("#fdm") and pg.evaluate("FD.rows.length") == 0 and pg.is_visible("#fdgo"))
    pg.evaluate(DROP, ["ТехноСонус", "Кровтех ООО ПК"]); pg.wait_for_function("FD.mem.length===3"); ok("Sledeće fascikle se DODAJU (ranije je nova brisala staru); više odjednom", pg.evaluate("FD.mem.map(m=>m.n)") == ["Корпорация Технологий", "ТехноСонус", "Кровтех ООО ПК"])
    pg.evaluate(DROP, ["ТехноСонус"]); pg.wait_for_timeout(500); ok("Ista fascikla dvaput → jednom u spisku", pg.evaluate("FD.mem.length") == 3)
    # posle ponovnog otvaranja
    pg.reload(); pg.wait_for_selector("#fdq"); pg.wait_for_function("FD.mem.length===3", timeout=15000); pg.fill("#fdq", "Корпорация 577\nТехносонус 9010"); pg.click("#fdgo")
    done = lambda n: pg.wait_for_function("n=>FD.busy===0&&FD.rows.length===n&&FD.rows.every(g=>g.st==='ok'||g.st==='none')", arg=n, timeout=250000); done(2)
    r = pg.evaluate("FD.rows.map(g=>[g.st,g.lot.src,g.doc&&g.doc.specNo,!!g.spec])"); ok("Posle ponovnog otvaranja stranice: bez ubacivanja fascikli, oba УПД i spec. nađeni", r == [["ok", "Корпорация Технологий", "1338", True], ["ok", "ТехноСонус", "266", True]], r)
    # nov fajl u zapamćenoj fascikli
    pg.evaluate("""async(b)=>{const m=FD.mem.find(m=>m.n==='Корпорация Технологий').h;const f=await m.getFileHandle('УПД 5555.pdf',{create:true});const w=await f.createWritable();await w.write(Uint8Array.from(atob(b),c=>c.charCodeAt(0)));await w.close()}""", UPD)
    pg.fill("#fdq", "Корпорация 5555"); pg.click("#fdgo"); done(1); ok("Nov fajl u zapamćenoj fascikli se vidi (sadržaj se čita iznova)", pg.evaluate("FD.files.some(x=>x.name==='УПД 5555.pdf')") and "УПД 5555.pdf" in pg.inner_text("#fdl"), pg.inner_text("#fdl")[:300])
    # slična imena + jedna kartica po postavšiku
    pg.evaluate("async()=>{const r=await navigator.storage.getDirectory(),t=await r.getDirectoryHandle('Отгрузки');window.showDirectoryPicker=async()=>t}")
    pg.fill("#fdq", A + "\nКорпорация 577"); pg.click("#fdpk"); done(17); pg.wait_for_timeout(300)
    r = pg.evaluate("Object.fromEntries(FD.rows.map(g=>[g.lot.words.join(' '),[g.st,g.lot.src,g.lot.sim]]))"); t = pg.inner_text("#fdl")
    ok("Opšta «Отгрузки»: zapamćena ima prednost, ostali iz opšte; tuđa se ne uzima", r["Корпорация"][:2] == ["ok", "Корпорация Технологий"] and r["Рутек"][1] == "ООО РУТЕК" and r["Новосталь маркет"][1] == "" and r["Новосталь маркет"][2] == ["Стройиндустрия Маркет"], r)
    ok("Razlika u slovu / kratko ime → ponuđena fascikla, ne uzima sama", r["Промкомплет"][2] == ["Промкомплект"] and r["ПК"][2] == ["Кровтех ООО ПК"] and r["Промкомплет"][0] == "none", r)
    ok("Jedna kartica po postavšiku, zbir: «нет папки: 7», «не найдено 9»", pg.locator("#fdl .card .fd-y", has_text="нет папки поставщика").count() == 7 and "нет папки: 7" in t and "не найдено 9" in t and "Прочитано 1 из 17" in t, t[:900])
    pg.screenshot(path="/tmp/i140.png", full_page=True)
    pg.locator("[data-fs]", has_text="Промкомплект").first.click(); pg.wait_for_function("FD.busy===0&&FD.rows.find(g=>g.no==='133').lot.src==='Промкомплект'&&FD.rows.find(g=>g.no==='133').st!=='wait'", timeout=120000); pg.wait_for_timeout(300)
    ok("Klik na ponuđenu → čita samo tog postavšika, ostali rezultati ostaju", pg.evaluate("FD.rows.find(g=>g.no==='577').st") == "ok" and pg.evaluate("FD.rows.length") == 17 and pg.evaluate("FD.rows.find(g=>g.no==='133').lot.files.length") == 1)
    pg.reload(); pg.wait_for_selector("#fdq"); pg.wait_for_function("FD.mem.length===3&&FD.root", timeout=15000); pg.fill("#fdq", "Промкомплет 133\nКорпорация 577"); pg.click("#fdgo"); done(2)
    ok("Izbor zapamćen: «Промкомплет» sledeći put sam ide u «Промкомплект»", pg.evaluate("FD.rows[0].lot.src") == "Промкомплект", pg.evaluate("FD.rows[0].lot.err"))
    # svi bez fascikle → jedna poruka, stari rezultati ostaju
    pg.fill("#fdq", "Аааааа 11\nБббббб 22\nВвввввв 33"); pg.click("#fdgo"); pg.wait_for_timeout(1200); t = pg.inner_text("body"); ok("Nijedan nema fasciklu → jedna poruka «выберите «Отгрузки»», bez crvenih kartica", "Ни для одного из 3" in t and pg.evaluate("FD.rows.length") == 2 and pg.evaluate("FD.busy") == 0, t[-600:])
    # obrisana fascikla / ✕
    pg.evaluate("async()=>{const r=await navigator.storage.getDirectory(),t=await r.getDirectoryHandle('Склад');await t.removeEntry('ТехноСонус',{recursive:true})}")
    pg.fill("#fdq", "Техносонус 9010\nКорпорация 577"); pg.click("#fdgo"); done(2); r = pg.evaluate("FD.rows.map(g=>[g.st,g.lot.err])"); ok("Zapamćena fascikla obrisana → jasno piše, ostali se čitaju", r[0][0] == "none" and "переименовали, удалили" in r[0][1] and r[1][0] == "ok", r)
    pg.evaluate("[...document.querySelectorAll('[data-mx]')][FD.mem.findIndex(m=>m.n==='ТехноСонус')].click()"); pg.wait_for_function("FD.mem.length===2"); pg.click("#fdgo"); done(2)
    ok("✕ zaboravlja fasciklu → postavšik se nađe u opštoj", pg.evaluate("FD.rows[0].st") == "ok" and pg.evaluate("FD.rows[0].doc.specNo") == "266", pg.evaluate("FD.rows[0].lot"))
    # dozvola
    pg.evaluate("()=>{const m=FD.mem.find(m=>m.n==='Корпорация Технологий');m.h={name:m.n,queryPermission:async()=>'prompt',requestPermission:async()=>'denied',entries:m.h.entries.bind(m.h)}}"); pg.click("#fdgo"); done(2); r = pg.evaluate("FD.rows[1].lot.err"); ok("Chrome bez dozvole → piše šta da klikne", "Разрешить" in (r or ""), r)
    # «Отгрузки» prevučena mišem = opšta
    pg.evaluate("async()=>{FD.root=null;FD.mem=[];await fdMemSave();await idb(s=>s.delete('sfroot'));fdMemPaint()}"); pg.fill("#fdq", ""); pg.evaluate(DROP, ["Отгрузки"]); pg.wait_for_function("FD.root&&FD.root.name==='Отгрузки'"); ok("«Отгрузки» prevučena mišem postaje opšta fascikla", pg.evaluate("FD.mem.length") == 0 and "Общая папка: Отгрузки" in pg.inner_text("#fdm"))
    ok("Ukrštanje: ista zapamćena opšta važi i za «Файлы поставщиков» (sfRoot)", pg.evaluate("sfRoot(false).then(h=>h.name)") == "Отгрузки")
    pg.evaluate("document.documentElement.dataset.th='graphite'"); pg.fill("#fdq", "Промкомплет 133, 7777"); pg.click("#fdgo"); done(2)
    c = pg.evaluate("(()=>{const e=document.querySelector('.fd-y');return [getComputedStyle(e).color,getComputedStyle(e).backgroundColor,getComputedStyle(e).fontWeight]})()"); lum = lambda s: (lambda v: sum(w * ((x / 255 / 12.92) if x <= 10 else ((x / 255 + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), v)))([float(x) for x in s[s.index("(") + 1:-1].split(",")[:3]]); a_, b_ = sorted((lum(c[0]), lum(c[1])), reverse=True)
    ok("Žuta traka na crno-narandžastoj temi: kontrast ≥ 12, podebljano", (a_ + .05) / (b_ + .05) >= 12 and int(c[2]) >= 600, c); pg.screenshot(path="/tmp/i140_g.png", full_page=True)
    pg.set_viewport_size({"width": 400, "height": 850}); pg.wait_for_timeout(300); ok("Telefon: ništa ne viri u stranu", pg.evaluate("document.documentElement.scrollWidth") <= 402)
    ok("Bez JS grešaka", not errs, errs[:4]); br.close()
print("\nИТОГ 1.9.140: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
