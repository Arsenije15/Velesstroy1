#!/usr/bin/env python3
# VELESSTROY 1.9.130 — спецификация к договору поставки в PDF («Печатная форма … Спецификация №… от …», Диадок / печать из Excel)
# → строки для «🧾 УПД → ЖВК»: шифр объекта, наименование (проект), наименование поставщика, марка, ед., кол-во.
# Таблица «№ поз · Шифр объекта · Наименование (проект) · Наименование (поставщик) · Марка · Ед. изм. · Кол-во · …» с
# строкой номеров колонок «1 2 3 … 14»; колонки — по этой строке (на следующих страницах — те же места). Бесплатно, на сервере.
import sys, re, json, subprocess

NUMS = re.compile(r"^\s*1\s+2\s+3\s+4\s+5\s+6\s+7\s+8(\s+\d+)*\s*$")
JUNK = re.compile(r"(Страница\s+\d+\s+из|Поставщик_{2,}|Покупатель_{2,}|Передан через|Подписан|^\s*[0-9a-f]{8}-[0-9a-f]{4}-|Сертификат|Действителен|Страница\s*$|^\s*Покупате\s*$|^\s*Поставщ\s*$)", re.I)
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
            if JUNK.search(l): lines.append(""); continue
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
                for s, e, tx in toks(l): d.setdefault(near((s + e) / 2), []).append(tx)
                C.append(d)
            anc = [i for i, d in enumerate(C) if any(re.fullmatch(r"\d{1,4}", x) for x in d.get(1, []))]
            if not anc:
                if rows:   # перенос строки на следующую страницу
                    for d in C:
                        for k, v in d.items(): rows[-1]["c"].setdefault(k, []).extend(v)
                continue
            own = {a: {} for a in anc}
            for i, d in enumerate(C):
                a = min(anc, key=lambda a: (abs(a - i), a))   # поровну — к верхнему номеру
                for k, v in d.items(): own[a].setdefault(k, []).extend(v)
            rows += [{"c": own[a], "line": [x[2] for x in toks(g[a])]} for a in anc]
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
        R.append({"shifr": shifr, "name": name or name2, "name2": name2 if name else "", "mark": J(5).replace("<>", "").strip(), "unit": unit, "qty": q})
    out({"no": no, "date": date, "rows": R, "pages": len([p for p in pages if p.strip()])})

if __name__ == "__main__":
    try: main(sys.argv[1])
    except Exception as e: out({"error": "Не удалось прочитать спецификацию: " + str(e)[:200]})
