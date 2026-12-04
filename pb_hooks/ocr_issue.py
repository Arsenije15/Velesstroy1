#!/usr/bin/env python3
# VELESSTROY 1.9.66 — текст со снимка выдачи (скриншот переписки: «Заявка 7112: Геотекстиль500-1800м2 …» + фото машины).
# 1) Yandex Vision OCR, если подключён помощник (ключ читается из файла на сервере, никуда не уходит);
# 2) иначе tesseract: находим, где начинается текст («Заявка …»), и читаем 4 варианта (×2/×3, серый/ч-б) — потом
#    количество выбирается голосованием (перечёркнутый ноль «Ø» tesseract читает то как 0, то как 6 или 9).
# Вывод: JSON {src, texts:[...], ms}. Разбор строк и сопоставление с заявками — на сервере (lib1966.js).
import sys, os, json, time, subprocess, tempfile, base64, re, urllib.request
sys.dont_write_bytecode = True
from PIL import Image, ImageOps

def env(path):
    o = {}
    try:
        for l in open(path, encoding="utf-8"):
            m = re.match(r"^([A-Z0-9_]+)='([^']*)'$", l.strip())
            if m: o[m.group(1)] = m.group(2)
    except Exception: pass
    return o

def to_image(path):
    if path.lower().endswith(".pdf") or open(path, "rb").read(5) == b"%PDF-":
        d = tempfile.mkdtemp()
        subprocess.run(["pdftoppm", "-r", "200", "-f", "1", "-l", "1", "-png", path, d + "/p"], check=True, timeout=60)
        f = sorted(os.listdir(d))[0]; return Image.open(os.path.join(d, f))
    im = Image.open(path); im = ImageOps.exif_transpose(im); return im

# 1.9.82: понятная причина, почему Yandex не прочитал (показывается в окне выдачи)
def why_http(code):
    return {401: "ключ не принят (401) — проверьте API-ключ помощника", 403: "нет доступа (403) — в Yandex Cloud сервисному аккаунту нужна роль ai.vision.user",
            429: "слишком много запросов (429) — повторите через минуту", 400: "снимок не принят (400) — слишком большой или не тот формат"}.get(code, "ошибка сервиса Yandex (HTTP %s)" % code)

def yandex(im, cfg, model="page"):
    key, folder = cfg.get("YC_KEY"), cfg.get("YC_FOLDER")
    if not key or not folder: return None, "Yandex не подключён (Настройки помощника)"
    b = tempfile.mktemp(suffix=".jpg"); im.convert("RGB").save(b, "JPEG", quality=92)
    body = json.dumps({"mimeType": "JPEG", "languageCodes": ["ru", "en"], "model": model, "content": base64.b64encode(open(b, "rb").read()).decode()}).encode()
    base = cfg.get("YC_OCR_BASE") or "https://ocr.api.cloud.yandex.net"
    err = ""
    for auth in ("Api-Key " + key, "Bearer " + key):
        try:
            rq = urllib.request.Request(base + "/ocr/v1/recognizeText", data=body, method="POST",
                headers={"Content-Type": "application/json", "Authorization": auth, "x-folder-id": folder, "x-data-logging-enabled": "false"})
            j = json.loads(urllib.request.urlopen(rq, timeout=40).read().decode())
            t = ((j.get("result") or {}).get("textAnnotation") or {}).get("fullText") or ""
            if t.strip(): return t, ""
            return None, "Yandex не нашёл текста на снимке"
        except urllib.error.HTTPError as e: err = why_http(e.code)
        except Exception as e: err = "нет связи с Yandex: " + str(e)[:100]
    return None, err

HAS_REQ = re.compile(r"(заявк|zajavk|(^|\s)\d{3,6}\s*[:;])", re.I)

# 1.9.69: размытость (дисперсия Лапласиана на снимке ~1200 px; резкий документ — сотни, размытый — единицы)
def blur_score(im):
    import numpy as np
    g = ImageOps.grayscale(im); k = 1200 / max(g.size)
    if k < 1: g = g.resize((max(1, int(g.width * k)), max(1, int(g.height * k))), Image.LANCZOS)
    a = np.asarray(g, dtype=float)
    if a.shape[0] < 3 or a.shape[1] < 3: return 999, 0
    lap = -4 * a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    return float(lap.var()), float(a.std())
BLUR_WARN = "Фото размыто — переснимите ближе, ровно и при хорошем свете (часть текста может быть прочитана неверно)."
def is_blurry(im):
    v, sd = blur_score(im); return sd > 20 and v < 30
