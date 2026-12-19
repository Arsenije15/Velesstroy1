#!/usr/bin/env python3
# VELESSTROY 1.9.124 — «💬 Написать Арсению» со страницы «УПД → ЖВК» (СКК / склад): замечание или предложение + скриншот / видео (до 50 МБ, до 5 файлов);
# у Арсения — «📨 Замечания» (Новые / Сделано), 🔔, раздел в «📤 Для Claude»; видео старше 90 дней удаляется (текст и картинки — нет). Иконка 🗗 = обновить.
# Ukrštanje: link «Поиск» ne može da piše; kladovщik i link ne čitaju zamečanija; 🔔 i «Для Claude» rade kao ranije.
import json, os, subprocess, time, urllib.request, urllib.error, urllib.parse
os.environ["no_proxy"] = "*"
B = os.environ.get("B", "http://127.0.0.1:8099"); RES = []; S = str(int(time.time()))[-5:]
def ok(n, c, i=""): RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:700]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e:
        t = e.read().decode()[:600]
        try: j = json.loads(t)
        except Exception: j = {}
        return {"_err": e.code, "_msg": j.get("message", ""), "_body": t}
q = urllib.parse.quote
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
def get(col, flt): return api("GET", f"/api/collections/{col}/records?perPage=500&sort=created&filter=" + q(flt), None, SU).get("items", [])
def user(un, role):
    if not get("users", f'username = "{un}"'):
        api("POST", "/api/collections/users/records", {"username": un, "email": un + "@m.local", "name": un, "role": role, "active": True, "password": "Passw0rd1234", "passwordConfirm": "Passw0rd1234"}, SU)
    return api("POST", "/api/collections/users/auth-with-password", {"identity": un, "password": "Passw0rd1234"})["token"]
ADM, KL = user("m124adm", "admin"), user("m124kl", "storekeeper")
def link(scope, name):
    L = api("POST", "/api/vs/skk/links/create", {"name": name, "mode": "work", "scope": scope}, ADM)
    return api("POST", "/api/vs/pub/skk/" + L.get("token", "")).get("token", ""), L.get("token", "")
SKK, SKKTOK = link("skk", "Кристина " + S); SKL, _ = link("sklad", "Склад " + S); FND, _ = link("find", "Соня " + S)
from PIL import Image
IMG = "/tmp/fb124.png"; Image.new("RGB", (320, 200), (30, 160, 90)).save(IMG)
VID = "/tmp/fb124.mp4"; open(VID, "wb").write(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 4000)
def post(tok, fields, files=()):
    a = ["curl", "-s", "--noproxy", "*", "-w", "\n%{http_code}", "-H", "Authorization: " + tok]
    for k, v in fields.items(): a += ["--form-string", f"{k}={v}"]
    for f in files: a += ["-F", "files=@" + f]
    out = subprocess.run(a + [B + "/api/vs/feedback"], capture_output=True, text=True).stdout.rsplit("\n", 1)
    try: j = json.loads(out[0] or "{}")
    except Exception: j = {}
    j["_code"] = int(out[1]) if len(out) > 1 and out[1].isdigit() else 0; return j
