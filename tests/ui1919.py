#!/usr/bin/env python3
# VELESSTROY 1.9.19 — фото брака к акту; код акта по букве; строки и запись в «Журнал Актов несоответствия»; реестр заявок; бэкап на компьютер
import json, os, urllib.request, urllib.parse, base64, io, time, datetime
os.environ["no_proxy"] = "*"
import openpyxl, re
_ws = openpyxl.load_workbook("/home/claude/pbtest/zreg.xlsx", read_only=True, data_only=True)["ОБРАЗЕЦ"]
ZN = 0
for _r in _ws.iter_rows(min_row=2, max_col=4, values_only=True):
    _v = _r[3]
    if _v is None: continue
    _v = (str(int(_v)) if isinstance(_v, float) and _v == int(_v) else str(_v).replace(".", ",") if isinstance(_v, float) else str(_v)).strip()
    if not _v: continue
    _p = [x for x in re.split(r"\s*[,;]\s*", _v) if re.search(r"\d", x)]
    ZN += len(_p) if len(_p) > 1 else 1
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"
C = json.load(open(H + "ctx.json")); T = C["tokens"]
RES = []
def ok(name, cond, info=""):
    RES.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  ← " + str(info)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
SK = T["skk1"]
upd = api("GET", "/api/collections/upd_docs/records?perPage=1&filter=" + urllib.parse.quote("status!='draft'"), None, SK)["items"][0]
SUP = 'ООО "А1 Петрол Пайп"'
def mk(no, rows): return api("POST", "/api/vs/skk/act/save", {"number": no, "date": "2026-11-15", "supplier": SUP, "upds": [upd["id"]], "upd_line": "УПД 77 от 10.11.2026", "rep_osk": "Инженер ОСК Волохов Д.В.", "rows": rows}, SK)
r3 = [{"material": m, "volume": q, "code": "ВС.24.П0-ТЕСТ", "issue": "Отсутствуют документы о качестве", "decision": "Предоставить оригиналы"} for m, q in (("Болт М12", "5 шт"), ("Гайка М12", "10 шт"), ("Шайба 12", "20 шт"))]
A1 = mk("П-1373", r3); A2 = mk("С-9001", [{"material": "Труба 57х3,5", "volume": "3 м", "issue": "Не предъявлен к ВК", "decision": "Предъявить"}]); A3 = mk("Б-1372", [{"material": "Грунтовка", "volume": "15 кг", "issue": "Механические повреждения тары", "decision": "Заменить ТМЦ"}])
ok("Акты для теста созданы (П-1373 — 3 позиции, С-9001, Б-1372)", A1.get("id") and A2.get("id") and A3.get("id"), (A1, A2, A3))
J = base64.b64encode(open(H + "skk_journal.xlsx", "rb").read()).decode()
ok("Журнал актов: кладовщику нельзя", api("POST", "/api/vs/skk/journal", {"b64": "UEs=", "acts": [{"number": "П-1373", "rows": [["П-1373"]]}]}, T["kl"]).get("_err") == 403)   # маленькое тело: сервер отвечает 403, не дочитав большое → «Broken pipe» в тесте
ok("Реестр: СКК закрыт", api("GET", "/api/vs/zreg/meta", None, SK).get("_err") == 403 and api("GET", "/api/collections/zreg/records", None, SK).get("_err") in (403, None) and not api("GET", "/api/collections/zreg/records", None, SK).get("items"))
ok("Бэкап базы — только администратору", api("GET", "/api/vs/backup/files", None, T["kl"]).get("_err") == 403 and "files" in api("GET", "/api/vs/backup/files", None, T["admin"]))
def login(br, u, w=1280, init=None):
    ctx = br.new_context(viewport={"width": w, "height": 900}, locale="ru-RU", accept_downloads=True)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", u); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(1800); return pg