# 1.9.69: поворот — снимок может быть вверх ногами или боком: считаем уверенно прочитанные слова при 0/90/180/270
def words_ok(g):
    f = tempfile.mktemp(suffix=".png"); g.save(f)
    r = subprocess.run(["tesseract", f, "-", "-l", "rus+eng", "--psm", "6", "tsv"], capture_output=True, text=True, timeout=90); os.remove(f)
    n = 0
    for l in r.stdout.splitlines()[1:]:
        c = l.split("\t")
        if len(c) < 12: continue
        try: conf = float(c[10])
        except Exception: continue
        if conf >= 60 and len(re.sub(r"[^A-Za-zА-Яа-яЁё0-9]", "", c[11])) >= 3: n += 1
    return n
def orient(im):
    g = ImageOps.grayscale(im); k = 1600 / max(g.size)
    if k < 1: g = g.resize((max(1, int(g.width * k)), max(1, int(g.height * k))), Image.LANCZOS)
    best = (words_ok(g), 0)
    if best[0] >= 15: return im, 0
    for r in (180, 90, 270):
        n = words_ok(g.rotate(-r, expand=True))
        if n > best[0]: best = (n, r)
    return (im.rotate(-best[1], expand=True) if best[1] else im), best[1]

def tess(im, psm="6"):
    f = tempfile.mktemp(suffix=".png"); im.save(f)
    r = subprocess.run(["tesseract", f, "-", "-l", "rus+eng", "--psm", psm], capture_output=True, text=True, timeout=90)
    os.remove(f); return r.stdout

def text_top(g):
    # где начинается текст выдачи: первая строка «Заявка …» / «7156: …» (выше — фото, их не читаем)
    f = tempfile.mktemp(suffix=".png"); g.save(f)
    r = subprocess.run(["tesseract", f, "-", "-l", "rus+eng", "--psm", "11", "tsv"], capture_output=True, text=True, timeout=90); os.remove(f)
    top = None
    for l in r.stdout.splitlines()[1:]:
        c = l.split("\t")
        if len(c) < 12: continue
        w = c[11].strip().lower()
        if re.match(r"^(заявк|zajavk)", w) or re.match(r"^\d{3,6}[:;]", w):
            y = int(c[7]); top = y if top is None else min(top, y)
    return top

def main():
    path = sys.argv[1]; cfg = env(sys.argv[2]) if len(sys.argv) > 2 else {}; hand = len(sys.argv) > 3 and sys.argv[3] == "hand"
    t0 = time.time(); im = to_image(path)
    if max(im.size) > 4000: im.thumbnail((4000, 4000))
    warn = BLUR_WARN if is_blurry(im) else ""
    im, rot = orient(im)
    # 1.9.82: печатный текст («page») и рукопись («handwritten»): «как рукопись» — сначала рукописная модель; печатная не нашла «Заявка …» — пробуем рукописную
    order = ["handwritten", "page"] if hand else ["page", "handwritten"]
    texts, used, whys = [], [], []
    t, why = yandex(im, cfg, order[0])
    if t: texts.append(t); used.append(order[0])
    elif why: whys.append(why)
    if cfg.get("YC_KEY") and (hand or not t or not HAS_REQ.search(t)) and not (why and ("401" in why or "403" in why)):
        t2, why2 = yandex(im, cfg, order[1])
        if t2: texts.append(t2); used.append(order[1])
        elif why2 and why2 not in whys: whys.append(why2)
    if texts:
        print(json.dumps({"src": "yandex", "texts": texts, "model": used, "rot": rot, "warning": warn, "ms": int((time.time() - t0) * 1000)}, ensure_ascii=False)); return
    why = "; ".join(whys)
    g = ImageOps.grayscale(im)
    g2 = g.resize((g.width * 2, g.height * 2), Image.LANCZOS)
    top = text_top(g2)
    if top is not None: g = g.crop((0, max(0, top // 2 - 25), g.width, g.height))
    texts = []
    for sc in (2, 3):
        x = g.resize((g.width * sc, g.height * sc), Image.LANCZOS)
        texts.append(tess(x)); texts.append(tess(x.point(lambda p: 255 if p > 150 else 0)))
    print(json.dumps({"src": "tesseract", "texts": texts, "yandex": why, "cropped": top is not None, "rot": rot, "warning": warn, "ms": int((time.time() - t0) * 1000)}, ensure_ascii=False))

if __name__ == "__main__":
    try: main()
    except Exception as e: print(json.dumps({"error": "Не удалось прочитать снимок: " + str(e)[:200]}, ensure_ascii=False))