r1 = post(SKK, {"kind": "remark", "text": "Шифры встали не в те строки " + S, "page": "УПД → ЖВК"}, [IMG, VID])
ok("СКК: замечание со скриншотом и видео отправлено", r1["_code"] == 200 and r1.get("id"), r1)
r2 = post(SKL, {"kind": "idea", "text": "Добавить кнопку печати " + S})
ok("Склад (ссылка): предложение отправлено", r2["_code"] == 200, r2)
ok("Пусто — подсказка «Напишите текст…», не сохраняется", post(SKK, {"text": ""})["_code"] == 400, "")
ok("Больше 5 файлов — нельзя", post(SKK, {"text": "x"}, [IMG] * 6)["_code"] == 400, "")
ok("Ссылка «Поиск» писать не может", post(FND, {"text": "x"})["_code"] == 403, "")
F1 = get("feedback", f'text ~ "Шифры встали не в те строки {S}"'); f1 = F1[0] if F1 else {}
ok("Запись: имя из ссылки «(СКК)», 2 файла, страница", f1.get("by_name") == f"Кристина {S} (СКК)" and len(f1.get("files", [])) == 2 and f1.get("page") == "УПД → ЖВК" and f1.get("done") is False, f1)
ok("Админ видит замечания", len(api("GET", "/api/collections/feedback/records?perPage=50", None, ADM).get("items", [])) >= 2, "")
ok("Кладовщик не видит", api("GET", "/api/collections/feedback/records", None, KL).get("items", []) == [] or api("GET", "/api/collections/feedback/records", None, KL).get("_err") == 403, "")
ok("СКК-ссылка не видит чужие замечания", api("GET", "/api/collections/feedback/records", None, SKK).get("_err") in (403,) or api("GET", "/api/collections/feedback/records", None, SKK).get("items", []) == [], "")
cl = api("GET", "/api/vs/diary/claude", None, ADM).get("text", "")
ok("Ukrštanje «📤 Для Claude»: раздел замечаний с текстом", "ЗАМЕЧАНИЯ И ПРЕДЛОЖЕНИЯ" in cl and ("Шифры встали не в те строки " + S) in cl and "[предложение]" in cl, cl[-600:])
ok("Чистка: кладовщик не может", api("POST", "/api/vs/feedback/clean?days=0", {}, KL).get("_err") == 403, "")
c90 = api("POST", "/api/vs/feedback/clean", {}, ADM)
ok("Чистка 90 дней: свежее видео остаётся", c90.get("removed") == 0 and len(get("feedback", f'id = "{f1.get("id","")}"')[0].get("files", [])) == 2, c90)
c0 = api("POST", "/api/vs/feedback/clean?days=0", {}, ADM); f1b = get("feedback", f'id = "{f1.get("id","")}"')[0]
ok("Чистка (срок 0): видео удалено, скриншот и текст остались", c0.get("removed", 0) >= 1 and len(f1b.get("files", [])) == 1 and f1b["files"][0].endswith(".png") and f1b.get("video_removed") == 1 and f1b.get("text"), (c0, f1b.get("files"), f1b.get("video_removed")))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); pg = br.new_context(viewport={"width": 420, "height": 900}).new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(B + "/?k=" + SKKTOK); pg.wait_for_timeout(2500)
    pg.goto(B + "/zhvk.html"); pg.wait_for_selector("#fbb", timeout=15000)
    ok("zhvk: ikonice 🗗 i 💬 pored 1 · 2 · 3", pg.is_visible("#rlb") and pg.is_visible("#fbb") and "🗗" in pg.inner_text("#rlb") and "ускорить" in pg.inner_text("#rlb") and "💬" in pg.inner_text("#fbb") and "Если хотите ускорить работу" in pg.inner_text("#rlhint"), "")
    pg.click("#fbb"); pg.wait_for_selector("#fbt", state="visible", timeout=5000)
    pg.click("#fbs"); pg.wait_for_timeout(300)
    ok("Prazno — poruka, ne šalje se", "Напишите текст" in pg.inner_text("#fbmsg"), pg.inner_text("#fbmsg"))
    pg.check("input[name=fbk][value=idea]"); pg.fill("#fbt", "С телефона: нужен фильтр по дате " + S); pg.set_input_files("#fbf", [IMG]); pg.click("#fbs")
    pg.wait_for_function("document.getElementById('fbmsg').textContent.includes('Отправлено')||document.getElementById('fbmsg').textContent.includes('Не отправилось')", timeout=30000)
    ok("Sa stranice: «✔ Отправлено Арсению»", "Отправлено" in pg.inner_text("#fbmsg"), pg.inner_text("#fbmsg"))
    F2 = get("feedback", f'text ~ "нужен фильтр по дате {S}"')
    ok("Sa stranice: zapis (predlog, 1 slika)", F2 and F2[0]["kind"] == "idea" and len(F2[0]["files"]) == 1, F2)
    pg.evaluate("localStorage.removeItem('vs_auth')"); pg.goto(B + "/"); pg.wait_for_selector("#li", timeout=15000); pg.fill("#li", "m124adm"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(3500)
    pg.evaluate("ntfLoad()"); pg.wait_for_timeout(2500)
    titles = pg.evaluate("NTF.items.filter(e=>e.kind==='fb').map(e=>ntfTitle(e))")
    ok("🔔: «📨 Замечание / Предложение от …»", any("📨 Замечание от Кристина" in t for t in titles) and any("📨 Предложение" in t for t in titles), titles[:4])
    pg.goto(B + "/#/feedback"); pg.wait_for_timeout(3000); t = pg.inner_text("#main")
    ok("«📨 Замечания»: novi, ime, tip, tekst, slika", ("Кристина " + S) in t and "ЗАМЕЧАНИЕ" in t and "ПРЕДЛОЖЕНИЕ" in t and pg.locator("#main img").count() >= 1, t[:400])
    ok("Brisan video — napomena", "видео удалено через 90 дней: 1" in t, "")
    n0 = pg.locator("[data-fbd]").count(); pg.locator("[data-fbd]").first.click(); pg.wait_for_timeout(2000)
    ok("«✔ Сделано» — nestaje iz «Новые»", pg.locator("[data-fbd]").count() == n0 - 1, (n0, pg.locator("[data-fbd]").count()))
    pg.click("[data-fbt=done]"); pg.wait_for_timeout(1500)
    ok("Tab «Сделано» — sa oznakom", "СДЕЛАНО" in pg.inner_text("#main"), "")
    ok("Meni ima «Замечания» (admin)", pg.evaluate("NAV.some(n=>n[0]==='feedback')"), "")
    ok("Bez grešaka JavaScript", not errs, errs[:3])
    br.close()
print(f"\nИТОГ 1.9.124: {sum(1 for _, c in RES if c)} из {len(RES)}")
