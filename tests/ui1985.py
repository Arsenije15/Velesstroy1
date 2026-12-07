#!/usr/bin/env python3
# VELESSTROY 1.9.85 — фото позиции везде, где эта заявка (у позиции, «Фото по заявке», машина с этой позицией — и сборная из другой заявки),
# без копий; удалили — пропало везде. Подсказки материала в новой заявке — из МПЗ и оперативки. MarkItDown в venv. CLAUDE.md + skill.
import json, os, io, re, time, uuid, base64, subprocess, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
REPO = os.environ.get("R", "/home/claude/arsenije15/velesstroy1")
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
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:500]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
def one(col, i): return api("GET", f"/api/collections/{col}/records/{i}", None, SU)
KL = T["kl"]; KLID = json.loads(base64.urlsafe_b64decode(KL.split(".")[1] + "==="))["id"]
def jpg(c): b = io.BytesIO(); Image.new("RGB", (80, 60), c).save(b, "JPEG"); return b.getvalue()
def mk(no, items):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Получатель " + S, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, KL)
    rid = r.get("request"); return rid, sorted(get("request_items", f"request='{rid}'"), key=lambda x: x["sort"])
# ---------- 1) фото позиции — везде, где заявка ----------
RA, IA = mk("Ф85-" + S, [("Кирпич М150 " + S, 500, "шт"), ("Цемент М500 " + S, 10, "меш")])
RB, IB = mk("Ф86-" + S, [("Арматура А500С 12 " + S, 2, "т")])
P1 = api("POST", "/api/collections/request_files/records", {"request": RA, "item": IA[0]["id"], "kind": "item", "uploaded_by": KLID}, KL, files={"file": ("poz1.jpg", jpg("red"), "image/jpeg")})
sh = api("POST", "/api/vs/shipment/create", {"request": "", "lines": [{"item": IA[0]["id"], "qty": "100"}, {"item": IB[0]["id"], "qty": "1"}], "steps": [], "vehicle": "Сборная " + S, "driver": "Иванов"}, KL)
SID = sh.get("shipment") or sh.get("id")
ok("Подготовка: фото позиции «Кирпич» (Ф85) + сборная машина (Кирпич из Ф85, Арматура из Ф86)", P1.get("id") and SID, (P1, sh))
cp = get("request_files", f"src='{P1.get('id')}'")
ok("Файл не копируется (копий фото позиции нет)", not cp, cp)
errs = []
def info(pg, rid, fid):
    pg.goto(B + "/#/request/" + rid); pg.wait_for_timeout(2600)
    return pg.evaluate("""(fid)=>{const has=el=>el?[...el.querySelectorAll('img')].filter(i=>i.src.includes(fid)).length:0;
      const h=[...document.querySelectorAll('#main h2')].find(x=>x.textContent.startsWith('Фото по заявке'));const gal=h?h.nextElementSibling:null;
      const card=[...document.querySelectorAll('#main .card')].find(c=>c.querySelector('[data-shpto]')||(c.querySelector('.name')&&c.querySelector('.name').textContent.includes('Сборная')));
      const pos=[...document.querySelectorAll('#main .card.res')].filter(c=>c.querySelector('[data-mfl]'));
      return {head:h?h.textContent:'',gal:has(gal),galtxt:gal?gal.innerText:'',ship:has(card),shiptxt:card?card.innerText:'',pos:pos.map(c=>has(c))}}""", fid)
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    a = info(pg, RA, P1.get("id", "x"))
    ok("Ф85: фото у позиции «Кирпич» — 1 раз (у «Цемента» нет)", a["pos"][:2] == [1, 0], a)
    ok("Ф85: «Фото по заявке (1)» — «📷 Фото позиций» с подписью «Поз. 1 · Кирпич М150»", a["head"].startswith("Фото по заявке (1)") and a["gal"] == 1 and ("Поз. 1 · Кирпич М150 " + S) in a["galtxt"], a)
    ok("Ф85: на машине «Сборная» — «📷 Фото позиций на этой машине (1)», подпись «№ Ф85-… · Кирпич», один раз", a["ship"] == 1 and "Фото позиций на этой машине (1)" in a["shiptxt"] and ("№ Ф85-" + S + " · Кирпич") in a["shiptxt"], a)
    b = info(pg, RB, P1.get("id", "x"))
    ok("Ф86 (другая заявка той же машины): фото «Кирпича» на карточке машины видно; в «Фото по заявке» Ф86 его нет", b["ship"] == 1 and b["gal"] == 0 and b["pos"] == [0], b)
    # перекрёстно: печать с фото и пропуск с фото этой машины — фото позиции на месте
    pg.evaluate(f"printClosed(['{RA}'])"); pg.wait_for_timeout(2500)
    pr = pg.evaluate("document.querySelector('#prt')?document.querySelector('#prt').innerHTML:''")
    ok("Перекрёстно: 🖨 «Печать с фото» Ф85 — фото позиции у «Кирпича»", P1.get("id", "x") in pr, len(pr))
    pg.evaluate("document.querySelector('#prt')&&document.querySelector('#prt').remove()"); pg.wait_for_timeout(300)
    # удалить в «Фото по заявке» → пропадает и у позиции, и на машине (и в Ф86)
    info(pg, RA, P1.get("id", "x"))
    h = pg.locator("#main h2", has_text="Фото по заявке")
    pg.locator(f'[data-iph] [data-fdel="{P1.get("id","x")}"]').first.click(); pg.wait_for_timeout(2500)
    if pg.locator("#modal").count():
        if pg.locator("#modal textarea, #modal input[type=text]").count(): pg.locator("#modal textarea, #modal input[type=text]").first.fill("лишнее фото " + S)
        if pg.locator("#modal button.p, #modal button.r").count(): pg.locator("#modal button.p, #modal button.r").first.click(); pg.wait_for_timeout(2000)
    gone = one("request_files", P1.get("id", "x")).get("_err") == 404
    a2 = info(pg, RA, P1.get("id", "x")); b2 = info(pg, RB, P1.get("id", "x"))
    ok("Удалил ✕ в «Фото по заявке» → файла нет; пропало у позиции, в галерее, на машине (и в Ф86)", gone and a2["pos"][:1] == [0] and a2["gal"] == 0 and a2["ship"] == 0 and b2["ship"] == 0, (gone, a2, b2))
    # ---------- 2) подсказки материала из МПЗ и оперативки ----------
    api("POST", "/api/collections/mpz_stock/records", {"name": "Прокладка паронитовая плоская фланцевая ПОН-Б-100-1,6 М" + S, "unit": "шт", "qty_end": 12, "warehouse": "Основной", "search_lc": ("прокладка паронитовая плоская фланцевая пон-б-100-1,6 м" + S)}, SU)
    api("POST", "/api/collections/oper_rows/records", {"pid": "84-" + S, "name_1c": "Фланец плоский стальной 159 О" + S, "unit": "шт", "qty": 8, "search_lc": ("84-" + S + " фланец плоский стальной 159 о" + S)}, SU)
    pg.goto(B + "/#/requests"); pg.wait_for_timeout(1500)
    pg.evaluate("requestForm()"); pg.wait_for_timeout(1200)
    rw = pg.locator("[data-row]").first; mi = rw.locator('[data-k="material"]')
    mi.click(); mi.type("паронит 100 м" + S, delay=20); pg.wait_for_timeout(1800)
    sp = pg.locator(".sugpop").inner_text() if pg.locator(".sugpop").count() else ""
    ok("Новая заявка: «паронит 100» (слова в любом порядке) → подсказка из МПЗ «Прокладка паронитовая … ПОН-Б-100-1,6», «МПЗ · остаток 12 шт»", "Прокладка паронитовая плоская фланцевая ПОН-Б-100-1,6" in sp and "МПЗ" in sp and "остаток 12 шт" in sp, sp)
    pg.locator(".sugpop .sgi", has_text="Прокладка паронитовая").first.dispatch_event("mousedown"); pg.wait_for_timeout(400)
    ok("…выбрал → материал и единица «шт» подставлены", mi.input_value() == "Прокладка паронитовая плоская фланцевая ПОН-Б-100-1,6 М" + S and rw.locator('[data-k="unit"]').input_value() == "шт", (mi.input_value(), rw.locator('[data-k="unit"]').input_value()))
    mi.fill(""); mi.type("159 фланец о" + S, delay=20); pg.wait_for_timeout(1800)
    sp2 = pg.locator(".sugpop").inner_text() if pg.locator(".sugpop").count() else ""
    ok("«159 фланец» → из оперативки «Фланец плоский стальной 159», метка «Оперативка», PID", "Фланец плоский стальной 159 О" + S in sp2 and "Оперативка" in sp2 and "PID 84-" + S in sp2, sp2)
    mi.press("ArrowDown"); mi.press("Enter"); pg.wait_for_timeout(300)
    ok("…стрелка + Enter тоже выбирает", mi.input_value() == "Фланец плоский стальной 159 О" + S, mi.input_value())
    pg.click("#modal [data-close]"); pg.wait_for_timeout(400)
    # перекрёстно: туннель новой заявки — та же подсказка
    pg.click("#rqNew"); pg.wait_for_timeout(1200); pg.click("#tunsk"); pg.wait_for_timeout(400); pg.fill("#tn", "П85-" + S); pg.click("#tunok"); pg.wait_for_timeout(600)
    tm = pg.locator('[data-tr] [data-k="material"]').first; tm.click(); tm.type("паронит м" + S, delay=20); pg.wait_for_timeout(1800)
    sp3 = pg.locator(".sugpop").inner_text() if pg.locator(".sugpop").count() else ""
    ok("Перекрёстно: туннель «Новая заявка», шаг «Позиции» — та же подсказка из МПЗ", "Прокладка паронитовая" in sp3 and "МПЗ" in sp3, sp3)
    pg.evaluate("tunClose(true)"); pg.wait_for_timeout(300)
    ok("Ошибок JS нет", not errs, errs[:3])
    br.close()
