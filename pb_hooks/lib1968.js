// VELESSTROY 1.9.68 — дашборд: что человек чаще открывает (журнал действий + открытия разделов), календарь, погода (согласие 5 моделей), переводчик
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
const jobj = (v, d) => { if (v && typeof v === "object") return v; try { const x = JSON.parse(v || ""); return x && typeof x === "object" ? x : d; } catch (_) { return d; } };
const pad = (n) => (n < 10 ? "0" : "") + n;
const ymd = (d) => d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate());

// ---------- настройки и учёт открытий (коллекция dash_prefs, только через эти маршруты) ----------
function prefRec(app, uid, create) {
  try { return app.findFirstRecordByFilter("dash_prefs", "user = {:u}", { u: uid }); } catch (_) {}
  if (!create) return null;
  const r = new Record(app.findCollectionByNameOrId("dash_prefs")); r.set("user", uid); r.set("usage", {}); r.set("cfg", {}); return r;
}
const CFG0 = { place: "Геленджик", lat: 44.5622, lon: 38.0848, crane_ms: 15, wx_base: "" };
function cfg(app) { const r = prefRec(app, "_global", false); const c = r ? jobj(r.getString("cfg"), {}) : {}; return Object.assign({}, CFG0, c); }
function setCfg(app, b) {
  const c = cfg(app);
  if (b.place != null) c.place = String(b.place).trim().slice(0, 80) || CFG0.place;
  if (b.lat != null && b.lat !== "") { const v = Number(String(b.lat).replace(",", ".")); if (!(v >= -90 && v <= 90)) throw new BadRequestError("Широта: число от -90 до 90"); c.lat = v; }
  if (b.lon != null && b.lon !== "") { const v = Number(String(b.lon).replace(",", ".")); if (!(v >= -180 && v <= 180)) throw new BadRequestError("Долгота: число от -180 до 180"); c.lon = v; }
  if (b.crane_ms != null && b.crane_ms !== "") { const v = Number(String(b.crane_ms).replace(",", ".")); if (!(v >= 5 && v <= 40)) throw new BadRequestError("Ветер для кранов: от 5 до 40 м/с"); c.crane_ms = v; }
  if (b.wx_base != null) { const v = String(b.wx_base).trim(); if (v && !/^http:\/\/127\.0\.0\.1:\d+\/?$/.test(v)) throw new BadRequestError("wx_base — только http://127.0.0.1:порт (для проверки)"); c.wx_base = v; }
  const r = prefRec(app, "_global", true); r.set("cfg", c); app.save(r);
  return c;
}
// открытия разделов: {"2026-11-29": {"requests": 3}}; храним 60 дней
function hit(app, uid, h, tzMin) {
  const keys = Object.keys(h || {}).filter((k) => /^[a-z]{2,12}$/.test(k)).slice(0, 40);
  if (!keys.length) return 0;
  const r = prefRec(app, uid, true); const u = jobj(r.getString("usage"), {});
  const day = ymd(new Date(Date.now() - (Number(tzMin) || 0) * 60000));
  const D = u[day] || (u[day] = {}); let n = 0;
  keys.forEach((k) => { const v = Math.max(0, Math.min(200, Math.round(Number(h[k]) || 0))); if (v) { D[k] = (D[k] || 0) + v; n += v; } });
  const lim = ymd(new Date(Date.now() - 61 * 864e5));
  Object.keys(u).forEach((d) => { if (d < lim) delete u[d]; });
  r.set("usage", u); app.save(r);
  return n;
}
// действие из журнала → раздел программы
function secOf(a, en) {
  a = String(a || ""); en = String(en || "");
  if (/^inbox_/.test(a)) return "inbox";
  if (/^(request_|req_share|archive_|pass_|issue_parse)/.test(a)) return "requests";
  if (/^leftover_/.test(a)) return "leftovers";
  if (/^shipment_/.test(a)) return "ship";
  if (/^(receipt_|approval_|nonconformity|check_done)/.test(a) || ((a === "create" || a === "update") && en === "receipts")) return "receive";
  if (/^(skk_|upd_|cert_|acts_import|sfiles_import|whin_)/.test(a)) return "skk";
  if (/^(reserve|reservation_|resource_status)/.test(a) || en === "resources") return "resources";
  if (a === "topic") return "topics";
  if (/^oper_/.test(a)) return "oper";
  if (/^mpz_/.test(a)) return "mpz";
  if (a === "ai_ask") return "ai";
  if (/^backup_/.test(a)) return "backup";
  if (/^(user_|demo_)/.test(a) || en === "users") return "users";
  if (/^field/.test(a)) return "fields";
  if (/^ureg_/.test(a)) return "ureg";
  if (/^zreg_/.test(a)) return "zreg";
  if (/^fstock_/.test(a)) return "fstock";
  if (a === "item_flag") return "map";
  if (a === "broadcast") return "bc";
  if (/^supplier_/.test(a) || en === "rules") return "rules";
  return "";
}
const SKIP = { dash: 1, "": 1 };
function rank(app, uid, days) {
  days = days || 60;
  const since = new Date(Date.now() - days * 864e5).toISOString().replace("T", " ");
  const S = {};
  const add = (k) => S[k] || (S[k] = { k, opens: 0, acts: 0, score: 0, last: "" });
  rows(app, "SELECT action, entity, COUNT(*) AS n, MAX(created) AS last FROM activity_log WHERE user = {:u} AND created >= {:s} GROUP BY action, entity",
    { action: "", entity: "", n: 0, last: "" }, { u: uid, s: since }).forEach((x) => {
    const k = secOf(x.action, x.entity); if (!k) return; const o = add(k); o.acts += x.n; o.score += 2 * x.n; if (x.last > o.last) o.last = x.last;
  });
  const r = prefRec(app, uid, false); const u = r ? jobj(r.getString("usage"), {}) : {};
  const d14 = ymd(new Date(Date.now() - 14 * 864e5));
  Object.keys(u).forEach((d) => { const D = u[d] || {}; Object.keys(D).forEach((k) => { if (SKIP[k]) return; const o = add(k); const n = Number(D[k]) || 0; o.opens += n; o.score += d >= d14 ? n : n / 2; if (d > o.last.slice(0, 10)) o.last = d; }); });
  return Object.keys(S).map((k) => S[k]).filter((o) => o.score > 0).sort((a, b) => b.score - a.score || (b.last > a.last ? 1 : -1))
    .map((o) => ({ k: o.k, opens: o.opens, acts: o.acts, score: Math.round(o.score * 10) / 10 }));
}

