#!/usr/bin/env python3
# VELESSTROY 1.9.128 — заявки на выдачу ТМЦ (форма «Приложение №1 к приказу №П-897» и похожие) из ТЕКСТА с раскладкой:
#   PDF → `pdftotext -layout`; или готовый текст (пакет «📎 Файлы для Claude», блоки «--- 1/17 · 6645 ….pdf ·»).
# Колонки находим по строке номеров «1 2 3 … 12(13)» под шапкой таблицы и по словам шапки (PID, Проектное, 1С, Объекта,
# Единица, Количество, Контрагент, №, Дата). Строка таблицы — где в 1-й колонке номер п/п; перенесённый текст выше/ниже
# номера относится к ближайшему номеру. Бесплатно, на сервере, без интернета. Рукопись (сканы) не читает — для них «📄 Из PDF» со сканами.
import sys, re, json, subprocess

PID = re.compile(r"^(\d{2,3}-\d{5}П?|\d{6})$")
NUMS = re.compile(r"^\s*1\s+2\s+3\s+4\s+5\s+6\s+7\s+8\s+9\s+10\s+11\s+12(\s+13)?\s*$")
FOOT = re.compile(r"^\s*(ПТО\s*/|ОМТС\s|ОМТС$|ПРИНЯТО|Учетчик|СОГЛАСОВАНО|ПОДТВЕРЖДЕНИЕ|Отпустил|Начальник склада|Ответственный)", re.I)
HEADSTART = re.compile(r"(Заявка на выдачу ТМЦ|ЗАЯВКА на выдачу ТМЦ)", re.I)
DATE = re.compile(r"\b\d{2}\.\d{2}\.\d{4}\b")

def out(o): sys.stdout.write(json.dumps(o, ensure_ascii=False)); sys.stdout.flush()
def toks(l): return [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", l)]
J = lambda v: " ".join(v or []).strip()

def short(p):
    p = re.sub(r"^МОЛ\s*", "", p or "").strip(" ,")
    m = re.search(r"([А-ЯЁ][а-яё\-]+)\s+([А-ЯЁ])[а-яё]+(?:\s+([А-ЯЁ])[а-яё]+)?\s*$", p)
    return (m.group(1) + " " + m.group(2) + "." + (m.group(3) + "." if m.group(3) else "")) if m else p

def header(h):
    m = re.search(r"\n([^\n]*)\n[^\n]*Должность, ФИО получателя", h)
    mol = short(" ".join(m.group(1).split())) if m else ""
    m = re.search(r"для\s+(.+)", h)
    org = " ".join(m.group(1).split()).replace('ООО "', "").replace('ЗАО "', "").replace('"', "") if m else ""
    org = re.sub(r"\s+ООО Велесстрой$", "", org)
    who = (org + " — " + mol) if org and mol else (org or mol)
    # дата оформления — в строке над подписью «дата оформления заявки» (не дата договора/доверенности)
    d = ""; HL = h.split("\n")
    k = next((i for i, l in enumerate(HL) if "дата оформления" in l), -1)
    zone = " ".join(HL[max(0, k - 2):k + 1]) if k >= 0 else " ".join(HL[:6])
    MON = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "мая": 5, "май": 5, "июн": 6, "июл": 7, "август": 8, "сентябр": 9, "октябр": 10, "ноябр": 11, "декабр": 12}
    m = re.search(r"(\d{2})\.(\d{2})\.(20\d\d)", zone)
    if m: d = m.group(0)
    if not d:
        m = re.search(r"[«\"]\s*(\d{1,2})\s*[»\"]\s*(\d{1,2})\s+(20\d\d)", zone)
        if m: d = "%02d.%02d.%s" % (int(m.group(1)), int(m.group(2)), m.group(3))
    if not d:
        m = re.search(r"[«\"]\s*(\d{1,2})\s*[»\"]\s*([а-я]+)\s+(20\d\d)", zone)
        if m:
            mm = next((v for kk, v in MON.items() if m.group(2).startswith(kk)), 0)
            if mm: d = "%02d.%02d.%s" % (int(m.group(1)), mm, m.group(3))
    return who, d

