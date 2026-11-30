/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.71 — папка «Учёт»: сколько угодно заявок → передать в учёт пачкой → реестр (PDF и Excel), история реестров
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
function jarr(v) { if (Array.isArray(v)) return v; try { const x = JSON.parse(v || "[]"); return Array.isArray(x) ? x : []; } catch (_) { return []; } }
const nk = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/\s+/g, "");

function state(r, inReg) {
  const st = r.getString("status"), us = r.getString("uchet_status");
  if (st === "cancelled") return "cancelled";
  if (st !== "closed") return "open";
  if (!us) return "ready";
  return inReg ? "in_reg" : "in_uchet";
}
function regOf(app) { const m = {}; rows(app, "SELECT no, COALESCE(ids,'[]') AS ids FROM uchet_regs ORDER BY no", { no: 0, ids: "" }).forEach((r) => jarr(r.ids).forEach((id) => { m[id] = r.no; })); return m; }
function brief(r, reg) {
  return { id: r.id, number: r.getString("number"), object: r.getString("object"), recipient: r.getString("recipient"), closed_at: r.getString("closed_at"),
    uchet_at: r.getString("uchet_at"), status: r.getString("status"), state: state(r, !!reg[r.id]), reg: reg[r.id] || 0 };
}
// номера → заявки (номер может повторяться в разных годах — показываем все совпадения)
function check(app, b) {
  const reg = regOf(app); const out = [], miss = [];
  const nums = jarr(b.numbers).map((x) => String(x || "").trim()).filter(Boolean).slice(0, 500);
  nums.forEach((n) => {
    // номер вписан как угодно: «у2-…», «У2-…» — регистр и пробелы не важны
    const k = nk(n); let list = [];
    [n, n.toUpperCase(), n.toLowerCase()].filter((x, i, A) => A.indexOf(x) === i).forEach((v) => { if (!list.length) list = app.findRecordsByFilter("requests", "number = {:n}", "-created", 20, 0, { n: v }); });
    if (!list.length) [n.toUpperCase(), n.toLowerCase()].forEach((v) => { if (!list.length) list = app.findRecordsByFilter("requests", "number ~ {:n}", "-created", 50, 0, { n: v.replace(/\s+/g, "").slice(0, 40) }).filter((r) => nk(r.getString("number")) === k); });
    if (!list.length) miss.push(n); else list.forEach((r) => out.push(brief(r, reg)));
  });
  jarr(b.ids).slice(0, 500).forEach((id) => { try { out.push(brief(app.findRecordById("requests", String(id)), reg)); } catch (_) {} });
  const seen = {}; return { items: out.filter((x) => !seen[x.id] && (seen[x.id] = 1)), missing: miss };
}
// закрытые, ещё не переданные — для выбора галочками
function ready(app) {
  const reg = regOf(app);
  return app.findRecordsByFilter("requests", "status = 'closed' && uchet_status = ''", "-closed_at", 300, 0).map((r) => brief(r, reg));
}
function snapOf(app, r) {
  const items = app.findRecordsByFilter("request_items", "request = {:r}", "sort", 0, 0, { r: r.id }).map((i) => ({
    material: i.getString("material"), unit: i.getString("unit"), ordered: i.getFloat("qty_ordered"), issued: i.getFloat("qty_issued"),
    fact_unit: i.getString("fact_unit"), fact_qty: i.getString("fact_qty"), issue_doc: i.getString("issue_doc"), rd: i.getString("rd") || "",
    mpz_code: i.getString("mpz_code") || "", mpz_name: i.getString("mpz_name") || "" }));
  return { id: r.id, number: r.getString("number"), object: r.getString("object"), recipient: r.getString("recipient"), closed_at: r.getString("closed_at"), uchet_at: r.getString("uchet_at"), items };
}
// передать пачкой: закрытые → в учёт (как кнопка «Передать в учёт»), затем реестр со снимком позиций
function create(app, a, b) {
  const L = require(`${__hooks}/lib.js`);
  const ids = jarr(b.ids).map((x) => String(x || "")).filter((x, i, A) => x && A.indexOf(x) === i).slice(0, 500);
  if (!ids.length) throw new BadRequestError("Добавьте заявки в папку.");
  let out = null;
  app.runInTransaction((tx) => {
    const reg = regOf(tx); const snap = []; const bad = [];
    const dd = L.todayLocal().split("-").reverse().join(".");
    ids.forEach((id) => {
      let r; try { r = tx.findRecordById("requests", id); } catch (_) { bad.push(id + ": не найдена"); return; }
      const no = r.getString("number");
      if (r.getString("status") !== "closed") { bad.push("№ " + no + ": не закрыта"); return; }
      if (reg[id]) { bad.push("№ " + no + ": уже в реестре № " + reg[id]); return; }
      if (!r.getString("uchet_status")) {
        const docNo = no + " от " + dd;
        tx.findRecordsByFilter("request_items", "request = {:r}", "sort", 0, 0, { r: r.id }).forEach((it) => {
          if (!it.getString("fact_unit")) it.set("fact_unit", it.getString("unit"));
          if (!it.getString("fact_qty")) it.set("fact_qty", String(it.getFloat("qty_issued")).replace(".", ","));
          if (!it.getString("issue_doc")) it.set("issue_doc", docNo);
          tx.save(it);
        });
        r.set("uchet_status", "in_uchet"); r.set("uchet_at", L.fmt(new Date())); if (L.authId(a)) r.set("uchet_by", a.id); tx.save(r);
        L.log(tx, a, "request_uchet", "requests", r.id, "Заявка № " + no + ": передана в учёт (папка «Учёт», реестр)", {});
      }
      try { require(`${__hooks}/lib1971m.js`).autoFill(tx, r.id); } catch (_) {}
      snap.push(snapOf(tx, r));
    });
    if (bad.length) throw new BadRequestError("Не передано — исправьте и повторите:\n" + bad.join("\n"));
    const mx = rows(tx, "SELECT COALESCE(MAX(no),0) AS n FROM uchet_regs", { n: 0 })[0].n;
    const g = new Record(tx.findCollectionByNameOrId("uchet_regs"));
    g.set("no", mx + 1); g.set("ids", ids); g.set("snap", snap); g.set("n_req", snap.length); g.set("n_items", snap.reduce((s, x) => s + x.items.length, 0));
    g.set("note", String(b.note || "").slice(0, 1000)); g.set("created_by", a.id); g.set("by_name", L.userName(a));
    tx.save(g);
    L.log(tx, a, "uchet_reg", "uchet_regs", g.id, "Реестр в учёт № " + (mx + 1) + ": заявок " + snap.length + " (№ " + snap.map((x) => x.number).join(", ").slice(0, 400) + "), позиций " + g.getInt("n_items"), { ids });
    out = view(g, true);
  });
  return out;
}
function view(g, full) {
  const o = { id: g.id, no: g.getInt("no"), n_req: g.getInt("n_req"), n_items: g.getInt("n_items"), by_name: g.getString("by_name"), created: g.getString("created"), note: g.getString("note") };
  if (full) o.snap = jarr(g.getString("snap")); else o.numbers = jarr(g.getString("snap")).map((x) => x.number);
  return o;
}
function list(app) { return app.findRecordsByFilter("uchet_regs", "id != ''", "-no", 200, 0).map((g) => view(g, false)); }
module.exports = { check, ready, create, list, view };
