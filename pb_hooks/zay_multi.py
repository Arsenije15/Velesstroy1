#!/usr/bin/env python3
# VELESSTROY 1.9.105 — чтение PDF с НЕСКОЛЬКИМИ заявками (склеенные «ilovepdf»): номер, позиции, кому → строки для «⚡ Быстрый ввод».
# Таблица читается по ячейкам (pdfplumber) и по названиям колонок, а не по их месту: формы разные (Приложение №1, АХО, старая форма).
# Сканы (картинка без текста) не угадываем: список страниц возвращается — их вводят вручную или через «＋ Чужая заявка».
import sys, re, json

def out(o): sys.stdout.write(json.dumps(o, ensure_ascii=False)); sys.stdout.flush()
try:
    import pdfplumber
except Exception:
    out({"error": "На сервере нет модуля чтения таблиц PDF (pdfplumber). Обновите сервер командой обновления — он установится сам."}); sys.exit(0)

cl = lambda s: " ".join((s or "").replace("\n", " ").split())
YEAR = lambda n: 1900 <= int(n) <= 2099

def num(q):
    q = (q or "").replace(" ", "").replace(" ", "")
    return q if re.fullmatch(r"\d+(,\d+)?", q) else None

def zno(p):
    """№ заявки: 4 цифры в верхней полосе страницы; если там нет — самые крупные 4 цифры на странице."""
    W = p.extract_words(extra_attrs=["size"])
    if not W: return None
    hs = sorted(w["bottom"] - w["top"] for w in W); med = hs[len(hs) // 2]
    # 1.9.139 (7636): лист начинается с продолжения таблицы (без шапки) — «5000» в колонке «Количество» не номер заявки
    try: box = [t.bbox for t in p.find_tables() if re.fullmatch(r"\d{1,3}", cl((t.extract() or [[""]])[0][0]))]
    except Exception: box = []
    c4 = [w for w in W if re.fullmatch(r"\d{4}", w["text"]) and not YEAR(w["text"]) and not any(b[0] <= w["x0"] <= b[2] and b[1] <= (w["top"] + w["bottom"]) / 2 <= b[3] for b in box)]
    c = [w for w in c4 if w["top"] < 70] or [w for w in c4 if w["bottom"] - w["top"] >= 1.5 * med]
    return max(c, key=lambda w: w["bottom"] - w["top"])["text"] if c else None

def pick(hdr):
    H = [cl(h).lower().replace(" ", "") for h in hdr]
    f = lambda k: [i for i, h in enumerate(H) if k in h]
    names = f("номенклатур") + f("1с") + f("наименованиетмц") + f("проектное")
    u, q = f("единица"), f("количеств")
    return names, (u[0] if u else None), (q[0] if q else None), len(hdr)
NOTNAME = re.compile(r"^(перемещени|не поставлен|по заявке|заявка на перемещ)", re.I)

def short_person(s):
    """«Начальник участка Дёмка Андрей Евгеньевич» → «Дёмка А.Е.»; иначе как есть."""
    s = re.sub(r"^\s*МОЛ\s*", "", s or "").strip(" ,")
    m = re.search(r"([А-ЯЁ][а-яё\-]+)\s+([А-ЯЁ])[а-яё]+\s+([А-ЯЁ])[а-яё]+\s*$", s)
    if m: return m.group(1) + " " + m.group(2) + "." + m.group(3) + "."
    m = re.search(r"([А-ЯЁ][а-яё\-]+\s+[А-ЯЁ]\.\s*(?:[А-ЯЁ]\.)?)\s*$", s)
    return re.sub(r"\.\.+", ".", m.group(1)) if m else s[:60]

NAME = re.compile(r"([А-ЯЁ][а-яё\-]+\s+[А-ЯЁ]\.\s*[А-ЯЁ]?\.?|[А-ЯЁ][а-яё\-]+\s+[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+)\s*$")
def who(text):
    t = text or ""
    m = re.search(r"\n([^\n]*)\nДолжность, ФИО получателя", t)
    person = short_person(m.group(1)) if m else ""
    # «для ЗАО"Энергострой" Мастер Участка ЭМР Пантелеев А.С.» — заказчик в строке «для»: он и есть «кому»
    m = re.search(r'для\s+(ЗАО|ООО)\s*"([^"]+)"\s*(.*)$', t, re.M)
    if m and NAME.search(m.group(3) or ""):
        return m.group(2) + " — " + short_person(NAME.search(m.group(3)).group(1))
    org = ""
    m = re.search(r'Основной склад ООО "Велесстрой"\s+(.+)', t)
    if m:
        org = cl(m.group(1))
    else:
        m = re.search(r"для\s+(.+?)(?:\s+ООО \"Велесстрой\")?\s*$", t, re.M)
        if m: org = cl(m.group(1))
    org = re.sub(r"^для\s+", "", org); org = re.sub(r'^(ООО|ЗАО)\s*"?|"$', "", org).replace('"', "").strip()
    if not org:   # «для ЗАО"Энергострой" Мастер Участка ЭМР Пантелеев А.С.»
        m = re.search(r'для\s+(ЗАО|ООО)\s*"([^"]+)"', t)
        if m: org = m.group(2)
    return (org + " — " + person) if org and person else (org or person)

def main(path):
    pdf = pdfplumber.open(path)
    Z, cur, scans, groups, g = [], None, [], [], None
    def grp(i, n, start):   # 1.9.106: страницы без прочитанных позиций — группы для распознавания со скана
        nonlocal g
        if start or g is None: g = {"pages": [], "no": n or ""}; groups.append(g)
        g["pages"].append(i)
    for i, p in enumerate(pdf.pages, 1):
        n = zno(p)
        text = p.extract_text() or ""
        if len(re.sub(r"\s", "", text)) < 60:   # почти нет текста — скан
            scans.append({"page": i, "no": n or ""}); grp(i, n, bool(n)); cur = None if n else cur; continue
        before = len(cur["rows"]) if cur and not n else None
        if n:
            cur = {"no": n, "page": i, "who": who(text), "rows": [], "notes": [], "map": None}; Z.append(cur)
        if not cur: continue
        for t in p.extract_tables():
            hi = next((k for k, r in enumerate(t) if any("Наименование" in (c or "") for c in r) and any("Единица" in (c or "") for c in r)), None)
            if hi is not None:
                mp = pick(t[hi])
                if mp[2] is None or not mp[0]: continue
                cur["map"] = mp; body = t[hi + 1:]
            elif cur["map"] and t and abs(len(t[0]) - cur["map"][3]) <= 2 and re.fullmatch(r"\d{1,3}", cl(t[0][0])):
                mp = cur["map"]; body = t   # продолжение таблицы на следующей странице — без шапки
            else: continue
            names, u, q, _ = mp
            for r in body:
                r = [cl(c) for c in r]
                if r and re.fullmatch(r"\d{1,3}", r[0]) and int(r[0]) == cur.get("last", 0) + 1 and any(re.search(r"[А-Яа-яA-Za-z]{3}", c) for c in r[1:]): cur["last"] = int(r[0])
                if q >= len(r): continue
                unit = r[u] if u is not None and u < len(r) else ""
                qq = r[q]
                tok = qq.replace("\u00a0", " ").split()
                if len(tok) > 1 and not re.fullmatch(r"\d{1,3}( \d{3})+(,\d+)?", qq):   # «54 51,6» — два числа в ячейке
                    cur["notes"].append("В количестве несколько чисел: «" + qq + "» — взято " + tok[0] + ", проверьте."); qq = tok[0]
                if "/" in qq and "/" in unit: qq, unit = qq.split("/")[0], unit.split("/")[0]   # «шт/кг 100/0,899» → 100 шт
                qq = num(qq)
                if not qq or all(re.fullmatch(r"\d{1,2}", c) for c in r if c): continue
                nm = next((r[k] for k in names if k < len(r) and r[k] and not re.fullmatch(r"[\d\s]+", r[k]) and not NOTNAME.match(r[k])), "")
                if not nm: continue
                cur["rows"].append([nm, re.sub(r",0+$", "", qq), unit])
        if cur and ((n and not cur["rows"]) or (before is not None and before == 0 and not cur["rows"])):
            grp(i, cur["no"], bool(n))   # заявка без позиций по тексту (скан с наложенным текстом ОМТС) — тоже на распознавание
        else:
            g = None
    # одинаковые заявки (тот же состав) — предупреждение, не запрет
    seen = {}
    for z in Z:
        z.pop("map", None)
        key = json.dumps(z["rows"], ensure_ascii=False)
        if z["rows"] and key in seen: z["notes"].append("Состав совпадает с заявкой № " + seen[key] + " — проверьте, не копия ли.")
        else: seen.setdefault(key, z["no"])
        k = z.pop("last", 0)
        if z["rows"] and k > len(z["rows"]): z["notes"].append("В таблице последний № " + str(k) + ", а позиций прочитано " + str(len(z["rows"])) + " — сверьте.")
        if not z["rows"]: z["notes"].append("Позиции не прочитаны (стр. " + str(z["page"]) + ").")
    Z = [z for z in Z if z["rows"] or not any(z["no"] == gg["no"] for gg in groups)]   # пустые — пойдут через распознавание
    out({"zayavki": Z, "scans": scans, "groups": groups, "pages": len(pdf.pages)})

if __name__ == "__main__":
    try: main(sys.argv[1])
    except Exception as e: out({"error": "Не удалось прочитать PDF: " + str(e)[:200]})
