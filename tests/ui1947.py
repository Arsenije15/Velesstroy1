#!/usr/bin/env python3
# VELESSTROY 1.9.47 — карта склада: рабочее поле шире снимка
import json, os, urllib.request, urllib.parse, time
os.environ["no_proxy"] = "*"
import openpyxl
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:8099"; H = "/home/claude/pbtest/"; T = json.load(open(H + "ctx.json"))["tokens"]; RES = []
def ok(n, c, i=""):
    RES.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + ("" if c else "  ← " + str(i)[:400]), flush=True)
def api(m, p, b=None, tok=None):
    r = urllib.request.Request(B + p, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try: x = urllib.request.urlopen(r).read(); return json.loads(x) if x else {}
    except urllib.error.HTTPError as e: return {"_err": e.code, "_body": e.read().decode()[:300]}
q = urllib.parse.quote; S = str(int(time.time()))[-5:]
KL = api("POST", "/api/collections/users/auth-refresh", None, T["kl"])["record"]["id"]
SU = api("POST", "/api/collections/_superusers/auth-with-password", {"identity": "root@t.local", "password": "Passw0rd1234"})["token"]
for col in ["smap_flags", "smap_cfg"]:
    for r in api("GET", f"/api/collections/{col}/records?perPage=500", None, SU).get("items", []): api("DELETE", f"/api/collections/{col}/records/" + r["id"], None, SU)
# старый флажок (до расширения) — должен остаться на том же месте снимка
old = api("POST", "/api/collections/smap_flags/records", {"x": 0.5, "y": 0.5, "material": "Старый флажок " + S, "color": "red", "created_by": KL}, T["kl"])
ok("Флажок в старой системе координат", old.get("id"), old)
ok("Сервер: левее снимка без расширенного поля — отказ", api("POST", "/api/collections/smap_flags/records", {"x": -0.2, "y": 0.4, "material": "рано", "created_by": KL}, T["kl"]).get("_err") == 400)
cf0 = api("POST", "/api/collections/smap_cfg/records", {"ext": {"l": 400, "r": 0, "t": 0, "b": 0}}, T["kl"])
ok("Сервер: флажок левее снимка (в расширенном поле) разрешён", api("POST", "/api/collections/smap_flags/records", {"x": -0.2, "y": 0.4, "material": "API левее " + S, "created_by": KL}, T["kl"]).get("id"))
ok("Сервер: дальше настроенного поля — отказ", api("POST", "/api/collections/smap_flags/records", {"x": -0.4, "y": 0.4, "material": "далеко", "created_by": KL}, T["kl"]).get("_err") == 400)
api("DELETE", "/api/collections/smap_cfg/records/" + cf0["id"], None, SU)
errs = []
def rel(pg, sel):   # положение элемента относительно снимка (0..1 внутри снимка)
    return pg.evaluate("""s=>{const e=document.querySelector(s),c=document.querySelector('#mapc'),G=mapGeo(),r=c.getBoundingClientRect(),b=e.getBoundingClientRect();
      const x0=r.left+r.width*G.PX(0)/100,y0=r.top+r.height*G.PY(0)/100,w=r.width*G.SW(1600)/100,h=r.height*G.SH(1000)/100;return [(b.left-x0)/w,(b.top-y0)/h]}""", sel)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-proxy-server"])
    c = br.new_context(viewport={"width": 1280, "height": 900}, locale="ru-RU", accept_downloads=True)
    pg = c.new_page(); pg.add_init_script("localStorage.setItem('vs_flag_form','modal')");  # 1.9.52: новый флажок теперь по шагам, здесь проверяется обычная форма
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "/"); pg.fill("#li", "kl"); pg.fill("#lp", "Passw0rd1234"); pg.click("#lb"); pg.wait_for_timeout(2000)
    if pg.locator("#tun").count(): pg.click("#tunx"); pg.wait_for_timeout(300)
    pg.goto(B + "/#/map"); pg.wait_for_timeout(2500)
    w0 = pg.locator("#mapc").bounding_box()["width"]
    z0 = rel(pg, '[data-zi="2"]'); f0 = rel(pg, f'[data-fl="{old["id"]}"]')
    pg.click('[data-md="zones"]'); pg.wait_for_timeout(500)
    ok("В «Зонах» есть кнопки рабочего поля", pg.locator("#mapext [data-ext]").count() == 6 and "1600×1000" in pg.inner_text("#mapextsz"))
    pg.click('[data-ext="l"]'); pg.wait_for_timeout(800); pg.click('[data-ext="b"]'); pg.wait_for_timeout(800)
    ok("⬅＋ и ⬇＋: поле 2000×1250, снимок указан", "2000×1250" in pg.inner_text("#mapextsz") and "снимок 1600×1000" in pg.inner_text("#mapextsz"), pg.inner_text("#mapextsz"))
    ok("Холст стал больше (рабочая поверхность шире)", pg.locator("#mapc").bounding_box()["width"] > w0 * 1.2, (w0, pg.locator("#mapc").bounding_box()["width"]))
    z1 = rel(pg, '[data-zi="2"]'); f1 = rel(pg, f'[data-fl="{old["id"]}"]')
    ok("Зоны и флажки остались на том же месте снимка", abs(z1[0] - z0[0]) < 0.004 and abs(z1[1] - z0[1]) < 0.004 and abs(f1[0] - f0[0]) < 0.004, (z0, z1, f0, f1))
    # новая зона — перетащить в левое поле
    pg.click("#mapzadd"); pg.wait_for_timeout(600)
    if pg.locator("#modal").count(): pg.fill("#modal input", "Площадка слева " + S) if pg.locator("#modal input").count() else None; pg.click("#mok") if pg.locator("#mok").count() else None
    pg.wait_for_timeout(600)
    i = pg.evaluate("MAPS.zones.length-1")
    pg.evaluate(f"(()=>{{const w=document.querySelector('#mapw');w.scrollLeft=0}})()"); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('#toast').innerHTML=''"); pg.wait_for_timeout(200)   # всплывающая подсказка внизу не должна перекрывать зону
    zb = pg.locator(f'[data-zi="{i}"]').bounding_box(); cb = pg.locator("#mapc").bounding_box()
    pg.mouse.move(zb["x"] + 12, zb["y"] + zb["height"] - 12); pg.mouse.down()   # за край: в центре стоит старый флажок
    pg.mouse.move(cb["x"] + 40, zb["y"] + zb["height"] / 2, steps=12); pg.mouse.up(); pg.wait_for_timeout(700)
    zx = pg.evaluate(f"MAPS.zones[{i}].x")
    ok("Зону можно утащить в новое поле левее снимка", zx < 0, zx)
    pg.click("#mapzsave"); pg.wait_for_timeout(1500)
    cfg = api("GET", "/api/collections/smap_cfg/records", None, T["kl"])["items"][0]
    ok("Поле и зона сохранены", cfg["ext"]["l"] == 400 and cfg["ext"]["b"] == 250 and any(z["x"] < 0 for z in cfg["zones"]), (cfg.get("ext"), [z["x"] for z in cfg["zones"]][-2:]))
    # флажок в новом поле
    pg.click('[data-md="flag"]'); pg.wait_for_timeout(400); pg.evaluate("document.querySelector('#mapw').scrollLeft=0;document.querySelector('#toast').innerHTML=''"); pg.wait_for_timeout(200)
    pg.evaluate("""(()=>{const c=document.querySelector('#mapc'),r=c.getBoundingClientRect();c.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width*150/2000,clientY:r.top+r.height*1150/1250}))})()"""); pg.wait_for_timeout(800)
    pg.fill("#fm", "Новое поле " + S); pg.click("#mok"); pg.wait_for_timeout(1500)
    nf = api("GET", "/api/collections/smap_flags/records?filter=" + q(f"material='Новое поле {S}'"), None, T["kl"])["items"]
    ok("Флажок поставлен в расширенном поле (левее и ниже снимка)", nf and nf[0]["x"] < 0 and nf[0]["y"] > 1, nf[0] if nf else None)
    pg.reload(); pg.wait_for_timeout(2500)
    ok("После перезагрузки поле то же (2000×1250)", pg.evaluate("mapGeo().CW") == 2000 and pg.evaluate("mapGeo().CH") == 1250)
    f2 = rel(pg, f'[data-fl="{old["id"]}"]')
    ok("Старый флажок — на месте после перезагрузки", abs(f2[0] - f0[0]) < 0.004 and abs(f2[1] - f0[1]) < 0.004)
    pg.click(f'[data-fl="{nf[0]["id"]}"]'); pg.wait_for_timeout(700)
    ok("Флажок в новом поле открывается", "Новое поле " + S in pg.inner_text("#modal")); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    if pg.locator("#modal").count(): pg.evaluate("document.querySelector('#modal')&&document.querySelector('#modal').remove()")
    # «Шире везде» и «Убрать пустое»
    pg.click('[data-md="zones"]'); pg.wait_for_timeout(500); pg.click('[data-ext="all"]'); pg.wait_for_timeout(800)
    ok("«Шире везде»: +половина снимка со всех сторон", pg.evaluate("[MAPS.ext.l,MAPS.ext.r,MAPS.ext.t,MAPS.ext.b]") == [1200, 800, 500, 750], pg.evaluate("MAPS.ext"))
    pg.click('[data-ext="fit"]'); pg.wait_for_timeout(800)
    e = pg.evaluate("MAPS.ext")
    ok("«Убрать пустое»: остаётся только место под объекты (слева, снизу)", e["l"] > 300 and e["b"] > 100 and e["r"] == 0 and e["t"] == 0, e)
    pg.click("#mapzsave"); pg.wait_for_timeout(1500)
    pg.click('[data-md="view"]'); pg.wait_for_timeout(500)
    with pg.expect_download() as d: pg.click("#mapxl")
    d.value.save_as(H + "map47.xlsx"); wb = openpyxl.load_workbook(H + "map47.xlsx"); txt = " ".join(str(v) for r in wb.active.iter_rows(values_only=True) for v in r if v)
    ok("Excel «что где лежит» — с флажком из нового поля (пересечение)", "Новое поле " + S in txt)
    # мини-карта в туннеле приёмки использует то же поле
    ok("Мини-карта туннеля: та же геометрия (точка на углу снимка → 0,0)", pg.evaluate("""(()=>{const G=mapGeo();const el=document.querySelector('#mapc');const r=el.getBoundingClientRect();
       const p=G.pt({clientX:r.left+r.width*G.PX(0)/100,clientY:r.top+r.height*G.PY(0)/100},el);return Math.abs(p.x)<0.002&&Math.abs(p.y)<0.002})()"""))
    br.close()
ok("Без ошибок JS", not errs, errs[:3])
# вернуть как было для других тестов
for r in api("GET", "/api/collections/smap_cfg/records?perPage=50", None, SU).get("items", []): api("DELETE", "/api/collections/smap_cfg/records/" + r["id"], None, SU)
for r in api("GET", "/api/collections/smap_flags/records?perPage=500", None, SU).get("items", []): api("DELETE", "/api/collections/smap_flags/records/" + r["id"], None, SU)
n = sum(1 for _, c in RES if c); print(f"{n}/{len(RES)} passed")