// ---------- календарь ----------
function locDay(iso, tz) { const t = Date.parse(String(iso || "").replace(" ", "T")); if (isNaN(t)) return ""; return new Date(t - tz * 60000).toISOString().slice(0, 10); }
function locTime(iso, tz) { const t = Date.parse(String(iso || "").replace(" ", "T")); if (isNaN(t)) return ""; return new Date(t - tz * 60000).toISOString().slice(11, 16); }
function txtDay(s) { s = String(s || "").trim(); let m = s.match(/(\d{1,2})[.\/-](\d{1,2})[.\/-](\d{2,4})/); if (m) { const y = m[3].length === 2 ? "20" + m[3] : m[3]; return y + "-" + pad(+m[2]) + "-" + pad(+m[1]); } m = s.match(/(\d{4})-(\d{2})-(\d{2})/); return m ? m[0] : ""; }
function cal(app, uid, from, to, tz) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(from) || !/^\d{4}-\d{2}-\d{2}$/.test(to) || to < from) throw new BadRequestError("Период: from/to в виде ГГГГ-ММ-ДД");
  if ((Date.parse(to) - Date.parse(from)) / 864e5 > 62) throw new BadRequestError("Период не длиннее 62 дней");
  tz = Math.max(-840, Math.min(840, Number(tz) || 0));
  // границы периода в UTC (с запасом на часовой пояс)
  const f = new Date(Date.parse(from + "T00:00:00Z") + tz * 60000).toISOString().replace("T", " ");
  const t = new Date(Date.parse(to + "T23:59:59Z") + tz * 60000).toISOString().replace("T", " ");
  const ev = []; const inR = (d) => d && d >= from && d <= to;
  // брони кранов / техники / людей — на каждый день брони
  rows(app, "SELECT r.id AS id, r.start AS st, r.\"end\" AS en, r.qty AS qty, r.site AS site, r.purpose AS purpose, r.status AS status, r.responsible AS resp, s.name AS name, s.category AS cat, s.unit AS unit FROM reservations r LEFT JOIN resources s ON s.id = r.resource WHERE r.status IN ('reserved','in_work') AND r.start <= {:t} AND r.\"end\" >= {:f} ORDER BY r.start LIMIT 600",
    { id: "", st: "", en: "", qty: 0, site: "", purpose: "", status: "", resp: "", name: "", cat: "", unit: "" }, { f, t }).forEach((x) => {
    const d0 = locDay(x.st, tz), d1 = locDay(x.en, tz); if (!d0) return;
    let d = d0 < from ? from : d0; const last = d1 > to ? to : (d1 || d0); let guard = 0;
    while (d <= last && guard++ < 63) {
      ev.push({ d, t: d === d0 ? locTime(x.st, tz) : "", t2: d === d1 ? locTime(x.en, tz) : "", k: "res", cat: x.cat, ti: (x.cat === "worker" ? "👷 " : "🏗 ") + (x.name || "Ресурс") + (x.qty > 1 ? " × " + x.qty : ""),
        s: [x.site, x.purpose, x.resp].filter(Boolean).join(" · ") + (x.status === "in_work" ? " · в работе" : ""), h: "#/resources/" + (x.cat || "crane") });
      d = ymd(new Date(Date.parse(d + "T00:00:00Z") + 864e5));
    }
  });
  // открытые заявки: планируемая дата получения ТМЦ
  rows(app, "SELECT id, number, object, recipient, planned_date AS pl FROM requests WHERE status = 'open' AND planned_date != '' LIMIT 5000",
    { id: "", number: "", object: "", recipient: "", pl: "" }).forEach((x) => {
    const d = txtDay(x.pl); if (!inR(d)) return;
    ev.push({ d, t: "", k: "req", ti: "▤ Заявка № " + (x.number || "—") + " — получение ТМЦ", s: [x.object, x.recipient].filter(Boolean).join(" · "), h: "#/request/" + x.id });
  });
  // напоминания по заявкам
  rows(app, "SELECT n.id AS id, n.text AS text, n.remind_at AS at, n.request AS rq, q.number AS no FROM request_notes n LEFT JOIN requests q ON q.id = n.request WHERE (n.done = 0 OR n.done IS NULL OR n.done = '' OR n.done = 'false') AND n.remind_at != '' AND n.remind_at >= {:f} AND n.remind_at <= {:t} LIMIT 500",
    { id: "", text: "", at: "", rq: "", no: "" }, { f, t }).forEach((x) => {
    ev.push({ d: locDay(x.at, tz), t: locTime(x.at, tz), k: "rnote", ti: "🔔 По заявке № " + (x.no || "—"), s: String(x.text || "").slice(0, 160), h: "#/request/" + x.rq });
  });
  // отгрузки: отправлены / доставлены
  rows(app, "SELECT s.id AS id, s.vehicle AS veh, s.driver AS drv, s.sent_at AS sa, s.delivered_at AS da, q.number AS no, q.id AS rq FROM request_shipments s LEFT JOIN requests q ON q.id = s.request WHERE (s.sent_at >= {:f} AND s.sent_at <= {:t}) OR (s.delivered_at >= {:f} AND s.delivered_at <= {:t}) LIMIT 500",
    { id: "", veh: "", drv: "", sa: "", da: "", no: "", rq: "" }, { f, t }).forEach((x) => {
    const sub = [x.veh, x.drv].filter(Boolean).join(" · ");
    if (x.sa && x.sa >= f && x.sa <= t) ev.push({ d: locDay(x.sa, tz), t: locTime(x.sa, tz), k: "ship", ti: "🚚 Отгрузка отправлена" + (x.no ? " · заявка № " + x.no : ""), s: sub, h: x.rq ? "#/request/" + x.rq : "#/home" });
    if (x.da && x.da >= f && x.da <= t) ev.push({ d: locDay(x.da, tz), t: locTime(x.da, tz), k: "ship", ti: "✅ Отгрузка доставлена" + (x.no ? " · заявка № " + x.no : ""), s: sub, h: x.rq ? "#/request/" + x.rq : "#/home" });
  });
  // мои заметки с напоминанием (те же, что в «📝 Заметки»)
  try {
    require(`${__hooks}/lib1944.js`).get(app, uid).forEach((x) => {
      if (!x || x.del || x.done || !x.remind) return; const d = locDay(x.remind, tz); if (!inR(d)) return;
      ev.push({ d, t: locTime(x.remind, tz), k: "note", id: x.id, ti: "📝 " + String(x.text || "").split("\n")[0].slice(0, 120), s: "", h: "" });
    });
  } catch (_) {}
  // итог дня по журналу (что реально сделано на складе)
  const mod = (tz <= 0 ? "+" : "-") + Math.abs(tz) + " minutes";
  const SUM = { request_issue: "выдач", receipt_complete: "приёмок закрыто", request_create: "заявок создано", upd_check: "УПД проверено", shipment_send: "отгрузок", skk_act_create: "актов СКК" };
  const byDay = {};
  rows(app, "SELECT strftime('%Y-%m-%d', created, {:m}) AS d, action, COUNT(*) AS n FROM activity_log WHERE created >= {:f} AND created <= {:t} AND action IN ('request_issue','receipt_complete','request_create','upd_check','shipment_send','skk_act_create') GROUP BY d, action",
    { d: "", action: "", n: 0 }, { m: mod, f, t }).forEach((x) => { if (!inR(x.d)) return; (byDay[x.d] = byDay[x.d] || []).push(SUM[x.action] + ": " + x.n); });
  Object.keys(byDay).forEach((d) => ev.push({ d, t: "", k: "sum", ti: "📊 Итог дня", s: byDay[d].join(" · "), h: "#/history" }));
  ev.sort((a, b) => (a.d + (a.t || "99")).localeCompare(b.d + (b.t || "99")));
  return ev.filter((e) => e.d);
}

