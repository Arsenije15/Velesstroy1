#!/usr/bin/env python3
# VELESSTROY 1.9.129 — «🔍 Сверка дня» (дневник ↔ выдачи, пропуска, фото, УПД) и «📄 Из PDF (много УПД)» в «📥 УПД за день».
# Фикстура: upd_multi11.pdf (11 стр.: дубль ЭДО, перевёрнутая ТОРГ-12, 1812 без строки, 9956/9911 одинаковые). Ukrštanje: чужие заявки, кнопки → карточка, 🔔-ссылка.
import re, json, os, subprocess, time, urllib.request, urllib.error, urllib.parse, zipfile, glob
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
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
ADM, KL = user("m129adm", "admin"), user("m129kl", "storekeeper")
ADMID = get("users", 'username = "m129adm"')[0]["id"]
from PIL import Image
IMG = "/tmp/m129.jpg"; Image.new("RGB", (200, 150), (40, 120, 200)).save(IMG)
def upfile(col, fields, fkey):
    a = ["curl", "-s", "--noproxy", "*", "-H", "Authorization: " + SU]
    for k, v in fields.items(): a += ["-F", f"{k}={v}"]
    a += ["-F", f"{fkey}=@{IMG}", B + f"/api/collections/{col}/records"]
    return json.loads(subprocess.run(a, capture_output=True, text=True).stdout or "{}")
import random
BASE = random.randint(100000, 899000)
N = {k: str(BASE + i) for i, k in enumerate(["ok", "noissue", "nopass", "plan", "extra", "foreign", "nophoto"])}
UNK = str(BASE + 50)
def req(no, keeper=""):
    return api("POST", "/api/collections/requests/records", {"number": no, "number_norm": no, "status": "open", "object": "Корпус 1", "recipient": "Иванов", "created_by": ADMID, "keeper": keeper}, SU)
R = {k: req(v, keeper="Петров" if k == "foreign" else "") for k, v in N.items()}
for k in R: api("POST", "/api/collections/request_items/records", {"request": R[k]["id"], "material": "Труба 57", "qty_ordered": 10, "qty_issued": 0, "unit": "шт"}, SU)
def issue(k): return api("POST", "/api/collections/activity_log/records", {"user": ADMID, "user_name": "m129adm", "action": "request_issue", "entity": "requests", "entity_id": R[k]["id"], "summary": "Заявка № " + N[k] + ": выдано"}, SU)
for k in ("ok", "nopass", "extra", "nophoto"): issue(k)
api("POST", "/api/collections/foreign_issues/records", {"request": R["foreign"]["id"], "number": N["foreign"], "material": "Труба 57", "qty": 2, "unit": "шт", "by": ADMID}, SU)
for k in ("ok", "nophoto"): api("POST", "/api/collections/passes/records", {"request": R[k]["id"], "request_no": N[k], "status": "confirmed"}, SU)
upfile("request_files", {"request": R["ok"]["id"], "kind": "shipment", "uploaded_by": ADMID}, "file")
U1 = api("POST", "/api/collections/upd_docs/records", {"number": "УТ-" + N["ok"][-4:], "date": "2026-12-21", "supplier": "СтройАльянс", "status": "new", "uploaded_by": ADMID}, SU)
UPD_MISS = "СТ-" + N["plan"][-5:] + "/1"
TXT = [f"план: отправить по {N['plan']} и {N['ok']}, завтра {N['noissue']}",
       f"poslao {N['ok']} Монтаж 6 шт, 1,2 т",
       f"отправил по заявке {N['noissue']} две машины в 12:30 21.12.2026",
       f"izdao {N['nopass']} 9 kom; otišlo {N['nophoto']}",
       f"отдал чужую {N['foreign']}",
       f"primio upd YT-{N['ok'][-4:]} od СтройАльянс, принял УПД {UPD_MISS} Эверест",
       f"отправил по заявке {UNK} — нет в программе, длина 1450 мм, 2026 год"]
for t in TXT: api("POST", "/api/collections/work_log/records", {"text": t, "by": ADMID}, SU)
import datetime
def day():
    a = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=2); b = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1)
    return a.strftime("%Y-%m-%d %H:%M:%S"), b.strftime("%Y-%m-%d %H:%M:%S")
