/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.68 — дашборд: частые разделы, календарь, погода, переводчик
routerAdd("GET", "/api/vs/dash", (e) => {
  const a = require(`${__hooks}/lib1968.js`).auth(e);
  const D = require(`${__hooks}/lib1968.js`); const c = D.cfg($app);
  let pult = null; try { pult = require(`${__hooks}/lib1961.js`).pult($app); ["mail", "open", "debt", "rcp", "pass", "inb"].forEach((k) => { if (pult[k]) delete pult[k].items; }); } catch (_) {}
  let ai = false; try { ai = require(`${__hooks}/lib1962.js`).status($app).on; } catch (_) {}
  return e.json(200, { rank: D.rank($app, a.id, 60), days: 60, cfg: { place: c.place, lat: c.lat, lon: c.lon, crane_ms: c.crane_ms }, ai, pult });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/dash/hit", (e) => {
  const a = require(`${__hooks}/lib1968.js`).auth(e);
  const b = e.requestInfo().body || {};
  return e.json(200, { n: require(`${__hooks}/lib1968.js`).hit($app, a.id, b.h || {}, b.tz) });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/dash/cal", (e) => {
  const a = require(`${__hooks}/lib1968.js`).auth(e);
  const q = e.requestInfo().query || {};
  return e.json(200, { events: require(`${__hooks}/lib1968.js`).cal($app, a.id, String(q.from || ""), String(q.to || ""), q.tz) });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/dash/wx", (e) => {
  require(`${__hooks}/lib1968.js`).auth(e);
  const q = e.requestInfo().query || {};
  return e.json(200, require(`${__hooks}/lib1968.js`).wx($app, q.force === "1"));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/dash/config", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = require(`${__hooks}/lib1968.js`).auth(e, ["admin", "manager"]);
  const c = require(`${__hooks}/lib1968.js`).setCfg($app, e.requestInfo().body || {});
  L.log($app, a, "dash_config", "dash_prefs", "", "Дашборд: погода — " + c.place + " (" + c.lat + ", " + c.lon + "), краны до " + c.crane_ms + " м/с", { place: c.place, lat: c.lat, lon: c.lon, crane_ms: c.crane_ms });
  return e.json(200, { cfg: { place: c.place, lat: c.lat, lon: c.lon, crane_ms: c.crane_ms } });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/dash/tr", (e) => {
  require(`${__hooks}/lib1968.js`).auth(e);
  return e.json(200, require(`${__hooks}/lib1968.js`).translate($app, e.requestInfo().body || {}));
}, $apis.requireAuth("users"));
