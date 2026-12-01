/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.72 — ОМТС: «барабан» PDF заявок Монтажа (проверка по PID, вписать поставщика/УПД/дату, № заявки, подпись)
routerAdd("GET", "/api/vs/omts/pdf", (e) => {
  const O = require(`${__hooks}/lib1972.js`); O.auth(e);
  return e.json(200, { items: O.list($app) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/omts/pdf/upload", (e) => {
  const O = require(`${__hooks}/lib1972.js`); const a = O.auth(e);
  return e.json(200, { items: O.save($app, a, e) });
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/omts/pdf/fill", (e) => {
  const O = require(`${__hooks}/lib1972.js`); const a = O.auth(e); const b = e.requestInfo().body || {};
  return e.json(200, O.fill($app, a, $app.findRecordById("omts_docs", String(b.id || "")), b));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/omts/pdf/recheck", (e) => {
  const O = require(`${__hooks}/lib1972.js`); O.auth(e); const b = e.requestInfo().body || {};
  return e.json(200, O.recheck($app, $app.findRecordById("omts_docs", String(b.id || ""))));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/omts/pdf/delete", (e) => {
  const O = require(`${__hooks}/lib1972.js`); const L = require(`${__hooks}/lib.js`); const a = O.auth(e); const b = e.requestInfo().body || {};
  const r = $app.findRecordById("omts_docs", String(b.id || "")); const nm = r.getString("name"); $app.delete(r);
  L.log($app, a, "omts_pdf_delete", "omts_docs", "", "ОМТС: удалён PDF «" + nm + "»", {});
  return e.json(200, { ok: true });
}, $apis.requireAuth("users"));
routerAdd("GET", "/api/vs/omts/pdf/{id}/{kind}", (e) => {
  const O = require(`${__hooks}/lib1972.js`); O.auth(e);
  const r = $app.findRecordById("omts_docs", e.request.pathValue("id")); const f = e.request.pathValue("kind") === "out" ? "out" : "file";
  if (!r.getString(f)) throw new NotFoundError("Файла нет.");
  const fsys = $app.newFilesystem();
  try { return fsys.serve(e.response, e.request, r.baseFilesPath() + "/" + r.getString(f), f === "out" ? (r.getString("number") || r.getString("name").replace(/\.pdf$/i, "")) + "_OMTS.pdf" : r.getString("name") || r.getString(f)); } finally { fsys.close(); }
}, $apis.requireAuth("users"));
// 1.9.73: ручная проверка в оперативке из «барабана»
routerAdd("GET", "/api/vs/omts/oper", (e) => {
  const O = require(`${__hooks}/lib1972.js`); O.auth(e);
  return e.json(200, { items: O.operFind($app, (e.requestInfo().query || {}).q || "") });
}, $apis.requireAuth("users"));