f, t = day()
j = api("GET", f"/api/vs/diary/check?from={q(f)}&to={q(t)}", None, KL)
ok("Odgovor za kladovщika", "reqs" in j and j.get("entries", 0) >= 7, j)
st = {x["no"]: x for x in j.get("reqs", [])}
g = lambda k: (st.get(N[k]) or {}).get("status")
ok("✅ poslao + izdavanje + propusk + foto → ok", g("ok") == "ok", st.get(N["ok"]))
ok("❌ «отправил», izdavanja nema → no_issue", g("noissue") == "no_issue" and st[N["noissue"]]["said"] == "sent", st.get(N["noissue"]))
ok("⚠ izdato bez propuska (srpski «izdao») → no_pass", g("nopass") == "no_pass", st.get(N["nopass"]))
ok("⚠ izdato + propusk, nema foto → no_photo", g("nophoto") == "no_photo", st.get(N["nophoto"]))
ok("🕓 samo u planu → plan_open", g("plan") == "plan_open", st.get(N["plan"]))
ok("Tuđa zajavka: izdavanje iz «Чужие» se računa (bez propuska / foto)", g("foreign") == "ok", st.get(N["foreign"]))
ok("❓ «по заявке» broj koga nema u programu → unknown", (st.get(UNK) or {}).get("status") == "unknown", st.get(UNK))
ok("Ne hvata količine / dimenzije / godine / vreme / datum (6 шт, 1450 мм, 2026, 12:30)", not any(n in st for n in ("6", "1450", "2026", "1230", "2112")), list(st))
up = {x["no"]: x for x in j.get("upds", [])}
ok("УПД «upd YT-…» (latinica) = УТ-… u programu → zaveden", any(v["status"] == "ok" and v["upd"] == U1["id"] for v in up.values()), up)
ok("УПД koga nema → ❌ no_upd", (up.get(UPD_MISS) or {}).get("status") == "no_upd", up)
ok("U programu izdato, u dnevniku ni reči → «extra»", any(x["no"] == N["extra"] for x in j.get("extra", [])), j.get("extra"))
ok("Broj problema (bad) ≥ 5", j.get("bad", 0) >= 5, j.get("bad"))
ok("Loš dan → 400", api("GET", "/api/vs/diary/check?from=x&to=y", None, KL).get("_err") == 400)
VW = user("m129vw", "viewer")
ok("Gledalac ne može", api("GET", f"/api/vs/diary/check?from={q(f)}&to={q(t)}", None, VW).get("_err") in (401, 403))

from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1200, "height": 1000}, accept_downloads=True).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "m129adm"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/wlog/check"); pg.wait_for_selector("#wlchk", timeout=15000)
    pg.wait_for_function("()=>/Записей в дневнике/.test((document.getElementById('wlchk')||{}).innerText||'')", timeout=30000)
    tx = pg.inner_text("#wlchk")
    ok("«#/wlog/check» (iz 🔔) sam pokreće proveru", "не заведено" in tx, tx[:300])
    ok("Ekran: ❌ sa dugmetom «✍ Выдача» i ⚠ «🎫 Пропуск», «📥 Принять» za УПД", "✍ Выдача" in tx and "🎫 Пропуск" in tx and "📥 Принять" in tx, tx[:600])
    pg.click(f'#wlchk a[href="#/request/{R["noissue"]["id"]}"]'); pg.wait_for_timeout(2500)
    ok("«✍ Выдача» otvara karticu te zajavke", R["noissue"]["id"] in pg.url, pg.url)
    # «📄 Из PDF (много УПД)»
    pg.goto(B + "/#/updday"); pg.wait_for_selector("#udxpdf", state="attached", timeout=15000)
    pg.set_input_files("#udxpdf", os.path.join(os.environ.get("FX", "/home/claude/pbtest"), "upd_multi11.pdf"))
    pg.wait_for_function("()=>/страниц\\s*11/.test((document.getElementById('udxps')||{}).innerText||'')||/red/.test((document.querySelector('#udxps .banner')||{}).className||'')", timeout=900000, polling=3000)
    mt = pg.inner_text("#udxps"); ut = pg.input_value("#udt")
    ok("Iz PDF-a 11 strana: УПД 4 (016/33684, 1812, 9956, 9911), dubl preskočen", "УПД 4" in mt and "дубли пропущены" in mt, mt[:500])
    ok("1812: «сумма … ≠ «Всего к оплате»» — upozorenje", "1812" in mt and "Всего к оплате" in mt, mt[:800])
    ok("9956 / 9911: «не дубль ли поставки?»", "не дубль ли поставки" in mt, mt[:900])
    ok("Okrenuta ТОРГ-12 → «👁 … посмотрите глазами: стр. … 7»", re.search(r"посмотрите глазами: стр\. [\d, ]*\b7\b", mt), mt[-500:])
    ok("Tekst «УПД за день» popunjen, kolona «Файл» sa stranama", ut.startswith("УПД №\tДата УПД") and "upd_multi11.pdf стр. 1-2" in ut and "upd_multi11.pdf стр. 8-9" in ut, ut[:300])
    rows = pg.evaluate("()=>UD.rows.map(g=>[g.upd,g.items.length,g.pg,(UD.files[0]||{}).name])")
    ok("Lista za «✅ Принять»: 4 УПД, svaki sa svojim stranama PDF-a", len(rows) == 4 and all(r[3] == "upd_multi11.pdf" and r[2] for r in rows), rows)
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()
G = open(os.environ.get("R", "/home/claude/vs_snap") + "/pb_hooks/ai_guide.md", encoding="utf-8").read()
ok("Priručnik: «Сверка дня» i «Из PDF (много УПД)»", "🔍 Сверка дня — дневник ↔ программа (1.9.129)" in G and "📄 Из PDF (много УПД) — в «📥 УПД за день» (1.9.129)" in G)
print("\nИТОГ 1.9.129: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
