/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.114 — «📥 УПД за день»: вечером Claude присылает текст по всем УПД за день → вставил, выбрал те же PDF → «✅ Принять».
// Каждый УПД — своя приёмка: материалы, «Место» и «Принял» (в заметке), его страницы из общего PDF (вырезаются на сервере, poppler),
// по желанию — чек-лист отмечен и приёмка завершена. Без блокировок: что не вышло — остаётся «в работе» с подсказкой.
const MAXSRC = 40;
const pagesOf = (s, max) => {   /* «13–16», «1», «3-4, 6» → [13,14,15,16] */
  const out = [];
  String(s || "").replace(/[–—]/g, "-").split(/[,;\s]+/).forEach((p) => {
    const m = p.match(/^(\d{1,4})(?:-(\d{1,4}))?$/); if (!m) return;
    let a = +m[1], b = m[2] ? +m[2] : a; if (b < a) { const t = a; a = b; b = t; }
    for (let i = a; i <= b && out.length < 200; i++) if (i >= 1 && (!max || i <= max) && out.indexOf(i) < 0) out.push(i);
  });
  return out;
};
function npages(path) {
  try { const t = toString($os.cmd("pdfinfo", path).output()); const m = t.match(/Pages:\s+(\d+)/); return m ? +m[1] : 0; } catch (_) { return 0; }
}
function srcPath(app, r) { return app.dataDir() + "/storage/" + r.collection().id + "/" + r.id + "/" + r.getString("file"); }
// Загрузить исходный PDF (один раз на пачку) — потом из него режутся страницы для каждого УПД
function srcSave(app, auth, L, e) {
  const fs = e.findUploadedFiles("file"); if (!fs || !fs.length) throw new BadRequestError("Нет файла.");
  const f = fs[0]; if (!/\.pdf$/i.test(f.name) && !/\.pdf$/i.test(f.originalName || "")) throw new BadRequestError("Нужен PDF.");
  const r = new Record(app.findCollectionByNameOrId("updday_src"));
  r.set("file", f); r.set("name", L.str(f.originalName || f.name).slice(0, 200)); if (L.authId(auth)) r.set("by", auth.id);
  app.save(r);
  const n = npages(srcPath(app, r)); r.set("pages", n); app.save(r);
  try {   /* храним последние MAXSRC исходников */
    const old = app.findRecordsByFilter("updday_src", "id != ''", "-created", 0, MAXSRC);
    old.forEach((x) => { try { app.delete(x); } catch (_) {} });
  } catch (_) {}
  return { id: r.id, pages: n, name: r.getString("name") };
}
// Что уже есть по этим УПД: принят / открыт / нет
function status(app, L, b) {
  const out = {};
  (Array.isArray(b.upds) ? b.upds : []).slice(0, 300).forEach((u) => {
    const n = L.normUpd(L.str(u)); if (!n) return;
    const rs = app.findRecordsByFilter("receipts", "upd_norm = {:u} && status != 'denied' && status != 'rejected'", "-created", 1, 0, { u: n });
    out[u] = rs.length ? { id: rs[0].id, status: rs[0].getString("status") } : null;
  });
  return out;
}
// Дозаполнить созданную приёмку: место, принял, страницы PDF, чек-лист, завершить
function fill(app, auth, L, b) {
  const r = app.findRecordById("receipts", L.str(b.receipt)), warn = [], SRC = L.str(b.src).slice(0, 60) || "📥 УПД за день";   // 1.9.137: src — «📂 Приёмка из папки»
  const place = L.str(b.place).slice(0, 200), acc = L.str(b.accepted).slice(0, 200), note = L.str(b.note).slice(0, 500);
  const add = [place ? "Место: " + place : "", acc ? "Принял: " + acc : "", note].filter(Boolean).join(" · ");
  if (add && r.getString("notes").indexOf(add) < 0) r.set("notes", (r.getString("notes") ? r.getString("notes") + "\n" : "") + add);
  if (b.qty_doc && !r.getString("qty_doc")) r.set("qty_doc", L.str(b.qty_doc).slice(0, 200));
  app.save(r);
  let att = 0;
  (Array.isArray(b.pages) ? b.pages : []).slice(0, 6).forEach((p) => {
    let s = null; try { s = app.findRecordById("updday_src", L.str(p.src)); } catch (_) { warn.push("исходный PDF не найден — загрузите заново"); return; }
    const pg = pagesOf(p.pages, s.getInt("pages")); if (!pg.length) { warn.push("страницы «" + L.str(p.pages) + "» нет в «" + s.getString("name") + "»"); return; }
    const dir = $os.tempDir() + "/vsud_" + r.id + "_" + Date.now(), out = dir + ".pdf", src = srcPath(app, s);
    try {
      $os.mkdirAll(dir, 0o755);
      pg.forEach((n) => { $os.cmd("pdfseparate", "-f", String(n), "-l", String(n), src, dir + "/p" + String(1000 + n).slice(1) + ".pdf").output(); });
      $os.cmd("sh", "-c", "pdfunite \"$0\"/p*.pdf \"$1\"", dir, out).output();
      const nf = $filesystem.fileFromPath(out); nf.name = ("УПД_" + r.getString("upd_number")).replace(/[^\wА-Яа-яЁё.-]+/g, "_").slice(0, 60) + "_стр" + pg[0] + (pg.length > 1 ? "-" + pg[pg.length - 1] : "") + ".pdf";
      const a = new Record(app.findCollectionByNameOrId("attachments"));
      a.set("receipt", r.id); a.set("kind", "document"); a.set("file", nf); a.set("comment", "📥 УПД за день: «" + s.getString("name") + "», стр. " + L.str(p.pages));
      a.set("uploaded_by", auth.id); app.save(a); att++;
    } catch (err) { warn.push("страницы не вырезались: " + String(err).slice(0, 120)); }
    try { $os.removeAll(dir); $os.remove(out); } catch (_) {}
  });
  let st = r.getString("status");
  if (b.complete && st === "in_progress") {
    const items = app.findRecordsByFilter("checklist_items", "receipt = {:r}", "sort", 0, 0, { r: r.id });
    const open = items.filter((i) => i.getBool("required") && !i.getBool("done"));
    if (open.length && b.autocheck) {
      open.forEach((i) => { i.set("done", true); i.set("done_at", L.fmt(new Date())); if (L.authId(auth)) i.set("done_by", auth.id); i.set("comment", "отмечено при «" + SRC + "»"); app.save(i); });
      L.log(app, auth, "check_done", "receipts", r.id, SRC + ": чек-лист отмечен (" + open.length + " п.) — УПД № " + r.getString("upd_number"), {});
    } else if (open.length) warn.push("не отмечен чек-лист: " + open.map((i) => "«" + i.getString("title") + "»").join(", "));
    if ((!open.length || b.autocheck) && items.length) {
      r.set("status", r.getBool("nc_flag") ? "completed_remarks" : "completed"); r.set("finished_at", L.fmt(new Date())); if (L.authId(auth)) r.set("storekeeper", auth.id); app.save(r);
      L.log(app, auth, "receipt_complete", "receipts", r.id, "Приёмка завершена (" + SRC + "): УПД № " + r.getString("upd_number"), {});
      st = r.getString("status");
    } else if (!items.length) warn.push("чек-лист пуст — приёмка осталась «в работе»");
  } else if (b.complete && st !== "in_progress") warn.push("статус «" + st + "» — завершить нельзя, откройте приёмку");
  L.log(app, auth, "updday", "receipts", r.id, SRC + ": УПД № " + r.getString("upd_number") + (add ? " · " + add : "") + (att ? " · PDF " + att : ""), { warn: warn });
  return { status: st, att: att, warn: warn };
}
module.exports = { pagesOf, srcSave, status, fill };
