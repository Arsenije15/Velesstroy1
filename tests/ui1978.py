#!/usr/bin/env python3
# VELESSTROY 1.9.78 — документы для помощника читаются и без MarkItDown (на сервере он не встал):
# встроенный разбор Word .docx / Excel .xlsx / PowerPoint .pptx (+ PDF — pdftotext); install.sh показывает причину и «встроенное чтение — OK»
import json, os, re, subprocess, tempfile, zipfile, shutil, time, urllib.request, io
os.environ["no_proxy"] = "*"
import openpyxl
R = os.environ.get("R", "/home/claude/vs_snap"); TM = R + "/pb_hooks/to_md.py"; RES = []
B = "http://127.0.0.1:8099"; T = json.load(open("/home/claude/pbtest/ctx.json"))["tokens"]; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:600]), flush=True)
D = tempfile.mkdtemp()
def run(path, name=None, nomd=True, extra=None):
    env = dict(os.environ); env.pop("VS_NO_MARKITDOWN", None)
    if nomd: env["VS_NO_MARKITDOWN"] = "1"
    a = ["python3", TM, path] + ([name] if name else [])
    p = subprocess.run((extra or []) + a, capture_output=True, text=True, timeout=120, env=env); return p.returncode, p.stdout, p.stderr
# --- файлы
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Нормы"; ws.append(["Материал", "Норма", "Ед."]); ws.append(["Арматура ф18 " + S, 1.5, "т"]); ws.append(["Бетон | B25", 12, "м3"])
wb.create_sheet("Пусто"); w2 = wb.create_sheet("Второй"); w2["B3"] = "только B3"; wb.save(D + "/t.xlsx")
js = D + "/mk.js"; open(js, "w").write("""const d=require('docx'),fs=require('fs');
const doc=new d.Document({sections:[{children:[new d.Paragraph({text:"Регламент склада",heading:d.HeadingLevel.HEADING_1}),new d.Paragraph("Выдача только по заявке %s."),new d.Paragraph({text:"Приёмка",heading:d.HeadingLevel.HEADING_2}),new d.Paragraph({text:"Проверить УПД",bullet:{level:0}}),
new d.Table({rows:[new d.TableRow({children:[new d.TableCell({children:[new d.Paragraph("Кто")]}),new d.TableCell({children:[new d.Paragraph("Что")]})]}),new d.TableRow({children:[new d.TableCell({children:[new d.Paragraph("Кладовщик")]}),new d.TableCell({children:[new d.Paragraph("Фото груза")]})]})]})]}]});
d.Packer.toBuffer(doc).then(b=>fs.writeFileSync('%s/t.docx',b));""" % (S, D))
subprocess.run(["node", js], env=dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()), timeout=60)
z = zipfile.ZipFile(D + "/t.pptx", "w"); z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
for n, txt in [(1, ["Слайд о приёмке " + S, "Фото обязательно"]), (2, ["Второй слайд"]), (10, ["Десятый"])]:
    z.writestr(f"ppt/slides/slide{n}.xml", '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree><p:sp><p:txBody>' + "".join(f"<a:p><a:r><a:t>{t}</a:t></a:r></a:p>" for t in txt) + "</p:txBody></p:sp></p:spTree></p:cSld></p:sld>")
