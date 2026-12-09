#!/usr/bin/env python3
# VELESSTROY 1.9.97 — popravke posle prave upotrebe (09.12):
# 1) ✉ Pismo sa tabelom iz Yandex / Outlook (svaka ćelija u <p>) — tabela se više ne raspada (УПД ЦБ-2870 + 577 u jednom pismu).
# 2) «📝 Текст из файла» → «→ Заявка текстом» za PDF / foto bez tabele «|» — u folder ide ORIGINALNI fajl (čita ga čitač PDF zajavki).
import json, os, glob, socket, socketserver, threading, time, uuid, subprocess, tempfile, urllib.request, urllib.error, urllib.parse, email
from email.message import EmailMessage
os.environ["no_proxy"] = "*"
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; RES = []; S = str(int(time.time()))[-5:]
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
ADM, KL = user("u97adm", "admin"), user("u97kl", "storekeeper")

# ---------- lažni IMAP ----------
MAILS = []; PASS = "app-pass-97"
class IH(socketserver.StreamRequestHandler):
    def w(self, s): self.wfile.write(s if isinstance(s, bytes) else s.encode()); self.wfile.flush()
    def handle(self):
        self.w("* OK fake IMAP ready\r\n")
        while True:
            ln = self.rfile.readline()
            if not ln: return
            p = ln.decode().strip().split(" "); tag, cmd = p[0], (p[1].upper() if len(p) > 1 else "")
            if cmd == "CAPABILITY": self.w("* CAPABILITY IMAP4rev1\r\n%s OK done\r\n" % tag)
            elif cmd == "LOGIN": self.w(("%s OK logged in\r\n" if (p[3].strip('"') if len(p) > 3 else "") == PASS else "%s NO [AUTHENTICATIONFAILED] Invalid credentials\r\n") % tag)
            elif cmd in ("SELECT", "EXAMINE"): self.w("* %d EXISTS\r\n* OK [UIDVALIDITY 97] ok\r\n%s OK [READ-ONLY] done\r\n" % (len(MAILS), tag))
            elif cmd == "UID" and p[2].upper() == "SEARCH":
                if p[3].upper() == "UID": lo = int(p[4].split(":")[0]); ids = [u for u, _ in MAILS if u >= lo]
                else: ids = [u for u, _ in MAILS]
                self.w("* SEARCH %s\r\n%s OK done\r\n" % (" ".join(map(str, ids)), tag))
            elif cmd == "UID" and p[2].upper() == "FETCH":
                u = int(p[3]); raw = dict(MAILS).get(u)
                if raw: self.w(b"* 1 FETCH (UID %d BODY[] {%d}\r\n" % (u, len(raw)) + raw + b")\r\n")
                self.w("%s OK done\r\n" % tag)
            elif cmd == "LOGOUT": self.w("* BYE\r\n%s OK bye\r\n" % tag); return
            else: self.w("%s BAD unknown\r\n" % tag)
class TS(socketserver.ThreadingTCPServer): allow_reuse_address = True; daemon_threads = True
s0 = socket.socket(); s0.bind(("127.0.0.1", 0)); PORT = s0.getsockname()[1]; s0.close()
srv = TS(("127.0.0.1", PORT), IH); threading.Thread(target=srv.serve_forever, daemon=True).start()
UID = [200]
def add(raw): UID[0] += 1; MAILS.append((UID[0], raw if isinstance(raw, bytes) else raw.encode()))
# tabela kakvu pravi Outlook / Yandex: svaka ćelija u <p class=MsoNormal>, prelomi reda u izvoru između tagova
def outlook_mail(subj, head, rows, plain):
    cell = lambda t, b=False: '<td style="padding:.75pt">\r\n<p class="MsoNormal">' + ("<b>" if b else "") + '<span style="mso-fareast-language:RU">' + t + '<o:p></o:p></span>' + ("</b>" if b else "") + '</p>\r\n</td>\r\n'
    h = ('<html><head><style><!-- p.MsoNormal {margin:0cm} --></style></head><body lang="RU"><div class="WordSection1">\r\n<p class="MsoNormal">' + subj + '<o:p></o:p></p>\r\n'
         '<table class="MsoNormalTable" border="0"><thead><tr>\r\n' + "".join(cell(x, True) for x in head) + '</tr></thead><tbody>\r\n'
         + "".join("<tr>\r\n" + "".join(cell(x) for x in r) + "</tr>\r\n" for r in rows) + '</tbody></table><p class="MsoNormal"><o:p>&nbsp;</o:p></p></div></body></html>')
    m = EmailMessage(); m["From"] = "Йованович Арсение <Yovanovich_A@velesstroy.com>"; m["To"] = "z97@m.local"; m["Subject"] = subj
    m.set_content(plain); m.add_alternative(h, subtype="html"); return m.as_bytes()

