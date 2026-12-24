#!/usr/bin/env python3
# VELESSTROY 1.9.130 — спецификация к договору поставки в PDF («Печатная форма … Спецификация №… от …», Диадок / печать из Excel)
# → строки для «🧾 УПД → ЖВК»: шифр объекта, наименование (проект), наименование поставщика, марка, ед., кол-во.
# 1.9.131: и цена, суммы, НДС, сроки — для Excel «как в PDF» (14 колонок).
# Таблица «№ поз · Шифр объекта · Наименование (проект) · Наименование (поставщик) · Марка · Ед. изм. · Кол-во · …» с
# строкой номеров колонок «1 2 3 … 14»; колонки — по этой строке (на следующих страницах — те же места). Бесплатно, на сервере.
import sys, re, json, subprocess

NUMS = re.compile(r"^\s*1\s+2\s+3\s+4\s+5\s+6\s+7\s+8(\s+\d+)*\s*$")
JUNK = re.compile(r"(Страница\s+\d+\s+из|Поставщик_{2,}|Покупатель_{2,}|Передан через|Подписан|^\s*[0-9a-f]{8}-[0-9a-f]{4}-|Сертификат|Действителен|Страница\s*$|^\s*Покупате\s*$|^\s*Поставщ\s*$)", re.I)
STAMP = re.compile(r"(Передан через|Подписан|Сертификат|Действителен)", re.I)
UUID = re.compile(r"[0-9a-f]{5,8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{6,12}", re.I)
END = re.compile(r"^\s*(ИТОГО|Итого|Всего|Таблица\s*№\s*2)", re.I)
UNITW = re.compile(r"^(шт|шт\.|м|м\.|мп|м2|м3|кг|т|тн|л|упак|уп|упк|компл|к-т|комп|пар|пара|рул|бухт|бухта|набор|лист|ед)$", re.I)
SPEC = re.compile(r"Спецификаци\S*\s*№\s*([^\s,;]+?)\s*от\s*(\d{1,2})\.(\d{1,2})\.(\d{2,4})", re.I)

def out(o): sys.stdout.write(json.dumps(o, ensure_ascii=False)); sys.stdout.flush()
CODE = re.compile(r"^([A-ZА-ЯЁ]{2}\.\d\S*-)\s+(\S.*)$")
def toks(l):
    out = []
    for m in re.finditer(r"\S+(?: \S+)*", l.replace("<>", "  ")):
        c = CODE.match(m.group())   # «ВС.24.П0-Э1.1-РД- Коробка …» — шифр и наименование слиплись одним пробелом
        if c: out += [(m.start(), m.start() + len(c.group(1)), c.group(1)), (m.end() - len(c.group(2)), m.end(), c.group(2))]
        else: out.append((m.start(), m.end(), m.group()))
    return out
def joinw(parts):
    s = ""
    for p in parts:
        p = p.strip()
        if not p: continue
        s = s + p if (s.endswith("-") and not s.endswith(" -")) else (s + " " + p if s else p)
    return re.sub(r"\s+", " ", s).strip()
def num(s):
    s = re.sub(r"[\s\u00a0]", "", str(s or "")).replace(",", ".")
    try: return float(s)
    except Exception: return None

