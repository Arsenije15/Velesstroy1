#!/usr/bin/env python3
# VELESSTROY 1.9.73 — штамп на фото задачи стропальщикам: крупно «ШАГ 1» сверху, внизу полоса: что/сколько, откуда → куда, задача/место/кран/бригада/дата.
# stamp_photo.py <in> <out.jpg> <json: {"badge":"ШАГ 1","sub":"фото 1 из 3","lines":[...]}>  — оригинал не меняется
import sys, json, glob
from PIL import Image, ImageDraw, ImageOps, ImageFont

def font(bold, size):
    for n in (["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "FreeSansBold.ttf"] if bold else ["DejaVuSans.ttf", "LiberationSans-Regular.ttf", "FreeSans.ttf"]):
        for p in glob.glob("/usr/share/fonts/**/" + n, recursive=True): return ImageFont.truetype(p, size)
    for p in glob.glob("/usr/share/fonts/**/*.ttf", recursive=True):
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()

def wrap(dr, t, f, w):
    out, line = [], ""
    for x in str(t).split():
        tt = (line + " " + x).strip()
        if dr.textlength(tt, font=f) <= w or not line: line = tt
        else: out.append(line); line = x
    if line: out.append(line)
    return out

def main(src, dst, spec):
    S = json.loads(spec)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    k = min(1.0, 1600.0 / max(im.size)); im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k)))) if k < 1 else im
    W, H0 = im.size; fs = max(18, W // 34); pad = int(fs * 0.7); lh = int(fs * 1.3)
    tmp = ImageDraw.Draw(im); fr = font(False, fs); fb = font(True, int(fs * 1.1))
    L = []
    for i, t in enumerate([x for x in S.get("lines", []) if x]):
        f = fb if i == 0 else fr
        L += [(s, f, i) for s in wrap(tmp, t, f, W - pad * 2)]
    band = len(L) * lh + pad * 2 if L else 0
    out = Image.new("RGB", (W, H0 + band), (17, 24, 39)); out.paste(im, (0, 0)); dr = ImageDraw.Draw(out)
    if band:
        dr.rectangle([0, H0, W, H0 + max(4, fs // 5)], fill=(245, 158, 11))
        for n, (s, f, i) in enumerate(L): dr.text((pad, H0 + pad + lh * n), s, font=f, fill=(251, 191, 36) if i == 0 else (255, 255, 255))
    # крупная метка «ШАГ 1» в левом верхнем углу
    b = S.get("badge", ""); sub = S.get("sub", "")
    if b:
        fbig = font(True, max(28, W // 11)); fsub = font(True, max(16, W // 34))
        bw = max(dr.textlength(b, font=fbig), dr.textlength(sub, font=fsub) if sub else 0) + pad * 2
        bh = fbig.size * 1.2 + (fsub.size * 1.3 if sub else 0) + pad
        dr.rounded_rectangle([pad, pad, pad + bw, pad + bh], radius=max(8, fs // 2), fill=(245, 158, 11), outline=(17, 24, 39), width=max(2, fs // 8))
        dr.text((pad * 2, pad + pad // 2), b, font=fbig, fill=(17, 24, 39))
        if sub: dr.text((pad * 2, pad + pad // 2 + fbig.size * 1.2), sub, font=fsub, fill=(17, 24, 39))
    out.save(dst, "JPEG", quality=86)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