r = api("POST", "/api/vs/mail/config", {"on": False, "user": "z97-%s@m.local" % S, "pass": PASS, "host": "127.0.0.1", "port": PORT, "allow": "", "wz": "заявка, zajavka", "wu": "упд, upd", "wf": "чужая"}, ADM)
ok("Podešavanje pošte (test sanduk)", r.get("pass") is True, r)
def check():
    for _ in range(30):
        r = api("POST", "/api/vs/mail/check", {}, KL)
        if r.get("skipped") != "уже читается": return r
        time.sleep(5)
    return r
def mine(): return get("inbox_files", f'by_name = "✉ Почта" && created >= "{T0}"')
T0 = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() - 2))

# ---------- 1) pravo pismo «УПД» (ako postoji) + sintetičko u istom obliku ----------
REAL = H + "upd_mail.eml"
if os.path.exists(REAL): add(open(REAL, "rb").read().replace(b"velesstroy.zajavki@yandex.ru", b"z97@m.local"))
else: print("SKIP pravo pismo: nema " + REAL + " (FIXTURES)")
HD = ["УПД №", "Поставщик", "Материал", "Количество", "Ед. изм."]
add(outlook_mail("УПД " + S, HD, [["ЦБ-9%s от 08.12.2026" % S, "ООО «БЛОК-ЮГ»", "Кольцо стеновое КС20.6", "18,000", "шт"],
                                  ["ЦБ-9%s от 08.12.2026" % S, "ООО «БЛОК-ЮГ»", "Кольцо стеновое КС10.6", "5,000", "шт"],
                                  ["57%s от 04.12.2026" % S, "ООО «КОРПОРАЦИЯ ТЕХНОЛОГИЙ»", "HL 9/1 Переход с ПП на чугун (сталь) DN100", "482,000", "шт"]],
                 "УПД\r\n\r\nУПД №\r\n\r\nПоставщик\r\n\r\nМатериал"))
add(outlook_mail("Заявка " + S, ["№", "Наименование в 1С", "Ед. изм.", "Кол-во"], [["1", "Цемент М500 " + S, "меш", "10"], ["2", "Песок речной", "т", "2,5"]], "Заявка\r\n\r\n№\r\n\r\nНаименование"))
r = check()
ok("Provera: pisma primljena", r.get("mails", 0) >= 2 and not r.get("ignored"), r)
for _ in range(20):
    api("POST", "/api/vs/inbox/next", {}, KL)
    if all(x["status"] in ("ready", "error") for x in mine()): break
    time.sleep(1)
F = mine()
syn = [x for x in F if x["kind"] == "upd" and S in (x.get("note") or "")]
it = api("GET", "/api/vs/inbox/item/" + syn[0]["id"], None, KL) if syn else {}; res = it.get("result") or {}
ok("Sintetičko Outlook pismo «УПД»: tabela ceo red (3 reda, 2 УПД), ne raspada se", it.get("status") == "ready" and res.get("n") == 3 and res.get("nupd") == 2 and "ЦБ-9" + S in res.get("number", ""), res)
if os.path.exists(REAL):
    rl = [x for x in F if x["kind"] == "upd" and S not in (x.get("note") or "")]
    rr = (api("GET", "/api/vs/inbox/item/" + rl[0]["id"], None, KL).get("result") or {}) if rl else {}
    ok("PRAVO pismo 09.12 (ЦБ-2870 БЛОК-ЮГ + 577 КОРПОРАЦИЯ ТЕХНОЛОГИЙ): 9 redova, 2 УПД", rr.get("n") == 9 and rr.get("nupd") == 2 and "ЦБ-2870" in rr.get("number", "") and "БЛОК-ЮГ" in rr.get("seller", ""), rr)