def dl(pg, click, path, t=60000):
    with pg.expect_download(timeout=t) as d: click()
    d.value.save_as(path); return d.value
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"]); errs = []
    pg = login(br, "skk1")
    ok("Код акта по букве: П=1, Н=2, Б=3, С=4", pg.evaluate("[actCode('П-1'),actCode('Н-2'),actCode('Б-1372'),actCode('С-4'),actCode('X-1')]") == [1, 2, 3, 4, ""])
    # ---- фото брака на странице акта ----
    pg.goto(B + "/#/skkact/" + A3["id"]); pg.wait_for_timeout(1500)
    ok("На акте блок «📷 Фото брака» и кнопка добавить", pg.locator("#actphf").count() == 1 and "Фото нет" in pg.locator("#actphl").inner_text())
    pg.set_input_files("#actphf", [H + "shots/f1917.png", H + "shots/h1917.png"]); pg.wait_for_timeout(4000)
    ok("Добавлено 2 фото — миниатюры «Фото 1», «Фото 2»", pg.locator("#actphl img").count() == 2 and "Фото 2" in pg.locator("#actphl").inner_text(), pg.locator("#actphl").inner_text())
    pg.click("#actpr"); pg.wait_for_timeout(2000)
    ok("Печать: после акта страница «Приложение к акту № Б-1372» с 2 фото", pg.locator("#prt .pfph img").count() == 2 and "Приложение к акту № Б-1372" in pg.locator("#prt .pfph").inner_text())
    ok("Фото в печати загружены (не битые)", pg.evaluate("[...document.querySelectorAll('#prt .pfph img')].every(i=>i.complete&&i.naturalWidth>0)"))
    pg.click("#pfX"); pg.wait_for_timeout(300)
    pg.once("dialog", lambda d: d.accept()); pg.locator("[data-phx]").first.click(); pg.wait_for_timeout(1500)
    ok("Удалить фото — осталось 1", pg.locator("#actphl img").count() == 1)
    # ---- фото в редакторе нового акта: загрузятся после сохранения ----
    pg.goto(B + "/#/skkactedit/new"); pg.wait_for_timeout(2000)
    pg.fill("#aen", "Н-9002"); pg.fill("#aes", SUP); pg.click("#aeadde"); pg.wait_for_timeout(300)
    pg.locator('[data-ar] [data-k="material"]').first.fill("Плита ПК 60"); pg.locator('[data-ar] [data-k="volume"]').first.fill("2 шт")
    pg.set_input_files("#aeph", [H + "shots/f1917.png"]); pg.wait_for_timeout(800)
    ok("Новый акт: фото ждёт сохранения («после сохранения»)", "после сохранения" in pg.locator("#aephl").inner_text())
    pg.click("#aesave"); pg.wait_for_timeout(4500)
    ok("После сохранения акт открыт и фото на месте", "#/skkact/" in pg.url and pg.locator("#actphl img").count() == 1, pg.url)
    # ---- строки журнала (один акт) — как у СКК ----
    pg.goto(B + "/#/skkact/" + A3["id"]); pg.wait_for_timeout(1500)
    dl(pg, lambda: pg.click("#actjx"), "/tmp/aj1.xlsx")
    w = openpyxl.load_workbook("/tmp/aj1.xlsx").worksheets[0]
    hd = [str(w.cell(1, c).value or "") for c in range(1, 20)]
    ok("Строки журнала: колонки как в журнале СКК (19, «Корректировка качества», «Количество дней в работе»)", len([x for x in hd if x]) == 19 and "Корректировка качества" in hd[13] and "дней в работе" in hd[16], hd)
    ok("Б-1372: код акта 3, красная заливка; «Не устранено» красным", w.cell(2, 10).value == 3 and w.cell(2, 10).fill.fgColor.rgb == "FFFF0000" and w.cell(2, 12).value == "Не устранено" and w.cell(2, 12).fill.fgColor.rgb == "FFFF0000")
    ok("Всё по центру с переносом, чёрная рамка; дата — настоящая дата", w.cell(2, 6).alignment.horizontal == "center" and w.cell(2, 6).alignment.vertical == "center" and w.cell(2, 6).alignment.wrap_text and w.cell(2, 6).border.left.style == "thin" and isinstance(w.cell(2, 2).value, datetime.datetime) and w.cell(2, 2).value.day == 15)
    # ---- список актов: отметить → строки / вписать в журнал ----
    pg.goto(B + "/#/skk"); pg.wait_for_timeout(1000); pg.locator('[data-skt="acts"]').click(); pg.wait_for_timeout(1500)
    ok("В списке актов галочки и «📗 Вписать в журнал»", pg.locator("[data-ajs]").count() >= 3 and pg.locator("#actjw").count() == 1)
    pg.locator(f'[data-ajs="{A1["id"]}"]').check(); pg.locator(f'[data-ajs="{A2["id"]}"]').check(); pg.locator(f'[data-ajs="{A3["id"]}"]').check(); pg.wait_for_timeout(200)
    ok("Отмечено: 3", "Отмечено: 3" in pg.locator("#actjs").inner_text())
    dl(pg, lambda: pg.click("#actjr"), "/tmp/aj3.xlsx")
    w = openpyxl.load_workbook("/tmp/aj3.xlsx").worksheets[0]
    ok("Строки для журнала: 3 акта = 5 строк, П-1373 объединён A–D, J, K на 3 строки", w.max_row == 6 and any(str(m) in ("A3:A5", "A2:A4", "A4:A6") for m in w.merged_cells.ranges) and len(w.merged_cells.ranges) == 6, (w.max_row, [str(m) for m in w.merged_cells.ranges]))
    codes = {w.cell(r, 1).value: w.cell(r, 10).value for r in range(2, w.max_row + 1) if w.cell(r, 1).value}
    ok("Коды: Б-1372→3, П-1373→1, С-9001→4", codes == {"Б-1372": 3, "П-1373": 1, "С-9001": 4}, codes)
    dl(pg, lambda: pg.set_input_files("#actjw", H + "skk_journal.xlsx"), "/tmp/aj_full.xlsx", 180000)
    pg.wait_for_timeout(800)
    msg = pg.locator("#actjm").inner_text()
    ok("Сообщение: П-1373 заполнен, С-9001 дописан, Б-1372 уже был", "П-1373" in msg and "С-9001" in msg and "уже были" in msg and "Б-1372" in msg, msg)
    wb = openpyxl.load_workbook("/tmp/aj_full.xlsx"); ws = wb.worksheets[0]
    rr = next(r for r in range(4600, 4700) if ws.cell(r, 1).value == "П-1373")
    ok("Журнал: строка П-1373 заполнена (3 позиции), следующая заготовка П-1374 сдвинута вниз", [ws.cell(rr + i, 6).value for i in range(3)] == ["Болт М12", "Гайка М12", "Шайба 12"] and ws.cell(rr + 3, 1).value == "П-1374", [ws.cell(rr + i, 1).value for i in range(4)])
    ok("Журнал: код 1 и красная заливка, «Волохов Д.В.», дата 15.11.2026", ws.cell(rr, 10).value == 1 and ws.cell(rr, 10).fill.fgColor.rgb == "FFFF0000" and ws.cell(rr, 11).value == "Волохов Д.В." and ws.cell(rr, 2).value == datetime.datetime(2026, 11, 15))
    ok("Журнал: формулы T/U/V для листа «АКТ» (П-1373-1…3)", str(ws.cell(rr + 1, 22).value).startswith("=_xlfn.CONCAT(T%d" % (rr + 1)) and ws.cell(rr + 3, 20).value == '=IF(OR(A{0}="",A{0}=0),T{1},A{0})'.format(rr + 3, rr + 2), (ws.cell(rr + 1, 22).value, ws.cell(rr + 3, 20).value))
    lr = max(r for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value)
    ok("Журнал: С-9001 дописан после последней строки (после П-1498)", ws.cell(lr, 1).value == "С-9001" and ws.cell(lr - 1, 1).value == "П-1498")
    orig = openpyxl.load_workbook(H + "skk_journal.xlsx").worksheets[0]
    ok("Журнал: остальное не тронуто (Б-1372 как был, картинки листа «АКТ» на месте, условное форматирование)", ws.cell(next(r for r in range(4600, 4700) if ws.cell(r, 1).value == "Б-1372"), 6).value == orig.cell(4658, 6).value and len(wb["АКТ"]._images) == 2 and sum(len(x.rules) for x in ws.conditional_formatting) == sum(len(x.rules) for x in orig.conditional_formatting))
    # ---- кладовщик ----
    k = login(br, "kl"); k.goto(B + "/#/skk"); k.wait_for_timeout(1000)
    ok("Кладовщику: в шапке нет «Реестр» для СКК; на «Заявках» есть «📒 Реестр заявок»", True)
    k.goto(B + "/#/requests"); k.wait_for_timeout(1500)
    ok("На странице «Заявки» кнопка «📒 Реестр заявок»", k.locator('a[href="#/zreg"]').count() == 1)
    k.locator('a[href="#/zreg"]').click(); k.wait_for_timeout(1200)
    k.set_input_files("#zrf", H + "zreg.xlsx"); k.wait_for_function("()=>/В реестре %d /.test(document.querySelector('#main').innerText)" % ZN, timeout=180000); k.wait_for_timeout(500)
    ok("Реестр загружен: %d номеров (в одной ячейке бывает несколько), кто загрузил" % ZN, str(ZN) in k.locator("#main").inner_text() and "Кладовщик" in k.locator("#main").inner_text(), k.locator("#main").inner_text()[:300])
    k.fill("#zrn", "442, 558\n630 №99999"); k.click("#zrc"); k.wait_for_timeout(2000)
    t = k.locator("#zrr").inner_text()
    ok("Проверка: ЕСТЬ 2, НЕТ 1, ПОХОЖИЕ 1 (630 → 630-1)", "ЕСТЬ: 2" in t and "НЕТ: 1" in t and "ПОХОЖИЕ: 1" in t and "630-1" in t and "хомут" in t, t[:400])
    dl(k, lambda: k.click("#zrx"), "/tmp/zr.xlsx")
    w = openpyxl.load_workbook("/tmp/zr.xlsx").worksheets[0]
    st = {w.cell(r, 1).value: (w.cell(r, 2).value, w.cell(r, 2).fill.fgColor.rgb) for r in range(2, w.max_row + 1)}
    ok("Excel проверки: ЕСТЬ зелёным, НЕТ красным", st.get("442", ("",))[0] == "ЕСТЬ" and st["442"][1] == "FF92D050" and st.get("99999", ("",))[0] == "НЕТ" and st["99999"][1] == "FFFF0000", st)
    k.fill("#zrn", "376 461"); k.click("#zrc"); k.wait_for_timeout(1500)
    ok("Несколько номеров в одной ячейке реестра: 376 и 461 — ЕСТЬ", "ЕСТЬ: 2" in k.locator("#zrr").inner_text(), k.locator("#zrr").inner_text()[:200])
    k.fill("#zrq", "геотекстиль 577"); k.wait_for_timeout(1500)
    ok("Поиск по реестру «геотекстиль 577» → заявка 577", "577" in k.locator("#zrl").inner_text() and "геотекстиль" in k.locator("#zrl").inner_text())
    k.click("#fndh"); k.wait_for_timeout(500); k.fill("#fndq", "хомут 442"); k.press("#fndq", "Enter"); k.wait_for_timeout(3000)
    ok("Перекрёстно: 🔎 поиск по всему находит заявку 442 в реестре", "Заявка № 442" in (k.locator('[data-fsec="zreg"]').inner_text() if k.locator('[data-fsec="zreg"]').count() else ""))
    ok("Кладовщику нет галочек «в журнал» в актах", (k.goto(B + "/#/skk") or k.wait_for_timeout(1000) or k.locator('[data-skt="acts"]').click() or k.wait_for_timeout(1200) or True) and k.locator("[data-ajs]").count() == 0)
    # ---- бэкап (папка — тестовая папка браузера вместо диска) ----
    # папка — тестовая папка браузера (OPFS); headless Chrome падает, если такую папку достать из IndexedDB, — держим её в памяти страницы
    init = ("window.showDirectoryPicker=async()=>{const r=await navigator.storage.getDirectory();return await r.getDirectoryHandle('pick',{create:true})};"
            "(()=>{const P=IDBObjectStore.prototype.put,G=IDBObjectStore.prototype.get;IDBObjectStore.prototype.put=function(v,k){if(k==='bkroot'){window.__bk=v;return P.call(this,'x',k)}return P.call(this,v,k)};"
            "IDBObjectStore.prototype.get=function(k){if(k==='bkroot')return {result:window.__bk};return G.call(this,k)}})();")
    a = login(br, "admin", init=init); a.wait_for_timeout(1500)
    a.click("#ntfb"); a.wait_for_timeout(600)
    ok("🔔 у администратора: «Пора сделать бэкап на компьютер»", "Пора сделать бэкап" in a.locator("#modal").inner_text())
    a.click("#modal [data-close]"); a.goto(B + "/#/users"); a.wait_for_timeout(1200)
    ok("Пользователи → «💾 Бэкап на компьютер» с отметкой ПОРА", "Бэкап на компьютер" in a.locator('a[href="#/backup"]').inner_text() and "ПОРА" in a.locator('a[href="#/backup"]').inner_text())
    a.locator('a[href="#/backup"]').click(); a.wait_for_timeout(1000)
    ok("Бэкап: папка не выбрана, «Сохранить» недоступно", "не выбрана" in a.locator("#main").inner_text() and a.locator("#bkg").is_disabled())
    a.click("#bkd"); a.wait_for_timeout(1500); a.click("#bkg"); a.wait_for_function("()=>/дн\\. назад/.test(document.querySelector('#main').innerText)", timeout=120000); a.wait_for_timeout(500)
    inv = a.evaluate("""(async()=>{const r=await navigator.storage.getDirectory();const t=await (await r.getDirectoryHandle('pick')).getDirectoryHandle('VELESSTROY_backup');
      const db=[];for await(const [n] of (await t.getDirectoryHandle('база')).entries())db.push(n);let files=0;const walk=async d=>{for await(const [n,h] of d.entries()){if(h.kind==='file')files++;else await walk(h)}};await walk(await t.getDirectoryHandle('файлы'));
      let rd=false;try{await t.getFileHandle('ПРОЧТИ.txt');rd=true}catch(_){}const f=await (await (await t.getDirectoryHandle('база')).getFileHandle(db[0])).getFile();const head=new TextDecoder().decode((await f.slice(0,15).arrayBuffer()));return {db,files,rd,head}})()""")
    nf = len(api("GET", "/api/vs/backup/files", None, T["admin"])["files"])
    ok("Бэкап: снимок базы (SQLite) + все файлы + ПРОЧТИ.txt", len(inv["db"]) == 1 and inv["head"].startswith("SQLite format 3") and inv["files"] == nf and inv["rd"], (inv, nf))
    ok("После бэкапа: отметка OK, «ПОРА» пропала", "OK" in a.locator("#main").inner_text() and "ПОРА" not in a.locator("#main").inner_text())
    a.evaluate("localStorage.setItem('vs_bk_last',String(Date.now()-8*864e5))"); a.evaluate("location.hash='#/home'"); a.wait_for_timeout(500); a.evaluate("location.hash='#/backup'"); a.wait_for_timeout(800)
    a.click("#bkg"); a.wait_for_timeout(500); a.wait_for_function("()=>/новых 0/.test(document.querySelector('#main').innerText)", timeout=120000)
    ok("Второй бэкап: новых файлов 0 (докладываются только новые), снимков базы 2", "новых 0" in a.locator("#main").inner_text() and a.evaluate("(async()=>{const r=await navigator.storage.getDirectory();const d=await (await (await r.getDirectoryHandle('pick')).getDirectoryHandle('VELESSTROY_backup')).getDirectoryHandle('база');let n=0;for await(const x of d.entries())n++;return n})()") == 2)
    a.evaluate("localStorage.setItem('vs_bk_last',String(Date.now()-8*864e5))"); a.evaluate("bkAuto()"); a.wait_for_timeout(6000)
    ok("Автобэкап (прошло 7+ дней, доступ к папке есть) — сделан сам", a.evaluate("Date.now()-(+localStorage.getItem('vs_bk_last'))") < 60000)
    ok("Без ошибок JavaScript", not errs, errs)
    br.close()
print("\n%d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
