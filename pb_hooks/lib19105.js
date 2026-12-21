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
// 1.9.106: сканы — бесплатное распознавание на сервере (ocr_zayavka.py) ТОЛЬКО для проверки глазами: у каждой строки картинка со скана
function pyRun(app, args, sec) {
  const py = ["python3", app.dataDir() + "/../venv/bin/python3"];
  for (let i = 0; i < py.length; i++) {
    try { return JSON.parse(toString($os.cmd("timeout", String(sec), "nice", "-n", "15", py[i], args[0], args[1], args[2]).output())); } catch (_) {}
  }
  return { error: "распознавание не запустилось" };
}
function shortWho(h) {
  h = h || {}; let p = String(h.recipient || "").trim(), o = String(h.to_org || "").replace(/^(ООО|ЗАО)\s*"?|"$/g, "").replace(/"/g, "").trim();
  const m = p.match(/([А-ЯЁ][а-яё\-]+)\s+([А-ЯЁ])[а-яё]+\s+([А-ЯЁ])[а-яё]+\s*$/); if (m) p = m[1] + " " + m[2] + "." + m[3] + ".";
  return o && p ? o + " — " + p : (o || p);
}
function scanCheck(app, path, groups) {
  const res = [], MAXP = 20; let used = 0, left = [];   /* 1.9.111: было 15 */
  (groups || []).forEach((g) => {
    if (used + g.pages.length > MAXP) { left = left.concat(g.pages); return; }
    used += g.pages.length;
    const j = pyRun(app, [`${__hooks}/zay_ocr_pages.py`, path, g.pages.join(",")], 1600);
    const rowOf = (it) => ({ material: it.material || "", qty: it.qty == null ? "" : String(it.qty).replace(/\.0+$/, "").replace(".", ","), unit: it.unit || "", crop: it.crop || "", struck: !!it.struck, warn: it.warn || [] });
    const D = j.docs || [];
    if (D.length > 1) {   /* 1.9.111: несколько заявок в одной пачке фото — каждая своей группой */
      D.forEach((dd, k) => {
        if (!dd.pages || !dd.pages.length) return;
        const h = dd.header || {};
        res.push({ no: String(h.number || (k === 0 ? g.no : "") || ""), who: shortWho(h), pages: dd.pages, error: "", rows: (j.items || []).filter((it) => it.doc === k).map(rowOf), previews: [] });
      });
      return;
    }
    const h = j.header || {};
    res.push({ no: String(h.number || g.no || ""), who: shortWho(h), pages: g.pages, error: j.error || "",
      rows: (j.items || []).map(rowOf), previews: j.previews || [] });
  });
  return { check: res, left: left };
}
function fromPdf(app, auth, L, upload) {
  const rec = app.findRecordById("request_ocr", L.str(upload));
  if (!L.isSuper(auth) && rec.getString("uploaded_by") !== auth.id) throw new ForbiddenError("Это не ваш файл.");
  const path = app.dataDir() + "/storage/" + rec.collection().id + "/" + rec.id + "/" + rec.getString("file");
  if (!/\.pdf$/i.test(path)) throw new BadRequestError("Нужен PDF. Фото и сканы одной заявки — кнопкой «＋ Чужая заявка».");
  const j = run(app, path);
  if (j.error) throw new BadRequestError(j.error);
  const Z = j.zayavki || [], clean = (s) => String(s || "").replace(/[\t\r\n]+/g, " ").trim();
  // 1.9.128: + PID, поставщик, УПД, наименование в 1С — из раскладки той же заявки (zay_layout.py); не нашлось — как раньше
  const X128 = require(`${__hooks}/lib19128.js`); let en = { n: 0 }; try { en = X128.enrich(app, path, Z, j.pages || 0); } catch (_) {}
  const lines = X128.lines(Z);
  const sc = scanCheck(app, path, j.groups);
  L.log(app, auth, "foreign_pdf", "requests", "", "📄 Чужие заявки из PDF: заявок " + Z.length + ", строк " + (lines.length - 1) + (j.scans && j.scans.length ? ", сканов (вручную): " + j.scans.length : ""), {});
  return { text: lines.join("\n"), enriched: en.n, zayavki: Z.map((z) => ({ no: z.no, who: z.who, date: z.date || "", rows: (z.rows || []).length, notes: z.notes || [] })), scans: j.scans || [], pages: j.pages || 0,
    check: sc.check, check_left: sc.left };
}
module.exports = { fromPdf, run };