zz = [x for x in F if x["kind"] == "zay" and S in (x.get("note") or "")]
zr = api("GET", "/api/vs/inbox/item/" + zz[0]["id"], None, KL) if zz else {}
ok("Outlook pismo «Заявка» sa tabelom u <p>: «Заявка текстом» → 2 pozicije", zr.get("status") == "ready" and len((zr.get("result") or {}).get("items", [])) == 2, zr.get("status"))
# «Чужая»: redovi kao pasusi
m = EmailMessage(); m["From"] = "yovanovich_a@velesstroy.com"; m["To"] = "z97@m.local"; m["Subject"] = "Чужая " + S
m.set_content("x"); m.add_alternative('<html><body><p class="MsoNormal">Заявка 7015:<o:p></o:p></p>\r\n<p class="MsoNormal">Основит - 20 меш<o:p></o:p></p>\r\n<p>7015 2 3</p></body></html>', subtype="html")
# (bez <td> uzima se text/plain — kao i ranije; proveravamo da HTML bez tabele ne kvari ništa)
add(m.as_bytes()); r = check()
fg = [x for x in get("inbox_files", f'kind = "fgn" && created >= "{T0}"')]
ok("«Чужая» pismo i dalje radi (HTML bez tabele ne smeta)", len(fg) == 1, r)

# ---------- 2) «→ Заявка текстом» za PDF i foto ----------
UP = "/mnt/user-data/uploads/"
F7137 = (glob.glob(UP + "4635c867-*.pdf") + glob.glob(H + "7137*.pdf"))[0]
j = api("POST", "/api/vs/totext", None, KL, files={"f": ("7137_НЭЛТ1.pdf", open(F7137, "rb").read(), "application/pdf")})
ok("PDF 7137 → tekst (kao 1.9.96)", j.get("how") == "текст из PDF", {k: v for k, v in j.items() if k != "text"})
z = api("POST", "/api/vs/totext/zay", {"id": j.get("id"), "text": j.get("text")}, KL)
ok("«→ Заявка текстом» za PDF: u folder ide ORIGINALNI PDF, № 7137 iz imena", z.get("file") is True and str(z.get("number", "")).startswith("7137"), z)
rec = api("GET", "/api/collections/inbox_files/records/" + z.get("id", "x"), None, SU)
ok("…u folderu je .pdf (ne .txt), ime fajla kao original", rec.get("file", "").lower().endswith(".pdf") and rec.get("name") == "7137_НЭЛТ1.pdf", (rec.get("file"), rec.get("name")))
for _ in range(60):
    api("POST", "/api/vs/inbox/next", {}, KL); it = api("GET", "/api/vs/inbox/item/" + z["id"], None, KL)
    if it.get("status") in ("ready", "error"): break
    time.sleep(2)
ok("ukrštanje čitač PDF zajavki: 7137 → «Ждут подтверждения», № 7137, 2 pozicije kabla (ranije: «не найдено ни одной позиции»)", it.get("status") == "ready" and ((it.get("result") or {}).get("header") or {}).get("number") == "7137" and len((it.get("result") or {}).get("items", [])) == 2, (it.get("status"), it.get("error")))
TMP = tempfile.mkdtemp(); subprocess.run(["pdftoppm", "-r", "120", "-jpeg", "-singlefile", F7137, TMP + "/p"], check=True)
j2 = api("POST", "/api/vs/totext", None, KL, files={"f": ("Заявка 7137 фото.jpg", open(TMP + "/p.jpg", "rb").read(), "image/jpeg")})
z2 = api("POST", "/api/vs/totext/zay", {"id": j2.get("id"), "text": j2.get("text")}, KL)
rec2 = api("GET", "/api/collections/inbox_files/records/" + z2.get("id", "x"), None, SU)
ok("Foto zajavke → u folder ide originalna slika (.jpg), ne tekst", z2.get("file") is True and rec2.get("file", "").lower().endswith(".jpg"), (z2, rec2.get("file")))
api("POST", "/api/vs/inbox/delete", {"id": z2.get("id")}, KL)
TT = "Заявка № 99%s\n№ | Наименование в 1С | Ед. изм. | Кол-во\n1 | Цемент М500 | меш | 10\n2 | Песок | т | 3" % S
z3 = api("POST", "/api/vs/totext/zay", {"id": j.get("id"), "text": TT}, KL)
ok("Ako u polju stoji tabela sa «|» (ispravljena / iz DeepSeek-a) — ide tekstom kao do sada", not z3.get("file") and z3.get("number") == "99" + S, z3)