# ---------- 3) MarkItDown в отдельном окружении (venv) ----------
from openpyxl import Workbook
wb = Workbook(); ws = wb.active; ws.title = "Склад"; ws.append(["Материал", "Кол-во"]); ws.append(["Паронит " + S, 5]); wb.save("/tmp/md85.xlsx")
def md(env): return subprocess.run(["python3", "-I", REPO + "/pb_hooks/to_md.py", "/tmp/md85.xlsx"], capture_output=True, timeout=300, env=dict(os.environ, **env)).stdout.decode()
if os.path.exists("/tmp/mdv/bin/python3"):
    o1 = md({"VS_NO_SYS_MD": "1", "VS_MD_VENV": "/tmp/mdv/bin/python3"})
    ok("to_md.py: системного MarkItDown нет → берёт из окружения программы (venv): таблица «Паронит»", ("Паронит " + S) in o1 and "| --- |" in o1, o1[:200])
o2 = md({"VS_NO_SYS_MD": "1", "VS_MD_VENV": "/nonexistent/python3"})
ok("to_md.py: ни системного, ни venv → встроенное чтение, как раньше", ("Паронит " + S) in o2 and "|---|" in o2, o2[:200])
ins = open(REPO + "/install.sh", encoding="utf-8").read()
ok("install.sh: MarkItDown ставится в $APP/venv (PEP 668), синтаксис bash в порядке", '"$APP/venv/bin/python3" -m pip install' in ins and "python3 -m venv" in ins and subprocess.run(["bash", "-n", REPO + "/install.sh"]).returncode == 0, "")
# ---------- 4) CLAUDE.md + skill ----------
cm = open(REPO + "/CLAUDE.md", encoding="utf-8").read() if os.path.exists(REPO + "/CLAUDE.md") else ""
sk = open(REPO + "/.claude/skills/objava-verzije/SKILL.md", encoding="utf-8").read() if os.path.exists(REPO + "/.claude/skills/objava-verzije/SKILL.md") else ""
ok("CLAUDE.md: srpski, komanda ažuriranja, pun lanac, test ukrštanja, «Nije testirano», večernji rad", all(x in cm for x in ["cd /root/velesstroy && git pull && bash install.sh", "regresioni lanac", "ukrštanja", "Nije testirano", "Danju"]), cm[:200])
ok("Skill «objava-verzije» (frontmatter name/description, postupak objave)", sk.startswith("---\nname: objava-verzije\ndescription:") and "Nije testirano" in sk, sk[:120])
leak = subprocess.run(["grep", "-rIl", "github_" + "pat_", REPO, "--exclude-dir=.git"], capture_output=True).stdout.decode().strip()
ok("Token nigde u repou (ni u CLAUDE.md, ni u skillu)", not leak, leak)
n_ok = sum(1 for _, c in RES if c)
print(f"ИТОГ: {n_ok}/{len(RES)} passed", flush=True)
