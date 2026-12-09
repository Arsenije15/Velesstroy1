#!/usr/bin/env python3
# VELESSTROY 1.9.94m — «✉ Почта для заявок»: читает новые письма из ящика (IMAP) и сохраняет вложения
# (PDF / фото) и текст письма в папку. Ничего не удаляет и не помечает прочитанным на почте (BODY.PEEK).
# Пароль — только из файла backup_state/mail.env (права 600), в базу и в браузер не уходит.
# Запуск: python3 mail_in.py <cfg.json> <outdir>  → JSON на stdout.
import imaplib, email, email.header, email.utils, json, os, re, ssl, sys, datetime, html

MAX_MAILS = 20               # писем за один заход
MAX_FILE = 25 * 1024 * 1024  # вложение больше — пропускаем
MAX_FILES = 10               # вложений из одного письма
EXT = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".heic": "image/heic", ".heif": "image/heif"}
MIME2EXT = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/heic": ".heic", "image/heif": ".heif"}


def read_env(p):
    o = {}
    try:
        for ln in open(p, encoding="utf-8"):
            m = re.match(r"^\s*([A-Z_]+)\s*=\s*'?(.*?)'?\s*$", ln)
            if m:
                o[m.group(1)] = m.group(2)
    except OSError:
        pass
    return o


def dec(s):
    if not s:
        return ""
    out = []
    for part, cs in email.header.decode_header(s):
        if isinstance(part, bytes):
            try:
                out.append(part.decode(cs or "utf-8", "replace"))
            except LookupError:
                out.append(part.decode("utf-8", "replace"))
        else:
            out.append(part)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def safe(name):
    name = re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", "_", name).strip(" .")
    return name[:150] or "file"


def html2text(h):
    # таблица из письма (Outlook / Excel вставкой) → строки через «|» — тот же разбор, что «Заявка текстом»
    h = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", h)
    h = re.sub(r"(?s)<!--.*?-->", " ", h)
    # 1.9.97: переносы строк в исходнике HTML — это просто пробелы; Outlook / Яндекс кладут каждую ячейку в <p>,
    # поэтому внутри ячейки <p>, <div>, <br> — тоже пробел, новая строка — только конец строки таблицы
    h = re.sub(r"\s+", " ", h)
    h = re.sub(r"(?is)(<t[dh]\b[^>]*>)(.*?)(</t[dh]\s*>)", lambda m: m.group(1) + re.sub(r"(?i)<br\s*/?>|</?p\b[^>]*>|</?div\b[^>]*>|</?li\b[^>]*>", " ", m.group(2)) + m.group(3), h)
    h = re.sub(r"(?i)</t[dh]\s*>", " | ", h)
    h = re.sub(r"(?i)<br\s*/?>|</p\s*>|</div\s*>|</tr\s*>|</li\s*>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    h = html.unescape(h)
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in h.split("\n")]
    return "\n".join(ln for ln in lines if ln.strip(" |"))


def body_text(msg):
    plain, htm = "", ""
    for p in msg.walk():
        if p.is_multipart() or p.get_filename():
            continue
        ct = p.get_content_type()
        if ct not in ("text/plain", "text/html"):
            continue
        try:
            raw = p.get_payload(decode=True) or b""
            t = raw.decode(p.get_content_charset() or "utf-8", "replace")
        except Exception:
            continue
        if ct == "text/plain" and not plain:
            plain = t
        elif ct == "text/html" and not htm:
            htm = t
    # если в HTML есть таблица, а в простом тексте нет «|» — берём таблицу из HTML
    if htm and re.search(r"(?i)<td", htm) and plain.count("|") < 2:
        return html2text(htm)
    return plain or (html2text(htm) if htm else "")


