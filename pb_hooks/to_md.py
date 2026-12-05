#!/usr/bin/env python3
# VELESSTROY 1.9.73 — документ для помощника → текст (Markdown). Word/Excel/PowerPoint/PDF — через MarkItDown (Microsoft);
# 1.9.78: если MarkItDown на сервере не встал — свой разбор без него (только стандартный Python): Word (.docx), Excel (.xlsx; .xls — если есть xlrd),
# PowerPoint (.pptx), PDF — pdftotext; txt/md/csv — как есть. Так документы читаются на любом сервере.
import sys, os, re, subprocess, zipfile
import xml.etree.ElementTree as ET
p = sys.argv[1]; ext = os.path.splitext(sys.argv[2] if len(sys.argv) > 2 else p)[1].lower()
out = sys.stdout.write
if ext in (".txt", ".md", ".csv"):
    out(open(p, encoding="utf-8", errors="replace").read()); sys.exit(0)

# 1.9.85: MarkItDown стоит в отдельном окружении Python рядом с программой (/opt/velesstroy/venv) — на Ubuntu 24.04 системный pip запрещён
VENV_PY = os.environ.get("VS_MD_VENV") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "venv", "bin", "python3")
def via_venv(src):
    if not os.path.exists(VENV_PY) or os.environ.get("VS_IN_VENV"): return None
    code = "import sys\nfrom markitdown import MarkItDown\nsys.stdout.write(MarkItDown(enable_plugins=False).convert(sys.argv[1]).text_content or '')"
    try:
        r = subprocess.run([VENV_PY, "-c", code, src], capture_output=True, timeout=240, env=dict(os.environ, VS_IN_VENV="1"))
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    except Exception: return None
def markitdown():
    if os.environ.get("VS_NO_MARKITDOWN"): return False          # для проверки запасного пути
    try:
        if os.environ.get("VS_NO_SYS_MD"): raise ImportError("проверка: системного MarkItDown нет")
        from markitdown import MarkItDown
    except Exception: MarkItDown = None
    src = p
    if ext and not p.lower().endswith(ext):   # MarkItDown смотрит на расширение
        src = p + ext
        try: os.symlink(p, src)
        except FileExistsError: pass
    try:
        if MarkItDown is not None: txt = MarkItDown(enable_plugins=False).convert(src).text_content or ""
        else:
            txt = via_venv(src)
            if txt is None: return False      # нет ни системного, ни в окружении программы — встроенный разбор
    except Exception: return False          # MarkItDown есть, но этот вид не читает (нет доп. пакетов) — встроенный разбор
    finally:
        if src != p:
            try: os.remove(src)
            except OSError: pass
    out(txt); return True

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
def cell(s): return re.sub(r"\s+", " ", str(s if s is not None else "")).strip().replace("|", "/")
def ptext(pe):
    t = []
    for x in pe.iter():
        if x.tag == W + "t" and x.text: t.append(x.text)
        elif x.tag == W + "tab": t.append("\t")
        elif x.tag in (W + "br", W + "cr"): t.append("\n")
    return "".join(t)
def table(rows):
    rows = [r for r in rows if any(c for c in r)]
    if not rows: return ""
    n = max(len(r) for r in rows); rows = [r + [""] * (n - len(r)) for r in rows]
    s = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * n]
    s += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(s)
def docx():
    z = zipfile.ZipFile(p); root = ET.fromstring(z.read("word/document.xml")); body = root.find(W + "body"); res = []
    for el in list(body if body is not None else []):
        if el.tag == W + "p":
            tx = ptext(el).strip()
            if not tx: continue
            st = el.find(W + "pPr/" + W + "pStyle"); sv = (st.get(W + "val") if st is not None else "") or ""
            m = re.search(r"(?:heading|заголовок|^)\s*(\d)$", sv, re.I)
            if m and ("heading" in sv.lower() or "заголов" in sv.lower() or sv.isdigit()): res.append("#" * max(1, min(6, int(m.group(1)))) + " " + tx)
            elif sv.lower() in ("title", "название"): res.append("# " + tx)
            elif el.find(W + "pPr/" + W + "numPr") is not None: res.append("- " + tx)
            else: res.append(tx)
        elif el.tag == W + "tbl":
            rows = [[cell(ptext(tc)) for tc in tr.findall(W + "tc")] for tr in el.iter(W + "tr")]
            t = table(rows)
            if t: res.append(t)
    out("\n\n".join(res))