# ---------- 2b) «Чужая» kao na papiru: broj zahteva, ispod «1. 100 м2», «2. 200 шт» ----------
NN = "70" + S
rq = api("POST", "/api/vs/request/create", {"number": NN, "object": "ОП Марина", "recipient": "Прораб " + S, "handed": True,
    "items": [{"material": "Геотекстиль 500", "qty_ordered": "500", "unit": "м2"}, {"material": "Дюбель 8х60", "qty_ordered": "1000", "unit": "шт"}, {"material": "Сетка", "qty_ordered": "50", "unit": "м2"}]}, KL)
RID = rq.get("request"); IT = sorted(get("request_items", f"request='{RID}'"), key=lambda x: x["sort"])
PAPER = f"Чужая\n{NN}\n1. 100 м2\n2. 200 шт"
pv = api("POST", "/api/vs/foreign/preview", {"text": PAPER}, KL); rows = pv.get("rows", [])
ok("«Чужая» kao na papiru: broj zahteva u svom redu, «1. 100 м2», «2. 200 шт» → 2 reda, poz. 1 i 2", pv.get("ok") == 2 and pv.get("bad") == 0 and [(x.get("pos"), x.get("qty")) for x in rows] == [(1, 100), (2, 200)] and not any(x.get("warn") for x in rows), rows)
pv = api("POST", "/api/vs/foreign/preview", {"text": f"Чужая {NN}\n1) 10 м²\n3 5\n2. 7 м2"}, KL); rows = pv.get("rows", [])
ok("Varijante: «Чужая 7015» u jednom redu, «1) 10 м²», «3 5»; jedinica se ne slaže (м2 / шт) → upozorenje, ne zabrana", pv.get("ok") == 3 and [(x.get("pos"), x.get("qty")) for x in rows] == [(1, 10), (3, 5), (2, 7)] and "единицы" in (rows[2].get("warn") or "") and not rows[0].get("warn"), rows)
iss0 = [x["qty_issued"] for x in sorted(get("request_items", f"request='{RID}'"), key=lambda x: x["sort"])]
ok("Pre «Записать выдачу» ništa nije skinuto", iss0 == [0, 0, 0], iss0)
j = api("POST", "/api/vs/foreign/issue", {"text": PAPER, "keeper": "Петров К.", "date": time.strftime("%Y-%m-%d")}, KL)
iss1 = [x["qty_issued"] for x in sorted(get("request_items", f"request='{RID}'"), key=lambda x: x["sort"])]
ok("Posle «Записать выдачу»: skinuto 100 м2 i 200 шт", len(j.get("rows", [])) == 2 and iss1 == [100, 200, 0], (j.get("_msg"), iss1))
old = api("POST", "/api/vs/foreign/preview", {"text": f"{NN} 3 4\nзаявка {NN} поз 3 кол 2\nЗаявка {NN}:\nСетка - 1"}, KL)
ok("Stari zapisi rade kao ranije («7015 3 4», «заявка … поз … кол», «Заявка 7015:» + materijal)", old.get("ok") == 3, old.get("rows"))

# ---------- 3) UI: УПД iz pisma → prijem sa 2 УПД po redu ----------
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(viewport={"width": 1280, "height": 900}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.fill("#li", "u97kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    pg.goto(B + "/#/inbox/upd"); pg.wait_for_timeout(2500)
    pg.click(f'[data-inbok="{syn[0]["id"]}"]'); pg.wait_for_timeout(3000)
    tun = pg.inner_text("#tun") if pg.query_selector("#tun") else ""
    ok("UI: potvrda УПД iz Outlook pisma → «Новая приёмка»: УПД ЦБ-9…, 2 poz., «ещё 1 УПД в очереди»", ("ЦБ-9" + S) in tun and "2 поз." in tun and "ещё 1 УПД в очереди" in tun, tun[:500])
    ok("…količina 18,000 → 18", "18" in pg.evaluate("[...document.querySelectorAll('#tun input')].map(x=>x.value).join(' ')"), "")
    ok("UI: bez grešaka JavaScript", not errs, errs)
    br.close()
api("POST", "/api/vs/mail/forget", {}, ADM)
srv.shutdown()
print("\nИТОГ 1.9.97: %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
