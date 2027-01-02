// VELESSTROY 1.9.141 — «⚡ Быстрый ввод» чужих: строка → позиция по PID / артикулу / названию 1С (не только по похожему названию),
// «уже записано раньше», «↩ Отменить весь ввод» (по batch), «🔁 Перезапустить сервер».
const LAT = { a: "а", b: "в", c: "с", e: "е", h: "н", k: "к", m: "м", o: "о", p: "р", t: "т", x: "х", y: "у" };
const fold = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/[abcehkmoptxy]/g, (c) => LAT[c]);
const flat = (s) => fold(s).replace(/[^0-9a-zа-я]/g, "");
const pids = (s) => String(s || "").split(/[\s,;]+/).map((x) => flat(x)).filter((x) => x.length >= 3 && /\d/.test(x));
// артикулы: «065B2391R1», «003G1391R» — буквы и цифры вместе; размеры «426х10» и «М10» не считаются
const arts = (s) => fold(s).split(/[^0-9a-zа-я]+/).filter((w) => w.length >= 6 && (w.match(/\d/g) || []).length >= 4 && /[a-zа-я]/.test(w.replace(/х/g, "")));
const unit = (s) => fold(s).replace(/[.\s]/g, "").replace(/²/g, "2").replace(/³/g, "3").slice(0, 3);
const r3 = (x) => Math.round(x * 1000) / 1000;
// rows — строки текста одной заявки, its — её позиции. Ставит o.mi (индекс позиции) / o.how / o.weak / o.amb
function match(rows, its, X66, pick) {
  const I = its.map((x) => { const t = [x.getString("material"), x.getString("name1c"), x.getString("project_name")].join(" ");
    return { t, p: pids(x.getString("rd")), a: arts(t), u: unit(x.getString("unit")), q: x.getFloat("qty_ordered") }; });
  const G = {}, L = [];
  rows.forEach((o) => { const k = o.material.toLowerCase() + "|" + o.pid; if (!G[k]) { G[k] = { o, rows: [], q: 0 }; L.push(G[k]); } G[k].rows.push(o); G[k].q = r3(G[k].q + o.qty); });
  L.forEach((g) => {
    const o = g.o, P = pids(o.pid), A = arts(o.material + " " + (o.name1c || "")), u = unit(o.unit); g.self = X66.score(o.material, o.material) || 1;
    g.c = I.map((x, i) => {
      const hit = P.length && x.p.length && P.some((p) => x.p.indexOf(p) >= 0), clash = P.length && x.p.length && !hit;
      const base = X66.score(o.material, x.t), art = A.filter((a) => x.a.some((b) => a === b || (Math.min(a.length, b.length) >= 8 && (a.indexOf(b) === 0 || b.indexOf(a) === 0)))).length;
      if (clash || (!hit && !art && !(base > 0))) return { i, s: -1 };
      const s = base + (o.name1c ? X66.score(o.name1c, x.t) * 0.5 : 0) + (art ? 6 : 0) + (hit ? 100 : 0) + (u && x.u ? (u === x.u ? 0.5 : -1.5) : 0) + (Math.abs(x.q - g.q) < 1e-9 ? 0.6 : 0);
      return { i, s, base, how: hit ? "PID" : art ? "артикул" : "название" };
    }).filter((x) => x.s > 0).sort((a, b) => b.s - a.s || a.i - b.i);
  });
  // каждой строке — своя позиция: сначала самые уверенные пары
  const used = {}, rest = L.slice();
  while (rest.length) {
    let bi = 0, bs = -1; rest.forEach((g, k) => { const f = g.c.find((x) => !used[x.i]); const s = f ? f.s : 0; if (s > bs) { bs = s; bi = k; } });
    const g = rest.splice(bi, 1)[0], free = g.c.filter((x) => !used[x.i]), top = g.c[0]; let w = free[0] || null;
    if (top && (!w || w.s < top.s * 0.6)) { w = top; g.share = 1; }   // лучшая позиция уже занята другой строкой, а остальные совсем не похожи
    if (w && !g.share && w.how !== "PID" && free[1] && free[1].s > w.s - 0.01) { g.amb = 1; w = null; }
    if (w) used[w.i] = 1;
    g.rows.forEach((o) => { if (w) { o.mi = w.i; o.how = w.how; if (g.share) o.share = 1; if (w.how === "название" && w.base < g.self * 0.5) o.weak = 1; } else if (g.amb) o.amb = 1; });
  }
  // ручной выбор на экране: {строка: id позиции | "new" | "skip"}
  rows.forEach((o) => { const p = pick && pick[o.line]; if (!p) return; delete o.weak; delete o.amb; delete o.share;
    if (p === "skip") { o.pskip = 1; return; } if (p === "new") { delete o.mi; o.how = "вы"; o.pnew = 1; return; }
    const i = its.findIndex((x) => x.id === p); if (i >= 0) { o.mi = i; o.how = "вы"; } });
}
// уже записано раньше: в этой заявке есть выдача с тем же количеством по этой же позиции (или по тому же материалу / названию 1С)
function dups(app, reqId, rows, its) {
  const F = app.findRecordsByFilter("foreign_issues", "request = {:r}", "-created", 3000, 0, { r: reqId }).map((f) => ({ item: f.getString("item"), q: f.getFloat("qty"), m: flat(f.getString("material")), d: f.getString("date"), k: f.getString("keeper") }));
  if (!F.length) return;
  rows.forEach((o) => { const it = o.mi === undefined ? null : its[o.mi], m = flat(o.material), n = flat(o.name1c);
    const f = F.find((x) => Math.abs(x.q - o.qty) < 1e-9 && ((it && x.item === it.id) || x.m === m || (n && x.m === n))); if (f) o.dup = { date: f.d, keeper: f.k }; });
}
// ---- «↩ Отменить весь ввод»
const isBoss = (L, a) => L.isSuper(a) || ["admin", "manager"].indexOf(L.role(a)) >= 0;
function batches(app, L, auth) {
  const since = new Date(Date.now() - 30 * 864e5).toISOString().replace("T", " "), by = {}, out = [];
  app.findRecordsByFilter("foreign_issues", "batch ~ 'q%' && created >= {:t}" + (isBoss(L, auth) ? "" : " && by = {:u}"), "-created", 5000, 0, { t: since, u: L.authId(auth) }).forEach((f) => {
    const b = f.getString("batch"); if (b[0] !== "q") return; let g = by[b]; if (!g) { g = by[b] = { batch: b, at: f.getString("created"), by: f.getString("by_name"), n: 0, req: {} }; out.push(g); }
    g.n++; g.req[f.getString("number")] = 1; });
  return out.slice(0, 20).map((g) => ({ batch: g.batch, at: g.at, by: g.by, n: g.n, reqs: Object.keys(g.req) }));
}
function undoBatch(app, auth, L, b) {
  const batch = L.str(b.batch); if (!/^q[0-9a-z]{8,}$/.test(batch)) throw new BadRequestError("Не указан ввод.");
  const t0 = new Date(parseInt(batch.slice(1, 9), 36) - 2000).toISOString().replace("T", " "), out = { undone: 0, items: 0, reqs: 0, closed: [], rows: 0 };
  app.runInTransaction((tx) => {
    const F = tx.findRecordsByFilter("foreign_issues", "batch = {:b}", "created", 0, 0, { b: batch }); if (!F.length) throw new NotFoundError("Этот ввод уже отменён.");
    if (!isBoss(L, auth) && F.some((f) => f.getString("by") !== L.authId(auth))) throw new ForbiddenError("Отменить можно свой ввод. Чужой — руководитель или администратор.");
    const t1 = new Date(new Date(F[F.length - 1].getString("created").replace(" ", "T")).getTime() + 2000).toISOString().replace("T", " ");
    const Q = {}, IT = {}, CL = {}; out.rows = F.length;
    F.forEach((f) => { const id = f.getString("request"); if (!(id in Q)) { try { Q[id] = tx.findRecordById("requests", id); } catch (_) { Q[id] = null; } }
      const r = Q[id]; if (r && r.getString("status") !== "open") { CL[r.getString("number")] = 1; return; }   // закрытые не трогаем
      let it = null; try { it = tx.findRecordById("request_items", f.getString("item")); } catch (_) {}
      if (it) { it.set("qty_issued", Math.max(0, r3(it.getFloat("qty_issued") - f.getFloat("qty")))); tx.save(it); IT[it.id] = 1; }
      tx.delete(f); out.undone++; });
    // позиции и заявки, созданные этим же вводом, — убрать, если на них больше ничего нет
    const born = (r) => { const c = r.getString("created"); return c >= t0 && c <= t1; };
    Object.keys(IT).forEach((id) => { const it = tx.findRecordById("request_items", id); if (!born(it) || it.getFloat("qty_issued") > 0) return;
      if (tx.findRecordsByFilter("foreign_issues", "item = {:i}", "", 1, 0, { i: id }).length) return; tx.delete(it); out.items++; });
    const refs = [], rc = tx.findCollectionByNameOrId("requests").id;
    tx.findAllCollections().forEach((c) => { if (c.type === "view") return; for (let k = 0; k < c.fields.length; k++) { const f = c.fields[k]; if (f.type && f.type() === "relation" && f.collectionId === rc) refs.push([c.name, f.name]); } });
    Object.keys(Q).forEach((id) => { const r = Q[id]; if (!r || !born(r) || r.getString("note").indexOf("Быстрый ввод") < 0 || r.getString("status") !== "open") return;
      if (refs.some((x) => tx.findRecordsByFilter(x[0], x[1] + " ?= {:r}", "", 1, 0, { r: id }).length)) return;
      tx.delete(r); out.reqs++; });
    out.closed = Object.keys(CL);
    L.log(tx, auth, "foreign_undo_batch", "foreign_issues", "", "↩ Отменён весь быстрый ввод: строк " + out.undone + ", убрано позиций " + out.items + ", заявок " + out.reqs + (out.closed.length ? "; закрытые не тронуты: " + out.closed.join(", ") : ""), { batch: batch });
  });
  return out;
}
// ---- «🔁 Перезапустить сервер»: программа мягко завершает себя, служба systemd (Restart=always) поднимает её через 3 с
function proc() {
  let st = ""; try { st = toString($os.readFile("/proc/self/stat")); } catch (_) {}
  const pid = (/^(\d+) /.exec(st) || [])[1] || "", start = (st.slice(st.lastIndexOf(")") + 2).split(" ") || [])[19] || "";   // 22-е поле — время запуска
  let cg = ""; try { cg = toString($os.readFile("/proc/self/cgroup")); } catch (_) {}
  return { boot: pid + "-" + start, pid: pid, service: /velesstroy\.service/.test(cg) };
}
function restart() {
  const p = proc(); if (!/^\d+$/.test(p.pid)) throw new BadRequestError("Не удалось определить процесс программы — перезапустите через Termius: systemctl restart velesstroy");
  if (!p.service && !$os.getenv("VS_RESTART_TEST")) throw new BadRequestError("Программа запущена не как служба — сама не поднимется. Перезапуск только через Termius.");
  // ответ успевает уйти (1 с); не завершилась за 10 с (занята расчётом) — принудительно
  $os.cmd("sh", "-c", "(sleep 1; kill -TERM " + p.pid + "; for i in 1 2 3 4 5 6 7 8 9 10; do sleep 1; kill -0 " + p.pid + " 2>/dev/null || exit 0; done; kill -KILL " + p.pid + ") >/dev/null 2>&1 &").run();
  return p;
}
// ---- кэш тяжёлых уведомлений: одновременно один расчёт (остальные получают прошлый результат); долгий (> 2 с) — не чаще, чем раз в 20 его длительностей
function cached(app, k, sig, calc) {
  const lk = k + "_busy", st = app.store(), now = Date.now(); let c = null; try { c = JSON.parse(st.get(k) || "null"); } catch (_) {}
  const old = c ? c.v : []; if (now - (+st.get(lk) || 0) < 120000) return old;
  if (c && c.ms > 2000 && now - c.t < c.ms * 20) return old;
  const s = sig(); if (c && c.s === s && now - c.t < 6 * 3600 * 1000) return old;
  st.set(lk, now);
  try { const v = calc(); st.set(k, JSON.stringify({ s, t: Date.now(), ms: Date.now() - now, v })); return v; } finally { st.remove(lk); }
}
module.exports = { cached, match, dups, batches, undoBatch, proc, restart, pids, arts };
