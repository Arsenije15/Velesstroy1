// VELESSTROY 1.9.78 — флажок карты из приёмки: материалы УПД (название, кол-во, ед.), номер УПД, фото груза — и фото, добавленные позже.
// Старые флажки «УПД № … — поставщик» дополняются из своих приёмок один раз (только добавляем, ничего не удаляем); без пары — список «🔗 связать с приёмкой».
// «📍 Где материал по моей заявке» — как «акт по моей заявке»: новый флажок приёмки с материалом из моей открытой заявки.
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
const MAX_ITEMS = 400, MAX_PH = 30;
const lc = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/\s+/g, " ").trim();
function jarr(rec, f) { try { const v = JSON.parse(rec.getString(f) || "[]"); return Array.isArray(v) ? v : []; } catch (_) { return []; } }
const qStr = (q) => (q === null || q === undefined || q === "" ? "" : String(Math.round(parseFloat(q) * 1000) / 1000).replace(".", ","));
function searchLc(f, it) {
  const X = require(`${__hooks}/lib_ext.js`);
  return X.lc([f.getInt("no") ? "№" + f.getInt("no") : "", f.getString("material"), f.getString("zone"), f.getString("note"), f.getString("qty"), f.getString("unit"), f.getString("upd")]
    .concat(it.map((x) => x.m + (x.d ? " " + x.d : ""))).join(" ")).slice(0, 8000);
}
const isImg = (n) => /\.(jpe?g|png|webp|heic|heif)$/i.test(String(n || ""));
// дополнить флажок из приёмки — только добавляем: ссылку на приёмку, № УПД, материалы, фото груза
function fill(app, flagId, rcpId) {
  let f, r; try { f = app.findRecordById("smap_flags", flagId); r = app.findRecordById("receipts", rcpId); } catch (_) { return null; }
  if (f.getString("icon")) return null;
  const res = { items: 0, photos: 0 }; let ch = false;
  if (f.getString("receipt") !== r.id) { f.set("receipt", r.id); ch = true; }
  const num = r.getString("upd_number").trim();
  if (!f.getString("upd") && num) { f.set("upd", num.slice(0, 120)); ch = true; }
  const it = jarr(f, "items"), have = {};
  have[lc(f.getString("material"))] = 1; it.forEach((x) => { have[lc(x && x.m)] = 1; });
  jarr(r, "upd_items").forEach((x) => {
    const m = String((x && x.name) || "").trim().slice(0, 300); if (!m || have[lc(m)] || it.length >= MAX_ITEMS) return;
    have[lc(m)] = 1; const o = { m, q: qStr(x.qty).slice(0, 40), u: String(x.unit || "").trim().slice(0, 20) }; if (num) o.d = num.slice(0, 120);
    it.push(o); res.items++;
  });
  if (res.items) { f.set("items", it); ch = true; }
  const done = jarr(f, "src_ph"); let n = (f.getStringSlice("photo") || []).length;
  app.findRecordsByFilter("attachments", "receipt = {:r} && kind = 'material'", "created", 200, 0, { r: r.id }).forEach((a) => {
    if (done.indexOf(a.id) >= 0 || n >= MAX_PH || !isImg(a.getString("file"))) return;
    try {
      const path = app.dataDir() + "/storage/" + a.baseFilesPath() + "/" + a.getString("file");
      f.set("photo+", [$filesystem.fileFromPath(path)]); done.push(a.id); n++; res.photos++; ch = true;
    } catch (err) { console.log("flag photo: " + err); }
  });
  if (res.photos) f.set("src_ph", done);
  if (!ch) return res;
  f.set("search_lc", searchLc(f, it));
  app.save(f);
  return res;
}
// все флажки этой приёмки (новое фото / материалы поправили)
function fillByReceipt(app, rcpId) {
  let n = 0;
  try { app.findRecordsByFilter("smap_flags", "receipt = {:r}", "", 20, 0, { r: rcpId }).forEach((f) => { const x = fill(app, f.id, rcpId); if (x && (x.items || x.photos)) n++; }); } catch (err) { console.log("flag fill: " + err); }
  return n;
}
// ---- старые флажки «УПД № … — поставщик» без приёмки: найти её по номеру УПД, поставщику и времени ----
const L0 = () => require(`${__hooks}/lib.js`);
function parse(f) {
  const t = String(f.material || ""), m = /УПД\s*№?\s*([^\s—–]+(?:\s+[^\s—–]+)?)\s*(?:[—–]\s*(.*))?$/i.exec(t);
  const num = String(f.upd || (m ? m[1] : "") || "").trim().replace(/[.,;]$/, ""), sup = m && m[2] ? m[2].trim() : "";
  return { num, sup };
}
function legacyList(app) {
  return rows(app, "SELECT id, COALESCE(no,0) AS no, COALESCE(material,'') AS material, COALESCE(upd,'') AS upd, COALESCE(zone,'') AS zone, created FROM smap_flags " +
    "WHERE COALESCE(receipt,'') = '' AND COALESCE(icon,'') = '' AND (material LIKE 'УПД%' OR COALESCE(upd,'') != '') ORDER BY created", { id: "", no: 0, material: "", upd: "", zone: "", created: "" });
}
function guess(app, f) {
  const p = parse(f); if (!p.num) return { why: "в подписи нет номера УПД" };
  const nn = L0().normUpd(p.num);
  let R = rows(app, "SELECT id, COALESCE(upd_number,'') AS no, COALESCE(supplier,'') AS sup, created FROM receipts WHERE upd_number = {:a} OR (upd_norm != '' AND upd_norm = {:b}) ORDER BY created",
    { id: "", no: "", sup: "", created: "" }, { a: p.num, b: nn });
  if (!R.length) return { why: "приёмки с УПД № " + p.num + " нет" };
  if (R.length > 1 && p.sup) { const s = lc(p.sup).slice(0, 12); const R2 = R.filter((r) => lc(r.sup).indexOf(s) >= 0 || s.indexOf(lc(r.sup).slice(0, 12)) >= 0); if (R2.length) R = R2; }
  if (R.length > 1) {   // несколько приёмок с этим номером — та, после которой поставили флажок (в пределах 3 дней)
    const ft = Date.parse(String(f.created).replace(" ", "T")), ok = R.filter((r) => { const t = Date.parse(String(r.created).replace(" ", "T")); return t <= ft + 3600e3 && ft - t <= 3 * 864e5; });
    if (ok.length === 1) R = ok; else return { why: "несколько приёмок с УПД № " + p.num + " — выберите вручную", cands: R.map((r) => r.id) };
  }
  return { rcp: R[0].id };
}
function backfill(app) {
  const out = { linked: 0, items: 0, photos: 0, left: [] };
  legacyList(app).forEach((f) => {
    const g = guess(app, f);
    if (!g.rcp) { out.left.push({ id: f.id, no: f.no, material: f.material, zone: f.zone, created: f.created, why: g.why }); return; }
    const x = fill(app, f.id, g.rcp); if (x) { out.linked++; out.items += x.items; out.photos += x.photos; }
  });
  return out;
}
// один раз после обновления (крон проверяет метку)
function backfillOnce(app) {
  const K = "vs_flags_v1978";
  try { const r = app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: K }); if (r) return null; } catch (_) {}
  const out = backfill(app);
  try { const c = new Record(app.findCollectionByNameOrId("org_settings")); c.set("key", K); c.set("data", { linked: out.linked, left: out.left.length, at: new Date().toISOString() }); app.save(c); } catch (err) { console.log("flags backfill mark: " + err); }
  try { if (out.linked || out.left.length) L0().log(app, null, "map_flags_fill", "smap_flags", "", "Флажки приёмок дополнены из УПД: " + out.linked + " (материалов " + out.items + ", фото " + out.photos + "), без пары: " + out.left.length, {}); } catch (_) {}
  return out;
}
// ---- «📍 Где материал по моей заявке» ----
function flagAlerts(app, uid) {
  const Z = require(`${__hooks}/lib19.js`);
  const reqs = app.findRecordsByFilter("requests", "status = 'open' && created_by = {:u}", "-created", 200, 0, { u: uid });
  if (!reqs.length) return [];
  const oldest = reqs.map((r) => r.getString("created")).sort()[0];
  const F = rows(app, "SELECT f.id AS id, COALESCE(f.no,0) AS no, COALESCE(f.material,'') AS material, COALESCE(f.items,'') AS items, COALESCE(f.zone,'') AS zone, COALESCE(f.upd,'') AS upd, " +
    "f.created AS created, COALESCE(r.supplier,'') AS sup, COALESCE(r.upd_number,'') AS rno FROM smap_flags f JOIN receipts r ON r.id = f.receipt WHERE f.created >= {:d} ORDER BY f.created DESC LIMIT 400",
    { id: "", no: 0, material: "", items: "", zone: "", upd: "", created: "", sup: "", rno: "" }, { d: oldest });
  if (!F.length) return [];
  // индекс: слово → материалы флажков (чтобы не сравнивать всё со всем)
  const M = [], IX = {};
  F.forEach((f) => { let it = []; try { it = JSON.parse(f.items || "[]") || []; } catch (_) {}
    it.filter((x) => x && x.m).forEach((x) => { const k = M.length, T = Z.toks(x.m); M.push({ f, m: x.m, q: x.q || "", u: x.u || "", T, S: Z.tokset(x.m) });
      T.filter((w) => w.length >= 4 && !/^\d/.test(w)).forEach((w) => { (IX[w.slice(0, 5)] = IX[w.slice(0, 5)] || []).push(k); }); }); });
  const out = [], seen = {};
  reqs.forEach((r) => {
    const rc = r.getString("created");
    app.findRecordsByFilter("request_items", "request = {:r}", "sort", 300, 0, { r: r.id }).forEach((it) => {
      const m = it.getString("material"), A = Z.toks(m), SA = Z.tokset(m), sd = it.getString("supply_doc") || "", sp = it.getString("supplier") || "";
      const push = (x, why) => { if (x.f.created < rc) return; const k = r.id + "|" + it.id + "|" + x.f.id; if (seen[k]) return; seen[k] = 1;
        out.push({ request: r.id, number: r.getString("number"), item: it.id, material: m, flag: x.f.id, flag_no: x.f.no, zone: x.f.zone, upd: x.f.upd || x.f.rno, supplier: x.f.sup, flag_material: x.m, qty: x.q, unit: x.u, why, t: x.f.created }); };
      // 1.9.84: № УПД + поставщик — как проверка акта («УПД № 9573 от 03.12.2026» = флажок «9573»; ЦБ-498 = 498 при том же поставщике)
      if (sd.trim()) F.forEach((f) => { if (require(`${__hooks}/lib1984.js`).updHit(f, sd, sp)) { let it2 = []; try { it2 = JSON.parse(f.items || "[]") || []; } catch (_) {}
        const best = it2.filter((x) => x && x.m).map((x) => ({ x, s: Z.simT(A, Z.tokset(x.m)) })).sort((a, b) => b.s - a.s)[0];
        push({ f, m: best ? best.x.m : f.material, q: best ? best.x.q || "" : "", u: best ? best.x.u || "" : "" }, "УПД заявки"); } });
      if (A.length < 2) return;
      const C = {}; A.filter((w) => w.length >= 4 && !/^\d/.test(w)).forEach((w) => (IX[w.slice(0, 5)] || []).forEach((k) => { C[k] = 1; }));
      Object.keys(C).forEach((k) => { const x = M[k]; const s = (Z.simT(A, x.S) + Z.simT(x.T, SA)) / 2; if (s >= 0.72) push(x, "материал"); });
    });
  });
  out.sort((a, b) => (b.t > a.t ? 1 : -1));
  return out.slice(0, 50);
}
function sig(app, uid) {
  const one = (sql, p) => { const r = rows(app, sql, { v: "" }, p); return r.length ? r[0].v : ""; };
  return [one("SELECT COALESCE(MAX(updated),'') || ':' || COUNT(*) AS v FROM smap_flags WHERE COALESCE(receipt,'') != ''"),
    one("SELECT COALESCE(MAX(updated),'') || ':' || COUNT(*) AS v FROM requests WHERE created_by = {:u}", { u: uid }), one("SELECT COALESCE(MAX(updated),'') || ':' || COUNT(*) AS v FROM request_items")].join("|");
}
function flagAlertsCached(app, uid) {
  const k = "vs_flagalerts_" + uid, s = sig(app, uid), st = app.store();
  const c = st.get(k); if (c && c.s === s && Date.now() - c.t < 6 * 3600 * 1000) return c.v;
  const v = flagAlerts(app, uid); st.set(k, { s, t: Date.now(), v }); return v;
}
module.exports = { fill, fillByReceipt, legacyList, guess, backfill, backfillOnce, flagAlerts, flagAlertsCached, parse };
