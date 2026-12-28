// VELESSTROY 1.9.139 — «Следить за шифрами»: личный список, сравнение без учёта русских/латинских двойников, пробелов и вида тире; находки → 🔔 (7 дней).
const F = (c, f, s, n, p) => { try { return $app.findRecordsByFilter(c, f, s || "", n || 0, 0, p || {}); } catch (_) { return []; } };
const J = (v, d) => { try { const x = JSON.parse(typeof v === "string" ? v : toString(v)); return x == null ? d : x; } catch (_) { return d; } };
const LAT = { "А": "A", "В": "B", "Е": "E", "Ё": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T", "Х": "X", "У": "Y" };
const norm = (s) => String(s || "").toUpperCase().replace(/[АВЕЁКМНОРСТХУ]/g, (c) => LAT[c]).replace(/[‐-―−]/g, "-").replace(/\s+/g, "");
const cut = (s, n) => String(s == null ? "" : s).replace(/\s+/g, " ").trim().slice(0, n);
function rec(uid) { return F("watch_shifr", "by = {:u}", "", 1, { u: uid })[0] || null; }
function list(uid) { const r = rec(uid); return r ? J(r.getString("items"), []).map(String) : []; }
function view(uid) {
  const since = new Date(Date.now() - 7 * 864e5).toISOString().replace("T", " ");
  return { items: list(uid), hits: F("watch_hits", "by = {:u} && created >= {:t}", "-created", 100, { u: uid, t: since }).map((r) => ({ id: r.id, at: r.getString("created"), watch: r.getString("watch"), shifr: r.getString("shifr"),
    material: r.getString("material"), qty: r.getFloat("qty"), unit: r.getString("unit"), upd: r.getString("upd"), supplier: r.getString("supplier"), spec: r.getString("spec") })) };
}
function save(uid, b) {
  const seen = {}, out = [];
  (Array.isArray(b.items) ? b.items : []).forEach((x) => { const v = cut(x, 200), k = norm(v); if (k.replace(/[^0-9A-ZА-Я]/g, "").length < 2 || seen[k]) return; seen[k] = 1; out.push(v); });
  if (out.length > 200) throw new BadRequestError("В списке уже 200 шифров — уберите ненужные.");
  const r = rec(uid) || new Record($app.findCollectionByNameOrId("watch_shifr")); r.set("by", uid); r.set("items", out); $app.save(r);
  return view(uid);
}
// rows: [{material, qty, unit, shifrs:[…]}] одного УПД → находки; повторное чтение того же УПД вторую запись не создаёт
function check(L, a, b) {
  const W = list(a.id).map((w) => ({ w, k: norm(w) })), hits = [], upd = cut(b.upd, 100), sup = cut(b.supplier, 500); let fresh = 0;
  (Array.isArray(b.rows) ? b.rows : []).slice(0, 1000).forEach((x, i) => {
    const S = (Array.isArray(x.shifrs) ? x.shifrs : []).map((s) => cut(s, 300)).filter(Boolean);
    const w = W.filter((q) => S.some((s) => norm(s).indexOf(q.k) >= 0)); if (!w.length) return;
    const full = S.filter((s) => w.some((q) => norm(s).indexOf(q.k) >= 0)), h = { i, watch: w.map((q) => q.w), shifr: full.join(", ") }; hits.push(h);
    if (!upd) return;
    const key = $security.md5([norm(upd), norm(sup).replace(/[^0-9A-ZА-Я]/g, ""), norm(x.material), String(x.qty), w.map((q) => q.k).sort().join("|")].join("¦"));
    if (F("watch_hits", "by = {:u} && key = {:k}", "", 1, { u: a.id, k: key }).length) return;
    const r = new Record($app.findCollectionByNameOrId("watch_hits")); r.set("by", a.id); r.set("key", key); r.set("watch", h.watch.join(", ").slice(0, 200)); r.set("shifr", h.shifr.slice(0, 2000)); r.set("material", cut(x.material, 1500));
    r.set("qty", +x.qty || 0); r.set("unit", cut(x.unit, 40)); r.set("upd", upd); r.set("supplier", sup); r.set("spec", cut(b.spec, 100));
    $app.save(r); fresh++;
  });
  return { hits, fresh, watching: W.length };
}
module.exports = { view, save, check, norm };
