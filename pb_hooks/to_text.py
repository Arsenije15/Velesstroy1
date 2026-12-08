#!/usr/bin/env python3
# VELESSTROY 1.9.96 — «📝 Текст из файла»: любой файл → текст. Бесплатно, без нейросети.
# PDF — сначала текст из самого PDF (pdftotext -layout); меньше ~30 знаков — это скан: страницы картинками
# (pdftoppm 200 dpi, не больше 10 страниц) → tesseract rus+eng. Фото → tesseract (поворот страницы определяется сам:
# --psm 0 → повернуть → --psm 1). Word / Excel / PowerPoint / txt — через to_md.py (тот же, что документы помощника).
# Запуск: python3 to_text.py <файл> <имя> → JSON {text, pages, how, warn} на stdout.
import sys, os, re, json, subprocess, tempfile, shutil

MAX_PAGES = 10
IMG = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".heic", ".heif")
HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, timeout=200):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except FileNotFoundError as e:
        return 127, "", str(e)


def pdf_pages(p):
    c, o, _ = run(["pdfinfo", p], 30)
    m = re.search(r"^Pages:\s+(\d+)", o, re.M)
    return int(m.group(1)) if m else 0


def rotate_if_needed(img, tmp):
    # поворот страницы: tesseract --psm 0 говорит «Rotate: 90/180/270»; поворачиваем картинку и читаем как обычно
    c, o, e = run(["tesseract", img, "-", "--psm", "0"], 60)
    m = re.search(r"Rotate:\s*(\d+)", o + e)
    ang = int(m.group(1)) if m else 0
    if ang not in (90, 180, 270):
        return img, 0
    try:
        import cv2
        im = cv2.imread(img)
        if im is None:
            return img, 0
        code = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}[ang]
        out = os.path.join(tmp, "rot_" + os.path.basename(img) + ".png")
        cv2.imwrite(out, cv2.rotate(im, code))
        return out, ang
    except Exception:
        return img, 0


def ocr(img, tmp):
    src, ang = rotate_if_needed(img, tmp)
    c, o, e = run(["tesseract", src, "-", "-l", "rus+eng", "--psm", "1"], 200)
    if c != 0 and not o.strip():
        raise RuntimeError("распознавание не запустилось: " + (e.strip()[:200] or "tesseract"))
    return o, ang


def clean(t):
    t = t.replace("\x0c", "\n").replace("\u0000", "")
    t = re.sub(r"[ \t]+\n", "\n", t)
    return re.sub(r"\n{4,}", "\n\n\n", t).strip()


def main():
    p = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else p
    ext = os.path.splitext(name)[1].lower() or os.path.splitext(p)[1].lower()
    res = {"text": "", "pages": 0, "how": "", "warn": ""}
    tmp = tempfile.mkdtemp(prefix="totext_")
    try:
        if ext == ".pdf":
            n = pdf_pages(p)
            res["pages"] = n
            c, o, _ = run(["pdftotext", "-layout", p, "-"], 120)
            if len(re.sub(r"\s+", "", o)) >= 30:
                res["text"], res["how"] = clean(o), "текст из PDF"
            else:   # скан
                last = min(n or MAX_PAGES, MAX_PAGES)
                run(["pdftoppm", "-r", "200", "-f", "1", "-l", str(last), "-png", p, os.path.join(tmp, "pg")], 240)
                imgs = sorted(f for f in os.listdir(tmp) if f.startswith("pg") and f.endswith(".png"))
                parts, rot = [], 0
                for i, f in enumerate(imgs):
                    t, a = ocr(os.path.join(tmp, f), tmp)
                    rot += 1 if a else 0
                    parts.append(("— стр. %d —\n" % (i + 1) if len(imgs) > 1 else "") + t.strip())
                res["text"], res["how"] = clean("\n\n".join(parts)), "распознано"
                if n > MAX_PAGES:
                    res["warn"] = "распознаны первые %d страниц из %d" % (MAX_PAGES, n)
                if rot:
                    res["warn"] = (res["warn"] + "; " if res["warn"] else "") + "повёрнутых страниц: %d (повёрнуты сами)" % rot
        elif ext in IMG:
            res["pages"] = 1
            t, a = ocr(p, tmp)
            res["text"], res["how"] = clean(t), "распознано"
            if a:
                res["warn"] = "фото было повёрнуто на %d° — повернул сам" % a
        else:   # Word / Excel / PowerPoint / txt — тот же разбор, что «Документы для помощника»
            c, o, e = run([sys.executable, os.path.join(HERE, "to_md.py"), p, name], 200)
            res["text"], res["how"], res["pages"] = clean(o), "текст из файла", 1
            if c != 0 and not o.strip():
                res["warn"] = "не удалось прочитать: " + (e.strip().splitlines() or ["?"])[-1][:200]
        if not res["text"] and not res["warn"]:
            res["warn"] = "текста не нашёл — сфотографируйте ровнее и при хорошем свете"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"text": "", "pages": 0, "how": "", "warn": "", "error": "Чтение файла: " + str(e)[:300]}, ensure_ascii=False))
