#!/usr/bin/env python3
# VELESSTROY 1.9.129 — «📄 Из PDF (много УПД)»: склеенный PDF с многими УПД → каждый УПД отдельно.
# Каждую страницу читает тот же ocr_upd.py, что приёмка (по одной странице). Дальше:
#  • страница с № УПД — начало нового УПД (или продолжение, если № тот же);
#  • страница без № но с позициями — продолжение предыдущего;
#  • без № и без позиций — не УПД (сертификат, паспорт, доверенность) или не прочиталась — в список «проверьте глазами»;
#  • тот же № УПД с теми же позициями ещё раз — дубль (ЭДО печатает дважды), пропускаем;
#  • сумма позиций (кол-во × цена) против «Всего к оплате» — не сходится → ⚠ (часто пропущена строка).
# Бесплатно, на сервере. Ход — в файл $VS_OCR_PROGRESS («5/32»).
import sys, os, re, json, subprocess, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
def out(o): sys.stdout.write(json.dumps(o, ensure_ascii=False)); sys.stdout.flush()
def prog(s):
    p = os.environ.get("VS_OCR_PROGRESS")
    if p:
        try: open(p, "w").write(s)
        except Exception: pass

def npages(path):
    t = subprocess.run(["pdfinfo", path], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
    m = re.search(r"Pages:\s+(\d+)", t); return int(m.group(1)) if m else 0

def read_page(path, i, tmp):
    pg = os.path.join(tmp, "p%03d.pdf" % i)
    subprocess.run(["pdfseparate", "-f", str(i), "-l", str(i), path, pg], capture_output=True, timeout=60)
    env = dict(os.environ); env.pop("VS_OCR_PROGRESS", None)
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, "ocr_upd.py"), pg], capture_output=True, timeout=240, env=env)
        j = json.loads(r.stdout.decode("utf-8", "replace") or "{}")
    except Exception as e:
        j = {"error": str(e)[:200]}
    j.pop("debug", None)
    return j

def norm(s): return re.sub(r"[\s\-/.]", "", str(s or "")).upper()
def num(v):
    try: return float(str(v).replace(" ", "").replace(",", "."))
    except Exception: return None
def d2(s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(s or ""))
    return "%s.%s.%s" % (m.group(3), m.group(2), m.group(1)) if m else str(s or "")

def main(path):
    n = npages(path)
    if not n: return out({"error": "Не удалось открыть PDF."})
    if n > 120: return out({"error": "Слишком много страниц (%d). Разделите PDF — до 120 страниц за раз." % n})
    tmp = tempfile.mkdtemp(prefix="vs_updm_")
    P = []
    try:
        for i in range(1, n + 1):
            prog("%d/%d" % (i, n))
            P.append(read_page(path, i, tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    U, skipped, dups, cur = [], [], [], None
    for i, j in enumerate(P, 1):
        h = j.get("header") or {}; its = j.get("items") or []; no = (h.get("number") or "").strip()
        if no:
            if cur and norm(cur["no"]) == norm(no):
                cur["pages"].append(i); cur["items"] += its; cur["checks"].append(j.get("check") or {}); continue
            cur = {"no": no, "date": d2(h.get("date")), "sup": h.get("seller") or "", "pages": [i], "items": list(its), "checks": [j.get("check") or {}]}
            U.append(cur)
        elif its and cur:
            cur["pages"].append(i); cur["items"] += its; cur["checks"].append(j.get("check") or {})
        else:
            skipped.append({"page": i, "why": "не УПД или не прочиталась" if not j.get("error") else j["error"][:120]}); cur = None
    # тот же № УПД с теми же позициями ещё раз — дубль (ЭДО печатает дважды): оставляем первый
    sig = lambda u: [(x.get("name", "")[:40], x.get("qty")) for x in u["items"]]
    keep = []
    for u in U:
        d = next((k for k in keep if norm(k["no"]) == norm(u["no"]) and sig(k) == sig(u)), None)
        if d: dups += [{"page": p, "no": u["no"]} for p in u["pages"]]
        else: keep.append(u)
    U = keep
    for u in U:
        tot = None
        for c in u["checks"]:
            if c.get("totals_found") and c.get("total_sum"): tot = c.get("total_sum")
        s = sum((num(x.get("qty")) or 0) * (num(x.get("price")) or 0) for x in u["items"])
        warn = []
        if tot is None: warn.append("итог «Всего к оплате» не найден — сверить сумму не удалось")
        elif abs(s - tot) > max(2.0, 0.002 * tot): warn.append("сумма позиций %.2f ≠ «Всего к оплате» %.2f — возможно, пропущена строка" % (s, tot))
        bad = [k + 1 for k, x in enumerate(u["items"]) if x.get("warn") or x.get("checked") is False]
        if bad: warn.append("проверьте строки: " + ", ".join(map(str, bad[:12])))
        if not u["items"]: warn.append("позиции не прочитаны")
        u["sum"] = round(s, 2); u["total"] = tot; u["warn"] = warn
        u["sup"] = re.sub(r"^[^\wА-Яа-яЁё\"«]+", "", u["sup"]).strip()
        u["items"] = [{"name": x.get("name", ""), "qty": x.get("qty"), "unit": x.get("unit", ""), "warn": bool(x.get("warn")) or x.get("checked") is False, "page": x.get("page")} for x in u["items"]]
        del u["checks"]
    # другой № УПД, но тот же поставщик, те же позиции и сумма — похоже на одну поставку дважды
    for a in range(len(U)):
        for b in range(a + 1, len(U)):
            x, y = U[a], U[b]
            if x["sup"] == y["sup"] and x["items"] and [(i["name"][:40], i["qty"]) for i in x["items"]] == [(i["name"][:40], i["qty"]) for i in y["items"]]:
                y["warn"].append("те же позиции и количество, что в УПД № %s — не дубль ли поставки?" % x["no"])
                x["warn"].append("те же позиции и количество, что в УПД № %s — не дубль ли поставки?" % y["no"])
    out({"pages": n, "upds": U, "skipped": skipped, "dups": dups})

if __name__ == "__main__":
    try: main(sys.argv[1])
    except Exception as e: out({"error": "Не удалось разобрать PDF: " + str(e)[:200]})