z.close()
ok("Тестовые файлы: Word, Excel, PowerPoint", all(os.path.exists(D + f) for f in ("/t.docx", "/t.xlsx", "/t.pptx")))
# --- встроенный разбор
rc, o, e = run(D + "/t.docx")
ok("Word без MarkItDown: заголовки «# Регламент склада», «## Приёмка», текст, пункт «- Проверить УПД»", rc == 0 and "# Регламент склада" in o and "\n## Приёмка" in o and ("Выдача только по заявке " + S) in o and "- Проверить УПД" in o, (rc, o[:300], e))
ok("Word: таблица — строки «| Кто | Что |», «| Кладовщик | Фото груза |»", "| Кто | Что |" in o and "| Кладовщик | Фото груза |" in o, o)
rc, o, e = run(D + "/t.xlsx")
ok("Excel без MarkItDown: лист «## Нормы», строки таблицей, число 1.5, «|» в ячейке заменён", rc == 0 and "## Нормы" in o and ("| Арматура ф18 " + S + " | 1.5 | т |") in o and "Бетон / B25" in o, (rc, o[:300], e))
ok("Excel: пустой лист пропущен, ячейка B3 второго листа — на месте", "## Пусто" not in o and "## Второй" in o and "| только B3 |" in o, o)
env_noopx = D + "/noopx"; os.makedirs(env_noopx, exist_ok=True); open(env_noopx + "/openpyxl.py", "w").write("raise ImportError('нет openpyxl')\n")
p = subprocess.run(["python3", TM, D + "/t.xlsx"], capture_output=True, text=True, env=dict(os.environ, VS_NO_MARKITDOWN="1", PYTHONPATH=env_noopx), timeout=60)
ok("Excel без MarkItDown и без openpyxl — прямо из файла, тот же текст", p.returncode == 0 and ("| Арматура ф18 " + S + " | 1.5 | т |") in p.stdout and "| только B3 |" in p.stdout, (p.returncode, p.stdout[:200], p.stderr[-200:]))
rc, o, e = run(D + "/t.pptx")
ok("PowerPoint без MarkItDown: «## Слайд 1 … 2 … 10» и текст слайдов", rc == 0 and "## Слайд 1" in o and ("Слайд о приёмке " + S) in o and "## Слайд 2" in o and "## Слайд 10" in o and "Десятый" in o, (rc, o, e))
shutil.copy(D + "/t.docx", D + "/blob_x")
rc, o, e = run(D + "/blob_x", "Регламент.docx")
ok("Файл в хранилище без расширения (вид — по имени «Регламент.docx») — читается", rc == 0 and "# Регламент склада" in o, (rc, e))
open(D + "/bad.docx", "w").write("это не docx")
rc, o, e = run(D + "/bad.docx")
ok("Повреждённый .docx — понятная ошибка «Файл повреждён…», не падение", rc == 3 and "повреждён" in e, (rc, e))
rc, o, e = run(D + "/bad.docx", "Старый.xls")
ok("Старый .xls без xlrd — «сохраните как .xlsx»", rc == 3 and "сохраните как .xlsx" in e, (rc, e))
rc, o, e = run(D + "/bad.docx", "Картинка.jpg")
ok("Неизвестный вид — «Этот вид файла не читается: .jpg (можно: …)»", rc == 3 and "не читается: .jpg" in e, (rc, e))
open(D + "/t.txt", "w").write("Простой текст " + S)
rc, o, e = run(D + "/t.txt")
ok("txt — как есть", rc == 0 and o == "Простой текст " + S)
# перекрёстно: с MarkItDown (как в 1.9.73) — тот же смысл
rc, o, e = run(D + "/t.docx", nomd=False)
ok("Перекрёстно: с MarkItDown Word по-прежнему читается (путь 1.9.73)", rc == 0 and "Регламент склада" in o and "Кладовщик" in o, (rc, e[-200:]))
# MarkItDown есть, но падает на файле → встроенный разбор
fk = D + "/fakemd"; os.makedirs(fk + "/markitdown", exist_ok=True); open(fk + "/markitdown/__init__.py", "w").write("class MarkItDown:\n    def __init__(self, **k): pass\n    def convert(self, p): raise RuntimeError('MissingDependency docx')\n")
p = subprocess.run(["python3", TM, D + "/t.docx"], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=fk), timeout=60)
ok("MarkItDown установлен, но не читает файл (нет доп. пакетов) → встроенный разбор, без ошибки", p.returncode == 0 and "# Регламент склада" in p.stdout, (p.returncode, p.stderr[-300:]))
# --- install.sh: MarkItDown не ставится → «встроенное чтение — OK» и причина
blk = open(R + "/install.sh", encoding="utf-8").read(); i = blk.find('  if ! python3 -c "import markitdown"'); j = blk.find("  python3 -c \"import openpyxl\" 2>/dev/null && echo", i)
fb = D + "/bin"; os.makedirs(fb, exist_ok=True)
# 1.9.85: MarkItDown ставится в $APP/venv (PEP 668) — мок: venv создаётся, pip в нём не находит пакет
VPY = '#!/bin/bash\nif [ "$1" = "-c" ] && [[ "$2" == *markitdown* ]]; then exit 1; fi\nif [ "$1" = "-m" ] && [ "$2" = "pip" ] && [[ "$*" == *markitdown* ]]; then echo "ERROR: Could not find a version that satisfies the requirement markitdown (from versions: none)"; echo "ERROR: No matching distribution found for markitdown"; exit 1; fi\nif [ "$1" = "-m" ] && [ "$2" = "pip" ]; then exit 0; fi\nexit 0\n'
open(fb + "/vpy", "w").write(VPY)
open(fb + "/python3", "w").write('#!/bin/bash\nif [ "$1" = "-c" ] && [[ "$2" == *markitdown* ]]; then exit 1; fi\nif [ "$1" = "--version" ]; then echo "Python 3.8.10"; exit 0; fi\nif [ "$1" = "-m" ] && [ "$2" = "venv" ] && [ "$3" = "--help" ]; then exit 0; fi\nif [ "$1" = "-m" ] && [ "$2" = "venv" ]; then mkdir -p "$3/bin"; cp "' + fb + '/vpy" "$3/bin/python3"; chmod +x "$3/bin/python3"; exit 0; fi\nexec /usr/bin/env -u PATH python3 "$@"\n')
open(fb + "/pip3", "w").write('#!/bin/bash\necho "ERROR: Could not find a version that satisfies the requirement markitdown (from versions: none)"\necho "ERROR: No matching distribution found for markitdown"\nexit 1\n')
for f in ("python3", "pip3"): os.chmod(fb + "/" + f, 0o755)
open(D + "/blk.sh", "w").write("set -euo pipefail\nAPP=" + D + "/app\n" + blk[i:j] + "echo KRAJ\n")
p = subprocess.run(["bash", D + "/blk.sh"], capture_output=True, text=True, env=dict(os.environ, PATH=fb + ":" + os.environ["PATH"]), timeout=60)
ok("install.sh: MarkItDown не встал → «Документы для помощника: встроенное чтение (Word, Excel, PowerPoint, PDF) — OK»", "встроенное чтение (Word, Excel, PowerPoint, PDF) — OK" in p.stdout and "KRAJ" in p.stdout and "читаться не будут" not in p.stdout, (p.stdout, p.stderr[-300:]))
ok("install.sh: видна причина — версия Python и последняя строка ошибки pip", "Python 3.8.10" in p.stdout and "No matching distribution found for markitdown" in p.stdout, p.stdout)
ok("install.sh: скрипт не обрывается (set -e) и синтаксис верный", p.returncode == 0 and subprocess.run(["bash", "-n", R + "/install.sh"]).returncode == 0, (p.returncode, p.stderr[-300:]))
# --- сервер: загрузка документа (как раньше) работает, текст ищется
def form(path, tok, files):
    bd = "----vs" + S; body = io.BytesIO()
    for k, (fn, data, ct) in files:
        body.write(f"--{bd}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{fn}\"\r\nContent-Type: {ct}\r\n\r\n".encode()); body.write(data); body.write(b"\r\n")
    body.write(f"--{bd}--\r\n".encode())
    r = urllib.request.Request(B + path, data=body.getvalue(), method="POST", headers={"Authorization": tok, "Content-Type": "multipart/form-data; boundary=" + bd})
    try: return json.loads(urllib.request.urlopen(r, timeout=300).read())
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:400]}
up = form("/api/vs/ai/docs/upload", T["admin"], [("f", ("Слайды_" + S + ".pptx", open(D + "/t.pptx", "rb").read(), "application/vnd.openxmlformats-officedocument.presentationml.presentation"))])
it = (up.get("items") or [{}])[0]
full = json.loads(urllib.request.urlopen(urllib.request.Request(B + "/api/vs/ai/docs/" + it.get("id", "x"), headers={"Authorization": T["admin"]}), timeout=60).read()) if it.get("id") else {}
ok("Сервер: PowerPoint загружен в «Документы для помощника» и прочитан (текст слайдов в базе)", not up.get("_err") and ("Слайд о приёмке " + S) in full.get("text", ""), (up, full.get("text", "")[:300]))
urllib.request.urlopen(urllib.request.Request(B + "/api/vs/ai/docs/set", data=json.dumps({"id": it.get("id", "x"), "del": True}).encode(), method="POST", headers={"Authorization": T["admin"], "Content-Type": "application/json"}), timeout=60)