def xlsx():
    try:
        import openpyxl
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True); res = []
        for ws in wb.worksheets:
            rows = []
            for r in ws.iter_rows(values_only=True):
                c = [cell(x) for x in r]
                while c and not c[-1]: c.pop()
                if any(c): rows.append(c)
                if len(rows) >= 20000: break
            if rows: res.append("## " + ws.title + "\n\n" + table(rows))
        out("\n\n".join(res)); return
    except ImportError: pass
    # без openpyxl — прямо из файла
    z = zipfile.ZipFile(p); S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"; ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        ss = ["".join(t.text or "" for t in si.iter(S + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(S + "si")]
    wbx = ET.fromstring(z.read("xl/workbook.xml")); names = [s.get("name") for s in wbx.iter(S + "sheet")]
    files = sorted([n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)], key=lambda n: int(re.findall(r"\d+", n)[-1])); res = []
    for i, f in enumerate(files):
        rows = []
        for r in ET.fromstring(z.read(f)).iter(S + "row"):
            c = {}
            for x in r.findall(S + "c"):
                ref = x.get("r", ""); col = 0
                for ch in re.sub(r"\d", "", ref): col = col * 26 + ord(ch) - 64
                v = x.find(S + "v"); t = x.get("t")
                if t == "s" and v is not None: val = ss[int(v.text)] if int(v.text) < len(ss) else ""
                elif t == "inlineStr": val = "".join(tt.text or "" for tt in x.iter(S + "t"))
                else: val = v.text if v is not None else ""
                c[col - 1 if col else len(c)] = cell(val)
            if c and any(c.values()): rows.append([c.get(k, "") for k in range(max(c) + 1)])
        if rows: res.append("## " + (names[i] if i < len(names) else "Лист %d" % (i + 1)) + "\n\n" + table(rows))
    out("\n\n".join(res))
def xls():
    try: import xlrd
    except ImportError:
        sys.stderr.write("Старый формат Excel (.xls) — откройте в Excel и сохраните как .xlsx, потом загрузите снова"); sys.exit(3)
    wb = xlrd.open_workbook(p); res = []
    for sh in wb.sheets():
        rows = [[cell(sh.cell_value(r, c)) for c in range(sh.ncols)] for r in range(min(sh.nrows, 20000))]
        t = table(rows)
        if t: res.append("## " + sh.name + "\n\n" + t)
    out("\n\n".join(res))
def pptx():
    z = zipfile.ZipFile(p); sl = sorted([n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)], key=lambda n: int(re.findall(r"\d+", n)[-1])); res = []
    for f in sl:
        i = int(re.findall(r"\d+", f)[-1]); paras = []
        for pa in ET.fromstring(z.read(f)).iter(A + "p"):
            tx = "".join(t.text or "" for t in pa.iter(A + "t")).strip()
            if tx: paras.append(tx)
        if paras: res.append("## Слайд %d\n\n" % i + "\n".join(paras))
    out("\n\n".join(res))

if markitdown(): sys.exit(0)
try:
    if ext == ".pdf": out(subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True, timeout=120).stdout)
    elif ext in (".docx", ".docm"): docx()
    elif ext in (".xlsx", ".xlsm"): xlsx()
    elif ext == ".xls": xls()
    elif ext in (".pptx", ".pptm"): pptx()
    else: sys.stderr.write("Этот вид файла не читается: " + ext + " (можно: Word .docx, Excel .xlsx, PowerPoint .pptx, PDF, txt)"); sys.exit(3)
except zipfile.BadZipFile:
    sys.stderr.write("Файл повреждён или это не " + ext + " — откройте и сохраните заново"); sys.exit(3)
sys.exit(0)