def colmap(hdr_lines, cols):
    """Какая колонка что содержит — по словам шапки над строкой номеров."""
    near = lambda x: min(range(len(cols)), key=lambda k: abs(cols[k] - x)) + 1
    M = {}
    def put(key, x):
        if key not in M: M[key] = near(x)
    for l in hdr_lines:
        for s, e, t in toks(l):
            x = (s + e) / 2
            for key, rx in (("proj", r"Проектное|Наименование ТМЦ"), ("c1", r"1С|номенклатур"), ("obj", r"Объекта"), ("unit", r"^Единица$|^Единица\s"),
                            ("qty", r"^Количе"), ("sup", r"Контрагент")):
                for m in re.finditer(rx, t):
                    # слово может стоять внутри длинного куска — берём его собственное место
                    put(key, s + m.start() + len(m.group()) / 2)
    # «№» и «Дата» документа поставки — в той же строке, что «Контрагент»
    for l in hdr_lines:
        if "Контрагент" in l:
            T = toks(l); k = next(i for i, t in enumerate(T) if "Контрагент" in t[2])
            if k + 1 < len(T): M.setdefault("dno", near((T[k + 1][0] + T[k + 1][1]) / 2))
            if k + 2 < len(T) and "Дата" in T[k + 2][2]: M.setdefault("ddate", near((T[k + 2][0] + T[k + 2][1]) / 2))
    n = len(cols)
    D13 = {"proj": 2, "c1": 3, "obj": 4, "unit": 5, "qty": 6, "sup": 7, "dno": 8}
    D12 = {"proj": 2, "obj": 3, "unit": 4, "qty": 5, "sup": 6, "dno": 7, "ddate": 8}
    for k, v in (D13 if n == 13 else D12).items(): M.setdefault(k, v)
    return M

def table(seg, cols, M):
    def cellof(l):
        d = {}
        for s, e, t in toks(l):
            c = min(range(len(cols)), key=lambda k: abs(cols[k] - (s + e) / 2)) + 1
            d.setdefault(c, []).append(t)
        return d
    grp, g = [], []
    for l in seg + [""]:
        if l.strip() == "":
            if g: grp.append(g); g = []
        else: g.append(l)
    rows = []
    for g in grp:
        C = [cellof(l) for l in g]
        anc = [i for i, d in enumerate(C) if any(re.fullmatch(r"\d{1,3}", t) for t in d.get(1, []))]
        if not anc:
            if rows:
                for d in C:
                    for k, v in d.items(): rows[-1].setdefault(k, []).extend(v)
            continue
        own = {a: {} for a in anc}
        for i, d in enumerate(C):
            a = min(anc, key=lambda a: (abs(a - i), -a))
            for k, v in d.items(): own[a].setdefault(k, []).extend(v)
        rows += [own[a] for a in anc]
    R = []
    for c in rows:
        c1 = c.get(1, []); nn = next((t for t in c1 if re.fullmatch(r"\d{1,3}", t)), "")
        w1 = [w for t in c1 for w in t.split()]
        pids = [w for w in w1 if PID.match(w)]
        extra = [w for w in w1 if w != nn and not PID.match(w)]
        def col(k):
            return J(c.get(M[k])) if k in M else ""
        proj = col("proj"); c1n = col("c1") if M.get("c1") not in (M.get("proj"), M.get("obj"), 1) else ""
        for nm in (proj, c1n):
            pids += [t for t in nm.split() if PID.match(t)]
        proj = " ".join(t for t in proj.split() if not PID.match(t))
        c1n = " ".join(t for t in c1n.split() if not PID.match(t))
        if extra: proj = (proj + " " + " ".join(extra)).strip()
        q = col("qty").split()
        qty = q[0] if q and re.fullmatch(r"[\d\s]*\d(,\d+)?", q[0]) else ""
        unit = (col("unit").split() or [""])[0]
        sup = col("sup"); doc = col("dno")
        if M.get("ddate") and M.get("ddate") != M.get("dno"): doc = (doc + " " + col("ddate")).strip()
        if re.fullmatch(r"Приложение\s*\d*", doc): doc = ""
        m = re.search(r"\s((?:УТ|АГ|ЦБ)\S+.*)$", sup)
        if m and not doc: doc = m.group(1); sup = sup[:m.start()].strip()
        sup = re.sub(r"(\S)- (\S)", r"\1-\2", sup)
        doc = re.sub(r"(\S+) (\d\d\.\d\d\.\d{4})", r"\1 от \2", doc).replace(" от от ", " от ")
        doc = re.sub(r"(\d\d\.\d\d\.\d{4}) (?=\S)", r"\1; ", doc)
        if not (nn and (proj or c1n)): continue
        R.append({"n": int(nn), "pid": ", ".join(dict.fromkeys(pids)), "name": proj or c1n, "name1c": c1n if proj else "", "obj": col("obj") if M.get("obj") not in (M.get("proj"),) else "",
                  "unit": unit, "qty": qty, "sup": sup, "doc": doc})
    # поставщик / документ в общей ячейке на несколько строк — заполняем вниз и помечаем
    last = {"sup": "", "doc": ""}
    for r in R:
        for k in ("sup", "doc"):
            if r[k]: last[k] = r[k]
            elif last[k]: r[k] = last[k]; r["merged"] = 1
    if R and any(r.get("merged") for r in R):
        first = next((r for r in R if r["doc"]), None)
        for r in R:
            if not r["doc"] and first: r["doc"] = first["doc"]; r["merged"] = 1
    return R

