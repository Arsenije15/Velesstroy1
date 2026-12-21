/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.104 — 🔎 выдача по чужой заявке «как пропуск»: номер → позиции → количество у каждой → записать (журнал «🤝 Чужие»)
const r3 = (x) => Math.round(x * 1000) / 1000;
const normNo = (no) => String(no || "").toUpperCase().replace(/[^0-9A-ZА-ЯЁ]/g, "");
function findReq(app, no) {
  const n = normNo(no); if (!n) throw new BadRequestError("Введите номер заявки.");
  const L = app.findRecordsByFilter("requests", "number_norm = {:n} && status != 'cancelled'", "-created", 5, 0, { n: n });
  if (!L.length) throw new NotFoundError("Заявка № " + no + " не найдена. Сначала заведите её: «⚡ Быстрый ввод» или «＋ Чужая заявка».");
  const f = L.find((r) => r.getString("keeper")) || null;
  if (!f) throw new BadRequestError("№ " + L[0].getString("number") + " — это ваша заявка. Выдача по ней — в разделе «Заявки».");
  return f;
}
// заявка + позиции: заказано / выдано / осталось
function load(app, no) {
  const r = findReq(app, no);
  const its = app.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: r.id });
  return {
    request: { id: r.id, number: r.getString("number"), recipient: r.getString("recipient"), object: r.getString("object"), keeper: r.getString("keeper"), status: r.getString("status") },
    items: its.map((it, i) => { const o = it.getFloat("qty_ordered"), d = it.getFloat("qty_issued"); return { id: it.id, pos: i + 1, material: it.getString("material"), unit: it.getString("unit"), ordered: o, issued: d, left: r3(Math.max(0, o - d)),
      pid: it.getString("rd"), supplier: it.getString("supplier"), doc: it.getString("supply_doc") }; }),   // 1.9.128: PID, поставщик, УПД
  };
}
// записать: {request, keeper, date, note, items:[{item, qty}]}
function issue(app, auth, L, X, b) {
  const rid = L.str(b.request), keeper = L.str(b.keeper).slice(0, 200), note = L.str(b.note).slice(0, 1000);
  let date = L.str(b.date).slice(0, 10); if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) date = L.todayLocal();
  const rows = (Array.isArray(b.items) ? b.items : []).map((x) => ({ item: L.str(x && x.item), qty: r3(parseFloat(String((x && x.qty) || "").replace(",", "."))) })).filter((x) => x.item && x.qty);
  if (!rows.length) throw new BadRequestError("Впишите количество хотя бы у одной позиции.");
  if (rows.some((x) => !(x.qty > 0))) throw new BadRequestError("Количество должно быть больше нуля.");
  const batch = "n" + Date.now().toString(36) + Math.floor(Math.random() * 1e4).toString(36), who = L.userName(auth), at = L.fmt(new Date()), out = [];
  app.runInTransaction((tx) => {
    const r = tx.findRecordById("requests", rid);
    if (!r.getString("keeper")) throw new BadRequestError("Это ваша заявка — выдача по ней в разделе «Заявки».");
    if (r.getString("status") !== "open") throw new BadRequestError("Заявка № " + r.getString("number") + " закрыта — откройте её повторно.");
    const its = tx.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: r.id }), col = tx.findCollectionByNameOrId("foreign_issues");
    const kp = keeper || r.getString("keeper");
    rows.forEach((x) => {
      const pos = its.findIndex((y) => y.id === x.item); if (pos < 0) throw new BadRequestError("Позиция не из этой заявки — обновите страницу.");
      const it = its[pos], old = it.getFloat("qty_issued"), nv = r3(old + x.qty);
      it.set("qty_issued", nv); it.set("issued_at", at); if (L.authId(auth)) it.set("issued_by", auth.id); tx.save(it);
      const f = new Record(col);
      f.set("request", r.id); f.set("item", it.id); f.set("number", r.getString("number")); f.set("object", r.getString("object")); f.set("recipient", r.getString("recipient"));
      f.set("pos", pos + 1); f.set("material", it.getString("material")); f.set("unit", it.getString("unit")); f.set("qty", x.qty); f.set("ordered", it.getFloat("qty_ordered")); f.set("issued_after", nv);
      f.set("keeper", kp); f.set("date", date); f.set("batch", batch); f.set("ph_cargo", 0); f.set("ph_doc", 0); f.set("note", note);
      if (L.authId(auth)) f.set("by", auth.id); f.set("by_name", who); tx.save(f);
      L.log(tx, auth, "request_issue", "requests", r.id, "Заявка № " + r.getString("number") + ": " + it.getString("material") + " — выдано " + nv + " из " + it.getFloat("qty_ordered") + " " + it.getString("unit") +
        " (было " + old + "; 🔎 по номеру" + (kp ? ", кладовщик " + kp : "") + ", " + date.split("-").reverse().join(".") + ")", { item: it.id, foreign: f.id });
      out.push({ id: f.id, item: it.id, qty: x.qty, after: nv, over: nv > it.getFloat("qty_ordered") + 1e-9 });
    });
    if (keeper) X.remember(tx, "keeper", keeper);
  });
  return { batch: batch, rows: out };
}
module.exports = { load, issue, normNo };