// ---------- погода: 5 моделей, медиана по часам, согласие моделей ----------
const MODELS = [["ecmwf_ifs", "ECMWF IFS 9 км", "ecmwf_ifs025", "ECMWF IFS 0,25°"], ["icon_seamless", "ICON (DWD)"], ["meteofrance_seamless", "ARPEGE (Météo-France)"], ["gfs_seamless", "GFS (NOAA)"], ["ukmo_seamless", "UK Met Office"]];
const HV = ["temperature_2m", "apparent_temperature", "precipitation", "wind_speed_10m", "wind_gusts_10m", "wind_direction_10m", "cloud_cover", "relative_humidity_2m", "weather_code"];
function wxPath(app) { return require(`${__hooks}/lib1946.js`).paths(app).state + "/wx_cache.json"; }
function wxRead(app) { try { return JSON.parse(toString($os.readFile(wxPath(app)))) || {}; } catch (_) { return {}; } }
function wxWrite(app, o) { try { $os.mkdirAll(wxPath(app).replace(/\/[^\/]+$/, ""), 0o755); } catch (_) {} try { $os.writeFile(wxPath(app), JSON.stringify(o), 0o644); } catch (_) {} }
function wxGet(base, c, models) {
  const q = "latitude=" + c.lat + "&longitude=" + c.lon + "&hourly=" + HV.join(",") + "&daily=sunrise,sunset&models=" + models.join(",") + "&wind_speed_unit=ms&timezone=auto&forecast_days=8";
  const r = $http.send({ url: base.replace(/\/+$/, "") + "/v1/forecast?" + q, method: "GET", timeout: 12, headers: { "User-Agent": "VELESSTROY-sklad/1.9.68" } });
  let j = null; try { j = r.json; if (!j || typeof j !== "object") j = JSON.parse(toString(r.body)); } catch (_) { j = null; }
  if (r.statusCode !== 200 || !j || !j.hourly) { const e = new Error("open-meteo " + r.statusCode + ": " + ((j && j.reason) || "").toString().slice(0, 160)); e.code = r.statusCode; throw e; }
  return j;
}
// значения одной модели из ответа (ключи с суффиксом _модель или без него, если модель одна)
function series(j, m, single) {
  const H = j.hourly || {}, o = {}; let any = false;
  HV.forEach((v) => { const a = H[v + "_" + m] || (single ? H[v] : null); if (Array.isArray(a)) { o[v] = a; if (v === "temperature_2m" && a.some((x) => x != null)) any = true; } });
  if (!any) return null;
  const D = j.daily || {}; o.sunrise = D["sunrise_" + m] || (single ? D.sunrise : null); o.sunset = D["sunset_" + m] || (single ? D.sunset : null);
  return o;
}
const med = (a) => { a = a.filter((x) => x != null && !isNaN(x)).sort((x, y) => x - y); if (!a.length) return null; const i = a.length >> 1; return a.length % 2 ? a[i] : (a[i - 1] + a[i]) / 2; };
const r1 = (x) => (x == null ? null : Math.round(x * 10) / 10);
function icon(t, p, cl, codes, night) {
  const n = codes.filter((c) => c != null).length || 1, cnt = (f) => codes.filter((c) => c != null && f(c)).length;
  if (cnt((c) => c >= 95) * 2 >= n) return ["⛈", "Гроза"];
  if (p != null && p >= 0.1) { if (t != null && t <= 0.5) return ["🌨", p >= 1 ? "Снег" : "Небольшой снег"]; return p >= 2 ? ["🌧", "Сильный дождь"] : p >= 0.5 ? ["🌧", "Дождь"] : ["🌦", "Небольшой дождь"]; }
  if (cnt((c) => c === 45 || c === 48) * 2 >= n) return ["🌫", "Туман"];
  if (cl == null) return [night ? "🌙" : "🌤", ""];
  if (cl < 20) return [night ? "🌙" : "☀️", "Ясно"]; if (cl < 55) return [night ? "🌙" : "🌤", "Малооблачно"]; if (cl < 85) return ["⛅", "Облачно"]; return ["☁️", "Пасмурно"];
}
function wx(app, force) {
  const c = cfg(app); const base = c.wx_base || "https://api.open-meteo.com";
  const key = [c.lat, c.lon, base].join("|"); const C = wxRead(app);
  if (!force && C.key === key && C.data && Date.now() - (C.at || 0) < 30 * 60000) return Object.assign({}, C.data, { cached: true });
  // сервер прогноза недавно не ответил — не дёргаем его при каждом открытии дашборда (5 минут)
  if (!force && C.key === key && C.failAt && Date.now() - C.failAt < 5 * 60000) {
    if (C.data) return Object.assign({}, C.data, { cached: true, stale: true, err: C.err || "" });
    return { none: true, err: "☁ Прогноз не получен: " + (C.err || "нет связи") + ". Повторю через несколько минут." };
  }
  const bad = C.key === key && Array.isArray(C.bad) ? C.bad : [];
  let j = null, used = [], err = "", nb = bad.slice();
  const want = MODELS.map((m) => (bad.indexOf(m[0]) >= 0 && m[2] ? m[2] : m[0])).filter((m) => bad.indexOf(m) < 0);
  try { j = wxGet(base, c, want); used = want.map((m) => ({ m, j })); }
  catch (e) {
    err = String(e.message || e);
    // одна неизвестная модель ломает весь запрос (400) — спрашиваем каждую отдельно и запоминаем, какие не отвечают; нет связи — сразу отказ
    if (e.code === 400) MODELS.forEach((M) => { [M[0], M[2]].filter(Boolean).some((m) => { if (bad.indexOf(m) >= 0) return false; try { used.push({ m, j: wxGet(base, c, [m]), single: true }); return true; } catch (e2) { if (e2.code === 400 && nb.indexOf(m) < 0) nb.push(m); err = String(e2.message || e2); return false; } }); });
  }
  const S = []; let ref = null;
  used.forEach((u) => { const s = series(u.j, u.m, u.single); if (!s) return; const M = MODELS.find((x) => x[0] === u.m || x[2] === u.m); S.push({ m: u.m, name: M ? (M[2] === u.m ? M[3] : M[1]) : u.m, s }); if (!ref) ref = u.j; });
  if (!S.length) {
    wxWrite(app, Object.assign({}, C.key === key ? C : {}, { key, bad: nb, failAt: Date.now(), err: err.slice(0, 300) }));
    if (C.key === key && C.data) return Object.assign({}, C.data, { cached: true, stale: true, err });
    return { none: true, err: "☁ Прогноз не получен: " + (err || "нет данных") + ". Проверьте, что сервер видит api.open-meteo.com." };   // не ошибка запроса — дашборд покажет текст
  }
  const time = ref.hourly.time || [], off = Number(ref.utc_offset_seconds) || 0;
  const nowL = new Date(Date.now() + off * 1000).toISOString().slice(0, 13);
  let i0 = time.findIndex((x) => String(x).slice(0, 13) === nowL); if (i0 < 0) i0 = 0;
  const sr = {}, ss = {}; S.forEach((x) => { (x.s.sunrise || []).forEach((v, i) => { const d = String(v || "").slice(0, 10); if (v && !sr[d]) sr[d] = String(v).slice(11, 16); }); (x.s.sunset || []).forEach((v) => { const d = String(v || "").slice(0, 10); if (v && !ss[d]) ss[d] = String(v).slice(11, 16); }); });
  const lim = Number(c.crane_ms) || 15;
  const H = time.map((tm, i) => {
    const g = (v) => S.map((x) => (x.s[v] ? x.s[v][i] : null));
    const T = g("temperature_2m"), P = g("precipitation"), G = g("wind_gusts_10m"), Wd = g("wind_direction_10m"), Ws = g("wind_speed_10m");
    const tv = T.filter((x) => x != null), pv = P.filter((x) => x != null), gv = G.filter((x) => x != null);
    // направление — векторное среднее
    let ux = 0, uy = 0; Wd.forEach((d, k) => { if (d == null) return; const s = Ws[k] == null ? 1 : Ws[k]; ux += s * Math.sin(d * Math.PI / 180); uy += s * Math.cos(d * Math.PI / 180); });
    const dir = ux || uy ? Math.round((Math.atan2(ux, uy) * 180 / Math.PI + 360) % 360) : null;
    const d = String(tm).slice(0, 10), hh = String(tm).slice(11, 16);
    const night = sr[d] && ss[d] ? hh < sr[d] || hh > ss[d] : (hh < "07:00" || hh > "19:00");
    const t = med(T), p = med(P), cl = med(g("cloud_cover"));
    const ic = icon(t, p, cl, g("weather_code"), night);
    return { tm, d, h: hh, t: r1(t), fl: r1(med(g("apparent_temperature"))), p: r1(p), pp: pv.length ? Math.round(100 * pv.filter((x) => x >= 0.1).length / pv.length) : null,
      w: r1(med(Ws)), g: r1(med(G)), gx: gv.length ? r1(Math.max.apply(null, gv)) : null, dir, cl: cl == null ? null : Math.round(cl), hu: med(g("relative_humidity_2m")),
      sp: tv.length > 1 ? r1(Math.max.apply(null, tv) - Math.min.apply(null, tv)) : 0, ic: ic[0], tx: ic[1], night };
  });
  const now = H[i0] || H[0];
  const next = H.slice(i0, i0 + 24); const spread = next.length ? next.reduce((a, x) => a + (x.sp || 0), 0) / next.length : 0;
  const agree = Math.max(0, Math.min(100, Math.round(100 - spread * 12)));
  const bora = (x) => x.dir != null && x.dir >= 10 && x.dir <= 100 && (x.g || 0) >= lim;
  const st = (gm, gx) => (gm >= lim ? "stop" : gm >= lim * 0.75 || gx >= lim ? "warn" : "ok");
  const days = []; const byD = {};
  H.forEach((x) => { (byD[x.d] = byD[x.d] || []).push(x); });
  Object.keys(byD).sort().forEach((d) => {
    const L = byD[d]; if (d < now.d) return;
    const work = L.filter((x) => x.h >= "07:00" && x.h <= "20:00"); const W = work.length ? work : L;
    const ts = L.map((x) => x.t).filter((x) => x != null);
    const day = L.filter((x) => x.h >= "09:00" && x.h <= "18:00"); const ps = L.reduce((a, x) => a + (x.p || 0), 0);
    const gm = Math.max.apply(null, W.map((x) => x.g || 0)), gx = Math.max.apply(null, W.map((x) => x.gx || 0));
    const mid = day.length ? day[Math.floor(day.length / 2)] : L[Math.floor(L.length / 2)];
    const thu = L.some((x) => x.ic === "⛈");
    const ic = thu ? ["⛈", "Возможна гроза"] : icon(mid.t, ps >= 1 ? Math.max(0.5, ps / 10) : ps >= 0.2 ? 0.1 : 0, med(day.map((x) => x.cl)), [], false);
    days.push({ d, tmin: ts.length ? Math.round(Math.min.apply(null, ts)) : null, tmax: ts.length ? Math.round(Math.max.apply(null, ts)) : null, p: r1(ps),
      pp: Math.max.apply(null, L.map((x) => x.pp || 0)), g: r1(gm), gx: r1(gx), crane: st(gm, gx), bora: W.some(bora), ic: ic[0], tx: ic[1], sr: sr[d] || "", ss: ss[d] || "" });
  });
  const data = {
    place: c.place, lat: c.lat, lon: c.lon, tzname: ref.timezone || "", crane_ms: lim, at: new Date().toISOString(),
    models: S.map((x) => ({ m: x.m, name: x.name, t: r1(x.s.temperature_2m ? x.s.temperature_2m[i0] : null), g: r1(x.s.wind_gusts_10m ? x.s.wind_gusts_10m[i0] : null) })),
    agree, now: Object.assign({}, now, { crane: st(now.g || 0, now.gx || 0), bora: bora(now) }), hours: H.slice(i0, i0 + 36), days: days.slice(0, 8),
  };
  wxWrite(app, { key, at: Date.now(), data, bad: nb });
  return data;
}