def parse_doc(text, no_hint=""):
    """Один документ (может быть несколько заявок подряд — склеенный PDF)."""
    L = text.split("\n")
    starts = [i for i, l in enumerate(L) if HEADSTART.search(l)] or [0]
    if starts[0] > 0 and not any(NUMS.match(l) for l in L[:starts[0]]): starts[0] = 0
    Z = []
    for k, s in enumerate(starts):
        part = L[s:(starts[k + 1] if k + 1 < len(starts) else len(L))]
        top = "\n".join(part[:8])
        m = [x for x in re.findall(r"(?<![\d.])(\d{4})(?![\d.])", top) if not 1900 <= int(x) <= 2099]
        no = m[0] if m else (no_hint if k == 0 else "")
        ni = [i for i, l in enumerate(part) if NUMS.match(l)]
        if not ni: continue
        who, d = header("\n".join(part[:ni[0]]))
        rows = []
        for j, i in enumerate(ni):
            cols = [(mm.start() + mm.end()) / 2 for mm in re.finditer(r"\d+", part[i])]
            hb = max(0, i - 14) if j == 0 else max(ni[j - 1] + 1, i - 14)
            M = colmap(part[hb:i], cols)
            end = next((x for x in range(i + 1, len(part)) if FOOT.match(part[x]) or (j + 1 < len(ni) and x >= ni[j + 1] - 14 and re.search(r"Наименование|Документ поставки", part[x]))), len(part))
            rows += table(part[i + 1:end], cols, M)
        notes = []
        if not rows: notes.append("Позиции не прочитаны — проверьте глазами (скан или другая форма).")
        if any(r.get("merged") for r in rows): notes.append("Поставщик/документ в общей ячейке на несколько строк — заполнено вниз, проверьте.")
        Z.append({"no": no, "who": who, "date": d, "rows": rows, "notes": notes})
    return Z

def pages(path, ranges):
    """Для «📄 Из PDF»: по каждой заявке, найденной zay_multi.py (страницы «a-b»), — позиции из раскладки, в том же порядке."""
    res = []
    for rg in ranges.split(","):
        a, _, b = rg.partition("-"); b = b or a
        t = subprocess.run(["pdftotext", "-layout", "-f", a, "-l", b, path, "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
        Z = parse_doc(t.replace("\f", "\n"))
        res.append(Z[0] if Z else {"no": "", "who": "", "date": "", "rows": [], "notes": []})
    out({"zayavki": res})

def main(path):
    if len(sys.argv) > 2: return pages(path, sys.argv[2])
    if path.lower().endswith(".pdf"):
        t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
        Z = parse_doc(t.replace("\f", "\n"))
    else:
        T = open(path, encoding="utf-8-sig", errors="replace").read()
        B = re.split(r"\n(?=--- \d+/\d+ · )", T)
        Z = []
        if len(B) > 1:
            for b in B[1:]:
                head, _, body = b.partition("\n")
                m = re.search(r"· (\d{4})", head)
                Z += parse_doc(body, m.group(1) if m else "")
        else:
            Z = parse_doc(T)
    Z = [z for z in Z if z["no"] or z["rows"]]
    out({"zayavki": Z})

if __name__ == "__main__":
    try: main(sys.argv[1])
    except Exception as e: out({"error": "Не удалось прочитать заявки: " + str(e)[:200]})