# ================= ЗАСТАВИЦЫ: флажок приёмки — материалы УПД, № УПД, фото груза; старые флажки; «📍 где материал по моей заявке» =================
import urllib.parse, base64, requests
from PIL import Image
from playwright.sync_api import sync_playwright
q = urllib.parse.quote
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=300).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:600]}
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&filter=" + q(flt), None, SU).get("items", [])
def rec(col, i): return api("GET", f"/api/collections/{col}/records/{i}", None, SU)
KLT = T["kl"]; KL = json.loads(base64.urlsafe_b64decode(KLT.split(".")[1] + "==="))["id"]; ADT = T["admin"]
def jpg(color):
    b = io.BytesIO(); Image.new("RGB", (64, 48), color).save(b, "JPEG"); return b.getvalue()
def att(rid, kind, color, name="a.jpg"):
    r = requests.post(B + "/api/collections/attachments/records", headers={"Authorization": KLT}, proxies={"http": None}, data={"receipt": rid, "kind": kind, "uploaded_by": KL}, files={"file": (name, jpg(color), "image/jpeg")}, timeout=60)
    return r.json()
def mkrcp(no, sup, items):
    j = api("POST", "/api/vs/upd/check", {"upd": no, "supplier": sup, "steps": True}, KLT); rid = j.get("receipt")
    if items is not None: api("POST", "/api/vs/receipt/upd_items", {"receipt": rid, "items": items}, KLT)
    return rid
