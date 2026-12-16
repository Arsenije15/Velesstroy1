#!/usr/bin/env python3
# VELESSTROY 1.9.116 — заявка другой формы (НЭЛТ: две колонки наименований, электронный PDF): «＋ Чужая заявка» / «Заполнить со скана»
# читает её тем же разбором, что «📄 Из PDF»; письмо «Чужая» с PDF во вложении → чужая заявка в папку «Заявки» (🤝, кладовщик в форме),
# текст письма без № заявки («чуж») — в выдачу НЕ попадает. Ukrštanje: старое «Чужая» текстом (строки выдачи) работает как раньше.
import json, os, socket, socketserver, threading, time, urllib.request, urllib.error, urllib.parse
from email.message import EmailMessage
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_body": t, "_msg": j.get("message", "")}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def one(col, id_): return api("GET", f"/api/collections/{col}/records/{id_}", None, SU)
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]

ADM, KL = user("m116adm", "admin"), user("m116kl", "storekeeper")
# ---------- лажный IMAP (как в ui1994m) ----------
MAILS = []; PASS = "app-pass-95"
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
            elif cmd in ("SELECT", "EXAMINE"): self.w("* %d EXISTS\r\n* OK [UIDVALIDITY 116] ok\r\n%s OK [READ-ONLY] done\r\n" % (len(MAILS), tag))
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
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
UID = [100]
def mail(frm, subj, text="", att=()):
    UID[0] += 1; m = EmailMessage(); m["From"] = frm; m["To"] = "z95@m.local"; m["Subject"] = subj; m.set_content(text or "см. вложение")
    for fn, data, mt in att: m.add_attachment(data, maintype=mt.split("/")[0], subtype=mt.split("/")[1], filename=fn)
    MAILS.append((UID[0], m.as_bytes())); return UID[0]
def check():
    for _ in range(30):
        r = api("POST", "/api/vs/mail/check", {}, KL)
        if r.get("skipped") != "уже читается": return r
        time.sleep(5)
    return r
def mine(): return get("inbox_files", f'by_name = "✉ Почта" && note ~ "{S}"')
import tempfile
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
FN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
pdfmetrics.registerFont(TTFont("DV", FN))
NO = "7" + S[-3:]
def nelt_pdf(no):
    p = os.path.join(tempfile.mkdtemp(), f"{no}_от_11.12.2026_ТМЦ_НЭЛТ_ГМ.pdf")
    st = ParagraphStyle("c", fontName="DV", fontSize=7, leading=8); big = ParagraphStyle("b", fontName="DV", fontSize=16)
    hdr = ["№ п/п", "PID/ номер заявки на закупку", "Проектное наименование МТР", "Наименование в 1С (складское)", "Наименование Объекта/ Код подобъекта", "Единица изм.", "Количество", "Контрагент", "№", "Дата", "Наличие остатков на складе", "Единица изм.", "Количество", "Сформированный расходный документ"]
    nums = ["", "1", "", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"]
    rows = [["1", "153-02950", "Лестничный лоток 100х600, L3000", "Лоток лестничный 600х100 L3000 сталь 1.5мм DKC LL1060", "ВС.24.П0-Э1.4-РД-В1С-ЭОМ.СО", "шт", "33,000", "Электротехнологии ООО", "016/24344", "15.09.2026", "", "", "", ""],
            ["2", "153-02958", "Горизонтальный изменяемый угол CPO 0-45град. 600х100", "Угол для лотка горизонтальный изменяемый 0-45град. 600х100 СРО DKC 360610", "ВС.24.П0-Э1.4-РД-В1С-ЭОМ.СО", "шт", "5,000", "Электротехнологии ООО", "016/29667", "02.11.2026", "", "", "", ""],
            ["3", "153-02952", "Лоток перфорированный 600х100 L 3000 толщ 1,2 мм", "Лоток листовой перфорированный 600х100 L3000 сталь 1.2мм DKC 3534712", "ВС.24.П0-Э1.4-РД-В1С-ЭОМ.СО", "шт", "143,000", "Электротехнологии ООО", "016/24344", "15.09.2026", "", "", "", ""]]
    t = Table([[Paragraph(c, st) for c in r] for r in [hdr, nums] + rows], colWidths=[22, 45, 100, 115, 85, 30, 40, 65, 45, 45, 55, 30, 40, 55])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, (0, 0, 0)), ("FONTNAME", (0, 0), (-1, -1), "DV")]))
    doc = SimpleDocTemplate(p, pagesize=landscape(A4), topMargin=20)
    doc.build([Paragraph("Заявка на выдачу ТМЦ " + no, big), Paragraph('Основной склад ООО "Велесстрой" ООО "НЭЛТ-Системная интеграция"', st),
               Paragraph("Кладовщик проекта Родыгин Никита Алексеевич", st), Paragraph("Должность, ФИО получателя (полностью)", st), Spacer(1, 8), t])
    return p
