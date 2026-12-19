/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.120 — шапка «📝 Заявка по ПИД» и кнопка «🔄 Обновить программу» (только админ).
routerAdd("GET", "/api/vs/pidzay/head", (e) => {
  const Z = require(`${__hooks}/lib19120.js`);
  return e.json(200, { head: Z.headGet($app), def: Z.HEAD_DEF });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/pidzay/head", (e) => {
  const L = require(`${__hooks}/lib.js`), Z = require(`${__hooks}/lib19120.js`);
  const a = L.requireRole(e, ["admin", "manager"]);
  if (a.getString("scope")) throw new ForbiddenError("По ссылке шапку по умолчанию менять нельзя — только в этой заявке.");
  const b = e.requestInfo().body || {};
  const h = Z.headSet($app, b.reset ? Z.HEAD_DEF : (b.head || {}));
  L.log($app, a, "pidzay_head", "org_settings", "", "📝 Заявка по ПИД: изменена шапка по умолчанию", {});
  return e.json(200, { head: h });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/admin/update", (e) => {
  const L = require(`${__hooks}/lib.js`), Z = require(`${__hooks}/lib19120.js`);
  const a = L.requireRole(e, ["admin"]); if (a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  return e.json(200, Z.upStatus($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/admin/update", (e) => {
  const L = require(`${__hooks}/lib.js`), Z = require(`${__hooks}/lib19120.js`);
  const a = L.requireRole(e, ["admin"]); if (a.getString("scope")) throw new ForbiddenError("Нет доступа.");
  const st = Z.upStart($app);
  L.log($app, a, "app_update", "", "", "🔄 Запущено обновление программы (git pull + install.sh). Было: " + (st.version || "?"), {});
  return e.json(200, st);
}, $apis.requireAuth("users"));
