/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.105 — «📄 Из PDF» в быстром вводе: склеенный PDF с несколькими чужими заявками → строки «№ · материал · кол-во · ед. · кому».
// Читает pb_hooks/zay_multi.py (pdfplumber, на сервере, бесплатно). Сканы не угадываем — список страниц.
function run(app, path) {
  const py = [["python3"], [app.dataDir() + "/../venv/bin/python3"]];
  let last = "";
  for (let i = 0; i < py.length; i++) {
    let txt = "";
    try { txt = toString($os.cmd("timeout", "180", "nice", "-n", "15", py[i][0], `${__hooks}/zay_multi.py`, path).output()); } catch (err) { last = String(err); continue; }
    let j = null; try { j = JSON.parse(txt); } catch (_) { last = txt.slice(0, 200); continue; }
    if (j.error && /pdfplumber/.test(j.error) && i < py.length - 1) { last = j.error; continue; }
    return j;
  }
  throw new BadRequestError("Чтение PDF не запустилось на сервере — выполните команду обновления. " + String(last).slice(0, 160));
}
function fromPdf(app, auth, L, upload) {
  const rec = app.findRecordById("request_ocr", L.str(upload));
  if (!L.isSuper(auth) && rec.getString("uploaded_by") !== auth.id) throw new ForbiddenError("Это не ваш файл.");
  const path = app.dataDir() + "/storage/" + rec.collection().id + "/" + rec.id + "/" + rec.getString("file");
  if (!/\.pdf$/i.test(path)) throw new BadRequestError("Нужен PDF. Фото и сканы одной заявки — кнопкой «＋ Чужая заявка».");
  const j = run(app, path);
  if (j.error) throw new BadRequestError(j.error);
  const Z = j.zayavki || [], clean = (s) => String(s || "").replace(/[\t\r\n]+/g, " ").trim();
  const lines = ["№ заявки\tМатериал\tКол-во\tЕд.\tКому"];
  Z.forEach((z) => (z.rows || []).forEach((r) => lines.push([z.no, clean(r[0]), clean(r[1]), clean(r[2]), clean(z.who)].join("\t"))));
  L.log(app, auth, "foreign_pdf", "requests", "", "📄 Чужие заявки из PDF: заявок " + Z.length + ", строк " + (lines.length - 1) + (j.scans && j.scans.length ? ", сканов (вручную): " + j.scans.length : ""), {});
  return { text: lines.join("\n"), zayavki: Z.map((z) => ({ no: z.no, who: z.who, rows: (z.rows || []).length, notes: z.notes || [] })), scans: j.scans || [], pages: j.pages || 0 };
}
module.exports = { fromPdf };
