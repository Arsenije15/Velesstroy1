#!/usr/bin/env python3
# VELESSTROY 1.4 — чтение «Заявки на выдачу ТМЦ» со скана (PDF / фото).
# Работает на сервере, без интернета: pdftoppm (poppler) + tesseract (rus) + OpenCV.
# Вывод: JSON {header:{number,date,object,recipient}, items:[...], pages, ms}
import sys, os, re, json, subprocess, tempfile, time, shutil

def out(o):
    sys.stdout.write(json.dumps(o, ensure_ascii=False)); sys.stdout.flush()

try:
    import cv2, numpy as np
except Exception as e:
    out({"error": "На сервере не установлено распознавание (OpenCV). Запустите install.sh ещё раз."}); sys.exit(0)
if not shutil.which("tesseract"):
    out({"error": "На сервере не установлен tesseract. Запустите install.sh ещё раз."}); sys.exit(0)

LANG = "rus+eng"
# 1.9.63: PDF из Excel — текст берём из самого PDF (мгновенно и без ошибок); распознавание — только для сканов и фото
WORDS = None   # [(x0, y0, x1, y1, text)] в пикселях страницы 300 dpi
CROPS = [False]   # 1.9.106: «--crops» — к каждой позиции картинка строки (для проверки глазами) и признак «зачёркнуто»

def pdf_text_chars(path):
    try: return len(re.sub(r"\s", "", subprocess.run(["pdftotext", "-l", "2", path, "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "ignore")))
    except Exception: return 0

def pdf_words(path, page, img_w, img_h):
    x = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), path, "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "ignore")
    m = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', x)
    if not m: return []
    kx, ky = img_w / float(m.group(1)), img_h / float(m.group(2))
    import html
    W = []
    for w in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', x):
        W.append((float(w.group(1)) * kx, float(w.group(2)) * ky, float(w.group(3)) * kx, float(w.group(4)) * ky, html.unescape(w.group(5))))
    return W

def words_in(y0, y1, x0, x1, left=False):
    # слова, центр которых внутри прямоугольника, — по строкам сверху вниз, в строке слева направо
    # left=True: по левому краю слова (текст ячейки Excel, вылезший в соседнюю колонку, остаётся в своей)
    ws = [w for w in WORDS if (x0 <= w[0] < x1 if left else x0 <= (w[0] + w[2]) / 2 <= x1) and y0 <= (w[1] + w[3]) / 2 <= y1]
    ws.sort(key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    lines = []
    for w in ws:
        yc, h = (w[1] + w[3]) / 2, max(1.0, w[3] - w[1])
        if lines and abs(lines[-1][0] - yc) < h * 0.55: lines[-1][1].append(w)
        else: lines.append([yc, [w]])
    return " ".join(" ".join(x[4] for x in sorted(l[1], key=lambda w: w[0])) for l in lines)

def TXT(img, y0, y1, x0, x1, psm=6, extra=None, zoom=1):
    if WORDS is not None: return words_in(y0, y1, x0, x1)
    c = img[max(0, y0):y1, max(0, x0):x1]
    if not c.size: return ""
    if zoom > 1:  # короткий текст (ед. изм.) — увеличить и добавить поля
        c = cv2.copyMakeBorder(cv2.resize(c, None, fx=zoom, fy=zoom, interpolation=cv2.INTER_CUBIC), 30, 30, 30, 30, cv2.BORDER_CONSTANT, value=255)
    return tess(c, psm, extra)

def tess(img, psm=6, extra=None):
    ok, buf = cv2.imencode(".png", img)
    cmd = ["tesseract", "stdin", "stdout", "-l", LANG, "--psm", str(psm)] + (extra or [])
    try:
        r = subprocess.run(cmd, input=buf.tobytes(), capture_output=True, timeout=40)
        return " ".join(r.stdout.decode("utf-8", "ignore").split())
    except Exception:
        return ""

# 1.9.69: размытое фото — предупреждаем (дисперсия Лапласиана на ~1200 px; резкий документ — сотни, размытый — единицы)
BLUR_WARN = "Фото размыто — переснимите ближе, ровно и при хорошем свете (часть текста может быть прочитана неверно)."
BLURRY = [False]
def is_blurry(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
    k = 1200 / max(g.shape[:2])
    if k < 1: g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    return float(g.std()) > 20 and float(cv2.Laplacian(g, cv2.CV_64F).var()) < 30

def osd_rotation(img):
    # сколько градусов повернуть по часовой стрелке, чтобы текст встал прямо
    small = cv2.resize(img, None, fx=0.5, fy=0.5)
    ok, buf = cv2.imencode(".png", small)
    try:
        r = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "0"], input=buf.tobytes(), capture_output=True, timeout=40)
        m = re.search(r"Rotate:\s*(\d+)", r.stdout.decode("utf-8", "ignore"))
        return int(m.group(1)) if m else 0
    except Exception:
        return 0

def flatten(img):
    # 1.9.111: фото с телефона — убрать тень и неровный свет (фон делим на размытую копию), поднять контраст. Бесплатно, на сервере.
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    bg = cv2.medianBlur(cv2.dilate(g, np.ones((7, 7), np.uint8)), 31)
    n = cv2.normalize(255 - cv2.absdiff(g, bg), None, 0, 255, cv2.NORM_MINMAX)
    n = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(n)
    return cv2.cvtColor(n, cv2.COLOR_GRAY2BGR)

def deskew(img):
    # фото с телефона: выровнять небольшой наклон (до ±7°) по длинным линиям таблицы
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    small = cv2.resize(g, None, fx=0.5, fy=0.5)
    ed = cv2.Canny(small, 50, 150)
    ls = cv2.HoughLinesP(ed, 1, np.pi / 720, threshold=200, minLineLength=small.shape[1] // 3, maxLineGap=20)
    if ls is None: return img, 0.0
    ang = []
    for x1, y1, x2, y2 in np.asarray(ls).reshape(-1, 4):
        a = np.degrees(np.arctan2(y2 - y1, x2 - x1))
        if abs(a) < 7: ang.append(a)
    if len(ang) < 3: return img, 0.0
    a = float(np.median(ang))
    if abs(a) < 0.5: return img, 0.0
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), a, 1.0)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255)), round(a, 2)