// ---------- переводчик (Yandex AI, если подключён) ----------
const LN = { ru: "русский", sr: "сербский (латиница)", en: "английский", uz: "узбекский (латиница)", tg: "таджикский (кириллица)", ky: "киргизский (кириллица)" };
function translate(app, b) {
  const text = String(b.text || "").trim().slice(0, 2000), from = String(b.from || ""), to = String(b.to || "");
  if (!text) throw new BadRequestError("Напишите текст для перевода");
  if (!LN[from] || !LN[to] || from === to) throw new BadRequestError("Выберите разные языки");
  const A = require(`${__hooks}/lib1962.js`); const st = A.status(app);
  if (!st.on) { const e = new BadRequestError("🤖 Yandex не подключён — показан разговорник"); throw e; }
  const j = A.call(app, { model: "gpt://" + st.folder + "/" + st.model, temperature: 0.1, max_tokens: 1500, messages: [
    { role: "system", content: "Ты переводчик на стройке и складе стройматериалов. Переведи текст пользователя с языка «" + LN[from] + "» на язык «" + LN[to] + "». Строительные термины, номера, единицы и названия материалов переводи точно, числа не меняй. Ответь только переводом, без пояснений и кавычек." },
    { role: "user", content: text }] });
  const out = String(((j.choices && j.choices[0] && j.choices[0].message) || {}).content || "").trim();
  if (!out) throw new BadRequestError("🤖 Yandex не вернул перевод");
  return { text: out, via: "yandex" };
}
function auth(e, roles) {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, roles || ["admin", "manager", "storekeeper", "viewer"]);
  let sc = ""; try { sc = a.getString("scope"); } catch (_) {}
  if (sc) throw new ForbiddenError("Недостаточно прав для этого действия.");
  return a;
}
module.exports = { auth, cfg, setCfg, hit, rank, cal, wx, translate, secOf, txtDay };
