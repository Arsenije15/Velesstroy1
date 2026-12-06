// VELESSTROY 1.9.89 — 🔑 код получателя для отгрузки, 🚚 ссылка водителю, 📱 SMS (SMS.ru): код получателю и заказчику — ссылка «история заявок»
// Ключ SMS.ru хранится только в backup_state/sms.env (права 600): не в базе, не в git, не в копиях, в браузер не уходит.
// Деньги: SMS платные (≈6–9 ₽ за 70 русских букв) — короткие шаблоны, месячный лимит, бесплатное имя отправителя по умолчанию.
const KEY = "sms_cfg";
const DEF = {
  code_on: false, sms_code: false, sms_order: false, cap: 100, base: "",
  tpl_code: "Код получения груза по заявке {номер}: {код}. Водителю не сообщайте.",
  tpl_order: "Заявка {номер} принята: {ссылка}",
};
const TRIES = 5;
const ALPH = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789";

function cfg(app) {
  let o = {}; try { const r = app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: KEY }); o = JSON.parse(r.getString("data") || "{}") || {}; } catch (_) { o = {}; }
  return Object.assign({}, DEF, o);
}
function saveCfg(app, o) {
  let r = null; try { r = app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: KEY }); } catch (_) {}
  if (!r) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", KEY); }
  r.set("data", o); app.save(r);
}
function envPath(app) { return require(`${__hooks}/lib1946.js`).paths(app).state + "/sms.env"; }
function secret(app) { return require(`${__hooks}/lib1946.js`).readEnv(envPath(app)); }
function writeSecret(app, o) {
  const P = require(`${__hooks}/lib1946.js`).paths(app); try { $os.mkdirAll(P.state, 0o700); } catch (_) {}
  const txt = "# ВЕЛЕССТРОЙ — ключ SMS.ru (записано программой " + new Date().toISOString() + ")\n" +
    Object.keys(o).filter((k) => o[k]).map((k) => k + "='" + String(o[k]).replace(/'/g, "") + "'").join("\n") + "\n";
  $os.writeFile(envPath(app), txt, 0o600);
}
// месяц по Москве — для лимита
function month() { return new Date(Date.now() + 3 * 3600000).toISOString().slice(0, 7); }
function used(app) {
  const m = new DynamicModel({ n: 0, c: 0 });
  try { app.db().newQuery("SELECT COALESCE(SUM(parts),0) AS n, COUNT(*) AS c FROM sms_log WHERE month = {:m} AND status = 'sent'").bind({ m: month() }).one(m); } catch (_) {}
  return { parts: m.n || 0, count: m.c || 0 };
}
function normPhone(s) {
  let d = String(s || "").replace(/\D/g, "");
  if (d.length === 11 && d[0] === "8") d = "7" + d.slice(1);
  if (d.length === 10 && d[0] === "9") d = "7" + d;
  return d.length >= 11 && d.length <= 13 ? d : "";
}
function phoneKey(s) { const d = String(s || "").replace(/\D/g, ""); return d.length >= 10 ? d.slice(-10) : ""; }
function maskPhone(s) { const d = String(s || "").replace(/\D/g, ""); return d.length > 8 ? "+" + d.slice(0, 4) + "***" + d.slice(-4) : d ? "***" : ""; }
// сколько SMS (частей) — так считает оператор: 70 русских букв или 160 латинских в одной
function parts(t) {
  t = String(t || ""); const n = t.length; if (!n) return 0;
  if (/^[\x20-\x7E\n\r]*$/.test(t)) return n <= 160 ? 1 : Math.ceil(n / 153);
  return n <= 70 ? 1 : Math.ceil(n / 67);
}
function fill(tpl, v) { return String(tpl || "").replace(/\{([^{}]{1,20})\}/g, (m, k) => (v[k] !== undefined && v[k] !== null ? String(v[k]) : m)).replace(/\s+/g, " ").trim(); }
function newCode() { return $security.randomStringWithAlphabet(4, "0123456789"); }
function lc(s) { return String(s || "").toLowerCase().replace(/ё/g, "е").replace(/\s+/g, " ").trim(); }
function contactPhone(app, name) {
  const k = lc(name); if (!k) return "";
  try { return app.findFirstRecordByData("contacts", "name_lc", k).getString("phone"); } catch (_) { return ""; }
}
function reqPhone(app, r) { return r.getString("phone") || contactPhone(app, r.getString("recipient")); }

// ---------- отправка одной SMS (SMS.ru) + запись в журнал SMS ----------
function send(app, phone, text, meta) {
  meta = meta || {};
  const s = secret(app), c = cfg(app), to = normPhone(phone), n = parts(text);
  const log = (st, err, cost) => {
    const r = new Record(app.findCollectionByNameOrId("sms_log"));
    r.set("kind", meta.kind || ""); r.set("phone", maskPhone(to || phone)); r.set("text", String(meta.logText || text).slice(0, 2000));
    r.set("status", st); r.set("error", String(err || "").slice(0, 500)); r.set("parts", n); r.set("cost", cost || 0);
    r.set("request", meta.request || ""); r.set("shipment", meta.shipment || ""); r.set("month", month());
    app.save(r);
    return { ok: st === "sent", status: st, error: String(err || ""), parts: n, phone: maskPhone(to || phone) };
  };
  if (!s.SMS_KEY) return log("off", "SMS не подключены (Инструменты → 📱 SMS и код получателя)");
  if (!to) return log("bad", "неверный номер телефона");
  if (!String(text || "").trim()) return log("bad", "пустой текст");
  const cap = parseInt(c.cap, 10) || 0;
  if (cap > 0 && used(app).parts + n > cap) return log("cap", "месячный лимит " + cap + " SMS исчерпан — не отправлено (лимит меняется в настройках SMS)");
  const base = (s.SMS_URL || "https://sms.ru").replace(/\/+$/, "");
  const body = "api_id=" + encodeURIComponent(s.SMS_KEY) + "&to=" + to + "&msg=" + encodeURIComponent(text) + "&json=1" + (s.SMS_FROM ? "&from=" + encodeURIComponent(s.SMS_FROM) : "");
  let r; try { r = $http.send({ url: base + "/sms/send", method: "POST", timeout: 15, headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: body }); }
  catch (err) { return log("error", "нет связи с SMS.ru: " + String(err).slice(0, 160)); }
  let j = null; try { j = r.json; if (!j || typeof j !== "object") j = JSON.parse(toString(r.body)); } catch (_) { j = null; }
  if (!j || j.status !== "OK") return log("error", (j && (j.status_text || ("код " + j.status_code))) || ("SMS.ru ответил " + r.statusCode));
  const one = j.sms && j.sms[to];
  if (!one || one.status !== "OK") return log("error", (one && (one.status_text || ("код " + one.status_code))) || "SMS.ru не принял сообщение");
  return log("sent", "", parseFloat(one.cost) || 0);
}
function balance(app) {
  const s = secret(app); if (!s.SMS_KEY) throw new BadRequestError("SMS не подключены.");
  const base = (s.SMS_URL || "https://sms.ru").replace(/\/+$/, "");
  let r; try { r = $http.send({ url: base + "/my/balance?api_id=" + encodeURIComponent(s.SMS_KEY) + "&json=1", method: "GET", timeout: 15 }); }
  catch (err) { throw new BadRequestError("Нет связи с SMS.ru: " + String(err).slice(0, 160)); }
  let j = null; try { j = r.json; if (!j || typeof j !== "object") j = JSON.parse(toString(r.body)); } catch (_) {}
  if (!j || j.status !== "OK") throw new BadRequestError("SMS.ru: " + ((j && (j.status_text || j.status_code)) || ("ответ " + r.statusCode)));
  return parseFloat(j.balance) || 0;
}
function status(app) {
  const s = secret(app), c = cfg(app);
  return Object.assign({}, c, { on: !!s.SMS_KEY, key: s.SMS_KEY ? "•••" + s.SMS_KEY.slice(-4) : "", from: s.SMS_FROM || "", test_url: !!s.SMS_URL, month: used(app), tries: TRIES });
}

// ---------- ссылка «история заявок» заказчика (по телефону; одна на номер, не истекает) ----------
function histToken(app, phone) {
  const key = phoneKey(phone); if (!key) return "";
  try { return app.findFirstRecordByFilter("hist_links", "phone_key = {:k}", { k: key }).getString("token"); } catch (_) {}
  const r = new Record(app.findCollectionByNameOrId("hist_links"));
  const t = $security.randomStringWithAlphabet(10, ALPH);
  r.set("phone_key", key); r.set("token", t); r.set("views", 0); app.save(r);
  return t;
}
function baseUrl(app, e) {
  const c = cfg(app); if (c.base) return String(c.base).replace(/\/+$/, "");
  let h = ""; try { h = e && e.request ? e.request.host : ""; } catch (_) { h = ""; }
  if (!h) return "";
  return (/^(127\.|localhost|\[::1\])/.test(h) ? "http://" : "https://") + h;
}
function histUrl(app, e, phone) { const t = histToken(app, phone); return t ? baseUrl(app, e) + "/h/" + t : ""; }
// все заявки этого заказчика: по телефону в заявке и по имени получателя из справочника телефонов
function histData(app, token) {
  if (!/^[A-Za-z0-9]{8,40}$/.test(token || "")) throw new NotFoundError("Ссылка не найдена.");
  let link; try { link = app.findFirstRecordByFilter("hist_links", "token = {:t}", { t: token }); } catch (_) { throw new NotFoundError("Ссылка не найдена."); }
  const key = link.getString("phone_key");
  const names = {};
  app.findRecordsByFilter("contacts", "phone != ''", "", 5000, 0).forEach((c) => { if (phoneKey(c.getString("phone")) === key) names[c.getString("name_lc")] = c.getString("name"); });
  const reqs = app.findRecordsByFilter("requests", "status != 'cancelled'", "-created", 5000, 0)
    .filter((r) => phoneKey(r.getString("phone")) === key || (!r.getString("phone") && names[lc(r.getString("recipient"))] !== undefined)).slice(0, 150);
  const out = reqs.map((r) => {
    const items = app.findRecordsByFilter("request_items", "request = {:r}", "sort", 300, 0, { r: r.id })
      .map((i) => ({ material: i.getString("material"), unit: i.getString("unit"), ordered: i.getFloat("qty_ordered"), issued: i.getFloat("qty_issued") }));
    return { number: r.getString("number"), date: r.getString("req_date") || r.getString("created"), object: r.getString("object"), recipient: r.getString("recipient"),
      status: r.getString("status"), items: items };
  });
  const ids = reqs.map((r) => r.id);
  const ships = ids.length ? app.findRecordsByFilter("request_shipments", "status != 'cancelled'", "-created", 3000, 0).filter((s) => {
    const X = require(`${__hooks}/lib_ext.js`); return X.shipRequests(s).some((id) => ids.indexOf(id) >= 0);
  }) : [];
  out.forEach((o, i) => {
    o.ships = ships.filter((s) => require(`${__hooks}/lib_ext.js`).shipRequests(s).indexOf(ids[i]) >= 0)
      .map((s) => ({ vehicle: s.getString("vehicle"), status: s.getString("status"), sent_at: s.getString("sent_at"), delivered_at: s.getString("delivered_at"), received_name: s.getString("received_name") }));
  });
  link.set("views", link.getInt("views") + 1); link.set("last_view", new Date().toISOString().replace("T", " "));
  try { app.saveNoValidate(link); } catch (_) {}
  const nm = Object.keys(names).map((k) => names[k]).filter(Boolean);
  return { who: nm.length ? nm.join(", ") : (reqs[0] ? reqs[0].getString("recipient") : ""), phone: "***" + key.slice(-4), requests: out, now: new Date().toISOString().replace("T", " ") };
}

// ---------- SMS заказчику: один раз на заявку (новая заявка или когда впервые вписали телефон) ----------
function orderSms(app, e, a, reqId, force) {
  const L = require(`${__hooks}/lib.js`);
  const c = cfg(app); if (!c.sms_order && !force) return null;
  let r; try { r = app.findRecordById("requests", reqId); } catch (_) { return null; }
  if (r.getString("sms_order_at") && !force) return null;
  if (r.getString("status") === "cancelled") return null;
  const ph = reqPhone(app, r); if (!normPhone(ph)) return null;
  const items = app.findRecordsByFilter("request_items", "request = {:r}", "sort", 300, 0, { r: r.id });
  const mats = items.map((i) => i.getString("material")).join("; ");
  const text = fill(c.tpl_order, { "номер": r.getString("number"), "позиций": items.length, "материалы": mats.length > 60 ? mats.slice(0, 57) + "…" : mats,
    "ссылка": histUrl(app, e, ph), "объект": r.getString("object") });
  const res = send(app, ph, text, { kind: "order", request: r.id });
  if (res.ok) { r.set("sms_order_at", L.fmt(new Date())); app.saveNoValidate(r); }
  L.log(app, a, "sms_order", "requests", r.id, "📱 Заявка № " + r.getString("number") + ": SMS заказчику " + res.phone + " — " + (res.ok ? "отправлено (" + res.parts + " SMS)" : "не отправлено: " + res.error), { sms: res.status });
  return res;
}

// ---------- 🔑 код получателя ----------
// SMS с кодом: каждому телефону из заявок отгрузки — один раз; в журналах сам код не пишется
function codeSms(app, a, shipId, force) {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`);
  const c = cfg(app); if (!c.sms_code && !force) return [];
  const s = app.findRecordById("request_shipments", shipId);
  if (!s.getBool("pickup_on") || s.getString("status") !== "sent") return [];
  const code = s.getString("pickup_code"); const seen = {}; const out = [];
  X.shipRequests(s).forEach((id) => {
    let r; try { r = app.findRecordById("requests", id); } catch (_) { return; }
    const ph = normPhone(reqPhone(app, r)); if (!ph || seen[ph]) return; seen[ph] = 1;
    const text = fill(c.tpl_code, { "номер": r.getString("number"), "код": code, "машина": s.getString("vehicle"), "объект": r.getString("object") });
    const res = send(app, ph, text, { kind: "code", shipment: s.id, request: r.id, logText: code ? text.split(code).join("••••") : text });
    out.push(res);
    L.log(app, a, "sms_code", "requests", r.id, "🔑 Отгрузка " + s.getString("vehicle") + ": код получателя по SMS " + res.phone + " — " + (res.ok ? "отправлен" : "не отправлен: " + res.error), { shipment: s.id, sms: res.status });
  });
  if (!out.length) L.log(app, a, "sms_code", "requests", s.getString("request"), "🔑 Отгрузка " + s.getString("vehicle") + ": SMS с кодом не отправлено — в заявке нет телефона получателя", { shipment: s.id });
  return out;
}
// проверка кода: "" — можно; иначе текст запрета (неверная попытка записывается сразу, вне транзакции)
function verify(app, shipId, code) {
  let s; try { s = app.findRecordById("request_shipments", shipId); } catch (_) { return ""; }
  if (!s.getBool("pickup_on")) return "";
  const t = s.getInt("pickup_tries");
  if (t >= TRIES) return "Код получателя заблокирован после " + TRIES + " неверных попыток — подтвердить доставку может руководитель или администратор (с объяснением).";
  const c = String(code === undefined || code === null ? "" : code).replace(/\D/g, "");
  if (!c) return "Нужен код получателя: его получил заказчик (SMS или ссылка для получателя). Водителю код не сообщается.";
  if (c === s.getString("pickup_code")) return "";
  s.set("pickup_tries", t + 1); app.saveNoValidate(s);
  const left = TRIES - t - 1;
  return "Неверный код получателя" + (left > 0 ? " — осталось попыток: " + left : " — код заблокирован, подтвердить может руководитель или администратор (с объяснением)") + ".";
}
// приёмка по коду на телефоне водителя: доставлено + выдача в заявки (что нельзя записать — пропускается и пишется в журнал)
function deliverByCode(tx, s, name) {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib_ext.js`);
  const reqIds = X.shipRequests(s); const nums = reqIds.map((id) => { try { return tx.findRecordById("requests", id).getString("number"); } catch (_) { return ""; } }).filter(Boolean).join(", ");
  const now = L.fmt(new Date()); let done = 0; const skip = [];
  if (!s.getBool("issue_done")) X.jsonArr(s, "lines").forEach((l) => {
    const q = Math.round(parseFloat(String(l.qty).replace(",", ".")) * 1000) / 1000; if (!(q > 0)) return;
    let it, rq; try { it = tx.findRecordById("request_items", l.item); rq = tx.findRecordById("requests", it.getString("request")); } catch (_) { skip.push((l.material || "позиция") + " — нет в заявке"); return; }
    if (rq.getString("status") !== "open") { skip.push("№ " + rq.getString("number") + " «" + it.getString("material") + "» — заявка не открыта"); return; }
    const nv = Math.round((it.getFloat("qty_issued") + q) * 1000) / 1000;
    if (nv > it.getFloat("qty_ordered") + 1e-9) { skip.push("№ " + rq.getString("number") + " «" + it.getString("material") + "» — было бы больше заказанного"); return; }
    const old = it.getFloat("qty_issued"); it.set("qty_issued", nv); it.set("issued_at", now); tx.save(it); done++;
    L.log(tx, null, "request_issue", "requests", rq.id, "Заявка № " + rq.getString("number") + ": " + it.getString("material") + " — выдано " + nv + " из " + it.getFloat("qty_ordered") + " " +
      it.getString("unit") + " (было " + old + ", по отгрузке " + s.getString("vehicle") + ", приёмка по коду получателя)", { item: it.id, shipment: s.id });
  });
  X.jsonArr(s, "reservation_ids").forEach((id) => {
    try { const v = tx.findRecordById("reservations", id); if (v.getString("status") === "reserved" || v.getString("status") === "in_work") { v.set("status", "released"); v.set("released_at", now); tx.save(v); } } catch (_) {}
  });
  s.set("status", "delivered"); s.set("delivered_at", now); s.set("received_via", "code"); s.set("received_name", String(name || "").slice(0, 200)); if (done) s.set("issue_done", true);
  tx.save(s);
  L.log(tx, null, "shipment_deliver", "requests", reqIds[0] || s.getString("request"), "Отгрузка " + s.getString("vehicle") + " (заявки № " + nums + "): ДОСТАВЛЕНО — принял «" + String(name || "").slice(0, 200) +
    "» по коду получателя (ссылка водителя), техника и люди освобождены" + (done ? "; выдача записана по " + done + " поз." : "") + (skip.length ? "; не записано: " + skip.join("; ") : ""), { shipment: s.id, requests: reqIds });
  return { issued: done, skipped: skip };
}

module.exports = { KEY, DEF, TRIES, cfg, saveCfg, secret, writeSecret, used, month, normPhone, phoneKey, maskPhone, parts, fill, newCode, reqPhone, send, balance, status,
  histToken, histUrl, histData, baseUrl, orderSms, codeSms, verify, deliverByCode };