def flag(material, rid=None, x=0.31, y=0.41, zone="Зона Т" + S, tok=None):
    b = {"x": x, "y": y, "zone": zone, "material": material, "color": "green", "created_by": KL}
    if rid: b["receipt"] = rid
    return api("POST", "/api/collections/smap_flags/records", b, tok or KLT)
def mkreq(no, items, tok=None):
    r = api("POST", "/api/vs/request/create", {"number": no, "object": "ОП Марина", "recipient": "Получатель " + S, "handed": True, "items": [{"material": m, "qty_ordered": str(qq), "unit": u} for (m, qq, u) in items]}, tok or KLT)
    return r.get("request")
# заявка кладовщика — раньше прихода (для уведомления)
RQ1 = mkreq("ЗФ1-" + S, [("Кирпич облицовочный М150 красный " + S, 500, "шт"), ("Гвозди строительные 100 мм " + S, 5, "кг")])
RQA = mkreq("ЗФА-" + S, [("Кирпич облицовочный М150 красный " + S, 50, "шт")], ADT)      # чужая заявка (администратора)
RQC = mkreq("ЗФЗ-" + S, [("Кирпич облицовочный М150 красный " + S, 10, "шт")])            # будет закрыта
api("PATCH", f"/api/collections/requests/records/{RQC}", {"status": "closed", "closed_at": time.strftime("%Y-%m-%d %H:%M:%S.000Z", time.gmtime())}, SU)
RQS = mkreq("ЗФУ-" + S, [("Камень бортовой БР 100.30.15 " + S, 20, "шт")])               # совпадение по № УПД (название другое)
it = get("request_items", f"request='{RQS}'")
if it: api("PATCH", f"/api/collections/request_items/records/{it[0]['id']}", {"supply_doc": "Ф78-" + S}, SU)
time.sleep(1.2)
# приёмка: УПД с материалами, 2 фото груза + фото документа
R1 = mkrcp("Ф78-" + S, "ООО Кирпичный двор " + S, [{"name": "Кирпич облицовочный М150 красный " + S, "qty": 480, "unit": "шт"}, {"name": "Раствор кладочный М100 " + S, "qty": 1.5, "unit": "м3"}, {"name": "Бортовой камень БР100.30.15 " + S, "qty": 20, "unit": "шт"}])
a1 = att(R1, "material", "red"); a2 = att(R1, "material", "blue"); ad = att(R1, "document", "white")
ok("Приёмка УПД Ф78: 3 материала, 2 фото груза + фото документа", R1 and a1.get("id") and a2.get("id") and ad.get("id"), (R1, a1, ad))
F1 = flag("УПД № Ф78-" + S + " — ООО Кирпичный двор " + S, R1)
time.sleep(0.5); f1 = rec("smap_flags", F1.get("id", "x"))
it1 = f1.get("items") or []
ok("Флажок со шага «Где выгрузили»: материалы УПД — 3 строки (название, кол-во, ед.)", len(it1) == 3 and any(x["m"] == "Кирпич облицовочный М150 красный " + S and x["q"] == "480" and x["u"] == "шт" for x in it1) and any(x["q"] == "1,5" and x["u"] == "м3" for x in it1), it1)
ok("…№ УПД на флажке и у каждого материала", f1.get("upd") == "Ф78-" + S and all(x.get("d") == "Ф78-" + S for x in it1), (f1.get("upd"), it1[:1]))
ok("…фото груза — 2 (фото документа не берётся)", len(f1.get("photo") or []) == 2 and len(f1.get("src_ph") or []) == 2, (f1.get("photo"), f1.get("src_ph")))
ok("…связан с приёмкой; поиск по флажку знает материалы («раствор кладочный»)", f1.get("receipt") == R1 and ("раствор кладочный м100 " + S) in f1.get("search_lc", ""), f1.get("search_lc", "")[:200])
att(R1, "material", "green"); time.sleep(0.5); f1 = rec("smap_flags", F1["id"])
ok("Фото груза добавили к приёмке позже — оно появилось и на флажке (3)", len(f1.get("photo") or []) == 3, f1.get("photo"))
api("POST", "/api/vs/receipt/upd_items", {"receipt": R1, "items": [{"name": "Кирпич облицовочный М150 красный " + S, "qty": 500, "unit": "шт"}, {"name": "Сетка кладочная 50х50 " + S, "qty": 10, "unit": "шт"}]}, KLT)
time.sleep(0.5); f1 = rec("smap_flags", F1["id"]); it1 = f1.get("items") or []
ok("Материалы УПД поправили: новый («Сетка кладочная») добавлен, прежние на флажке остались (ничего не удаляется)", len(it1) == 4 and any(x["m"].startswith("Сетка кладочная") for x in it1) and any(x["m"].startswith("Раствор кладочный") for x in it1), [x["m"] for x in it1])
up = api("PATCH", f"/api/collections/smap_flags/records/{F1['id']}", {"note": "ряд 2 " + S}, KLT); f1b = rec("smap_flags", F1["id"])
ok("Флажок изменили вручную (примечание) — материалы, № УПД и фото на месте", not up.get("_err") and len(f1b.get("items") or []) == 4 and f1b.get("upd") == "Ф78-" + S and len(f1b.get("photo") or []) == 3 and f1b.get("note") == "ряд 2 " + S, up)
R2 = mkrcp("Ф79-" + S, "ООО Большой УПД " + S, [{"name": "Позиция %03d %s" % (k, S), "qty": k, "unit": "шт"} for k in range(1, 151)])
F2 = flag("УПД № Ф79-" + S, R2); f2 = rec("smap_flags", F2.get("id", "x"))
api("PATCH", f"/api/collections/smap_flags/records/{F2.get('id','x')}", {"note": "правка"}, KLT); f2b = rec("smap_flags", F2.get("id", "x"))
ok("Большой УПД (150 строк) — все 150 материалов на флажке, и после правки флажка тоже (раньше было до 60)", len(f2.get("items") or []) == 150 and len(f2b.get("items") or []) == 150, (len(f2.get("items") or []), len(f2b.get("items") or [])))
# ---- старые флажки (до 1.9.78): без связи с приёмкой ----
R3 = mkrcp("Ф80-" + S, "ООО Легаси " + S, [{"name": "Утеплитель Rockwool 100 мм " + S, "qty": 12, "unit": "уп"}]); att(R3, "material", "yellow")
L1 = api("POST", "/api/collections/smap_flags/records", {"x": 0.5, "y": 0.5, "zone": "Старая " + S, "material": "УПД № Ф80-" + S + " — ООО Легаси " + S, "color": "green", "created_by": KL}, KLT)
L2 = api("POST", "/api/collections/smap_flags/records", {"x": 0.52, "y": 0.5, "zone": "Старая " + S, "material": "УПД № НЕТ-" + S + " — ООО Пропажа", "color": "green", "created_by": KL}, KLT)
L3 = api("POST", "/api/collections/smap_flags/records", {"x": 0.54, "y": 0.5, "zone": "Старая " + S, "material": "Щебень 20-40 ручной " + S, "color": "red", "created_by": KL}, KLT)
lg = api("GET", "/api/vs/map/legacy", None, KLT).get("items", []); lgi = {x["id"]: x for x in lg}
ok("«🔗 Флажки без приёмки»: Ф80 — приёмка найдена; НЕТ — «приёмки с УПД № … нет»; обычный флажок «Щебень» — не в списке", L1.get("id") in lgi and lgi[L1["id"]]["auto"] == R3 and L2.get("id") in lgi and "нет" in lgi[L2["id"]]["why"] and L3.get("id") not in lgi and F1["id"] not in lgi, [(x["material"], x["why"]) for x in lg if S in x["material"]])
bf = api("POST", "/api/vs/map/backfill", None, KLT); l1 = rec("smap_flags", L1["id"]); l2 = rec("smap_flags", L2["id"])
ok("«Дополнить все»: старый флажок Ф80 получил материал УПД, № УПД и фото груза", bf.get("linked", 0) >= 1 and l1.get("receipt") == R3 and len(l1.get("items") or []) == 1 and l1.get("upd") == "Ф80-" + S and len(l1.get("photo") or []) == 1, (bf, l1.get("items"), l1.get("photo")))
ok("…флажок без пары не тронут, остался в списке", not l2.get("receipt") and not (l2.get("items") or []) and L2["id"] in [x["id"] for x in api("GET", "/api/vs/map/legacy", None, KLT).get("items", [])])
rs = api("GET", "/api/vs/map/rcp?q=" + q("Ф80-" + S), None, KLT).get("items", [])
ok("Выбор приёмки по № УПД: находит Ф80, видно поставщика и число материалов", len(rs) == 1 and rs[0]["id"] == R3 and rs[0]["n"] == 1 and S in rs[0]["sup"], rs)
lk = api("POST", "/api/vs/map/link", {"flag": L2["id"], "receipt": R3}, KLT); l2 = rec("smap_flags", L2["id"])
ok("«🔗 Связать» вручную: флажок без пары связан с приёмкой — материал и фото добавились", lk.get("items") == 1 and lk.get("photos") == 1 and l2.get("receipt") == R3, (lk, l2.get("items")))
ok("Связать с другой приёмкой уже связанный флажок — нельзя (понятная ошибка)", api("POST", "/api/vs/map/link", {"flag": L2["id"], "receipt": R1}, KLT).get("_err") == 400)
ok("Связать может только кладовщик/руководитель/админ (СКК — нет)", api("POST", "/api/vs/map/link", {"flag": L3["id"], "receipt": R1}, T["skk1"]).get("_err") == 403)
bf2 = api("POST", "/api/vs/map/backfill", None, KLT); l1b = rec("smap_flags", L1["id"])
ok("Повторное «Дополнить все» — без повторов (материалов и фото столько же)", len(l1b.get("items") or []) == 1 and len(l1b.get("photo") or []) == 1, (bf2, l1b.get("items")))
mk = get("org_settings", "key='vs_flags_v1978'")
ok("Один раз после обновления (каждые 10 мин проверка): старые флажки дополнены сами — метка «vs_flags_v1978» есть", len(mk) == 1 and "linked" in (mk[0].get("data") or {}), mk)
# ---- 📍 уведомление ----
fa = api("GET", "/api/vs/request/flagalerts", None, KLT).get("alerts", [])
m1 = [x for x in fa if x["request"] == RQ1]
ok("📍 Уведомление: по заявке ЗФ1 — «Кирпич облицовочный …» на флажке УПД Ф78 (зона, поставщик)", m1 and m1[0]["flag"] == F1["id"] and m1[0]["flag_no"] == f1.get("no") and m1[0]["zone"] == "Зона Т" + S and m1[0]["upd"] == "Ф78-" + S and ("Кирпичный двор " + S) in m1[0]["supplier"], m1[:1])
ok("…гвозди (их нет в УПД) — без уведомления; закрытая заявка — без уведомления", not any("Гвозди" in x["material"] for x in m1) and not any(x["request"] == RQC for x in fa))
ok("…совпадение по № УПД заявки (в заявке «Камень бортовой», в УПД «Бортовой камень»)", any(x["request"] == RQS and x["why"] in ("УПД заявки", "материал") and x["flag"] == F1["id"] for x in fa), [(x["number"], x["why"]) for x in fa if x["request"] == RQS])
fa2 = api("GET", "/api/vs/request/flagalerts", None, ADT).get("alerts", [])
ok("Чужая заявка — уведомление получает её автор (администратор), не кладовщик", any(x["request"] == RQA for x in fa2) and not any(x["request"] == RQA for x in fa))
RQ2 = mkreq("ЗФ2-" + S, [("Утеплитель Rockwool 100 мм " + S, 3, "уп")])
ok("Заявка, созданная после прихода (флажок уже лежал), — без уведомления (как с актами)", not any(x["request"] == RQ2 for x in api("GET", "/api/vs/request/flagalerts", None, KLT).get("alerts", [])))
ok("Просмотр (СКК) — уведомлений о флажках нет (403/пусто)", api("GET", "/api/vs/request/flagalerts", None, T["skk1"]).get("_err") == 403 or not api("GET", "/api/vs/request/flagalerts", None, T["skk1"]).get("alerts"))
g = api("GET", "/api/vs/ai/docs/guide", None, ADT).get("text", "")
ok("Справочник помощника: флажок приёмки, «🔗 Флажки без приёмки», «📍 Материал по вашей заявке»", "Флажок приёмки" in g and "Флажки без приёмки" in g and "Материал по вашей заявке" in g)
# ---- UI ----
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 1300, "height": 900}, locale="ru-RU").new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda x: x.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2500)
    if pg.locator("#tun").count() and pg.locator("#tunx").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.evaluate("localStorage.setItem(ntfKey(),'2000-01-01')"); pg.evaluate("ntfLoad()"); pg.wait_for_timeout(2500)
    pg.click("#ntfb"); pg.wait_for_timeout(800); nt = pg.locator("#modal").inner_text()
    ok("Колокольчик: «📍 Материал по вашей заявке № ЗФ1-… : Кирпич … — флажок № …, Зона … (УПД № Ф78-…)»", ("📍 Материал по вашей заявке № ЗФ1-" + S) in nt and ("флажок № " + str(f1.get("no"))) in nt and ("УПД № Ф78-" + S) in nt, nt[:600])
    pg.locator("#modal a", has_text="ЗФ1-" + S).first.click(); pg.wait_for_timeout(1800)
    ok("Нажал уведомление → карта, открыт флажок № " + str(f1.get("no")), "#/map/o=" + F1["id"] in pg.url and pg.locator("#modal").count() == 1 and ("№ " + str(f1.get("no"))) in pg.locator("#modal").inner_text(), (pg.url, pg.locator("#modal").inner_text()[:200] if pg.locator("#modal").count() else ""))
    fv = pg.locator("#modal").inner_text() if pg.locator("#modal").count() else ""
    ok("Карточка флажка: «📄 Приёмка УПД № Ф78-… →», «Материалы по УПД (4)», 3 фото", ("Приёмка УПД № Ф78-" + S) in fv and "Материалы по УПД (4)" in fv and pg.locator("#modal img").count() == 3, fv[:400])
    if pg.locator("#modal").count(): pg.locator("#modal .box>.mx").click(); pg.wait_for_timeout(300)
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2000)
    ok("Карта: кнопка «🔗 Флажки без приёмки»", pg.locator("#maplg").count() == 1)
    pg.click("#maplg"); pg.wait_for_timeout(1200); lm = pg.locator("#modal").inner_text()
    ok("Окно «Флажки приёмок без материалов и фото»: Ф80 и НЕТ уже связаны — в списке нет", ("Ф80-" + S) not in lm and ("НЕТ-" + S) not in lm, lm[:300])
    pg.locator("#modal [data-close]").last.click(); pg.wait_for_timeout(200)
    pg.goto(B + "/#/request/" + RQ1); pg.wait_for_timeout(3000); rv = pg.locator("#main").inner_text()
    ok("Перекрёстно (1.9.49): в заявке у «Кирпич облицовочный» — «📍 Где грузить»: флажок № " + str(f1.get("no")), "Где грузить" in rv and ("№ " + str(f1.get("no"))) in rv, rv[:500])
    br.close()
ok("UI (флажки): нет ошибок JavaScript", not errs, errs[:5])

print("ИТОГ UI 1.9.78: прошло %d из %d" % (sum(1 for _, c in RES if c), len(RES)))
