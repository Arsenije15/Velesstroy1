/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.89 — 🔑 код получателя для отгрузки, 🚚 ссылка водителю (приёмка по коду), 📱 SMS (SMS.ru), 📜 история заявок заказчика по ссылке

// ---------- настройки SMS и кода: только администратор; ключ в ответ не возвращается ----------
routerAdd("GET", "/api/vs/sms/status", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Только администратор.");
  const P = require(`${__hooks}/lib1989.js`); const st = P.status($app);
  st.log = $app.findRecordsByFilter("sms_log", "id != ''", "-created", 30, 0).map((r) => ({ at: r.getString("created"), kind: r.getString("kind"), phone: r.getString("phone"),
    text: r.getString("text"), status: r.getString("status"), error: r.getString("error"), parts: r.getInt("parts") }));
  return e.json(200, st);
}, $apis.requireAuth("users"));

routerAdd("POST", "/api/vs/sms/config", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Только администратор.");
  const P = require(`${__hooks}/lib1989.js`); const b = e.requestInfo().body || {};
  const s = P.secret($app);
  if (b.off) { P.writeSecret($app, {}); L.log($app, a, "sms_config", "", "", "📱 SMS отключены (ключ SMS.ru удалён с сервера)", {}); return e.json(200, P.status($app)); }
  const key = L.str(b.key).trim(), from = L.str(b.from).trim();
  if (key) { if (!/^[A-Za-z0-9\-]{16,64}$/.test(key)) throw new BadRequestError("Ключ не похож на api_id SMS.ru — скопируйте его целиком (вида 1A2B3C4D-…)."); s.SMS_KEY = key; }
  if (b.from !== undefined) { if (from && !/^[A-Za-z0-9 .\-]{2,11}$/.test(from)) throw new BadRequestError("Имя отправителя — до 11 латинских букв и цифр. Оставьте пустым — бесплатное имя."); s.SMS_FROM = from; }
  const url = L.str(b.url).trim(); if (url && /^http:\/\/127\.0\.0\.1:\d+$/.test(url)) s.SMS_URL = url;   // только для проверки программы
  const c = P.cfg($app);
  ["code_on", "sms_code", "sms_order"].forEach((k) => { if (b[k] !== undefined) c[k] = !!b[k]; });
  if (b.cap !== undefined) { const n = parseInt(b.cap, 10); if (!(n >= 0 && n <= 100000)) throw new BadRequestError("Лимит в месяц — от 0 до 100000 SMS (0 — без лимита)."); c.cap = n; }
  if (b.base !== undefined) { const x = L.str(b.base).trim().replace(/\/+$/, ""); if (x && !/^https?:\/\/[A-Za-z0-9.\-]+(:\d+)?$/.test(x)) throw new BadRequestError("Адрес программы — вида https://сайт (без пути)."); c.base = x; }
  if (b.tpl_code !== undefined) { const t = L.str(b.tpl_code).trim().slice(0, 500); if (t.indexOf("{код}") < 0) throw new BadRequestError("В тексте SMS с кодом должно быть {код}."); c.tpl_code = t; }
  if (b.tpl_order !== undefined) { const t = L.str(b.tpl_order).trim().slice(0, 500); if (!t) throw new BadRequestError("Текст SMS заказчику пустой."); c.tpl_order = t; }
  if ((c.sms_code || c.sms_order) && !s.SMS_KEY) throw new BadRequestError("Чтобы отправлять SMS, вставьте ключ api_id SMS.ru.");
  P.saveCfg($app, { code_on: c.code_on, sms_code: c.sms_code, sms_order: c.sms_order, cap: c.cap, base: c.base, tpl_code: c.tpl_code, tpl_order: c.tpl_order });
  P.writeSecret($app, s);
  L.log($app, a, "sms_config", "", "", "📱 Настройки SMS и кода получателя: код " + (c.code_on ? "включён" : "выключен") + ", SMS с кодом " + (c.sms_code ? "да" : "нет") +
    ", SMS заказчику " + (c.sms_order ? "да" : "нет") + ", лимит " + (c.cap || "без лимита") + " в месяц" + (s.SMS_KEY ? ", ключ •••" + s.SMS_KEY.slice(-4) : ", ключа нет"), {});
  return e.json(200, P.status($app));
}, $apis.requireAuth("users"));

routerAdd("POST", "/api/vs/sms/test", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]);
  const P = require(`${__hooks}/lib1989.js`); const b = e.requestInfo().body || {};
  if (!P.normPhone(b.phone)) throw new BadRequestError("Проверьте номер телефона.");
  const r = P.send($app, b.phone, "Проверка SMS из складской программы. Всё работает.", { kind: "test" });
  L.log($app, a, "sms_test", "", "", "📱 Проверочная SMS на " + r.phone + ": " + (r.ok ? "отправлена" : "не отправлена — " + r.error), {});
  if (!r.ok) throw new BadRequestError("Не отправлено: " + r.error);
  return e.json(200, Object.assign(r, { month: P.used($app) }));
}, $apis.requireAuth("users"));

