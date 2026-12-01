// VELESSTROY 1.9.67 — «Склад Велесстрой Монтаж»: заявка на проектный материал из свободного текста.
// «гипсокартон белый 150 м2, раздел В2-АР1» → свободные позиции оперативки: есть PID и № УПД, статус «поставлено»,
// «законтрактовано» или «отгружено», раздел в шифре, свободно = по оперативке − уже заявлено. Пользователь выбирает,
// сколько из какой позиции; потом — обычная заявка («на почте» у склада Велесстрой) и печатная форма.
const X = () => require(`${__hooks}/lib1966.js`);
const lc = (s) => String(s || "").toLowerCase().replace(/ё/g, "е");
const n3 = (v) => Math.round((+v || 0) * 1000) / 1000;
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
const NORM = (c) => "UPPER(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(" + c + ",''),'-',''),' ',''),'.',''),'/',''))";
const dmy = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(d || "")); return m ? m[3] + "." + m[2] + "." + m[1] : String(d || ""); };
const nk = (s) => String(s || "").toUpperCase().replace(/[^0-9A-ZА-ЯЁ]/g, "");
// раздел / шифр: латиница и кириллица выглядят одинаково (В2 / B2, АР / AP) — приводим к кириллице
const LK = { A: "А", B: "В", C: "С", E: "Е", H: "Н", K: "К", M: "М", O: "О", P: "Р", T: "Т", X: "Х", Y: "У" };
const cyr = (s) => nk(s).replace(/[ABCEHKMOPTXY]/g, (ch) => LK[ch]);
const STATUS_RE = /(постав|законтракт|отгруж)/;
const statusOk = (st) => { const s = lc(st).trim(); return STATUS_RE.test(s) && !/(^|\s)не\s/.test(s); };
// свободный текст → строки и раздел: «раздел В2-АР1», «po razdelu В2-АР1», «шифр …»
function parseRequest(text, razdel) {
  let t = String(text || "").replace(/\r/g, "");
  let rz = String(razdel || "").trim();
  const m = t.match(/(?:^|[\s,;])(?:раздел[уа]?|razdel[ua]?|po\s+razdelu|по\s+разделу|шифр|šifra|sifra)\s*[:\-]?\s*([A-Za-zА-Яа-яЁё0-9][A-Za-zА-Яа-яЁё0-9.\-]*)/i);
  if (m) { if (!rz) rz = m[1]; t = t.replace(m[0], " "); }
  const lines = t.split(/\n|;/).map((l) => l.replace(/^[\s\-–•*\d.)]+(?=\D)/, "").trim()).filter((l) => /[A-Za-zА-Яа-яЁё]{3,}/.test(l));
  const items = lines.map((l) => { const p = X().parseItem(l); const q = p.q.find((x) => x.u) || p.q[0] || null;
    return { text: l, name: p.q.length ? p.name : l, qty: q ? q.q : null, unit: q ? q.u : "" }; });
  return { razdel: rz.replace(/[.,;]+$/, ""), items };
}
// свободные позиции по одной строке запроса
function findFree(app, item, razdel) {
  const T = X().toks(item.name); const words = T.words.filter((w) => w.length >= 3);
  if (!words.length) return { cands: [], words };
  // предотбор в базе: самое длинное слово запроса (основа; для латиницы — и кириллицей: «gipsokarton» → «гипсок»); № УПД есть
  const main = String(item.name).toLowerCase().split(/[^a-zа-яёčćšžđ]+/).filter((w) => w.length >= 3).sort((x, y) => y.length - x.length)[0] || "";
  const vars = X().toks(main).words.filter((w) => w.length >= 3);
  const need = String(item.name).split(/[^A-Za-zА-Яа-яЁёČĆŠŽĐčćšžđ]+/).filter((w) => w.length >= 3).length;   // слов в запросе (без дублей транслита)
  const P = {}; const like = (vars.length ? vars : words.slice(0, 2)).map((w, i) => { P["w" + i] = "%" + w + "%"; return "search_lc LIKE {:w" + i + "}"; }).join(" OR ");
  const R = rows(app, "SELECT id, COALESCE(pid,'') AS pid, COALESCE(name_proj,'') AS np, COALESCE(name_1c,'') AS n1, COALESCE(name_supp,'') AS ns, COALESCE(code,'') AS code, COALESCE(object,'') AS obj, COALESCE(subobject,'') AS sub, " +
    "COALESCE(unit,'') AS unit, COALESCE(qty,0) AS qty, COALESCE(unit_c,'') AS uc, COALESCE(qty_c,0) AS qc, COALESCE(qty_delivered,0) AS dlv, COALESCE(stage,'') AS st, COALESCE(supplier,'') AS sup, COALESCE(torg,'') AS torg, COALESCE(torg_date,'') AS td FROM oper_rows " +
    "WHERE COALESCE(pid,'') != '' AND (" + like + ") LIMIT 3000",   // 1.9.73: и без УПД — покажем «нет УПД», но выбрать нельзя
    { id: "", pid: "", np: "", n1: "", ns: "", code: "", obj: "", sub: "", unit: "", qty: 0.5, uc: "", qc: 0.5, dlv: 0.5, st: "", sup: "", torg: "", td: "" }, P);
  const rz = cyr(razdel);
  // 1.9.72: «25-60» — диапазон чисел (винт 3,9 25-60 → все длины от 25 до 60)
  const RG = []; String(item.name || "").replace(/(?:^|\s)(\d+(?:[.,]\d+)?)-(\d+(?:[.,]\d+)?)(?=\s|$)/g, (m0, a, b) => { const x = parseFloat(a.replace(",", ".")), y = parseFloat(b.replace(",", ".")); if (x < y) RG.push([x, y]); return m0; });
  const inRg = (t) => RG.every((g) => (String(t).replace(/(\d),(?=\d)/g, "$1.").replace(/\d+(?:\.\d+)?-\d+(?:\.\d+)?/g, " ").match(/\d+(?:\.\d+)?/g) || []).some((n) => { const v = parseFloat(n); return v >= g[0] - 1e-9 && v <= g[1] + 1e-9; }));
  const NUMS = RG.length ? String(item.name || "").replace(/\d+(?:[.,]\d+)?-\d+(?:[.,]\d+)?/g, " ").split(/\s+/).filter((w) => /^\d+(?:[.,]\d+)?$/.test(w)).map((w) => w.replace(",", ".")) : [];
  const numIn = (t, n) => { t = String(t).replace(/(\d),(?=\d)/g, "$1."); let i = -1; while ((i = t.indexOf(n, i + 1)) >= 0) { const a = t[i - 1], b = t[i + n.length], c = t[i + n.length + 1]; if ((a === undefined || !/[\d.]/.test(a)) && (b === undefined || !(/\d/.test(b) || (b === "." && c && /\d/.test(c))))) return true; } return false; };
  const G = {};
  R.forEach((r) => {
    if (!statusOk(r.st)) return;
    if (RG.length && !inRg([r.np, r.n1, r.ns].join(" "))) return;
    if (RG.length && !NUMS.every((n) => numIn([r.np, r.n1, r.ns].join(" "), n))) return;   // с диапазоном — и остальные числа запроса обязательны («3,9»)
    if (rz && cyr(r.code + " " + r.obj + " " + r.sub).indexOf(rz) < 0) return;
    // 1.9.73: главное — проектное наименование (как в оперативке), под ним — наименование поставщика; 1С — мелко
    const name = r.np || r.ns || r.n1; const sc0 = X().score(item.name, [r.np, r.n1, r.ns].join(" "));
    if (sc0 < Math.max(1, Math.ceil(need / 2) - 0.01)) return;   // половина слов запроса — в названии
    const scp = r.np ? X().score(item.name, r.np) : 0; const sc = sc0 + (scp >= sc0 - 1e-9 ? 0.5 : 0) + (cyr(r.np).indexOf(cyr(item.name).trim()) >= 0 ? 1 : 0);
    const noUpd = !String(r.torg || "").trim();
    const k = nk(r.pid); const g = G[k] || (G[k] = { pid: r.pid, name, name_proj: r.np, name_1c: r.n1, name_supp: r.ns, code: r.code, unit: r.unit, max: 0, unit_rd: r.unit, max_rd: 0, unit_c: r.uc, max_c: 0, stage: r.st, sups: [], docs: [], score: sc, td: r.td, no_upd: true });
    if (!noUpd) g.no_upd = false;
    g.max_rd = n3(g.max_rd + r.qty); g.max_c = n3(g.max_c + r.qc); if (!g.unit_c && r.uc) g.unit_c = r.uc;
    if (r.sup && g.sups.indexOf(r.sup) < 0) g.sups.push(r.sup);
    if (!noUpd) require(`${__hooks}/lib1963.js`).docs(r.torg, dmy(r.td)).forEach((d) => { if (g.docs.indexOf(d) < 0) g.docs.push(d); });
    if (sc > g.score) g.score = sc; if (r.td && (!g.td || r.td < g.td)) g.td = r.td;
  });
  const keys = Object.keys(G); if (!keys.length) return { cands: [], words };
  // уже заявлено по PID (все заявки, кроме отменённых) — у склада Велесстрой и у Монтажа
  const ph = keys.map((k, i) => "{:p" + i + "}").join(","); const PP = {}; keys.forEach((k, i) => { PP["p" + i] = k; });
  const usedRows = {}; rows(app, "SELECT " + NORM("i.rd") + " AS k, COALESCE(i.unit,'') AS u, SUM(COALESCE(i.qty_ordered,0)) AS q FROM request_items i JOIN requests r ON r.id = i.request WHERE r.status != 'cancelled' AND " + NORM("i.rd") + " IN (" + ph + ") GROUP BY k, u",
    { k: "", u: "", q: 0.5 }, PP).forEach((x) => { (usedRows[x.k] = usedRows[x.k] || []).push(x); });
  const U = X().normU(item.unit || "");
  const cands = keys.map((k) => { const g = G[k]; pickUnit(g, U); g.used = usedIn(usedRows[k] || [], g); g.free = n3(g.max - g.used); g.unit_ok = !U || !g.unit || X().normU(g.unit) === U; return g; })
    .map((g) => { g.no_qty = !(g.max > 0); return g; }).filter((g) => g.free > 0 || g.no_qty).sort((a, b) => ((a.no_upd || a.no_qty) - (b.no_upd || b.no_qty)) || b.score - a.score || (a.td || "9").localeCompare(b.td || "9") || b.free - a.free).slice(0, 40);
  return { cands, words };
}
// 1.9.69: в оперативке два количества — по РД (часто в тн) и по контрактации (часто в шт). Берём то, в чём просят;
// без единицы в запросе — по РД, как раньше; нет единицы РД — по контрактации.
function pickUnit(g, U) {
  const nU = (u) => X().normU(u || "");
  const useC = g.unit_c && g.max_c > 0 && ((U && nU(g.unit_c) === U && nU(g.unit_rd) !== U) || (!g.unit_rd && !U));
  g.unit = useC ? g.unit_c : g.unit_rd; g.max = useC ? g.max_c : g.max_rd; g.by = useC ? "c" : "rd";
  g.ratio = g.max_rd > 0 && g.max_c > 0 ? g.max_c / g.max_rd : 0;   // сколько единиц контрактации в одной единице РД
  g.alt = useC ? (g.unit_rd ? { unit: g.unit_rd, max: g.max_rd } : null) : (g.unit_c && nU(g.unit_c) !== nU(g.unit_rd) ? { unit: g.unit_c, max: g.max_c } : null);
  return g;
}
// уже заявлено — в выбранной единице; заявленное в другой единице пересчитываем через соотношение РД / контрактация
function usedIn(list, g) {
  const nU = (u) => X().normU(u || ""); let s = 0;
  list.forEach((x) => {
    const u = nU(x.u), q = +x.q || 0;
    if (!u || u === nU(g.unit)) s += q;
    else if (g.ratio && g.by === "c" && u === nU(g.unit_rd)) s += q * g.ratio;
    else if (g.ratio && g.by === "rd" && u === nU(g.unit_c)) s += q / g.ratio;
    else s += q;
  });
  return n3(s);
}
// 1.9.73: сначала ищем по словам человека («акустикгипс» = «АкустикГипс» в оперативке), потом — по тексту помощника; позиции объединяем
function findBoth(app, orig, text, razdel) {
  const r = find(app, text, razdel); if (!orig || String(orig).trim() === String(text).trim()) return r;
  const r0 = find(app, orig, razdel || r.razdel); const same = r0.lines.length === r.lines.length;
  r.lines.forEach((ln, i) => {
    let best = same ? r0.lines[i] : null;
    if (!best) { let bs = 0; r0.lines.forEach((o) => { const sc = X().score(o.text, ln.text) + X().score(ln.name, o.text); if (sc > bs) { bs = sc; best = o; } }); if (!best && r0.lines.length === 1) best = r0.lines[0]; }
    if (!best || !best.cands.length) return;
    const seen = {}; ln.cands = best.cands.concat(ln.cands).filter((c) => { const k = nk(c.pid); if (seen[k]) return false; seen[k] = 1; return true; }).slice(0, 40);
    ln.orig = best.name; if (ln.qty == null && best.qty != null) { ln.qty = best.qty; ln.unit = best.unit; }
    const ok = ln.cands.filter((c) => c.unit_ok && !c.no_upd && !c.no_qty); ln.free_total = n3(ok.reduce((s, c) => s + c.free, 0)); ln.enough = ln.qty != null ? ln.free_total >= ln.qty : null;
  });
  // строки человека, которые помощник потерял, — тоже показываем
  if (!same) r0.lines.forEach((o) => { if (o.cands.length && !r.lines.some((ln) => ln.orig === o.name)) r.lines.push(Object.assign(o, { orig: o.name })); });
  return r;
}
function find(app, text, razdel) {
  const p = parseRequest(text, razdel);
  return { razdel: p.razdel, lines: p.items.map((it) => { const f = findFree(app, it, p.razdel); const tot = n3(f.cands.filter((c) => c.unit_ok).reduce((s, c) => s + c.free, 0));
    return Object.assign(it, { cands: f.cands, free_total: n3(f.cands.filter((c) => c.unit_ok && !c.no_upd && !c.no_qty).reduce((s, c) => s + c.free, 0)), enough: it.qty != null ? f.cands.filter((c) => c.unit_ok && !c.no_upd && !c.no_qty).reduce((s, c) => s + c.free, 0) >= it.qty : null }); }) };
}
// создать обычную заявку из выбранных позиций (сервер ещё раз проверяет свободное количество)
function create(app, a, L, b) {
  const number = L.str(b.number).trim(); const norm = nk(number);
  if (!norm) throw new BadRequestError("Укажите номер заявки.");
  const picks = (Array.isArray(b.items) ? b.items : []).map((x) => ({ pid: L.str(x.pid), qty: n3(parseFloat(String(x.qty).replace(",", "."))) })).filter((x) => x.pid && x.qty > 0);
  if (!picks.length) throw new BadRequestError("Выберите позиции и сколько взять.");
  let out = null;
  app.runInTransaction((tx) => {
    if (tx.findRecordsByFilter("requests", "number_norm = {:n} && status != 'cancelled'", "", 1, 0, { n: norm }).length) throw new BadRequestError("Заявка № " + number + " уже есть у склада — возьмите другой номер.");
    const sum = {}; picks.forEach((p) => { const k = nk(p.pid); sum[k] = n3((sum[k] || 0) + p.qty); });
    const items = [];
    Object.keys(sum).forEach((k) => {
      const R = rows(tx, "SELECT COALESCE(pid,'') AS pid, COALESCE(name_proj,'') AS np, COALESCE(name_1c,'') AS n1, COALESCE(name_supp,'') AS ns, COALESCE(code,'') AS code, COALESCE(unit,'') AS unit, COALESCE(qty,0) AS qty, COALESCE(unit_c,'') AS uc, COALESCE(qty_c,0) AS qc, COALESCE(stage,'') AS st, COALESCE(supplier,'') AS sup, COALESCE(torg,'') AS torg, COALESCE(torg_date,'') AS td FROM oper_rows WHERE " + NORM("pid") + " = {:k} ORDER BY torg_date",
        { pid: "", np: "", n1: "", ns: "", code: "", unit: "", qty: 0.5, uc: "", qc: 0.5, st: "", sup: "", torg: "", td: "" }, { k });
      const ok = R.filter((r) => statusOk(r.st) && String(r.torg).trim());
      if (!ok.length) throw new BadRequestError("PID " + k + ": в оперативке нет позиции с УПД и статусом «поставлено / законтрактовано / отгружено».");
      const want = (b.items || []).find((x) => nk(x.pid) === k) || {};
      // 1.9.69: единица — та, в которой выбрано (по РД или по контрактации: 0,012 тн = 200 шт)
      const g = { unit_rd: ok[0].unit, max_rd: n3(ok.reduce((s, r) => s + r.qty, 0)), unit_c: (ok.find((r) => r.uc) || {}).uc || "", max_c: n3(ok.reduce((s, r) => s + r.qc, 0)) };
      pickUnit(g, X().normU(L.str(want.unit)));
      const max = g.max;
      const used = usedIn(rows(tx, "SELECT COALESCE(i.unit,'') AS u, COALESCE(SUM(COALESCE(i.qty_ordered,0)),0) AS q FROM request_items i JOIN requests r ON r.id = i.request WHERE r.status != 'cancelled' AND " + NORM("i.rd") + " = {:k} GROUP BY u", { u: "", q: 0.5 }, { k }), g);
      const free = n3(max - used);
      if (sum[k] > free + 1e-9) throw new BadRequestError("PID " + ok[0].pid + ": свободно " + free + " " + g.unit + ", а выбрано " + sum[k] + " — кто-то уже заявил. Обновите поиск.");
      const r0 = ok[0]; const D = require(`${__hooks}/lib1963.js`).docs(r0.torg, dmy(r0.td));
      const doc = L.str(want.doc) && D.indexOf(L.str(want.doc)) >= 0 ? L.str(want.doc) : D[0] || "";
      items.push({ material: r0.np || r0.ns || r0.n1, project_name: r0.np, name1c: r0.n1, objcode: r0.code, unit: g.unit, qty: sum[k], rd: r0.pid, supplier: r0.sup, supply_doc: doc, line: L.str(want.line).slice(0, 300) });
    });
    const r = new Record(tx.findCollectionByNameOrId("requests"));
    r.set("number", number); r.set("number_norm", norm);
    const d = L.parse(b.req_date); r.set("req_date", L.fmt(d || new Date()));
    r.set("object", L.str(b.object).slice(0, 300)); r.set("recipient", L.str(b.recipient).slice(0, 300));
    [["planned_date", 40], ["from_wh", 300], ["to_org", 300], ["contract_no", 100], ["contract_date", 60], ["poa_no", 100], ["poa_date", 60]].forEach((f) => r.set(f[0], L.str(b[f[0]]).slice(0, f[1])));
    r.set("tmc_kind", "проектные");
    r.set("note", ("Создана в «Склад Велесстрой Монтаж» (" + L.userName(a) + ")" + (b.razdel ? ", раздел " + L.str(b.razdel) : "") + (L.str(b.note) ? ". " + L.str(b.note) : "")).slice(0, 1000));
    r.set("status", "open"); r.set("signatures", {}); r.set("signed_all", false); if (!L.isSuper(a)) r.set("created_by", a.id); r.set("warehouse", "");
    tx.save(r);   // «на почте»: склад нажмёт «Принято», когда заявитель принесёт бумагу
    const col = tx.findCollectionByNameOrId("request_items");
    items.forEach((c, i) => { const it = new Record(col); it.set("request", r.id); it.set("sort", (i + 1) * 10);
      ["material", "project_name", "name1c", "objcode", "unit", "rd", "supplier", "supply_doc"].forEach((f) => it.set(f, c[f])); it.set("qty_ordered", c.qty); it.set("qty_issued", 0); it.set("acts", []); it.set("extra", {});
      tx.save(it); });
    L.log(tx, a, "request_create", "requests", r.id, "Новая заявка № " + number + " от «Склад Велесстрой Монтаж» (" + items.length + " поз.) — на почте", { items, source: "mz" });
    out = { request: r.id, number, items: items.length };
  });
  return out;
}
// заявки Монтажа (созданные по этой ссылке / этим пользователем) — номер, статус, сколько выдано; и данные для печатной формы
function mine(app, a) {
  const R = rows(app, "SELECT r.id, r.number, COALESCE(r.req_date,'') AS d, r.status, COALESCE(r.handed_at,'') AS h, COALESCE(r.signed_all,FALSE) AS sg, COUNT(i.id) AS n, COALESCE(SUM(COALESCE(i.qty_ordered,0)),0) AS q, COALESCE(SUM(MIN(COALESCE(i.qty_issued,0), COALESCE(i.qty_ordered,0))),0) AS iss " +
    "FROM requests r LEFT JOIN request_items i ON i.request = r.id WHERE r.created_by = {:u} GROUP BY r.id ORDER BY r.created DESC LIMIT 200",
    { id: "", number: "", d: "", status: "", h: "", sg: false, n: 0, q: 0.5, iss: 0.5 }, { u: a.id });
  return R.map((x) => ({ id: x.id, number: x.number, date: String(x.d).slice(0, 10), status: x.status, handed: !!x.h, signed: !!x.sg, n: x.n, pct: x.q > 0 ? Math.round(100 * x.iss / x.q) : 0 }));
}
function printData(app, a, id) {
  const r = app.findRecordById("requests", id);
  if (r.getString("created_by") !== a.id) throw new ForbiddenError("Это не ваша заявка.");
  const o = {}; ["number", "req_date", "object", "recipient", "planned_date", "from_wh", "to_org", "contract_no", "contract_date", "poa_no", "poa_date", "tmc_kind", "status", "handed_at"].forEach((f) => { o[f] = r.getString(f); });
  o.id = r.id; let sig = {}; try { sig = JSON.parse(r.getString("signatures") || "{}") || {}; } catch (_) {} o.signatures = sig;
  const items = app.findRecordsByFilter("request_items", "request = {:r}", "sort,created", 0, 0, { r: id }).map((it) => {
    const x = {}; ["material", "project_name", "name1c", "objcode", "unit", "rd", "supplier", "supply_doc", "stock_note"].forEach((f) => { x[f] = it.getString(f); });
    x.qty_ordered = it.getFloat("qty_ordered"); x.qty_issued = it.getFloat("qty_issued"); return x; });
  return { r: o, items };
}
function vmAuth(e) {   // Монтаж (ссылка, работа) или склад Велесстрой (админ / руководитель / кладовщик)
  const L = require(`${__hooks}/lib.js`); const a = e.auth;
  if (a && a.getString("scope") === "mz") return require(`${__hooks}/lib1932.js`).mzWriter(e);
  return L.requireRole(e, L.WRITE_ROLES);
}
module.exports = { findBoth, parseRequest, find, create, mine, printData, cyr, vmAuth };
