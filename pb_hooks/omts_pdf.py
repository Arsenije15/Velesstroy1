#!/usr/bin/env python3
# VELESSTROY 1.9.72 — ОМТС: PDF заявки Монтажа.
#   scan <in.pdf>                    → JSON: страницы и слова с координатами (pdftotext -bbox, poppler)
#   fill <in.pdf> <out.pdf> <draws>  → тот же PDF (страницы как картинки 150 dpi) с вписанным текстом: поставщик, УПД, дата, № заявки, подпись ОМТС
import sys, json, os, re, subprocess, tempfile, glob, html

def scan(pdf):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "b.html")
        subprocess.run(["pdftotext", "-bbox", pdf, out], check=True, capture_output=True, timeout=120)
        s = open(out, encoding="utf-8", errors="replace").read()
    pages = []
    for m in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', s, re.S):
        words = [[round(float(a), 2), round(float(b), 2), round(float(c), 2), round(float(e), 2), html.unescape(t)]
                 for a, b, c, e, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', m.group(3), re.S)]
        pages.append({"w": float(m.group(1)), "h": float(m.group(2)), "words": words})
    print(json.dumps({"pages": pages}, ensure_ascii=False))

def font(bold, size):
    from PIL import ImageFont
    names = ["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf", "FreeSansBold.ttf" if bold else "FreeSans.ttf"]
    for n in names:
        for p in glob.glob("/usr/share/fonts/**/" + n, recursive=True):
            return ImageFont.truetype(p, size)
    for p in glob.glob("/usr/share/fonts/**/*.ttf", recursive=True):
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    raise SystemExit("нет шрифта с кириллицей: apt-get install fonts-dejavu-core")

def wrap(dr, text, f, maxw):
    out, line = [], ""
    for w in str(text).split():
        t = (line + " " + w).strip()
        if dr.textlength(t, font=f) <= maxw or not line: line = t
        else: out.append(line); line = w
    if line: out.append(line)
    return out

def fill(pdf, outp, drawsp):
    from PIL import Image, ImageDraw
    D = json.load(open(drawsp, encoding="utf-8")); DPI = 150; k = DPI / 72.0
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-r", str(DPI), "-png", pdf, os.path.join(d, "p")], check=True, capture_output=True, timeout=300)
        files = sorted(glob.glob(os.path.join(d, "p*.png")), key=lambda x: int(re.findall(r"(\d+)\.png$", x)[0]))
        imgs = []
        for i, fp in enumerate(files):
            im = Image.open(fp).convert("RGB"); dr = ImageDraw.Draw(im)
            for x in [x for x in D.get("draws", []) if x.get("page", 0) == i]:
                size = float(x.get("size", 7)); bold = bool(x.get("bold")); col = tuple(x.get("color", [20, 40, 140]))
                maxw = float(x.get("w", 0)) * k; lines = [str(x.get("text", ""))]
                while True:
                    f = font(bold, max(6, int(size * k)))
                    lines = wrap(dr, x.get("text", ""), f, maxw) if maxw else [str(x.get("text", ""))]
                    if not maxw or (len(lines) <= int(x.get("lines", 3)) and all(dr.textlength(l, font=f) <= maxw + 1 for l in lines)) or size <= 4.5: break
                    size -= 0.5
                lh = f.size * 1.15; y = float(x["y"]) * k - lh * len(lines) / 2 if x.get("vmid", True) else float(x["y"]) * k
                for l in lines[: int(x.get("lines", 3)) if maxw else 1]:
                    tw = dr.textlength(l, font=f); al = x.get("align", "c"); X = float(x["x"]) * k
                    px = X - tw / 2 if al == "c" else (X - tw if al == "r" else X)
                    dr.text((px, y), l, font=f, fill=col); y += lh
            imgs.append(im)
        if not imgs: raise SystemExit("PDF без страниц")
        imgs[0].save(outp, "PDF", resolution=DPI, save_all=True, append_images=imgs[1:])
    print(json.dumps({"ok": True, "pages": len(imgs)}))

if __name__ == "__main__":
    if sys.argv[1] == "scan": scan(sys.argv[2])
    elif sys.argv[1] == "fill": fill(sys.argv[2], sys.argv[3], sys.argv[4])
