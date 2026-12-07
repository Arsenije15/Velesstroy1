/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.91 — расход помощника (₽ за день, лимит) и переключатель «копия в облако: вкл/выкл»
routerAdd("GET", "/api/vs/ai/cost", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin", "manager"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Только в основной программе.");
  return e.json(200, require(`${__hooks}/lib1991.js`).report($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/ai/cost", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Только администратор.");
  const C = require(`${__hooks}/lib1991.js`); const c = C.saveCfg($app, e.requestInfo().body || {});
  L.log($app, a, "ai_cost", "", "", "🤖 Лимит помощника: " + (c.limit ? c.limit + " ₽ в день" : "без лимита"));
  return e.json(200, C.report($app));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/backup/cloud/switch", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, ["admin"]);
  if (a.getString && a.getString("scope")) throw new ForbiddenError("Только администратор.");
  const on = !!(e.requestInfo().body || {}).on; const C = require(`${__hooks}/lib1991.js`); C.setCloud($app, on);
  if (on) { try { require(`${__hooks}/lib1946.js`).run($app, "files"); } catch (_) {} try { require(`${__hooks}/lib1948.js`).snapshot($app, true); } catch (_) {} }
  L.log($app, a, "backup_cloud", "backup", "", on ? "☁ Копия в облако включена" : "☁ Копия в облако выключена (в облако ничего не отправляется)");
  return e.json(200, require(`${__hooks}/lib1946.js`).status($app));
}, $apis.requireAuth("users"));