P1 = nelt_pdf(NO)

# ---------- 1) «＋ Чужая заявка» → «Заполнить со скана»: заявка формы НЭЛТ ----------
import subprocess
me = get("users", 'username = "m116kl"')[0]["id"]
up = json.loads(subprocess.run(["curl", "-s", "--noproxy", "*", "-H", "Authorization: " + KL, "-F", "uploaded_by=" + me, "-F", "file=@" + P1, B + "/api/collections/request_ocr/records"], capture_output=True, text=True).stdout)
t0 = time.time(); r = api("POST", "/api/vs/request/ocr", {"upload": up.get("id")}, KL)
IT = r.get("items") or []
ok("Заявка формы НЭЛТ (электронный PDF) читается: № и 3 позиции", (r.get("header") or {}).get("number") == NO and len(IT) == 3, r if "_err" in r else (r.get("header"), len(IT)))
ok("Позиции и количество верные (33 / 5 / 143 шт, название из 1С)", [(x.get("qty"), x.get("unit")) for x in IT] == [(33, "шт"), (5, "шт"), (143, "шт")] and "LL1060" in IT[0].get("material", "") if IT else False, IT[:1])
ok("Чтение не дольше 4 минут (электронный PDF)", time.time() - t0 < 240, round(time.time() - t0))

# ---------- 2) письмо «Чужая» с PDF во вложении ----------
api("POST", "/api/vs/mail/config", {"on": False, "user": "z116-%s@m.local" % S, "pass": PASS, "host": "127.0.0.1", "port": PORT, "allow": "", "wz": "заявка, zajavka", "wu": "упд, upd", "wf": "чужая"}, ADM)
pdfb = open(P1, "rb").read()
mail("Йованович Арсение <yovanovich_a@velesstroy.com>", f"чужая {S}", "чуж", att=[(os.path.basename(P1), pdfb, "application/pdf")])
r = check()
F = mine()
ok("Письмо «Чужая» + PDF → 1 файл в папке «Заявки» (🤝), а не в выдачу", len(F) == 1 and F[0]["kind"] == "zay" and F[0]["note"].startswith("🤝"), [(x["kind"], x["note"][:40]) for x in F])
ok("Текст «чуж» без № заявки — в «Из почты — ждут выдачи» НЕ попал", not any(x["kind"] == "fgn" for x in F))
for _ in range(40):
    api("POST", "/api/vs/inbox/next", {}, KL)
    F = mine()
    if F and F[0]["status"] in ("ready", "error"): break
    time.sleep(3)
res = (F[0].get("result") or {}) if F else {}
ok("Прочитано из вложения: № и 3 позиции, пометка «чужая» для формы", F and F[0]["status"] == "ready" and (res.get("header") or {}).get("number") == NO and len(res.get("items") or []) == 3 and res.get("foreign") == 1, F and (F[0]["status"], F[0].get("error"), (res.get("header") or {})))
lg = api("GET", "/api/vs/mail/status", None, ADM).get("log", [])
ok("Ukrštanje журнал почты: «🤝 чужая заявка …»", any("🤝 чужая заявка" in (x.get("what") or "") for x in lg), [x.get("what") for x in lg[:3]])

# ---------- 3) ukrštanje: старое «Чужая» текстом (строки выдачи) — как раньше ----------
mail("Йованович Арсение <yovanovich_a@velesstroy.com>", f"Чужая {S} текст", f"Заявка {NO}:\nЛоток лестничный - 2 шт")
r = check()
ok("Ukrštanje: «Чужая» с № заявки в тексте → по-прежнему в выдачу (fgn)", any(x["kind"] == "fgn" and x["number"] == NO for x in mine()), [(x["kind"], x["number"]) for x in mine()])

# ---------- 4) форма заявки из папки: поле «кладовщик» заполнено ----------
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "m116kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    zid = [x for x in mine() if x["kind"] == "zay"][0]["id"]
    pg.evaluate("id=>inbConfirm(id)", zid); pg.wait_for_selector("#rk", timeout=20000); pg.wait_for_timeout(1500)
    ok("Подтверждение из папки → форма заявки: № и позиции из PDF, «🤝 кладовщик» заполнен", pg.input_value("#rn") == NO and pg.input_value("#rk") != "" and len(pg.query_selector_all("[data-row]")) == 3,
       (pg.input_value("#rn"), pg.input_value("#rk"), len(pg.query_selector_all("[data-row]"))))
    ok("Без ошибок JavaScript", not errs, errs[:3])
    br.close()
srv.shutdown()
print(f"\nИТОГ 1.9.116: {sum(1 for _, c in RES if c)} из {len(RES)}")
