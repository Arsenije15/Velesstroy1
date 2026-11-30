// VELESSTROY 1.9.69 — помощник: заявки человека (все статусы) и что он реально получил; один человек под разными именами
function rows(app, sql, model, P) { const R = arrayOf(new DynamicModel(model)); const q = app.db().newQuery(sql); if (P) q.bind(P); q.all(R); return JSON.parse(JSON.stringify(R)); }
const n3 = (v) => Math.round((+v || 0) * 1000) / 1000;
const lc = (s) => String(s || "").toLowerCase().replace(/ё/g, "е");
const dmy = (s) => { const m = String(s || "").match(/(\d{4})-(\d{2})-(\d{2})/); return m ? m[3] + "." + m[2] + "." + m[1] : ""; };
const STOP = /^(все|всё|вся|заявк\w*|заявок|что|чего|получил\w*|брал\w*|взял\w*|выдан\w*|выдал\w*|по|на|у|и|от|для|кто|какие|какой|сколько|мне|покажи|найди|список|открыт\w*|закрыт\w*|материал\w*|за|в|с|о|его|ее|её|их|sve|svi|zajavk\w*|zajavke|sta|šta|je|uzeo|dobio|od|po|za)$/;
// основа имени для поиска (склонения): «Константина» → «констант», «Кравченко» → «кравчен», «Божича» → «божич»
const stem = (w) => { w = lc(w); return w.length <= 5 ? w : w.slice(0, Math.max(5, w.length - 2)); };
const LAT = { a: "а", b: "б", v: "в", g: "г", d: "д", e: "е", z: "з", i: "и", j: "й", k: "к", l: "л", m: "м", n: "н", o: "о", p: "п", r: "р", s: "с", t: "т", u: "у", f: "ф", h: "х", c: "ц", č: "ч", ć: "ч", š: "ш", ž: "ж", đ: "дж", y: "ы" };
const cyr = (w) => /[a-zčćšžđ]/.test(w) ? w.replace(/lj/g, "ль").replace(/nj/g, "нь").replace(/dž/g, "дж").split("").map((c) => LAT[c] || c).join("") : w;
// разговорные формы имён
const NICK = { "костя": "константин", "kostja": "константин", "kosta": "константин", "саша": "александр", "серёжа": "сергей", "сережа": "сергей", "дима": "дмитрий", "миша": "михаил", "вова": "владимир", "коля": "николай", "женя": "евгений", "лёша": "алексей", "леша": "алексей", "паша": "павел", "андрюша": "андрей" };
function aliasRec(app, create) {
  try { return app.findFirstRecordByFilter("dash_prefs", "user = '_aliases'"); } catch (_) {}
  if (!create) return null; const r = new Record(app.findCollectionByNameOrId("dash_prefs")); r.set("user", "_aliases"); r.set("usage", {}); r.set("cfg", {}); return r;
}
function aliases(app) { const r = aliasRec(app, false); try { return r ? (JSON.parse(r.getString("cfg") || "{}") || {}) : {}; } catch (_) { return {}; } }
function nameWords(q) {
  return lc(q).split(/[^a-zа-яčćšžđ]+/).filter((w) => w.length >= 3 && !STOP.test(w)).map((w) => cyr(NICK[w] || w)).map((w) => NICK[w] || w)
    .filter((w, i, A) => A.indexOf(w) === i).slice(0, 4);
}
const cnt = (app, st) => rows(app, "SELECT COUNT(*) AS n FROM requests q WHERE q.status != 'cancelled' AND (COALESCE(q.search_lc,'') LIKE {:p} OR EXISTS (SELECT 1 FROM request_items i WHERE i.request = q.id AND COALESCE(i.search_lc,'') LIKE {:p}))",
  { n: 0 }, { p: "%" + st + "%" })[0].n;