def main(path):
    t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
    m = SPEC.search(t)
    no, date = (m.group(1).rstrip("г."), "%s-%02d-%02d" % ((m.group(4) if len(m.group(4)) == 4 else "20" + m.group(4)), int(m.group(3)), int(m.group(2)))) if m else ("", None)
    tm = re.search(r"^\s*(?:ИТОГО|Итого|Всего)[^\n]*", t, re.M)
    tot_line = tm.group(0) if tm else ""
    pages = t.split("\f"); cols = None; rows = []; started = False; ended = False
    for pg in pages:
        L = pg.split("\n")
        ni = next((i for i, l in enumerate(L) if NUMS.match(l)), None)
        if ni is not None:
            cols = [(mm.start() + mm.end()) / 2 for mm in re.finditer(r"\d+", L[ni])]; seg = L[ni + 1:]; started = True
        elif started and not ended: seg = L
        else: continue
        lines = []
        for l in seg:
            if END.match(l): ended = True; break
            l = UUID.sub(" ", l)
            jm = JUNK.search(l)
            if jm:   # 1.9.131: штамп «Передан через Диадок…» справа на строке таблицы — режем только штамп, слева текст оставляем
                keep = l[:jm.start()] if STAMP.match(jm.group()) else ""
                if not keep.strip(): lines.append(""); continue
                l = keep
            lines.append(l)
        grp, g = [], []
        for l in lines + [""]:
            if l.strip() == "":
                if g: grp.append(g); g = []
            else: g.append(l)
        near = lambda x: min(range(len(cols)), key=lambda k: abs(cols[k] - x)) + 1
        for g in grp:
            C = []
            for l in g:
                d = {}
                for s, e, tx in toks(l):
                    # 1.9.131: текст двух соседних колонок слипся одним пробелом — режем по пробелу у границы колонок (если с обеих сторон ≥ 12 знаков)
                    cut = None
                    for bi in range(1, min(len(cols) - 1, 5)):
                        bd = (cols[bi] + cols[bi + 1]) / 2
                        if s < bd - 12 and e > bd + 12:
                            sp = [m.start() for m in re.finditer(" ", tx) if abs(s + m.start() - bd) <= 8]
                            if sp: cut = min(sp, key=lambda x: abs(s + x - bd)); break
                    if cut is not None:
                        d.setdefault(near(s + cut / 2), []).append(tx[:cut]); d.setdefault(near(s + cut + 1 + (len(tx) - cut - 1) / 2), []).append(tx[cut + 1:]); continue
                    d.setdefault(near((s + e) / 2), []).append(tx)
                C.append(d)
            anc = [i for i, d in enumerate(C) if any(re.fullmatch(r"\d{1,4}", x) for x in d.get(1, []))]
            if not anc:
                if rows:   # перенос строки на следующую страницу
                    for d in C:
                        for k, v in d.items(): rows[-1]["c"].setdefault(k, []).extend(v)
                continue
            # 1.9.131: текст ячейки стоит по центру строки с № позиции (сверху и снизу поровну) — границу между позициями
            # ищем так, чтобы у каждой колонки 2–5 «вверх» и «вниз» от № было поровну строк (было: к ближайшему №, имя соседа уезжало)
            owner = [None] * len(C); lo = 0
            for q, a in enumerate(anc):
                for j in range(lo, a + 1): owner[j] = a
                nxt = anc[q + 1] if q + 1 < len(anc) else None
                if nxt is None:
                    for j in range(a + 1, len(C)): owner[j] = a
                    break
                up = {k: max([a - j for j in range(lo, a + 1) if C[j].get(k)] or [0]) for k in (2, 3, 4, 5)}
                best = None
                for cut in range(a + 1, nxt + 1):
                    dn = {k: max([j - a for j in range(a + 1, cut) if C[j].get(k)] or [0]) for k in (2, 3, 4, 5)}
                    cost = (sum(abs(up[k] - dn[k]) for k in up), abs(cut - (a + nxt + 1) / 2))
                    if best is None or cost < best[0]: best = (cost, cut)
                for j in range(a + 1, best[1]): owner[j] = a
                lo = best[1]
            own = {a: {} for a in anc}
            for i, d in enumerate(C):
                for k, v in d.items(): own[owner[i]].setdefault(k, []).extend(v)
            rows += [{"c": own[a], "line": [x[2] for x in toks(g[a])], "raw": g[a], "pos": next((x for x in C[a].get(1, []) if re.fullmatch(r"\d{1,4}", x)), "")} for a in anc]
        if ended: break
    R = []
    for r in rows:
        c = r["c"]; J = lambda k: joinw(c.get(k, []))
        shifr = re.sub(r"\s+", "", J(2)) if re.search(r"[A-ZА-Я]{2}\.\d", J(2)) else J(2)
        q = num((J(7).split() or [""])[0]); unit = (J(6).split() or [""])[0]
        # строка с № позиции: «… шт 30 28,07 …» — ед. и кол-во надёжнее по порядку, чем по колонкам (страницы бывают сдвинуты)
        W = [w for x in r.get("line", []) for w in x.split()]
        for k, w in enumerate(W):
            if UNITW.match(w) and k + 1 < len(W) and num(W[k + 1]) is not None:
                unit, q = w, num(W[k + 1]); break
        name, name2 = J(3), J(4)
        if not (name or name2): continue
        # 1.9.131: колонки 8–14 (цена, сумма без НДС, ставка, НДС, сумма с НДС, сроки) — по порядку после «ед. кол-во» в строке с № позиции
        F = []
        mm = re.search(r"(?<!\S)(" + UNITW.pattern[2:-2] + r")\s+(\d+(?:[.,]\d+)?)(?=\s{2,}|\s*$)", r.get("raw", ""), re.I)
        if mm: F = [x.strip() for x in re.split(r"\s{2,}", r["raw"][mm.end():].replace("<>", " ").strip()) if x.strip()]
        F += [""] * 7
        vat = re.sub(r"[^\d,.]", "", F[2])
        # 1.9.131: в «Марка» убираем прилипшие «шт 2,00» (ед. и кол-во стоят отдельно)
        R.append({"pos": r.get("pos", ""), "shifr": shifr, "name": name or name2, "name2": name2 if name else "", "mark": re.sub(r"\s+(" + UNITW.pattern[2:-2] + r")(\s+[\d\s]+(?:[.,]\d+)?)?\s*$", "", J(5).replace("<>", ""), flags=re.I).strip(), "unit": unit, "qty": q,
                  "price": num(F[0]), "sum": num(F[1]), "vat": (vat + "%") if vat else "", "vat_sum": num(F[3]), "total": num(F[4]), "term1": F[5] or J(13), "term2": F[6] or J(14)})
    mny = [num(x) for x in re.findall(r"\d{1,3}(?:[ \u00a0]\d{3})*,\d{2}", tot_line)]
    out({"no": no, "date": date, "rows": R, "total_pdf": mny[-1] if mny else None, "pages": len([p for p in pages if p.strip()])})

if __name__ == "__main__":
    try: main(sys.argv[1])
    except Exception as e: out({"error": "Не удалось прочитать спецификацию: " + str(e)[:200]})