def main():
    cfg = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    env = read_env(cfg.get("env", ""))
    pw = env.get("MAIL_PASS", "")
    user = cfg.get("user") or env.get("MAIL_USER", "")
    if not pw or not user:
        print(json.dumps({"error": "Почта не подключена: нет адреса или пароля приложения"}))
        return
    host, port = cfg.get("host", "imap.yandex.ru"), int(cfg.get("port") or 993)
    try:
        if cfg.get("ssl", True):
            M = imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=60)
        else:  # только для теста на 127.0.0.1 (программа другого не допускает)
            M = imaplib.IMAP4(host, port, timeout=60)
        M.login(user, pw)
    except imaplib.IMAP4.error as e:
        print(json.dumps({"error": "Почта не пустила: " + str(e)[:200] + " — проверьте адрес и пароль приложения, IMAP включён?"}))
        return
    except Exception as e:
        print(json.dumps({"error": "Нет связи с " + host + ": " + str(e)[:200]}))
        return
    try:
        typ, d = M.select("INBOX", readonly=True)
        if typ != "OK":
            raise RuntimeError("папка «Входящие» не открылась")
        uv = ""
        try:
            r = M.response("UIDVALIDITY")[1]
            uv = (r[0].decode() if r and r[0] else "")
        except Exception:
            pass
        last = int(cfg.get("last_uid") or 0)
        if uv and str(cfg.get("uidvalidity") or "") not in ("", uv):
            last = 0  # ящик пересоздан — номера писем другие
        if last > 0:
            typ, d = M.uid("SEARCH", None, "UID", "%d:*" % (last + 1))
        else:  # первый запуск: только письма за последние дни (не весь архив)
            since = (datetime.date.today() - datetime.timedelta(days=int(cfg.get("first_days") or 3))).strftime("%d-%b-%Y")
            typ, d = M.uid("SEARCH", None, "SINCE", since)
        uids = sorted(int(x) for x in (d[0].split() if d and d[0] else []) if int(x) > last)
        more = len(uids) > MAX_MAILS
        uids = uids[:MAX_MAILS]
        res = {"uidvalidity": uv, "last_uid": last, "mails": [], "more": more}
        for uid in uids:
            typ, d = M.uid("FETCH", str(uid), "(BODY.PEEK[])")
            raw = next((x[1] for x in (d or []) if isinstance(x, tuple)), None)
            res["last_uid"] = max(res["last_uid"], uid)
            if not raw:
                continue
            msg = email.message_from_bytes(raw)
            frm = email.utils.parseaddr(dec(msg.get("From", "")))
            m = {"uid": uid, "from": (frm[1] or "").lower(), "from_name": frm[0], "subject": dec(msg.get("Subject", ""))[:200],
                 "date": msg.get("Date", ""), "files": [], "skipped": []}
            k = 0
            for p in msg.walk():
                if p.is_multipart():
                    continue
                fn = dec(p.get_filename() or "")
                ct = p.get_content_type()
                ext = os.path.splitext(fn)[1].lower()
                if not fn and ct in MIME2EXT and (p.get("Content-Disposition") or "").lower().startswith("inline"):
                    fn = "фото" + MIME2EXT[ct]; ext = MIME2EXT[ct]
                if not fn:
                    continue
                if ext not in EXT:
                    m["skipped"].append(fn + " (не PDF и не фото)")
                    continue
                data = p.get_payload(decode=True) or b""
                if len(data) > MAX_FILE:
                    m["skipped"].append(fn + " (больше 25 МБ)")
                    continue
                if k >= MAX_FILES:
                    m["skipped"].append(fn + " (больше 10 вложений)")
                    continue
                k += 1
                path = os.path.join(out, "%d_%d%s" % (uid, k, ext))
                with open(path, "wb") as f:
                    f.write(data)
                m["files"].append({"path": path, "name": safe(fn)})
            # текст письма — всегда (1.9.95): без вложений это «Заявка текстом» / таблица УПД; для «Чужая» — строки выдачи
            t = body_text(msg).strip()
            if t:
                path = os.path.join(out, "%d_text.txt" % uid)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(t[:60000])
                m["text"] = path
            res["mails"].append(m)
        print(json.dumps(res, ensure_ascii=False))
    finally:
        try:
            M.logout()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"error": "Чтение почты: " + str(e)[:300]}))
