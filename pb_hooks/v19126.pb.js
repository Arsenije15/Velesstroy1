/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.126 — «📎 Файлы для Claude»: свои прочитанные файлы за N дней и один пакет текста из отмеченных
routerAdd("GET", "/api/vs/toclaude/list", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  const d = parseInt(e.request.url.query().get("days"), 10);
  return e.json(200, { items: require(`${__hooks}/lib19126.js`).mine($app, a, isNaN(d) ? 14 : d) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/toclaude/pack", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  const b = e.requestInfo().body || {};
  return e.json(200, require(`${__hooks}/lib19126.js`).pack($app, a, Array.isArray(b.ids) ? b.ids.join(",") : b.ids));
}, $apis.requireAuth("users"));
