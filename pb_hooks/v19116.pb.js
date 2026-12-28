/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.116 — «🧾 УПД → ЖВК» (pb_public/zhvk.html): PDF УПД читает сервер тем же ocr_upd.py, что приёмка. Файл не хранится.
routerAdd("POST", "/api/vs/zhvk/pdf", (e) => {
  const L = require(`${__hooks}/lib.js`);
  const a = e.auth; if (!a || (a.getBool && !a.getBool("active"))) throw new ForbiddenError("Войдите в программу.");
  const fs = e.findUploadedFiles("file"); if (!fs || !fs.length) throw new BadRequestError("Нет файла.");
  const nm = String(fs[0].originalName || fs[0].name || ""), img = /\.(jpe?g|png)$/i.test(nm) && String((e.requestInfo().body || {}).kind || "") !== "spec";   // 1.9.137: фото УПД из группы
  if (!/\.pdf$/i.test(nm) && !img) throw new BadRequestError("Нужен PDF.");
  const rec = new Record($app.findCollectionByNameOrId("request_ocr"));
  rec.set("uploaded_by", a.id); rec.set("file", fs[0]); $app.save(rec);
  const path = $app.dataDir() + "/storage/" + rec.collection().id + "/" + rec.id + "/" + rec.getString("file");
  let res = null, txt = "";
  const kind = String((e.requestInfo().body || {}).kind || "");   // 1.9.130: kind=spec — спецификация в PDF
  if (kind === "spec") {
    let sp; try { sp = require(`${__hooks}/lib19130.js`).spec(path); } finally { try { $app.delete(rec); } catch (_) {} }
    L.log($app, a, "zhvk_pdf", "", "", "🧾 УПД → ЖВК: прочитана спецификация № " + (sp.no || "?") + " (PDF), строк " + sp.rows.length, {});
    return e.json(200, { spec_doc: sp });
  }
  try {
    try { txt = toString($os.cmd("timeout", "280", "nice", "-n", "10", "python3", `${__hooks}/ocr_upd.py`, path).output()); } catch (err) { throw new BadRequestError("Чтение PDF не запустилось на сервере: " + String(err).slice(0, 160)); }
    try { res = JSON.parse(txt); } catch (_) { throw new BadRequestError("PDF не прочитался — попробуйте Excel этого УПД."); }
    if (res.error) throw new BadRequestError(res.error);
    let t = ""; try { t = toString($os.cmd("pdftotext", "-layout", path, "-").output()); } catch (_) {}
    const m = /специфика\S*\s*№\s*([^\s,;]+)\s*от\s*(\d{1,2}\.\d{1,2}\.\d{2,4})/i.exec(t);
    if (m) { const d = m[2].split("."); res.spec = { no: m[1], date: (d[2].length === 2 ? "20" + d[2] : d[2]) + "-" + d[1].padStart(2, "0") + "-" + d[0].padStart(2, "0") }; }
    delete res.debug; (res.items || []).forEach((x) => { delete x.crop; });
    // 1.9.130: в зону «УПД» положили спецификацию (нет № УПД и позиций, есть «Спецификация №») — читаем как спецификацию
    if (!(res.items || []).length && !(res.header && res.header.number) && res.spec) { try { res.spec_doc = require(`${__hooks}/lib19130.js`).spec(path); } catch (_) {} }
    // 1.9.139: скан — № спецификации прочитан распознаванием («Основание передачи» под таблицей)
    const hs = !res.spec && /^№(\S+) от (\d{2})\.(\d{2})\.(\d{4})$/.exec((res.header && res.header.spec) || ""); if (hs) res.spec = { no: hs[1], date: hs[4] + "-" + hs[3] + "-" + hs[2] };
  } finally { try { $app.delete(rec); } catch (_) {} }
  L.log($app, a, "zhvk_pdf", "", "", "🧾 УПД → ЖВК: прочитан PDF УПД № " + ((res.header && res.header.number) || "?") + ", позиций " + ((res.items || []).length), {});
  return e.json(200, res);
}, $apis.requireAuth("users"));
