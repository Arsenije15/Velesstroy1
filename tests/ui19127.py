#!/usr/bin/env python3
# VELESSTROY 1.9.127 — popravke 1.9.126: original samo za poslednjih 30 (tekst ostaje do 200), paket najviše 200 000 znakova + upozorenje u prozoru.
import json, os, glob, time, uuid, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; RES = []
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None, files=None):
    h = {"Authorization": tok} if tok else {}; data = None
    if files:
        bnd = uuid.uuid4().hex; parts = []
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
KL = user("t127kl", "storekeeper")
def up(content, name, ct, tok=KL): return api("POST", "/api/vs/totext", None, tok, files={"f": (name, content, ct)})
# 1) 210 malih fajlova → ostaje 200, original samo kod 30, tekst kod svih
t0 = time.time()
for i in range(210): up(("строка %d · УПД %d" % (i, 6000 + i)).encode(), "m%03d.txt" % i, "text/plain")
ALL = get("totext_jobs", "id != ''"); allp = []
pg_ = 1
while True:
    x = api("GET", f"/api/collections/totext_jobs/records?perPage=500&page={pg_}&fields=id,fname,file,text", None, SU); allp += x.get("items", [])
    if pg_ >= x.get("totalPages", 1): break
    pg_ += 1
ok("Posle 210 fajlova čuva se tačno 200 (najstariji obrisani)", len(allp) == 200 and not any(r["fname"] in ("m000.txt", "m009.txt") for r in allp), (len(allp), round(time.time() - t0)))
wf = [r for r in allp if r["file"]]
ok("Original (fajl) samo kod poslednjih 30", len(wf) == 30 and all(r["fname"] >= "m180.txt" for r in wf), (len(wf), sorted(r["fname"] for r in wf)[:3]))
ok("Tekst ostaje i kod starih (bez originala)", all(r["text"].strip() for r in allp), [r["fname"] for r in allp if not r["text"].strip()][:5])
old = next(r for r in allp if r["fname"] == "m050.txt")
pk = api("POST", "/api/vs/toclaude/pack", {"ids": [old["id"]]}, KL)
ok("Ukrštanje: stari fajl (bez originala) ulazi u paket za Claude", "УПД 6050" in pk.get("text", ""), pk)
z = api("POST", "/api/vs/totext/zay", {"id": old["id"], "text": "Заявка: болт М16 — 10 шт"}, KL)
ok("Ukrštanje: «→ Заявка текстом» za stari fajl ide tekstom (bez greške)", not z.get("_err") and not z.get("file"), z)
# 2) paket > 200 000 znakova se seče
big = ("Кабель ВВГнг 3х2,5 — 100 м; " * 9000).encode()   # ~250 000 знаков
bj = up(big, "огромный.txt", "text/plain"); sm = up("малый файл УПД 777".encode(), "малый.txt", "text/plain")
pk = api("POST", "/api/vs/toclaude/pack", {"ids": [sm["id"], bj["id"]]}, KL)
tx = pk.get("text", "")
ok("Paket > 200 000 znakova: odsečen sa oznakom, javlja «cut»", pk.get("cut") == 2 and 190000 <= pk.get("chars", 0) <= 200400 and "[обрезано" in tx, {k: v for k, v in pk.items() if k != "text"})
ok("Fajl koji nije stao nije izgubljen tiho: «малый.txt · НЕ ВОШЁЛ — отправьте отдельным пакетом»", "малый.txt · НЕ ВОШЁЛ" in tx, tx[-300:])
pk2 = api("POST", "/api/vs/toclaude/pack", {"ids": [sm["id"]]}, KL)
ok("Isti mali fajl posebno — ulazi ceo", pk2.get("cut") == 0 and "УПД 777" in pk2.get("text", ""), {k: v for k, v in pk2.items() if k != "text"})
# 3) prozor: upozorenje
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 390, "height": 860}).new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "t127kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.evaluate("()=>toClaude()"); pg.wait_for_selector("#tcl [data-id]", timeout=20000)
    pg.click("#tcnone"); pg.check(f'[data-id="{sm["id"]}"]'); pg.wait_for_timeout(300)
    t1 = pg.inner_text("#tcsum")
    pg.check(f'[data-id="{bj["id"]}"]'); pg.wait_for_timeout(300); t2 = pg.inner_text("#tcsum")
    ok("Mali paket — bez upozorenja; veliki — «⚠ Больше 200 000 знаков… частями»", "200 000" not in t1 and "частями" in t2, (t1, t2))
    ok("Bez JS grešaka", not errs, errs[:3])
    br.close()
print("\nИТОГ 1.9.127: %d/%d passed" % (sum(1 for _, c in RES if c), len(RES)))
