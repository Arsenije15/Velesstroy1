/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.136 — «🏷 Сверь этикетку» и «🧠 Мои грабли».
// По позиции заявки ищем похожие материалы: МПЗ (есть остаток) и оперативка (уже привезено) — и показываем, ЧЕМ отличаются
// (производитель, плотность, размер, марка). Только запросы в базу, без ИИ. Ничего не запрещает.
const F = (col, flt, sort, lim, p) => { try { return $app.findRecordsByFilter(col, flt, sort || "", lim || 300, 0, p || {}); } catch (_) { return []; } };
function rows(sql, model, P) { const R = arrayOf(new DynamicModel(model)); $app.db().newQuery(sql).bind(P || {}).all(R); return JSON.parse(JSON.stringify(R)); }
const STOP = { "для": 1, "по": 1, "от": 1, "или": 1, "без": 1, "гост": 1, "ту": 1, "мм": 1, "см": 1, "шт": 1, "тип": 1, "марка": 1, "кг": 1, "гр": 1, "м2": 1, "м3": 1, "на": 1, "из": 1, "под": 1, "ооо": 1, "ао": 1, "рулон": 1, "цвет": 1, "м": 1, "г": 1, "с": 1, "в": 1, "и": 1 };
const L2C = { a: "а", b: "в", c: "с", e: "е", h: "н", k: "к", m: "м", o: "о", p: "р", t: "т", x: "х", y: "у" }, C2L = {}; Object.keys(L2C).forEach((k) => { C2L[L2C[k]] = k; });
const TR = { "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ж": "zh", "з": "z", "и": "i", "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "u", "я": "a" };
// ключ слова: «ТЕХНОНИКОЛЬ» = «Technonicol»; латинские буквы внутри русского слова исправляются
function key(w) {
  if (/\d/.test(w)) return w.replace(/[а-я]/g, (c) => C2L[c] || c);
  if (/[а-я]/.test(w)) w = w.replace(/[a-z]/g, (c) => L2C[c] || c).replace(/[а-я]/g, (c) => TR[c]);
  return w.replace(/sch/g, "sh").replace(/ch/g, "h").replace(/ph/g, "f").replace(/ck/g, "k").replace(/c/g, "k").replace(/w/g, "v").replace(/y/g, "i").replace(/(.)\1+/g, "$1");
}
function words(s) {
  s = String(s || "").toLowerCase().replace(/ё/g, "е").replace(/(гост|ту)\s*р?\s*[\d][\d.\-–\/]*/g, " ").replace(/(\d),(\d)/g, "$1.$2").replace(/(\d)\s*[xх×*]\s*(?=\d)/g, "$1х")
    .replace(/(\d)\s*(?:г|гр|кг|мм|см|м|м2|м²|м3|м³|шт|л)(?![a-zа-я0-9х])/g, "$1 ");
  const out = [], seen = {};
  (s.match(/[a-zа-я0-9.]+/g) || []).forEach((w) => { w = w.replace(/^\.+|\.+$/g, ""); if (!w || STOP[w] || (w.length < 2 && !/\d/.test(w))) return; const k = key(w); if (k && !seen[k]) { seen[k] = 1; out.push({ w, k, n: /\d/.test(w) }); } });
  return out;
}
const lead = (k) => parseFloat((k.match(/\d+(?:\.\d+)?/) || ["0"])[0]);
const isDim = (k) => /\dx\d/.test(k) || /^(dn|ду|dy|ф|d|д)\d/.test(k);
// совпадение двух слов: 1 — то же, 0.5 — близкий размер (57х3.5 ↔ 57х4, DN75 ↔ DN80), 0 — разное, -1 — явно другой размер
function eq(a, b) {
  if (a.k === b.k) return 1;
  if (a.n !== b.n) return 0;
  if (a.n) { if (!isDim(a.k) || !isDim(b.k)) return 0; const x = lead(a.k), y = lead(b.k); return x && y && Math.max(x, y) / Math.min(x, y) <= 1.25 ? 0.5 : -1; }
  const m = Math.min(a.k.length, b.k.length); if (m < 5) return 0;
  let i = 0; while (i < m && a.k[i] === b.k[i]) i++; return i >= Math.max(5, m - 2) ? 1 : 0;
}
function cmp(A, B) {
  let hit = 0, far = false; const ua = [], used = {};
  A.forEach((a) => { let best = 0, bi = -1, neg = false; B.forEach((b, i) => { if (used[i]) return; const e = eq(a, b); if (e < 0) neg = true; if (e > best) { best = e; bi = i; } });
    if (best > 0) { hit += best; if (best === 1) used[bi] = 1; else ua.push(a.w); } else { if (neg) far = true; ua.push(a.w); } });
  const ub = B.filter((_, i) => !used[i]).map((b) => b.w), sc = A.length + B.length ? 2 * hit / (A.length + B.length) : 0;
  const one = ua.length === 1 && ub.length === 1 && A.length >= 3 && hit >= 2;   // различается ровно одно слово (500 ↔ 300)
  return { sc, a: ua, b: ub, same: !ua.length && !ub.length, ok: !far && (sc >= 0.6 || one) };
}
// подсказки для отбора в базе: числа и начала слов заявки (кроме первого слова)
function hints(V, st) { const H = {}; V.forEach((A) => A.forEach((x) => { if (x.n) (x.w.match(/\d+/g) || []).forEach((d) => { if (d.length > 1) H[d] = 1; }); else if (x.w.slice(0, 5) !== st) H[x.w.slice(0, 5)] = 1; })); return Object.keys(H).slice(0, 10); }
// кандидаты: первое слово то же + больше всего общего (число важнее слова); считает база, разбираем только 200 лучших (78 тыс. строк — доли секунды)
function pool(stem, H) {
  const P = { a: "%" + stem + "%" }, rk = H.length ? H.map((h, i) => { P["h" + i] = h; return "(instr(search_lc, {:h" + i + "}) > 0)" + (/^\d/.test(h) ? " * 3" : ""); }).join(" + ") : "1";
  const tail = " ORDER BY MAX(" + rk + ") DESC LIMIT 200";
  const m = rows("SELECT name, COALESCE(MAX(unit),'') AS unit, COALESCE(SUM(qty_end),0) AS q, COALESCE(MAX(warehouse),'') AS wh FROM mpz_stock WHERE search_lc LIKE {:a} AND qty_end > 0 AND (" + rk + ") > 0 GROUP BY name" + tail, { name: "", unit: "", q: 0.1, wh: "" }, P);
  const o = rows("SELECT COALESCE(name_supp,'') AS ns, COALESCE(name_1c,'') AS n1, COALESCE(name_proj,'') AS np, COALESCE(supplier,'') AS sup FROM oper_rows WHERE search_lc LIKE {:a} AND (qty_delivered > 0 OR torg != '') AND (" + rk + ") > 0 GROUP BY ns, n1, np, sup" + tail, { ns: "", n1: "", np: "", sup: "" }, P);
  m.forEach((x) => { x.t = words(x.name); }); o.forEach((x) => { x.t = [x.ns, x.n1, x.np].filter((n, i, a) => n && a.indexOf(n) === i).map(words); });
  return { m, o };
}
function rakes(uid) { return F("rakes", "by = {:u}", "-updated", 300, { u: uid }).map((r) => ({ id: r.id, match: r.getString("match"), note: r.getString("note") })); }
const hitRake = (T, k) => { const W = words(k.match); return W.length > 0 && W.every((a) => T.some((b) => eq(a, b) === 1)); };
function one(it, PO, RK, chk) {
  const V = [], add = (s) => { const w = words(s); if (w.length) V.push(w); };
  ["material", "name1c", "project_name", "mpz_name"].forEach((f) => add(it.getString(f)));
  const sup = it.getString("supplier"), out = { material: it.getString("material"), supplier: sup, sim: [], sups: [], rakes: [], chk: null, miss: [] };
  if (V.length) {
    const A = V[0], h = A.filter((x) => !x.n && x.w.length >= 4)[0];
    out.rakes = RK.filter((k) => hitRake([].concat.apply([], V).concat(words(sup)), k));
    if (h) {
      const st = h.w.slice(0, 5), H = V.some((a) => a.length < 2) ? [] : hints(V, st), pk = st + "|" + H.join(" "); if (!PO[pk]) PO[pk] = pool(st, H);
      const best = (T) => { let b = null; V.forEach((a) => T.forEach((t) => { const c = cmp(a, t); if (c.same) b = c; else if (!(b && b.same) && (!b || c.sc > b.sc)) b = c; })); return b; };
      const L = {}, S = {};
      PO[pk].m.forEach((x) => { const c = best([x.t]); if (c && !c.same && c.ok) { const k = x.t.map((y) => y.k).sort().join(" "); if (!L[k]) L[k] = { name: x.name, src: "МПЗ", q: Math.round(x.q * 1000) / 1000, unit: x.unit, wh: x.wh, sup: "", a: c.a, b: c.b, sc: c.sc }; } });
      PO[pk].o.forEach((x) => { const c = best(x.t); if (!c) return; if (c.same) { if (x.sup) S[x.sup] = 1; return; } if (!c.ok || !x.t.length) return;
        const k = x.t[0].map((y) => y.k).sort().join(" "); if (L[k]) { if (x.sup && !L[k].sup) L[k].sup = x.sup; return; }
        L[k] = { name: x.ns || x.n1 || x.np, src: "Оперативка", q: 0, unit: "", wh: "", sup: x.sup, a: c.a, b: c.b, sc: c.sc }; });
      out.sim = Object.keys(L).map((k) => L[k]).sort((a, b) => (b.src === "МПЗ") - (a.src === "МПЗ") || b.sc - a.sc).slice(0, 5);
      out.sims = Object.keys(L).length; out.sups = Object.keys(S).slice(0, 5);
      out.sim.forEach((s) => { if (s.a.length) out.miss = out.miss.concat(s.a.filter((w) => out.miss.indexOf(w) < 0)); });
    }
  }
  if (chk && chk.getString("material") === out.material) out.chk = { answer: chk.getString("answer"), got: chk.getString("got"), by: chk.getString("by_name"), at: chk.getString("updated") };
  out.warn = out.sim.length > 0 || out.sups.length > 1;
  return out;
}
function view(uid, req, ids) {
  let its = req ? F("request_items", "request = {:r}", "sort,created", 200, { r: req }) : [];
  if (!req) ids.slice(0, 60).forEach((id) => { try { its.push($app.findRecordById("request_items", id)); } catch (_) {} });
  const PO = {}, RK = rakes(uid), out = {};
  its.forEach((it) => { out[it.id] = one(it, PO, RK, F("label_checks", "item = {:i}", "", 1, { i: it.id })[0]); });
  return { items: out };
}
function save(L, a, b) {
  const ans = String(b.answer || ""); if (["ok", "bad", "later"].indexOf(ans) < 0) throw new BadRequestError("Выберите, что написано на этикетке.");
  let it; try { it = $app.findRecordById("request_items", String(b.item || "")); } catch (_) { throw new NotFoundError("Позиция не найдена."); }
  let c = F("label_checks", "item = {:i}", "", 1, { i: it.id })[0]; if (!c) { c = new Record($app.findCollectionByNameOrId("label_checks")); c.set("item", it.id); }
  const got = String(b.got || "").trim().slice(0, 1500), who = L.userName(a);
  c.set("request", it.getString("request")); c.set("material", it.getString("material")); c.set("answer", ans); c.set("got", got); c.set("by", a.id); c.set("by_name", who); $app.save(c);
  let no = ""; try { no = $app.findRecordById("requests", it.getString("request")).getString("number"); } catch (_) {}
  L.log($app, a, "label_check", "requests", it.getString("request"), "🏷 Заявка № " + no + ": " + it.getString("material") + " — " + (ans === "ok" ? "этикетка сверена" + (got ? " («" + got + "»)" : "") : ans === "bad" ? "на этикетке другое: «" + (got || "?") + "»" : "этикетка не сверена, отложено"), { item: it.id });
  return { answer: ans, got, by: who, at: c.getString("updated") };
}
// для «📌 Мой день»: сколько позиций сверено и есть ли «другое»
function counts(req, its) {
  const M = {}; F("label_checks", "request = {:r}", "", 500, { r: req }).forEach((c) => { M[c.getString("item")] = c; });
  let ok = 0, bad = 0; its.forEach((it) => { const c = M[it.id]; if (!c || c.getString("material") !== it.getString("material")) return; if (c.getString("answer") === "ok") ok++; else if (c.getString("answer") === "bad") bad++; });
  return { n: its.length, ok, bad };
}
function rakeSave(uid, b) {
  const m = String(b.match || "").trim().slice(0, 300), n = String(b.note || "").trim().slice(0, 1000);
  if (!words(m).length) throw new BadRequestError("Впишите материал — хотя бы одно слово."); if (!n) throw new BadRequestError("Впишите, что помнить.");
  const r = b.id ? mine(uid, b.id) : new Record($app.findCollectionByNameOrId("rakes"));
  r.set("by", uid); r.set("match", m); r.set("note", n); $app.save(r); return { id: r.id };
}
function mine(uid, id) { let r = null; try { r = $app.findRecordById("rakes", String(id || "")); } catch (_) {} if (!r || r.getString("by") !== uid) throw new NotFoundError("Памятка не найдена."); return r; }
function rakeDel(uid, id) { $app.delete(mine(uid, id)); return { ok: true }; }
module.exports = { words, cmp, view, save, counts, rakes, rakeSave, rakeDel };
