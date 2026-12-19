/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.124 — «📨 Замечания»: отправка со страницы «УПД → ЖВК» (любой вошедший, в т.ч. по ссылке СКК / Склад); видео > 90 дней — удаляется.
routerAdd("POST", "/api/vs/feedback", (e) => e.json(200, require(`${__hooks}/lib19124.js`).save($app, e)), $apis.requireAuth("users"));
cronAdd("vs_feedback_clean", "17 3 * * *", () => { try { const n = require(`${__hooks}/lib19124.js`).cleanup($app); if (n) console.log("vs_feedback_clean: удалено видео", n); } catch (err) { console.log("vs_feedback_clean", err); } });
routerAdd("POST", "/api/vs/feedback/clean", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]); if (a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  const d = parseInt(e.request.url.query().get("days"), 10); return e.json(200, { removed: require(`${__hooks}/lib19124.js`).cleanup($app, isNaN(d) ? 90 : d) });
}, $apis.requireAuth("users"));
