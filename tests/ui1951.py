#!/usr/bin/env python3
# VELESSTROY 1.9.51 — удаление приёмки (админ/руководитель, причина, журнал, вместе с фото/чек-листом)
import json, os, io, time, urllib.request, urllib.parse
os.environ["no_proxy"] = "*"
import requests
from PIL import Image
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r, timeout=120).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
KL = api("POST", "/api/collections/users/auth-refresh", None, T["kl"])["record"]["id"]
buf = io.BytesIO(); Image.new("RGB", (200, 150), (10, 120, 90)).save(buf, "JPEG"); JPG = buf.getvalue()
def mk(n):
    j = api("POST", "/api/vs/upd/check", {"upd": f"УД-{S}-{n}", "supplier": "ООО Тест удаления", "sender": "Склад А", "vehicle": "А123"}, T["kl"])
    rid = j.get("receipt")
    requests.post(B + "/api/collections/attachments/records", headers={"Authorization": T["kl"]}, proxies={"http": None}, data={"receipt": rid, "kind": "material", "uploaded_by": KL}, files={"file": ("p.jpg", JPG, "image/jpeg")})
    return rid
R1, R2, R3 = mk(1), mk(2), mk(3)
ok("Три приёмки с фото созданы", all([R1, R2, R3]) and len(api("GET", "/api/collections/attachments/records?filter=" + q(f"receipt='{R1}'"), None, SU)["items"]) == 1)
ok("Кладовщик удалить не может", api("POST", "/api/vs/receipt/delete", {"receipt": R1, "reason": "проба"}, T["kl"]).get("_err") in (401, 403))
ok("Через коллекцию напрямую удалить нельзя", api("DELETE", "/api/collections/receipts/records/" + R1, None, T["admin"]).get("_err") in (400, 403, 404))
ok("Без причины — отказ", api("POST", "/api/vs/receipt/delete", {"receipt": R1, "reason": " "}, T["admin"]).get("_err") == 400)
d = api("POST", "/api/vs/receipt/delete", {"receipt": R2, "reason": "дубль " + S}, T["boss"])
ok("Руководитель удаляет с причиной", d.get("ok") and d["deleted"]["upd"] == f"УД-{S}-2" and d["deleted"]["files"] == 1, d)
ok("Приёмки больше нет", api("GET", "/api/collections/receipts/records/" + R2, None, SU).get("_err") == 404)
ok("Её фото и чек-лист удалены вместе с ней", api("GET", "/api/collections/attachments/records?filter=" + q(f"receipt='{R2}'"), None, SU)["totalItems"] == 0 and api("GET", "/api/collections/checklist_items/records?filter=" + q(f"receipt='{R2}'"), None, SU)["totalItems"] == 0)
lg = api("GET", "/api/collections/activity_log/records?filter=" + q(f"action='receipt_delete' && entity_id='{R2}'"), None, SU).get("items", [])
ok("Запись в журнале: кто, что, причина", lg and "дубль " + S in lg[0].get("summary", "") and f"УД-{S}-2" in lg[0].get("summary", ""), lg[:1])
ok("Другие приёмки не тронуты (пересечение)", api("GET", "/api/collections/receipts/records/" + R1, None, SU).get("id") == R1)
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    for who, can_del in [("kl", False), ("admin", True)]:
        c = br.new_context(viewport={"width": 390, "height": 844}, locale="ru-RU", is_mobile=True, has_touch=True)
        pg = c.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
        pg.goto(B + "/"); pg.fill("#li", who); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
        if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
        pg.goto(B + f"/#/receipt/{R1}"); pg.wait_for_timeout(2500)
        ok(f"[{who}] кнопка «🗑 Удалить» {'есть' if can_del else 'нет'}", (pg.locator("#rcDel").count() == 1) == can_del)
        if can_del:
            pg.click("#rcDel"); pg.wait_for_timeout(500)
            t = pg.inner_text("#modal")
            ok("Окно: что удалится (фото 1)", f"УД-{S}-1" in t and "фото и документы — 1" in t, t[:300])
            pg.click("#rdok"); pg.wait_for_timeout(600)
            ok("Без причины не удаляет", pg.locator("#modal").count() == 1 and api("GET", "/api/collections/receipts/records/" + R1, None, SU).get("id") == R1)
            pg.fill("#rdr", "ошибка в УПД"); pg.click("#rdok"); pg.wait_for_timeout(2000)
            ok("Удалено → список приёмок", pg.url.endswith("#/receive") and api("GET", "/api/collections/receipts/records/" + R1, None, SU).get("_err") == 404)
            ok("В списке приёмок её нет, третья на месте", f"УД-{S}-1" not in pg.inner_text("#main") and f"УД-{S}-3" in pg.inner_text("#main"), pg.inner_text("#main")[:300])
        c.close()
    br.close()
ok("Без JS-ошибок", not errs, errs[:3])
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