def fix_codes(s):
    # «БП-ГЗ5» → «БП-Г35»: буква З рядом с цифрами — это тройка
    s = re.sub(r"(?<=[A-Za-zА-Яа-я\-])З(?=\d)", "3", s or "")
    return re.sub(r"(?<=\d)З", "3", s)

def rotate(img, deg):
    return {0: img, 90: cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE), 180: cv2.rotate(img, cv2.ROTATE_180),
            270: cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)}.get(deg, img)

def masks(g):
    bw = cv2.adaptiveThreshold(~g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, -10)
    H, W = bw.shape
    hk = cv2.getStructuringElement(cv2.MORPH_RECT, (max(20, W // 30), 1))
    vk = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(20, H // 40)))
    return cv2.dilate(cv2.erode(bw, hk), hk), cv2.dilate(cv2.erode(bw, vk), vk)

def peaks(proj, minlen, gap=8):
    idx = np.where(proj > minlen)[0]; grp = []
    for i in idx:
        if grp and i - grp[-1][-1] <= gap: grp[-1].append(i)
        else: grp.append([i])
    return [int(np.mean(p)) for p in grp]

def lc(s): return (s or "").lower().replace("ё", "е")
def words(s): return re.findall(r"[A-Za-zА-Яа-яЁё]{3,}", s or "")
def quality(s):  # сколько «настоящих» слов — шум со скана даёт обрывки
    w = words(s); return sum(len(x) for x in w) - 3 * len(re.findall(r"[=_|~“”‘’`^<>]", s or ""))

def vrun(ver, x):   # самый длинный непрерывный отрезок вертикальной линии около x
    col = ver[:, max(0, x - 3):x + 4].max(1) > 0
    best = cur = 0; s0 = b0 = 0
    for y, v in enumerate(col):
        if v:
            if cur == 0: s0 = y
            cur += 1
            if cur > best: best, b0 = cur, s0
        else: cur = 0
    return best, b0

def find_table(g, strict=False):
    hor, ver = masks(g)
    H, W = g.shape
    xs = [x for x in peaks(ver.sum(0) / 255, H * 0.10) if 12 < x < W - 12]   # края кадра — не линии
    if strict and len(xs) >= 6:
        # 1.9.91 (PDF от Алисы): над таблицей рамка «Номер заявки / Начальник участка / Склад» — её короткие вертикали не колонки
        runs = {x: vrun(ver, x) for x in xs}; mx = max(r[0] for r in runs.values())
        xs = [x for x in xs if runs[x][0] >= 0.4 * mx]
    if len(xs) < 6: return None
    x0, x1 = xs[0], xs[-1]
    # горизонтальные линии внутри ширины таблицы
    band = hor[:, x0:x1]
    ys = peaks(band.sum(1) / 255, (x1 - x0) * 0.25)
    if len(ys) < 4: ys = peaks(band.sum(1) / 255, (x1 - x0) * 0.12)   # 1.9.91 (7227, стр. 2): бледный скан — линии строк рвутся на куски
    # вертикальные линии: где по высоте они есть (граница таблицы)
    vv = ver[:, x0:x1].sum(1) / 255
    rows_with_v = np.where(vv > 255 * 0 + 3)[0]
    if not len(rows_with_v) or len(ys) < 4: return None
    top, bot = int(rows_with_v.min()), int(rows_with_v.max())
    if strict: top = max(top, min(runs[x][1] for x in xs) - 5)   # 1.9.91: верх таблицы — по длинным вертикалям (без рамки над ней)
    ys = [y for y in ys if top - 15 <= y <= bot + 15]
    return {"xs": xs, "ys": ys, "top": top, "bot": bot, "hor": hor, "ver": ver}

KEYS = [("n", ["п/п", "n/п", "№ п", "№п"]), ("rd", ["закупк", "pid", "рид"]), ("project", ["проектн"]),
        ("name1c", ["1с", "1c", "складск", "номенклатур"]), ("objcode", ["подобъект", "объект"]),
        ("unit", ["единиц"]), ("qty", ["количеств"]), ("supplier", ["контраг", "котраг", "контрагент"]),
        ("docdate", ["дата"]), ("docno", [])]
TEMPLATE = ["n", "rd", "project", "name1c", "objcode", "unit", "qty", "supplier", "docno", "docdate"]

def map_columns(clean, xs, y_from, y_to):
    heads = []
    for j in range(len(xs) - 1):
        heads.append(lc(TXT(clean, max(0, y_from), y_to, xs[j] + 4, xs[j + 1] - 4)) if xs[j + 1] - xs[j] > 23 and y_to > y_from else "")
    col = {}
    for j, h in enumerate(heads):
        for key, words in KEYS:
            if key in col or not words: continue
            if key in ("unit", "qty") and "qty" in col and key == "unit": continue
            if any(w in h for w in words):
                # «единица/количество» второй раз — это «выдано фактически», не берём
                col[key] = j; break
    # № документа — колонка между контрагентом и датой
    if "supplier" in col and "docdate" in col and col["docdate"] - col["supplier"] == 2: col["docno"] = col["supplier"] + 1
    # запасной вариант: стандартный порядок формы
    ok = all(k in col for k in ("project", "unit", "qty"))
    if not ok:
        n = len(xs) - 1
        start = 1 if n >= 14 and len(heads[0]) == 0 else 0
        col = {k: start + i for i, k in enumerate(TEMPLATE) if start + i < n}
    return col, heads

def num(s):
    t = (s or "").replace(" ", "").replace(" ", "")
    t = re.sub(r"[^0-9.,]", "", t)
    if not t: return None
    if "," in t and "." in t: t = t.replace(",", "") if t.rfind(".") > t.rfind(",") else t.replace(".", "").replace(",", ".")
    elif "," in t: t = t.replace(",", ".")
    try:
        v = float(t)
        return round(v, 3)
    except Exception:
        return None

def split_supply(t):
    t = re.sub(r"\s+", " ", (t or "")).strip(" |_—-")
    toks = t.split(" "); sup = []
    for i, w in enumerate(toks):
        if re.fullmatch(r"(000|ООО|OOO|0О0)[,.]?", w): sup.append("ООО"); continue
        if re.search(r"\d", w): return " ".join(sup).strip(" ,.|"), " ".join(toks[i:]).strip(" |")
        sup.append(w)
    return " ".join(sup).strip(" ,.|"), ""

def supply_text(t):
    # 1.9.63: PDF с текстом — «Поставщик  №документа  [от]  дата»; номер — перед датой, поставщик — всё до номера
    t = re.sub(r"\s+", " ", (t or "")).strip(" |;")
    t = re.sub(r"\b[oо][тt]\b", "от", t)
    t = re.sub(r"(?<![\w/])(\d)\s+(\d{5,}\S*)", r"\1\2", t)   # «1 0070379/12» → «10070379/12» (Excel разрывает число)
    m = re.search(r"^(?P<sup>.*?)\s*(?P<no>№?\s*[A-Za-zА-Яа-яЁё]{0,6}[\-–]?\d[\w\-/.]*)\s*(?:от\s*)?(?P<date>\d{1,2}\.\d{1,2}\.\d{2,4})", t)
    if not m: return None, None
    sup = m.group("sup").strip(" ,;|")
    if re.fullmatch(r"(спец(ификация)?|упд|торг-?12|сч(ет|ёт)?|счет-фактура|№)\.?", sup.lower()): return "", t
    return sup, (m.group("no").strip() + " от " + m.group("date") + t[m.end():]).strip(" ;")

def clean_doc(d):
    d = re.sub(r"\s*[|\]\[)(]\s*", "", d or "")
    d = re.sub(r"^\d{1,2}\s+(?=[A-Za-zА-Яа-я])", "", d.strip())
    d = re.sub(r"[\s.,:;'_\-]+$", "", d)
    d = re.sub(r"\b[oо][тt]\b", "от", d, flags=re.I)
    m = re.search(r"(\d{1,2})[.,](\d{1,2})[.,](20\d{2}|\d{2})", d)
    if m and " от " not in d and not d.startswith("от"):
        d = d[:m.start()].strip() + " от " + d[m.start():]
    return re.sub(r"\s+", " ", d).strip()

def label_number(pw, ph):
    labs = [w for w in WORDS if w[4].lower().startswith("(номер")]
    if not labs: return None
    L = labs[0]; lx = (L[0] + L[2]) / 2
    c = [w for w in WORDS if re.fullmatch(r"\d{3,7}", w[4]) and w[3] <= L[1] + 2 and L[1] - w[1] < ph * 0.09 and abs((w[0] + w[2]) / 2 - lx) < pw * 0.06]
    if not c: return None
    return min(c, key=lambda w: abs((w[0] + w[2]) / 2 - lx) + (L[1] - w[3]))[4]

def header_fields(text):
    t = re.sub(r"[ \t]+", " ", text)
    h = {}
    m = re.search(r"заявк[аи]\s+на\s+выдачу\s+тмц\D{0,20}?(\d{3,7})", t, re.I)
    if m: h["number"] = m.group(1)
    else:   # PDF из Excel: номер стоит над заголовком справа — «7137 Заявка на выдачу ТМЦ (номер заявки)»
        m = re.search(r"(?<![\d.,/-])(\d{3,7})(?![\d.,/-])\s+заявк[аи]\s+на\s+выдачу\s+тмц", t, re.I) or re.search(r"(?<![\d.,/-])(\d{3,7})(?![\d.,/-])[^\d]{0,60}\(\s*номер\s+заявки\s*\)", t, re.I)
        if m: h["number"] = m.group(1)
    # 1.9.102: № заявки — всегда 4 цифры, «большой» номер (7431), а не номер бланка «485-АР»
    def n4(x): return re.fullmatch(r"\d{4}", x or "") and not re.fullmatch(r"(19|20)\d\d", x)
    own = [x for x in re.findall(r"(?m)^\s*№?\s*(\d{4})\s*$", t) if n4(x)]
    if own: h["number"] = max(own, key=int)
    elif not n4(h.get("number")):
        c = [m.group(1) for m in re.finditer(r"(?<![\d.,/:\-])(\d{4})(?![\d.,/:\-]|\s*(?:г\b|года|шт|м2|м3|кг|мм|м\b|т\b))", t) if n4(m.group(1))]
        if c: h["number"] = max(c, key=int)
    for m in re.finditer(r"\b(\d{2})[.,](\d{2})[.,](20\d{2})", t):
        if "приказ" in t[max(0, m.start() - 40):m.start()].lower(): continue
        if int(m.group(3)) < 2020: continue   # дата приказа из шапки бланка (21.12.2016), когда слово «приказ» не распозналось
        h["date"] = "%s-%s-%s" % (m.group(3), m.group(2), m.group(1)); break
    if "date" not in h:   # «"26"ноября 2026г.», «"_26_"___11___ 2026г.» над «дата оформления заявки»
        MON = {"янв": 1, "фев": 2, "мар": 3, "апр": 4, "мая": 5, "май": 5, "июн": 6, "июл": 7, "авг": 8, "сен": 9, "окт": 10, "ноя": 11, "дек": 12}
        m = re.search(r"[\"«“]?[\s_]*(\d{1,2})[\s_]*[\"»”]?[\s_]*([А-Яа-яЁё]{3,9}|\d{1,2})[\s_]*(20\d{2})\s*г?\.?.{0,40}?дата\s+оформления", t, re.I | re.S)
        if m:
            mo = int(m.group(2)) if m.group(2).isdigit() else MON.get(m.group(2)[:3].lower())
            if mo and 1 <= mo <= 12 and 1 <= int(m.group(1)) <= 31: h["date"] = "%s-%02d-%02d" % (m.group(3), mo, int(m.group(1)))
    m = re.search(r"\b(ОП\s*[\"«“][^\"»”\n]{3,60}[\"»”])", t)
    if m: h["object"] = m.group(1).replace("«", "\"").replace("»", "\"").replace("“", "\"").replace("”", "\"")
    m = re.search(r"\bМОЛ\b\s*(.{5,200})", t)
    if m:
        r = re.split(r"Должност|по договору|\d{2}[.,]\d{2}[.,]\d{4}", m.group(1))[0]
        r = " ".join(w for w in r.split() if re.fullmatch(r"[«»\"A-Za-zА-Яа-яЁё.\-]{2,}", w))
        if len(r) >= 5: h["recipient"] = r.strip(" .")
    # «Со склада … для …»
    LATC = {"A": "А", "B": "В", "C": "С", "E": "Е", "H": "Н", "K": "К", "M": "М", "O": "О", "P": "Р", "T": "Т", "X": "Х", "Y": "У"}
    def fixo(v):
        v = re.sub(r"\b(OOO|000|0OO|O0O)\b", "ООО", v).replace("Велссстрой", "Велесстрой")
        w = [x for x in v.split() if re.search(r"[А-Яа-яA-Za-z0-9]{2,}", x) or x in ("«", "»", "\"")]
        while w and len(re.sub(r"[^А-Яа-яA-Za-z]", "", w[0])) < 2: w.pop(0)
        return " ".join(w).strip(" =.,:;_|«-")
    m = re.search(r"склада\s+(.{4,80}?)\s+для\s+(.{3,80}?)\s+Наименование склада", t, re.I)
    if m:
        fw = fixo(re.sub(r"^[^А-Яа-яA-Za-z\"«]+", "", m.group(1)).strip())
        to = fixo(re.sub(r"^[^А-Яа-яA-Za-z\"«]+", "", m.group(2)).strip())
        if len(fw) >= 4: h["from_wh"] = fw
        if len(to) >= 3 and re.search(r"[А-Яа-я]{3}", to): h["to_org"] = to
    m = re.search(r"договору\s*№\s*[,.]?\s*([^\s,]{2,40})", t)
    if m and re.search(r"\d", m.group(1)): h["contract_no"] = re.sub(r"[ABCEHKMOPTXY]", lambda c: LATC[c.group(0)], m.group(1).strip(" ,."))
    m = re.search(r"договору\s*№.{0,45}?[оo][тtr]\s*[\"“«]?\s*(\d{1,2})\s*[\"”»]?\s*([А-Яа-я]{3,9}|\d{2})\s*(20\d{2})", t)
    if m: h["contract_date"] = "«%s» %s %s" % (m.group(1).zfill(2), m.group(2), m.group(3))
    m = re.search(r"доверенности\s*№\s*(\d{1,10})\s*[оo][тt]\s*[\"“«]?\s*(\d{1,2})\s*[\"”»]?\s*([А-Яа-я]{3,9}|\d{2})\s*(20\d{2})", t)
    if m: h["poa_no"] = m.group(1); h["poa_date"] = "«%s» %s %s" % (m.group(2).zfill(2), m.group(3).replace("апоеля", "апреля"), m.group(4))
    m = re.search(r"вида\s+ТМЦ:?\s*_?\s*([А-Яа-я]{4,12})", t, re.I)
    if m:
        k = m.group(1).lower()
        h["tmc_kind"] = "непроектные" if k.startswith("непро") else "проектные" if k.startswith("про") else k
    return h

def pdf_table(path, page, img):
    """1.9.139 (7636): на следующем листе одна-две строки таблицы без шапки — по линиям картинки таблица не видна; берём линии самого PDF."""
    try:
        import pdfplumber
        with pdfplumber.open(path) as d:
            p = d.pages[page - 1]; kx, ky = img.shape[1] / float(p.width), img.shape[0] / float(p.height)
            for t in p.find_tables():
                R = t.extract()
                if not R or not re.fullmatch(r"\d{1,3}", (R[0][0] or "").strip()): continue
                xs = sorted({round(v * kx) for r in t.rows for c in r.cells if c for v in (c[0], c[2])})
                ys = sorted({round(v * ky) for r in t.rows for c in r.cells if c for v in (c[1], c[3])})
                X = [v for i, v in enumerate(xs) if not i or v - xs[i - 1] > 8]; Y = [v for i, v in enumerate(ys) if not i or v - ys[i - 1] > 8]
                Z = np.zeros(img.shape[:2], np.uint8)
                if len(X) > 4 and len(Y) > 1: return {"xs": X, "ys": Y, "top": Y[0], "bot": Y[-1], "hor": Z, "ver": Z}
    except Exception: pass
    return None

def last_no(path):
    """последний № п/п таблицы по тексту PDF: 1, 2, 3 … подряд (для предупреждения о непрочитанных позициях)"""
    try: t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "ignore")
    except Exception: return 0
    if len(re.findall(r"заявка на выдачу", t, re.I)) > 1: return 0   # несколько заявок в одном PDF — нумерация у каждой своя
    k = 0
    for l in t.replace("\f", "\n").split("\n"):
        if re.match(r"^\s*1\s+2\s+3\s+4\s+5\b", l): continue
        m = re.match(r"^\s{0,12}(\d{1,3})\s{2,}\S", l)
        if m and int(m.group(1)) == k + 1: k += 1
    return k

def page_rows(img, first, prev=None, tb=None):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    tb = tb or find_table(g, WORDS is not None)
    if not tb: return None, [], {}
    hor, ver = tb["hor"], tb["ver"]
    lines = cv2.dilate(cv2.bitwise_or(hor, ver), np.ones((5, 5), np.uint8))
    clean = g.copy(); clean[lines > 0] = 255
    ys, xs = tb["ys"], tb["xs"]
    bands = [(ys[i], ys[i + 1]) for i in range(len(ys) - 1)]
    if not bands: return None, [], {}   # 1.9.111: одна линия — не таблица (раньше падало на всём файле)
    start = None
    for i, (a, b) in enumerate(bands):
        if b - a >= 80 and i > 0 and bands[i - 1][1] - bands[i - 1][0] < 65:
            start = i; break
    if start is None:
        # 1.9.84 (заявка 7262): строки данных низкие (одна строка текста) — начало после двух тонких полос под шапкой
        # («Заявитель / ОМТС / Склад» и строка номеров колонок «1 2 3 … 12»)
        for i in range(2, len(bands)):
            if bands[i - 1][1] - bands[i - 1][0] < 50 and bands[i - 2][1] - bands[i - 2][0] < 50 and bands[i][1] - bands[i][0] >= 50:
                start = i; break
    if start is None: start = 0
    head_from = max(tb["top"], bands[start][0] - 420)
    head_to = bands[start - 1][0] if start > 0 else bands[start][0]
    # «Заявитель / ОМТС / Склад» и строка номеров — тонкие, их пропускаем
    while start > 1 and bands[start - 1][1] - bands[start - 1][0] < 65 and head_to > head_from + 60 and bands[start - 2][1] - bands[start - 2][0] < 65:
        head_to = bands[start - 2][0]; break
    col, heads = map_columns(clean, xs, head_from, head_to)
    found = sum(1 for k in ("project", "unit", "qty", "supplier") if any(w in " ".join(heads) for w in dict(KEYS)[k]))
    if found < 2 and start == 0 and len(bands) > 1:
        # 1.9.91 (PDF от Алисы): шапка колонок — первая полоса таблицы, данные — со второй
        col0, heads0 = map_columns(clean, xs, bands[0][0], bands[0][1])
        f0 = sum(1 for k in ("project", "unit", "qty", "supplier") if any(w in " ".join(heads0) for w in dict(KEYS)[k]))
        if f0 >= 2: col, heads, found, start = col0, heads0, f0, 1
    x0, x1 = xs[0], xs[-1]
    centers = [((xs[j] + xs[j + 1]) / 2 - x0) / max(1, x1 - x0) for j in range(len(xs) - 1)]
    cont = False
    if found < 2:
        # продолжение таблицы на следующей странице (без шапки): колонки — как на прошлой странице
        if not prev or abs(len(xs) - prev["n"]) > 1: return None, [], {"heads": heads, "nohead": True}
        col = {}
        for k, rc in prev["ratios"].items():
            j = min(range(len(centers)), key=lambda q: abs(centers[q] - rc))
            if abs(centers[j] - rc) > 0.035: return None, [], {"heads": heads, "nohead": True}
            col[k] = j
        cont = True; start = 0
        while start < len(bands) and bands[start][1] - bands[start][0] < 65: start += 1  # строка номеров колонок, если повторена
    header = {}
    if first and not cont:
        header = header_fields(TXT(clean, 0, max(50, tb["top"] - 5), 0, clean.shape[1], 6, ["-c", "preserve_interword_spaces=1"]))
        if WORDS is not None:   # 1.9.63: № заявки — число прямо над подписью «(номер заявки)» (штамп склада: 7137, 7087 …)
            n = label_number(clean.shape[1], clean.shape[0])
            if n: header["number"] = n
    items = []
    for a, b in bands[start:]:
        if b - a < 50: continue
        def cell(key, psm=6, extra=None, zoom=1):
            j = col.get(key)
            if j is None or j >= len(xs) - 1: return ""
            return TXT(clean, a + 5, b - 5, xs[j] + 5, xs[j + 1] - 5, psm, extra, zoom)
        it = {"project": cell("project"), "name1c": cell("name1c"), "rd": cell("rd"), "unit": cell("unit"),
              "objcode": cell("objcode")}
        if WORDS is None and not re.search(r"[A-Za-zА-Яа-я]", it["unit"]): it["unit"] = cell("unit", 7, None, 2) or cell("unit", 10, None, 2) or cell("unit", 8)
        qraw = cell("qty")
        if WORDS is None and num(qraw) is None: qraw = cell("qty", 7) or cell("qty", 8, ["-c", "tessedit_char_whitelist=0123456789,. "])
        it["qty_raw"] = qraw; it["qty"] = num(qraw)
        ms = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*/\s*\d+(?:[.,]\d+)?\s*", qraw or "")   # 1.9.139: «шт/кг 300/0,603» → 300 шт (склеивалось в 3000,603)
        if ms: it["qty"] = num(ms.group(1)); it["unit"] = (it["unit"] or "").split("/")[0]
        # 1.9.84: в ячейке два числа («54 51,6»): первое — заявлено, второе вписал ОМТС → в примечание, не «5451,6»
        tq = (qraw or "").replace("\u00a0", " ").split()
        if len(tq) == 2 and all(re.fullmatch(r"\d+(?:[.,]\d+)?", x) for x in tq) and not (re.fullmatch(r"\d{1,3}", tq[0]) and re.fullmatch(r"\d{3}(?:[.,]\d+)?", tq[1])):
            it["qty"] = num(tq[0]); it["stock_note"] = "ОМТС: " + tq[1]
        # поставщик + № + дата — одной полосой (печатный текст часто заходит на линию)
        js = [col[k] for k in ("supplier", "docno", "docdate") if k in col]
        sup_txt = ""
        if js:
            x_a, x_b = xs[min(js)] + 5, xs[min(max(js) + 1, len(xs) - 1)] - 5
            # 1.9.63: PDF с текстом — колонки по очереди (многострочные ячейки не перемешиваются)
            sup_txt = " ".join(words_in(a + 5, b - 5, xs[j] - 3, xs[j + 1] - 3, True) for j in range(min(js), min(max(js) + 1, len(xs) - 1))) if WORDS is not None else TXT(clean, a + 5, b - 5, x_a, x_b, 6)
        it["supplier"], doc = split_supply(sup_txt)
        if WORDS is not None:
            sp2, d2 = supply_text(sup_txt)
            # текст ячейки, вылезший в соседние колонки («ЕВРАЗМаркет 1 / 0070379/12 от 07.10.2026»): вся полоса построчно
            band = words_in(a + 5, b - 5, xs[min(js)] - 3, xs[min(max(js) + 1, len(xs) - 1)] - 3, True) if js else ""
            sp3, d3 = supply_text(band)
            def sc(sp, d): return -1 if sp is None else (0 if re.search(r"\d{4,}", sp) else 2) + (1 if len((d or "").split(" от ")[0]) >= 2 else 0)
            if sc(sp3, d3) > sc(sp2, d2): sp2, d2 = sp3, d3
            if sp2 is not None: it["supplier"], doc = sp2, d2
            # 1.9.139: несколько УПД в одной ячейке, № и дата — в своих колонках: «774 от 14.04.2026; 911 от 28.04.2026»
            if all(k in col for k in ("supplier", "docno", "docdate")):
                cw = lambda k: words_in(a + 5, b - 5, xs[col[k]] - 3, xs[min(col[k] + 1, len(xs) - 1)] - 3, True)
                N_, D_, S_ = cw("docno").split(), re.findall(r"\d{2}\.\d{2}\.\d{4}", cw("docdate")), cw("supplier")
                if len(N_) > 1 and len(N_) == len(D_) and all(re.search(r"\d", x) for x in N_) and re.search(r"[A-Za-zА-Яа-я]{3}", S_):
                    it["supplier"], doc = S_, "; ".join("%s от %s" % z_ for z_ in zip(N_, D_))
        it["supplier"] = re.sub(r"[^A-Za-zА-Яа-яЁё0-9\"«» ]+$", "", it["supplier"]).strip()
        if WORDS is not None:   # перенос слов в ячейке Excel: «Энергонефтегаз- комплекс», «Нефтехимавтоматик а ООО»
            it["supplier"] = re.sub(r"(\w)-\s+(\w)", r"\1-\2", it["supplier"])
            it["supplier"] = re.sub(r"([а-яё]{5,})\s([а-яё])(?=\s|$)", r"\1\2", it["supplier"])
        it["supply_doc"] = clean_doc(doc) if WORDS is None else re.sub(r"\s+", " ", re.sub(r"\b[oо][тt]\b", "от", doc or "")).strip(" |")
        m = re.search(r"\d{2}\s*-\s*\d{3,}[0-9A-Za-zА-Яа-я]?", it["rd"]) or re.search(r"(?<![\d,.])\d{4,9}(?![\d,.])", it["rd"])
        it["rd"] = re.sub(r"\s", "", m.group(0)) if m else ""
        it["unit"] = re.sub(r"[^A-Za-zА-Яа-я0-9²³.]", "", it["unit"]).lower()[:8]
        q1, qp = quality(it["name1c"]), quality(it["project"])
        use1c = len(words(it["name1c"])) >= 2 and q1 >= 8
        mat = it["name1c"] if use1c else it["project"]
        pmin = 1 if WORDS is not None else 2   # 1.9.84: PDF с текстом — короткое проектное «Грунтовка ЭП-0199» тоже настоящее (на скане 1 слово — часто шум)
        if use1c and len(words(it["project"])) >= pmin and qp >= (5 if WORDS is not None else 8) and it["project"] != it["name1c"]: it["alt"] = it["project"]
        if not use1c and len(words(it["project"])) < 2: mat = it["name1c"] if q1 > qp else it["project"]
        # шум со скана в пустых колонках не переносим
        if not (len(words(it["name1c"])) >= 2 and q1 >= 8): it["name1c"] = ""
        if not (len(words(it["project"])) >= pmin and qp >= (5 if WORDS is not None else 8)): it["project"] = ""
        it["name1c"], it["project"] = fix_codes(it["name1c"].strip(" |_:;")), fix_codes(it["project"].strip(" |_:;"))
        if not re.search(r"\d", it["objcode"]) or len(it["objcode"]) < 5: it["objcode"] = ""
        it["material"] = fix_codes(re.sub(r"\s*[|:;]\s*$", "", mat).strip(" |_:;"))
        if it.get("alt"): it["alt"] = fix_codes(it["alt"])
        # пустая строка / подписи под таблицей
        if len(it["material"]) < 3 and it["qty"] is None: continue
        if WORDS is not None and it["qty"] is None and not it["rd"] and len(words(it["material"])) < 2: continue   # обрывок текста под таблицей
        if re.search(r"пто|оот|подпис|должност", lc(it["material"])) and it["qty"] is None: continue
        if it["qty"] is None and not it["rd"] and not it["unit"] and not it["supplier"] and not it["objcode"]: continue   # 1.9.84: хвост подписи «…выдаче СИЗ)» под таблицей
        # 1.9.91 (7227, стр. 5): блок «ПОДТВЕРЖДЕНИЕ ВЫДАЧИ / ПОЛУЧЕНИЯ», «Вед. специалист …», подписи — не позиции
        if not it["rd"] and (len(it["material"]) < 3 or re.search(r"выдач|получени|о?дпис|специалист|\bсиз\b|ф\.\s?и\.\s?о|должност|^в?\s*работу$", lc(" ".join([it["material"], it["project"], it["name1c"], it["supplier"]])))): continue
        # 1.9.91: продолжение ячейки предыдущей строки («(ГПП, отрезок 13 м.)») — дописываем к материалу выше
        if items and it["qty"] is None and not it["rd"] and re.match(r"[(а-яёa-z]", it["material"]) and not it["supplier"]:
            pv = items[-1]; pv["material"] = (pv["material"] + " " + it["material"]).strip()
            if pv.get("name1c") and it["name1c"]: pv["name1c"] = (pv["name1c"] + " " + it["name1c"]).strip()
            if pv.get("project") and it["project"]: pv["project"] = (pv["project"] + " " + it["project"]).strip()
            continue
        warn = []
        if it["qty"] is None: warn.append("qty")
        if len(it["material"]) < 5: warn.append("material")
        if not it["unit"]: warn.append("unit")
        if it["supply_doc"] and len(re.sub(r"\D", "", it["supply_doc"])) < 6: warn.append("supply_doc")
        it["warn"] = warn
        if CROPS[0] and img.ndim == 3:   # 1.9.106: полоса строки со скана + красная черта поперёк = зачёркнуто
            try:
                import base64
                xe = xs[min(col.get("qty", len(xs) - 2) + 1, len(xs) - 1)] if "qty" in col else x1   # до конца колонки «Количество» — крупнее и читаемее
                strip = img[max(0, a - 4):b + 4, max(0, x0 - 4):xe + 4]
                full = img[max(0, a - 4):b + 4, max(0, x0 - 4):x1 + 4]
                bb, gg, rr = full[:, :, 0].astype(int), full[:, :, 1].astype(int), full[:, :, 2].astype(int)
                red = ((rr > 150) & (gg < 110) & (bb < 110)).sum(axis=0)
                if full.shape[1] and (red > 0).sum() > 0.25 * full.shape[1]: it["struck"] = True
                k = 1100 / max(1, strip.shape[1]); sm = cv2.resize(strip, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else strip
                ok_, buf = cv2.imencode(".jpg", sm, [cv2.IMWRITE_JPEG_QUALITY, 60])
                if ok_: it["crop"] = base64.b64encode(buf.tobytes()).decode()
            except Exception: pass
        items.append(it)
    # 1.9.102: поставщик вписан один раз над первой строкой (7431: «СтройАльянс» на линии) — для всех строк без поставщика
    if WORDS is not None and items and "supplier" in col and not any(i["supplier"] for i in items) and col["supplier"] < len(xs) - 1:
        bb = [x for x in bands[start:] if x[1] - x[0] >= 50]
        if bb:
            j = col["supplier"]
            txt = words_in(bb[0][0] - 25, bb[-1][1], xs[j] - 3, xs[j + 1] - 3, False)   # по центру слова: «СтройАльянс» начинается в колонке «Количество»
            cand = [w for w in txt.split() if re.fullmatch(r"[«\"]?[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё\-\"»]{2,}", w) and not re.fullmatch(r"(?i)от|ут|ооо|ао", w)]
            if cand:
                sp = cand[0].strip("«»\"")
                for i in items:
                    if not i["supplier"]: i["supplier"] = sp
    ratios = {k: centers[j] for k, j in col.items() if j < len(centers)}
    return header, items, {"cols": col, "heads": heads, "cont": cont, "n": len(xs), "ratios": ratios}

UNITS = ["т", "кг", "м", "м2", "м3", "шт", "л", "компл", "упак", "пог.м", "рул", "меш", "лист", "пара", "уп"]
def fix_units(items):
    seen = [i["unit"] for i in items if i["unit"] in UNITS]
    for it in items:
        u = it["unit"].replace("м²", "м2").replace("м³", "м3").strip(".")
        if u in UNITS: it["unit"] = u; continue
        cand = [x for x in UNITS if u and x.startswith(u)]
        best = sorted(cand, key=lambda x: -seen.count(x))
        if best and (seen.count(best[0]) > 0 or (len(cand) == 1 and len(u) >= 2)):
            it["unit"] = best[0]; it["warn"].append("unit")
        else:
            # не прочиталось — берём единицу, которая преобладает в этой заявке (и подсвечиваем)
            top = max(set(seen), key=seen.count) if seen else ""
            it["unit"] = top if top and seen.count(top) >= 0.6 * len(items) else ""
            it["warn"] = [w for w in it["warn"] if w != "unit"] + ["unit"]
def check_doc(it):
    for m in re.finditer(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", it["supply_doc"] or ""):
        if not (1 <= int(m.group(1)) <= 31 and 1 <= int(m.group(2)) <= 12): it["warn"].append("supply_doc")
    it["supplier"] = re.sub(r"(\s+\S{1,2})+$", lambda m: m.group(0) if re.fullmatch(r"\s+(ООО|АО|ИП)", m.group(0)) else "", it["supplier"]).strip(" +-=")

def big_images(path):
    # 1.9.91: страницы-сканы (картинка почти во всю страницу) — если по тексту PDF на них ничего не нашлось, читаем как скан
    # (скан, на который ОМТС напечатал поставщика / УПД: в тексте PDF только эти надписи, материалов там нет)
    pg = set()
    try:
        r = subprocess.run(["pdfimages", "-list", path], capture_output=True, text=True, timeout=60)
        for l in r.stdout.splitlines()[2:]:
            f = l.split()
            if len(f) > 4 and f[2] == "image" and int(f[3]) >= 1500 and int(f[4]) >= 1500: pg.add(int(f[0]))
    except Exception: pass
    return pg

def main(path):
    t0 = time.time()
    tmp = tempfile.mkdtemp(prefix="vsocr")
    try:
        pages = []
        low = path.lower()
        with open(path, "rb") as f: magic = f.read(5)
        textpdf = False
        scans = set()
        if magic.startswith(b"%PDF"):
            textpdf = pdf_text_chars(path) > 200
            if textpdf: scans = big_images(path)
            subprocess.run(["pdftoppm", "-r", "300", "-png", "-l", "20" if CROPS[0] else "6", path, os.path.join(tmp, "p")], check=True, timeout=300)   # 1.9.111: проверка сканов — до 20 стр.
            pages = sorted(os.path.join(tmp, x) for x in os.listdir(tmp) if x.endswith(".png"))
        else:
            pages = [path]
        header, items, dbg = {}, [], []
        docs = [{"header": {}, "pages": []}]   # 1.9.111: в одном PDF несколько заявок (фото подряд) — новая заявка там, где на странице своя шапка таблицы
        prev, prev_rot = None, None
        global WORDS
        for i, p in enumerate(pages):
            img = cv2.imread(p)
            if img is None: continue
            if i == 0 and not textpdf and is_blurry(img): BLURRY[0] = True
            if textpdf:
                WORDS = pdf_words(path, i + 1, img.shape[1], img.shape[0])
                if len(WORDS) > 20:
                    h, its, d = page_rows(img, not header, prev)
                    if prev and not its:
                        tb2 = pdf_table(path, i + 1, img)
                        if tb2: h, its, d = page_rows(img, False, prev, tb2)
                    if d.get("cols") and (its or (i + 1) not in scans):
                        if not d.get("cont"): prev = {"n": d["n"], "ratios": d["ratios"]}
                        for it in its: it["page"] = i + 1; it["src"] = "text"
                        if h: header = h
                        items.extend(its); d["rot"] = 0; d["text"] = True; d.pop("ratios", None); dbg.append(d); continue
                WORDS = None   # таблица не нашлась по тексту — распознаём как скан
            if max(img.shape[:2]) < 2400:  # маленькое фото — увеличим
                k = 3000 / max(img.shape[:2]); img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
            img, skew = deskew(img)
            rot = osd_rotation(img)
            tries = ([prev_rot] if prev_rot is not None else []) + [rot] + [r for r in (0, 90, 270, 180) if r != rot and r != prev_rot]
            first = (not header) or CROPS[0]
            flat = False
            for base in (img, None):
                if base is None:   # 1.9.111: таблица не нашлась — ещё раз по снимку без тени
                    base = flatten(img); flat = True
                for r in tries:
                    h, its, d = page_rows(rotate(base, r), first, prev)
                    if not d.get("nohead") and d.get("cols"): rot = r; break
                else:
                    h, its, d = {}, [], {}
                if d.get("cols"): break
            d["flat"] = flat
            if CROPS[0] and d.get("cols") and not d.get("cont") and any(x.get("doc") == len(docs) - 1 for x in items):
                docs.append({"header": {}, "pages": []})
            if CROPS[0]:
                docs[-1]["pages"].append(i + 1)
                if h and not docs[-1]["header"]: docs[-1]["header"] = h
                for it in its: it["doc"] = len(docs) - 1
            if d.get("cols") and not d.get("cont"): prev, prev_rot = {"n": d["n"], "ratios": d["ratios"]}, rot
            elif d.get("cols"): prev_rot = rot
            for it in its: it["page"] = i + 1
            if h: header = h
            for it in its: items.append(it)
            d["rot"] = rot; d["skew"] = skew; d.pop("ratios", None); dbg.append(d)
        fix_units(items)
        for it in items: check_doc(it)
        res = {"header": header, "items": items, "pages": len(pages), "ms": int((time.time() - t0) * 1000), "debug": dbg}
        if CROPS[0]: res["docs"] = docs
        if BLURRY[0]: res["warning"] = BLUR_WARN
        if textpdf and items and not CROPS[0]:
            k = last_no(path)
            if k > len(items): res["warning"] = "В заявке позиций: %d, а прочитано: %d — сверьте с бумагой, чего не хватает." % (k, len(items))
        out(res)
    except Exception as e:
        out({"error": "Не удалось прочитать файл: " + str(e)[:200]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    if "--crops" in sys.argv: CROPS[0] = True
    main([x for x in sys.argv[1:] if x != "--crops"][0])
