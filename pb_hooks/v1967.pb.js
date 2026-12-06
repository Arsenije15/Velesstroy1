/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.67 — «Склад Велесстрой Монтаж»: заявка на проектный материал из свободного текста → свободные позиции оперативки → обычная заявка
routerAdd("POST", "/api/vs/mz/zay/find", (e) => {
  const a = require(`${__hooks}/lib1967.js`).vmAuth(e); const b = e.requestInfo().body || {}; const Z = require(`${__hooks}/lib1967.js`);
  let text = String(b.text || "").slice(0, 4000); const t0 = Date.now(); let ai = "";
  if (!text.trim()) throw new BadRequestError("Напишите, что нужно: «гипсокартон 150 м2», каждая позиция с новой строки.");
  // помощник (если подключён): свободные слова → строки «наименование - количество единица» и раздел
  const p0 = Z.parseRequest(text, b.razdel);
  if (b.ai !== false && (!p0.items.length || p0.items.some((x) => x.qty == null))) {
    try { const AI = require(`${__hooks}/lib1962.js`); const st = AI.status($app);
      if (st.on) { const j = AI.call($app, { model: "gpt://" + AI.readCfg($app).YC_FOLDER + "/" + st.model, temperature: 0, max_tokens: 600, messages: [
        { role: "system", content: "Перепиши запрос на строительные материалы: каждая позиция с новой строки в виде «наименование - количество единица» (по-русски, единицы: м2, м, шт, кг, т, м3, рул, упак). Если указан раздел или шифр (например В2-АР1) — последней строкой «раздел: …». Без пояснений." },
        { role: "user", content: text }] });
        const t = String((((j.choices || [])[0] || {}).message || {}).content || "").trim(); if (t) { text = t; ai = "yandex"; } } } catch (err) { ai = "ошибка: " + String(err).slice(0, 120); }
  }
  const r = Z.findBoth($app, String(b.text || "").slice(0, 4000), text, b.razdel); r.ai = ai; r.text = text; r.ms = Date.now() - t0;
  return e.json(200, r);
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/mz/zay/create", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = require(`${__hooks}/lib1967.js`).vmAuth(e);
  const out = require(`${__hooks}/lib1967.js`).create($app, a, L, e.requestInfo().body || {});
  try { const d = require(`${__hooks}/lib1975.js`).mzToOmts($app, a, out.request); if (d) out.omts = d; } catch (err) { console.log("mz→omts: " + err); }   // 1.9.75: сразу в барабан ОМТС
  try { require(`${__hooks}/lib1989.js`).orderSms($app, e, a, out.request); } catch (err) { console.log("sms order: " + err); }   // 1.9.89
  return e.json(200, out);
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/mz/zay/list", (e) => {
  const a = require(`${__hooks}/lib1967.js`).vmAuth(e); return e.json(200, { items: require(`${__hooks}/lib1967.js`).mine($app, a) });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/mz/zay/print/{id}", (e) => {
  const a = require(`${__hooks}/lib1967.js`).vmAuth(e); return e.json(200, require(`${__hooks}/lib1967.js`).printData($app, a, e.request.pathValue("id")));
}, $apis.requireAuth("users"));
