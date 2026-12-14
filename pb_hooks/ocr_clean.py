#!/usr/bin/env python3
# VELESSTROY 1.9.111 — «✨ Очистить»: фото / PDF с телефона → читаемая копия. Бесплатно, на сервере (OpenCV, poppler).
# Обрезает лист по краям (если виден), выравнивает перспективу, убирает тень, поднимает контраст, поворачивает (rot = 0/90/180/270).
# Вызов: ocr_clean.py вход выход.(jpg|pdf) [rot]  → JSON {ok, pages, warped}
import sys, os, json, subprocess, tempfile, shutil
def out(o): sys.stdout.write(json.dumps(o, ensure_ascii=False)); sys.stdout.flush()
try:
    import cv2, numpy as np
except Exception:
    out({"error": "На сервере нет OpenCV — запустите install.sh ещё раз."}); sys.exit(0)
MAXP = 20
def warp(img):
    h, w = img.shape[:2]; s = 1000.0 / max(h, w); sm = cv2.resize(img, (int(w * s), int(h * s)))
    g = cv2.GaussianBlur(cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    e = cv2.dilate(cv2.Canny(g, 40, 120), None, iterations=2)
    cs, _ = cv2.findContours(e, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in sorted(cs, key=cv2.contourArea, reverse=True)[:5]:
        a = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(a) == 4 and 0.35 * sm.shape[0] * sm.shape[1] < cv2.contourArea(a) < 0.98 * sm.shape[0] * sm.shape[1]:
            p = a.reshape(4, 2).astype("float32") / s; r = np.zeros((4, 2), "float32"); sm_ = p.sum(1); d = np.diff(p, axis=1).ravel()
            r[0] = p[np.argmin(sm_)]; r[2] = p[np.argmax(sm_)]; r[1] = p[np.argmin(d)]; r[3] = p[np.argmax(d)]
            W = int(max(np.linalg.norm(r[2] - r[3]), np.linalg.norm(r[1] - r[0]))); H = int(max(np.linalg.norm(r[1] - r[2]), np.linalg.norm(r[0] - r[3])))
            if W < 200 or H < 200: continue
            M = cv2.getPerspectiveTransform(r, np.array([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]], "float32"))
            return cv2.warpPerspective(img, M, (W, H)), True
    return img, False
def flat(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bg = cv2.medianBlur(cv2.dilate(g, np.ones((7, 7), np.uint8)), 31)
    n = cv2.normalize(255 - cv2.absdiff(g, bg), None, 0, 255, cv2.NORM_MINMAX)
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(n)
ROT = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}
def one(img, rot):
    if max(img.shape[:2]) > 3500:
        k = 3500.0 / max(img.shape[:2]); img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    img, wp = warp(img)
    if rot in ROT: img = cv2.rotate(img, ROT[rot])
    return flat(img), wp
def main(src, dst, rot):
    tmp = tempfile.mkdtemp(prefix="vsclean")
    try:
        with open(src, "rb") as f: magic = f.read(5)
        if magic.startswith(b"%PDF"):
            subprocess.run(["pdftoppm", "-r", "200", "-jpeg", "-l", str(MAXP), src, os.path.join(tmp, "p")], check=True, timeout=300)
            pages = sorted(os.path.join(tmp, x) for x in os.listdir(tmp) if x.endswith(".jpg"))
        else:
            pages = [src]
        outs, wps = [], 0
        for i, p in enumerate(pages):
            img = cv2.imread(p)
            if img is None: continue
            o, wp = one(img, rot); wps += 1 if wp else 0
            q = os.path.join(tmp, "c%03d.jpg" % i); cv2.imwrite(q, o, [cv2.IMWRITE_JPEG_QUALITY, 82]); outs.append(q)
        if not outs: out({"error": "Не получилось открыть файл как картинку или PDF."}); return
        if dst.lower().endswith(".pdf"):
            from PIL import Image
            ims = [Image.open(q).convert("L") for q in outs]
            ims[0].save(dst, save_all=True, append_images=ims[1:], resolution=200)
        else:
            shutil.copy(outs[0], dst)
        out({"ok": True, "pages": len(outs), "warped": wps})
    except Exception as e:
        out({"error": "Не удалось очистить: " + str(e)[:200]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].lstrip("-").isdigit() else 0)
