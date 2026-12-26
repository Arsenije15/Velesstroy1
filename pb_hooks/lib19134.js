/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.134 — «📌 Мой день»: заявки, которые человек сам отметил «＋ В мой день», и где он по каждой.
// «Где я» считается из того, что программа уже знает: позиции выданы (все / N из M), пропуск, фото, чужая закрыта.
// Новый день начинается пустым, незавершённые (⏳) переносятся сами с пометкой «со вчера».
const F = (col, flt, sort, lim, p) => { try { return $app.findRecordsByFilter(col, flt, sort || "-created", lim || 300, 0, p || {}); } catch (_) { return []; } };
function tday() { return new Date(Date.now() + 3 * 3600000).toISOString().slice(0, 10); }   // Москва / Геленджик UTC+3
function items(rec) { try { const v = JSON.parse(rec.getString("items") || "[]"); return Array.isArray(v) ? v : []; } catch (_) { return []; } }

function status(id) {
  let r; try { r = $app.findRecordById("requests", id); } catch (_) { return null; }
  const its = F("request_items", "request = {:r}", "created", 500, { r: id });
  let m = 0, full = 0, part = 0; const mat = [];
  its.forEach((it) => { const o = it.getFloat("qty_ordered"), d = it.getFloat("qty_issued"); if (o <= 0 && d <= 0) return; m++; if (o > 0 ? d + 1e-9 >= o : d > 0) full++; else if (d > 0) part++;
    mat.push({ m: it.getString("material"), q: o, u: it.getString("unit"), d: d }); });   // 1.9.135: материал и количество — мелко под № заявки
  const foreign = !!r.getString("keeper"), closed = r.getString("status") === "closed";
  const pass = F("passes", "request = {:r} || request_no = {:n} || request_nos ~ {:n}", "-created", 1, { r: id, n: r.getString("number") }).length > 0;
  const photo = F("request_files", "request = {:r} && (kind = 'shipment' || kind = 'item' || kind = 'general')", "", 1, { r: id }).length > 0;
  const all = m > 0 && full === m;
  // готово: своя — всё выдано и есть пропуск; чужая — закрыта или всё выдано
  const done = foreign ? (closed || all) : (all && pass) || (closed && pass);
  let label;
  if (foreign) label = closed ? "закрыта" : all ? "выдано полностью" : full + part ? "выдано " + full + " из " + m : "не выдано";
  else label = (all || closed ? "выдано полностью" : full + part ? "выдано " + full + " из " + m : "не выдано") + (pass ? " · пропуск" : " · нет пропуска") + (photo ? " · фото" : "");
  return { id, no: r.getString("number"), recipient: r.getString("recipient"), keeper: r.getString("keeper"), foreign, n: m, full, part, pass, photo, closed, done, label, mat, lab: foreign || done ? null : require(`${__hooks}/lib19136.js`).counts(id, its) };
}

// запись на сегодня; если её нет — создаём и переносим незавершённые с прошлого раза
function today(uid) {
  const d = tday();
  let rec = F("my_day", "user = {:u} && day = {:d}", "", 1, { u: uid, d })[0];
  if (rec) return rec;
  rec = new Record($app.findCollectionByNameOrId("my_day"));
  rec.set("user", uid); rec.set("day", d);
  const prev = F("my_day", "user = {:u} && day < {:d}", "-day", 1, { u: uid, d })[0];
  const carry = prev ? items(prev).filter((x) => { const s = status(x.id); return s && !s.done; }) : [];
  rec.set("items", JSON.stringify(carry));
  try { $app.save(rec); } catch (_) { rec = F("my_day", "user = {:u} && day = {:d}", "", 1, { u: uid, d })[0] || rec; }   // гонка двух вкладок
  return rec;
}
function view(uid) {
  const rec = today(uid), d = rec.getString("day");
  const L = items(rec).map((x) => { const s = status(x.id); if (!s) return null; s.from = x.from || d; s.carried = s.from < d; return s; }).filter(Boolean);
  return { day: d, sent: rec.getString("sent"), items: L, done: L.filter((x) => x.done).length, open: L.filter((x) => !x.done).length };
}
function toggle(uid, id, on) {
  const rec = today(uid), d = rec.getString("day"); let L = items(rec);
  const has = L.some((x) => x.id === id);
  if (on === undefined) on = !has;
  if (on && !has) { try { $app.findRecordById("requests", id); } catch (_) { throw new NotFoundError("Заявка не найдена."); } L.push({ id, from: d }); }
  if (!on) L = L.filter((x) => x.id !== id);
  rec.set("items", JSON.stringify(L)); $app.save(rec);
  return { on: !!on, count: L.length };
}
function send(uid, text) {
  text = String(text || "").trim().slice(0, 5000);
  if (!text) throw new BadRequestError("Пустой текст для дневника.");
  const w = new Record($app.findCollectionByNameOrId("work_log"));
  w.set("text", text); w.set("by", uid); $app.save(w);
  const rec = today(uid); rec.set("sent", new Date().toISOString()); $app.save(rec);
  return { id: w.id };
}
module.exports = { tday, status, view, toggle, send };
