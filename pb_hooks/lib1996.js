// VELESSTROY 1.9.96 — «📝 Текст из файла» («Инструменты»): PDF / фото / скан / Word / Excel → текст. Бесплатно, без нейросети.
// PDF — текст из самого PDF, скан и фото — распознавание на сервере (to_text.py: pdftotext / pdftoppm + tesseract rus+eng,
// поворот страницы сам), Word / Excel / PowerPoint — to_md.py. Текст — в totext_jobs (последние 200), исходный файл — у последних 30 (1.9.127).
// «→ Заявка текстом»: текст кладётся в папку «Заявки» (как письмо без вложений, 1.9.94m) → разбор «Заявка текстом» (1.9.92)
// → «Ждут подтверждения» → человек проверяет и сохраняет. Ничего не создаётся без подтверждения.
const KEEP = 200;   // 1.9.126: было 30 — «📤 Для Claude» собирает пакет из многих файлов
const nowIso = () => new Date().toISOString().replace("T", " ");
function view(r) {
  return { id: r.id, fname: r.getString("fname"), pages: r.getInt("pages"), how: r.getString("how"), warn: r.getString("warn"), text: r.getString("text"),
    created: r.getString("created"), by_name: r.getString("by_name"), size: r.getInt("size") };
}
const KEEP_FILE = 30;   // 1.9.127: исходный файл (PDF/фото, до 50 МБ) — только у последних 30; у старых остаётся текст — диск и копии не растут
function prune(app) {
  try { app.findRecordsByFilter("totext_jobs", "id != ''", "-created", 200, KEEP).forEach((r) => { try { app.delete(r); } catch (_) {} }); } catch (_) {}
  try { app.findRecordsByFilter("totext_jobs", "file != ''", "-created", 500, KEEP_FILE).forEach((r) => { try { r.set("file", ""); app.save(r); } catch (_) {} }); } catch (_) {}
}
function upload(app, e, a) {
  const L = require(`${__hooks}/lib.js`); let files = []; try { files = e.findUploadedFiles("f") || []; } catch (_) {}
  if (!files.length) throw new BadRequestError("Выберите файл: PDF, фото, Word, Excel или текст.");
  const f = files[0], nm = String(f.originalName || f.name || "файл").slice(0, 300);
  const r = new Record(app.findCollectionByNameOrId("totext_jobs"));
  r.set("file", f); r.set("fname", nm); r.set("size", f.size || 0); if (L.authId(a)) r.set("by", a.id); r.set("by_name", L.userName(a)); app.save(r);
  const t0 = Date.now(); let j = null, raw = "";
  try { raw = toString($os.cmd("timeout", "300", "nice", "-n", "15", "python3", `${__hooks}/to_text.py`, app.dataDir() + "/storage/" + r.baseFilesPath() + "/" + r.getString("file"), nm).output()); }
  catch (err) { raw = JSON.stringify({ error: "Чтение не запустилось на сервере (запустите install.sh ещё раз): " + String(err && err.message || err).replace(/^GoError:\s*/, "").slice(0, 200) }); }
  try { j = JSON.parse(String(raw).trim().split("\n").pop()); } catch (_) { j = { error: "Не удалось прочитать файл — попробуйте другой." }; }
  r.set("text", String(j.text || "").slice(0, 2900000)); r.set("pages", j.pages || 0); r.set("how", String(j.how || "").slice(0, 100));
  r.set("warn", String(j.error || j.warn || "").slice(0, 500)); r.set("ms", Date.now() - t0); app.save(r);
  prune(app);
  try { L.log(app, a, "totext", "totext_jobs", r.id, "📝 Текст из файла: «" + nm + "» — " + (j.how || "?") + ", " + String(j.text || "").length + " знаков" + (j.error || j.warn ? " · " + (j.error || j.warn) : ""), {}); } catch (_) {}
  return view(r);
}
function last(app, a) {
  const L = require(`${__hooks}/lib.js`);
  const R = app.findRecordsByFilter("totext_jobs", L.authId(a) ? "by = {:u}" : "id != ''", "-created", 1, 0, { u: L.authId(a) ? a.id : "" });
  return R.length ? view(R[0]) : null;
}
// «→ Заявка текстом»: в папку «Заявки» (.txt) → очередь → «Заявка текстом» → «Ждут подтверждения»
function toZay(app, a, b) {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib1965.js`);
  let text = String(b.text || "").replace(/\r/g, "").trim(), fname = "текст", job = null;
  if (b.id) { job = app.findRecordById("totext_jobs", String(b.id)); if (!text) text = job.getString("text"); fname = job.getString("fname") || fname; }
  // 1.9.97: PDF / фото / скан без таблицы «|» — в папку идёт ИСХОДНЫЙ файл: его читает обычный читатель заявок (колонки видит по расположению),
  // а текст из PDF «разъезжается» по колонкам и «Заявкой текстом» не разбирается. Таблица с «|» / табуляцией (Алиса, DeepSeek) — текстом, как раньше.
  const table = text.split("\n").filter((l) => (l.match(/\|/g) || []).length >= 2 || (l.match(/\t/g) || []).length >= 2).length >= 2;
  // текст не правили (как прочитан из PDF / фото) — тоже исходный файл: распознанное фото часто содержит «|» от линий таблицы
  const same = job && text.replace(/\s+/g, "") === job.getString("text").replace(/\s+/g, "");
  if (job && (same || !table) && /\.(pdf|jpe?g|png|webp|heic|heif|tiff?|bmp)$/i.test(fname) && job.getString("file")) return fileToZay(app, a, job, fname, text);
  if (!text) throw new BadRequestError("Текста нет — сначала выберите файл.");
  const m = /заявк\S*\s*№?\s*([0-9A-Za-zА-Яа-яЁё][0-9A-Za-zА-Яа-яЁё\-\/]{0,30})/i.exec(text); const no = m && /\d/.test(m[1]) ? m[1] : "";
  const dir = require(`${__hooks}/lib1946.js`).paths(app).state + "/totext_tmp"; try { $os.mkdirAll(dir, 0o700); } catch (_) {}
  const path = dir + "/" + Date.now() + ".txt"; $os.writeFile(path, text.slice(0, 60000), 0o600);
  const r = new Record(app.findCollectionByNameOrId("inbox_files"));
  try {
    r.set("kind", "zay"); r.set("file", $filesystem.fileFromPath(path));
    r.set("name", ("Текст — " + fname.replace(/\.[A-Za-z0-9]{2,5}$/, "") + ".txt").slice(0, 300));
    r.set("number", no.slice(0, 120)); r.set("number_norm", X.normNo(no).slice(0, 120));
    r.set("note", ("📝 Текст из файла «" + fname + "»").slice(0, 1000)); if (L.authId(a)) r.set("uploaded_by", a.id); r.set("by_name", L.userName(a));
    r.set("status", "queued"); r.set("queued_at", nowIso()); r.set("queued_by", L.userName(a)); r.set("result", null); r.set("ref", ""); r.set("ref_no", "");
    app.saveNoValidate(r);
  } finally { try { $os.remove(path); } catch (_) {} }
  try { L.log(app, a, "totext_zay", "inbox_files", r.id, "📝 Текст из файла «" + fname + "» → папка «Заявки»" + (no ? " (№ " + no + ")" : "") + " — читается «Заявка текстом»", {}); } catch (_) {}
  return { id: r.id, number: no };
}
function fileToZay(app, a, job, fname, text) {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib1965.js`);
  let no = X.parseName("zay", fname); if (!/\d/.test(no)) { const m = /заявк\S*\s*№?\s*([0-9][0-9A-Za-zА-Яа-яЁё\-\/]{0,30})/i.exec(text || ""); no = m ? m[1] : ""; }
  const src = app.dataDir() + "/storage/" + job.baseFilesPath() + "/" + job.getString("file");
  const f = $filesystem.fileFromPath(src); try { f.originalName = fname; f.name = fname.replace(/[^\wА-Яа-яЁё.\-]+/g, "_").slice(-120); } catch (_) {}
  const r = new Record(app.findCollectionByNameOrId("inbox_files"));
  r.set("kind", "zay"); r.set("file", f); r.set("name", fname.slice(0, 300)); r.set("number", String(no || "").slice(0, 120)); r.set("number_norm", X.normNo(no || "").slice(0, 120));
  r.set("note", ("📝 Текст из файла «" + fname + "» — читается как PDF / фото заявки").slice(0, 1000)); if (L.authId(a)) r.set("uploaded_by", a.id); r.set("by_name", L.userName(a));
  r.set("status", "queued"); r.set("queued_at", nowIso()); r.set("queued_by", L.userName(a)); r.set("result", null); r.set("ref", ""); r.set("ref_no", "");
  app.saveNoValidate(r);
  try { L.log(app, a, "totext_zay", "inbox_files", r.id, "📝 Текст из файла «" + fname + "» → папка «Заявки» (исходный файл)" + (no ? " (№ " + no + ")" : ""), {}); } catch (_) {}
  return { id: r.id, number: no, file: true };
}
module.exports = { upload, last, toZay, view };