// заявки человека: заявитель/получатель в шапке или «(Фамилия И.О.)» в названии позиции
function personRequests(app, q, opts) {
  opts = opts || {};
  let W = nameWords(q);
  if (!W.length) return { error: "Не понял, о ком речь — напишите имя или фамилию." };
  const A = aliases(app);
  // запоминаем: «Константин Кравченко» — один человек (оба слова встречаются в заявках)
  if (W.length === 2 && W.every((w) => cnt(app, stem(w)) > 0)) {
    const [x, y] = W.map(stem); let ch = false;
    [[x, y], [y, x]].forEach(([a, b]) => { A[a] = A[a] || []; if (A[a].indexOf(b) < 0) { A[a].push(b); ch = true; } });
    if (ch) { try { const r = aliasRec(app, true); r.set("cfg", A); app.save(r); } catch (_) {} }
  }
  const S = []; W.forEach((w) => { const s = stem(w); if (S.indexOf(s) < 0) S.push(s); (A[s] || []).forEach((t) => { if (S.indexOf(t) < 0) S.push(t); }); });
  const P = {}; const cond = S.map((s, i) => { P["p" + i] = "%" + s + "%"; return "COALESCE(q.search_lc,'') LIKE {:p" + i + "} OR COALESCE(i.search_lc,'') LIKE {:p" + i + "}"; }).join(" OR ");
  const R = rows(app, "SELECT q.id AS rid, COALESCE(q.number,'') AS no, COALESCE(NULLIF(q.req_date,''), q.created) AS date, COALESCE(q.object,'') AS object, COALESCE(q.recipient,'') AS recipient, q.status AS status, " +
    "COALESCE(q.closed_at,'') AS closed_at, COALESCE(q.handed_at,'') AS handed, COALESCE(q.signed_all,FALSE) AS signed, i.id AS iid, COALESCE(i.material,'') AS material, COALESCE(i.unit,'') AS unit, " +
    "COALESCE(i.qty_ordered,0) AS ordered, COALESCE(i.qty_issued,0) AS issued, COALESCE(i.issued_at,'') AS issued_at " +
    "FROM requests q JOIN request_items i ON i.request = q.id WHERE q.status != 'cancelled' AND q.id IN (SELECT q.id FROM requests q JOIN request_items i ON i.request = q.id WHERE " + cond + ") " +
    "ORDER BY COALESCE(NULLIF(q.req_date,''), q.created) DESC, i.sort LIMIT 4000",
    { rid: "", no: "", date: "", object: "", recipient: "", status: "", closed_at: "", handed: "", signed: false, iid: "", material: "", unit: "", ordered: 0.5, issued: 0.5, issued_at: "" }, P);
  const G = {}, order = [];
  R.forEach((r) => { let g = G[r.rid]; if (!g) { g = G[r.rid] = { id: r.rid, no: r.no, date: String(r.date).slice(0, 10), object: r.object, recipient: r.recipient, status: r.status, closed_at: r.closed_at, mail: r.status === "open" && !r.handed, signed: !!r.signed, items: [] }; order.push(g); }
    g.items.push({ iid: r.iid, material: r.material, unit: r.unit, ordered: n3(r.ordered), issued: n3(r.issued), issued_at: String(r.issued_at).slice(0, 10) }); });
  const st = (g) => g.status === "closed" ? (g.signed ? "закрыта" : "закрыта, без подписей") : g.mail ? "на почте" : "открыта";
  const by = { "открыта": 0, "на почте": 0, "закрыта": 0, "закрыта, без подписей": 0 }; order.forEach((g) => { by[st(g)]++; });
  const T = {}; order.forEach((g) => g.items.forEach((x) => { if (x.issued > 0) { const u = x.unit || "—"; T[u] = n3((T[u] || 0) + x.issued); } }));
  const withIssue = order.filter((g) => g.items.some((x) => x.issued > 0));
  const list = (opts.only_received ? withIssue : order);
  return {
    person: q, searched_as: S, requests_total: order.length, by_status: by, requests_with_issue: withIssue.length, received_totals: Object.keys(T).map((u) => T[u] + " " + u),
    requests: list.slice(0, 40).map((g) => ({ no: g.no, date: dmy(g.date), status: st(g), closed: g.closed_at ? dmy(g.closed_at) : "", object: g.object, recipient: g.recipient,
      // только то, что реально выдано (> 0)
      received: g.items.filter((x) => x.issued > 0).map((x) => ({ material: x.material, qty: x.issued, unit: x.unit, date: dmy(x.issued_at) })),
      not_issued_positions: g.items.filter((x) => !(x.issued > 0)).length })),
    not_listed: Math.max(0, list.length - 40),
    // карточки-доказательства: сначала заявки с выдачей и только выданные позиции
    _groups: withIssue.map((g) => Object.assign({}, g, { applicant: g.recipient, items: g.items.filter((x) => x.issued > 0) }))
      .concat(opts.only_received ? [] : order.filter((g) => withIssue.indexOf(g) < 0).map((g) => Object.assign({}, g, { applicant: g.recipient }))),
  };
}
// это вопрос о человеке? — слово из вопроса есть у заявителя / получателя или в скобках в названии позиции «(Кравченко К.Л.)»
function personHint(app, q) {
  if (!/(заявк|zajavk|получил|взял|брал|выдал|dobio|uzeo|primio)/i.test(q)) return "";
  const W = nameWords(q); const A = aliases(app);
  for (const w of W) {
    const s = stem(w);
    if (A[s] && A[s].length) return w;
    const n = rows(app, "SELECT COUNT(*) AS n FROM requests WHERE status != 'cancelled' AND COALESCE(search_lc,'') LIKE {:p}", { n: 0 }, { p: "%" + s + "%" })[0].n
      || rows(app, "SELECT COUNT(*) AS n FROM request_items WHERE COALESCE(search_lc,'') LIKE {:p}", { n: 0 }, { p: "%(" + s + "%" })[0].n;
    if (n) return w;
  }
  return "";
}
module.exports = { personRequests, personHint, nameWords, stem };
