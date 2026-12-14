#!/usr/bin/env python3
# VELESSTROY 1.9.106 — распознать со скана ТОЛЬКО указанные страницы PDF (одна заявка): вырезать их в отдельный PDF и прочитать ocr_zayavka.py с картинками строк.
# Вызов: zay_ocr_pages.py файл.pdf 21,22,23 → JSON ocr_zayavka (+ crop/struck у позиций). Бесплатно, на сервере.
import sys, os, json, subprocess, tempfile, shutil
MAXP = 20   # 1.9.111: было 6 — 19 фото подряд читались только первые 6
def out(o): sys.stdout.write(json.dumps(o, ensure_ascii=False)); sys.stdout.flush()
def main(path, pages):
    tmp = tempfile.mkdtemp(prefix="vszop")
    try:
        parts = []
        for p in pages[:MAXP]:
            f = os.path.join(tmp, "p%03d.pdf" % p)
            subprocess.run(["pdfseparate", "-f", str(p), "-l", str(p), path, f], check=True, timeout=60); parts.append(f)
        one = os.path.join(tmp, "z.pdf")
        if len(parts) == 1: shutil.copy(parts[0], one)
        else: subprocess.run(["pdfunite"] + parts + [one], check=True, timeout=60)
        here = os.path.dirname(os.path.abspath(__file__))
        r = subprocess.run([sys.executable, os.path.join(here, "ocr_zayavka.py"), one, "--crops"], capture_output=True, timeout=1500)
        txt = r.stdout.decode("utf-8", "ignore")
        try: j = json.loads(txt)
        except Exception: j = {"error": "распознавание не дало результата"}
        j.pop("debug", None); j["src_pages"] = pages[:MAXP]
        for dd in j.get("docs") or []: dd["pages"] = [pages[k - 1] for k in dd.get("pages", []) if 0 < k <= len(pages)]   # номера страниц исходного PDF
        if not j.get("items"):   # не распознано — картинки страниц, чтобы ввести вручную, не открывая PDF
            import base64
            prev = []
            for f in parts:
                subprocess.run(["pdftoppm", "-r", "80", "-jpeg", "-jpegopt", "quality=60", "-singlefile", f, f[:-4]], timeout=60)
                if os.path.exists(f[:-4] + ".jpg"): prev.append(base64.b64encode(open(f[:-4] + ".jpg", "rb").read()).decode())
            j["previews"] = prev
        if len(pages) > MAXP: j["skipped_pages"] = pages[MAXP:]
        out(j)
    except Exception as e:
        out({"error": "Не удалось распознать страницы " + ",".join(map(str, pages)) + ": " + str(e)[:150]})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__":
    main(sys.argv[1], [int(x) for x in sys.argv[2].split(",") if x.strip()])
