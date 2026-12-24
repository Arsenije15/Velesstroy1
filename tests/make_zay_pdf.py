#!/usr/bin/env python3
# Тестовые заявки (PDF из Excel) для ui1963: из настоящей заявки 7137 (zay_7137.pdf) убираем текст строк позиций 1–2
# (pikepdf: блоки BT…ET в этой полосе), сетка таблицы и шапка остаются; новая строка рисуется поверх (reportlab + pypdf).
# python3 make_zay_pdf.py <zay_7137.pdf> <out.pdf> "PID|Проектное|Наименование 1С|Код|Ед|Кол-во|Контрагент|№ док|Дата"
import io, sys, pikepdf
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter
src, out, row = sys.argv[1], sys.argv[2], sys.argv[3].split("|")
pdf = pikepdf.open(src); pg = pdf.pages[0]
ops = list(pikepdf.parse_content_stream(pg)); keep = []; blk = None
for a, o in ops:
    o_ = str(o)
    if o_ == "BT": blk = [(a, o)]; td = None; continue
    if blk is not None:
        blk.append((a, o))
        if o_ == "Td" and td is None: td = (float(a[0]), float(a[1]))
        if o_ == "ET":
            if not (td and 325 <= td[1] <= 376): keep += blk   # строки позиций 1 и 2 (y 329…373) — выкидываем
            blk = None
        continue
    keep.append((a, o))
pg.Contents = pdf.make_stream(pikepdf.unparse_content_stream(keep))
b = io.BytesIO(); pdf.save(b)
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
ov = io.BytesIO(); w, h = float(pg.mediabox[2]), float(pg.mediabox[3]); c = canvas.Canvas(ov, pagesize=(w, h)); c.setFont("DV", 6.2)
X = [25.1, 42.0, 91.6, 187.5, 295.0, 376.9, 406.2, 443.1, 499.9, 545.8]
for k, v in enumerate(["1"] + row):
    if v: c.drawString(X[k], 364.6, v)
c.showPage(); c.save()
base = PdfReader(io.BytesIO(b.getvalue())); top = PdfReader(io.BytesIO(ov.getvalue()))
wr = PdfWriter(); p0 = base.pages[0]; p0.merge_page(top.pages[0]); wr.add_page(p0)
for p in base.pages[1:]: wr.add_page(p)
with open(out, "wb") as f: wr.write(f)
