// VELESSTROY 1.9.120 — ссылка «Поиск» для Сони (поиск, заявка по ПИД, дневник Арсения),
// шапка заявки по ПИД (меняется в программе), кнопка «🔄 Обновить программу» (только админ).
const HEAD_DEF = {
  object: "ОП «Геленджик Марина»",
  from_wh: "Основной склад ООО «Велесстрой»",
  to_org: "ООО «Велесстрой Монтаж»",
  recipient: "Кладовщик «ВелесстройМонтаж» Димирчиди Андрей Николаевич",
  contract_no: "23-24-ВС/01-ОРСО", contract_date: "07.10.2024",   // 1.9.122: дата договора — как на бумажной заявке 7487
  poa_no: "121", poa_date: "01.01.2026",
  planned_date: "",
};
const KEYS = Object.keys(HEAD_DEF);
function headGet(app) {
  let d = {}; try { d = JSON.parse(app.findFirstRecordByFilter("org_settings", "key = 'pidzay'").getString("data") || "{}") || {}; } catch (_) { d = {}; }
  const o = {}; KEYS.forEach((k) => { o[k] = d[k] != null ? String(d[k]) : HEAD_DEF[k]; });
  return o;
}
function headSet(app, b) {
  const o = {}; KEYS.forEach((k) => { o[k] = String((b && b[k]) == null ? "" : b[k]).slice(0, 300); });
  let r; try { r = app.findFirstRecordByFilter("org_settings", "key = 'pidzay'"); } catch (_) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "pidzay"); }
  r.set("data", JSON.stringify(o)); app.save(r);
  return o;
}
// --- обновление программы: программа кладёт файл-запрос, сервер (служба velesstroy-update от root) сам запускает git pull + install.sh
function upPaths(app) {
  const P = require(`${__hooks}/lib1946.js`).paths(app);
  return { req: P.state + "/update.request", log: P.state + "/update.log", done: P.state + "/update.done", ver: P.state + "/version.txt", state: P.state };
}
function rd(p) { try { return toString($os.readFile(p)); } catch (_) { return ""; } }
function upStatus(app) {
  const p = upPaths(app);
  let running = false; try { $os.stat(p.req); running = true; } catch (_) {} try { $os.stat(p.state + "/update.running"); running = true; } catch (_) {}
  let done = {}; try { done = JSON.parse(rd(p.done) || "{}") || {}; } catch (_) { done = {}; }
  let unit = false; try { $os.stat(p.state + "/update.unit"); unit = true; } catch (_) {}
  return { running: running, version: rd(p.ver).trim(), done: done, log: rd(p.log).split("\n").slice(-40).join("\n"), ready: unit };
}
function upStart(app) {
  const p = upPaths(app);
  let busy = false; try { $os.stat(p.req); busy = true; } catch (_) {} try { $os.stat(p.state + "/update.running"); busy = true; } catch (_) {}
  if (busy) throw new BadRequestError("Обновление уже идёт — подождите минуту.");
  try { $os.mkdirAll(p.state, 0o700); } catch (_) {}
  $os.writeFile(p.req, new Date().toISOString(), 0o600);
  return upStatus(app);
}
module.exports = { HEAD_DEF, headGet, headSet, upStatus, upStart };
