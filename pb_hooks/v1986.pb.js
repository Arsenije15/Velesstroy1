/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.86 — «📋 Таблица от DeepSeek» в приёмке: текст запроса для DeepSeek (меняется в программе, общий для всех)
routerAdd("GET", "/api/vs/dsprompt", (e) => {
  require(`${__hooks}/lib.js`).requireRole(e, ["admin", "manager", "storekeeper", "viewer", "skk", "skk_view"]);
  let p = ""; try { const r = $app.findFirstRecordByFilter("org_settings", "key = 'ds_prompt'"); p = String((JSON.parse(r.getString("data") || "{}") || {}).prompt || ""); } catch (_) {}
  return e.json(200, { prompt: p });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/dsprompt", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const a = L.requireRole(e, ["admin", "manager", "storekeeper"]);
  const p = L.str((e.requestInfo().body || {}).prompt).slice(0, 3000);
  let r = null; try { r = $app.findFirstRecordByFilter("org_settings", "key = 'ds_prompt'"); } catch (_) {}
  if (!r) { r = new Record($app.findCollectionByNameOrId("org_settings")); r.set("key", "ds_prompt"); }
  r.set("data", { prompt: p, by: a.getString("name") || a.getString("username") || a.id, at: new Date().toISOString() }); $app.save(r);
  return e.json(200, { prompt: p });
}, $apis.requireAuth("users"));