routerAdd("GET", "/api/vs/sms/balance", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, ["admin"]);
  return e.json(200, { balance: require(`${__hooks}/lib1989.js`).balance($app) });
}, $apis.requireAuth("users"));

// ---------- 🔑 код получателя: показать (руководитель / администратор, с записью в журнал) и SMS ещё раз ----------
routerAdd("GET", "/api/vs/shipment/code", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Недостаточно прав.");
  const s = $app.findRecordById("request_shipments", L.str(e.request.url.query().get("id")));
  if (!s.getBool("pickup_on")) throw new BadRequestError("У этой отгрузки нет кода получателя.");
  L.log($app, a, "pickup_code_view", "requests", s.getString("request"), "🔑 Отгрузка " + s.getString("vehicle") + ": код получателя показан — " + L.userName(a), { shipment: s.id });
  return e.json(200, { code: s.getString("pickup_code"), tries: s.getInt("pickup_tries"), locked: s.getInt("pickup_tries") >= require(`${__hooks}/lib1989.js`).TRIES, status: s.getString("status") });
}, $apis.requireAuth("users"));

routerAdd("POST", "/api/vs/shipment/code/sms", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager"]);
  const b = e.requestInfo().body || {};
  const s = $app.findRecordById("request_shipments", L.str(b.shipment));
  if (!s.getBool("pickup_on") || s.getString("status") !== "sent") throw new BadRequestError("Код есть только у отправленной отгрузки.");
  const res = require(`${__hooks}/lib1989.js`).codeSms($app, a, s.id, true);
  if (!res.length) throw new BadRequestError("В заявках этой отгрузки нет телефона получателя — впишите телефон в заявке («✉ Сообщение заявителю»).");
  return e.json(200, { sent: res.filter((x) => x.ok).length, results: res.map((x) => ({ phone: x.phone, ok: x.ok, error: x.error })) });
}, $apis.requireAuth("users"));

// ---------- 📜 история заявок заказчика: ссылка без входа (бесплатно переслать в MAX / WhatsApp) ----------
routerAdd("POST", "/api/vs/hist/link", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  const P = require(`${__hooks}/lib1989.js`); const b = e.requestInfo().body || {};
  let ph = L.str(b.phone);
  if (!ph && L.str(b.request)) { try { ph = P.reqPhone($app, $app.findRecordById("requests", L.str(b.request))); } catch (_) {} }
  if (!P.phoneKey(ph)) throw new BadRequestError("Нужен телефон заказчика.");
  const t = P.histToken($app, ph);
  L.log($app, a, "hist_link", "requests", L.str(b.request), "📜 Ссылка «история заявок» для " + P.maskPhone(ph), {});
  return e.json(200, { path: "/h/" + t, url: P.baseUrl($app, e) + "/h/" + t });
}, $apis.requireAuth("users"));

routerAdd("GET", "/h/{token}", (e) => {
  const t = String(e.request.pathValue("token") || "").replace(/[^A-Za-z0-9]/g, "").slice(0, 40);
  return e.redirect(302, "/h.html?t=" + t);
});
routerAdd("GET", "/api/vs/pub/hist/{token}", (e) => {
  e.response.header().set("Cache-Control", "no-store");
  return e.json(200, require(`${__hooks}/lib1989.js`).histData($app, e.request.pathValue("token")));
});

// ---------- 🚚 ссылка водителю: приёмка по коду получателя на его телефоне ----------
routerAdd("POST", "/api/vs/pub/ship/{token}/receive", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const P = require(`${__hooks}/lib1989.js`);
  const link = require(`${__hooks}/lib16.js`).shareLink(e.request.pathValue("token"));
  if (link.getString("kind") !== "driver") throw new ForbiddenError("Приёмка по коду — только по ссылке водителя.");
  const b = e.requestInfo().body || {};
  const name = L.str(b.name).trim().slice(0, 200);
  if (name.length < 2) throw new BadRequestError("Напишите, кто принял груз (фамилия).");
  const sid = link.getString("shipment");
  const s0 = $app.findRecordById("request_shipments", sid);
  if (s0.getString("status") === "delivered") throw new BadRequestError("Груз уже принят.");
  if (s0.getString("status") !== "sent") throw new BadRequestError("Отгрузка ещё не отправлена со склада.");
  if (!s0.getBool("pickup_on")) throw new BadRequestError("У этой отгрузки нет кода получателя — доставку отметит склад.");
  const msg = P.verify($app, sid, b.code);
  if (msg) throw new BadRequestError(msg);
  let out = null;
  $app.runInTransaction((tx) => {
    const s = tx.findRecordById("request_shipments", sid);
    if (s.getString("status") !== "sent") throw new BadRequestError("Груз уже принят.");
    out = P.deliverByCode(tx, s, name);
  });
  return e.json(200, Object.assign({ ok: true }, out));
});
