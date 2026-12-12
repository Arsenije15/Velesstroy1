// VELESSTROY 1.9.95 — ✉ Почта: какие письма читать — по слову в теме письма.
// «Заявка» → папка «Заявки» (вложения или текст письма — «Заявка текстом»); «УПД» → «Поставки (УПД)» (вложения или
// таблица DeepSeek / Алиса в тексте письма); «Чужая» → «🤝 Чужие заявки»: строки «заявка позиция количество» (или
// «Заявка 7112 - Основит - 20») ждут кнопки «Записать выдачу». Письмо без этих слов — не читается, только строка в журнале.
// Слова меняются в программе («✉ Почта для заявок»); все три поля пустые — читаются все письма (как в 1.9.94).
// 🔔: что пришло почтой и ждёт подтверждения — цифра на колокольчике, всплывающее окно, системное уведомление.
const WDEF = { wz: "заявка, zajavka", wu: "упд, upd", wf: "чужая" };
const lc = (s) => String(s || "").toLowerCase().replace(/ё/g, "е");
function words(s) { return lc(s).split(/[,;\n]+/).map((x) => x.trim()).filter((x) => x.length >= 2).slice(0, 20); }
// слово в теме: «Заявка» находит «FW: RE: Заявка 7227», «заявки», «Заявку»; короткие («УПД») — как есть
function hit(subj, list) {
  const s = lc(subj);
  // 1.9.104: и без двух последних букв — «чужая» находит «Чужие», «чужих» (корень слова)
  return list.some((w) => s.indexOf(w) >= 0 || (w.length >= 5 && (s.indexOf(w.slice(0, -1)) >= 0 || s.indexOf(w.slice(0, -2)) >= 0)));
}
// какое письмо: "fgn" / "upd" / "zay"; null — в теме нет слова (не читать); "any" — слова не заданы (читать всё, как раньше)
function kindBySubj(c, subj) {
  const z = words(c.wz), u = words(c.wu), f = words(c.wf);
  if (!z.length && !u.length && !f.length) return "any";
  if (hit(subj, f)) return "fgn";   // «Чужая заявка 7112» — это выдача, а не новая заявка
  if (hit(subj, u)) return "upd";
  if (hit(subj, z)) return "zay";
  return null;
}
function wordsLabel(c) { return [c.wz, c.wu, c.wf].map((x) => words(x)[0]).filter(Boolean).map((w) => "«" + w + "»").join(" / "); }
// таблица УПД текстом (DeepSeek / Алиса): для карточки в папке — № УПД, поставщик, строк. Полный разбор — при подтверждении
// (тот же, что «📋 Таблица от DeepSeek» в приёмке).
function updBrief(text) {
  const out = { number: "", seller: "", n: 0, nupd: 0 }, seen = {};
  String(text || "").replace(/\r/g, "").split("\n").forEach((raw) => {
    const l = raw.replace(/\*\*/g, "").trim();
    if (!l || /^```/.test(l) || /^[\s|:+\-–—]+$/.test(l)) return;
    let f = null;
    if ((l.match(/\|/g) || []).length >= 2) f = l.replace(/^\|/, "").replace(/\|$/, "").split("|").map((x) => x.trim());
    else if (l.indexOf("\t") >= 0) f = l.split("\t").map((x) => x.trim());
    else if ((l.match(/;/g) || []).length >= 3) f = l.split(";").map((x) => x.trim());
    if (!f || f.length < 4) return;
    const x = lc(l);
    if (/поставщик/.test(x) && /(материал|наименован)/.test(x)) return;   // заголовок
    if (/^(итого|всего)/.test(lc(f[0])) || /^(итого|всего)/.test(lc(f[2] || ""))) return;
    const no = String(f[0] || "").replace(/^№\s*/, "").trim();
    out.n++; if (!out.number && no) { out.number = no.slice(0, 120); out.seller = String(f[1] || "").slice(0, 200); }
    if (no && !seen[no]) { seen[no] = 1; out.nupd++; }
  });
  return out;
}
// номера заявок из строк «Чужая» (для карточки и списка)
function fgnNumbers(text) {
  const P = require(`${__hooks}/lib1981.js`).parseText(text), out = [];
  P.forEach((o) => { if (o.no && out.indexOf(o.no) < 0) out.push(o.no); });
  return out.slice(0, 20);
}
const fpath = (app, r) => app.dataDir() + "/storage/" + r.collection().id + "/" + r.id + "/" + r.getString("file");
function readText(app, r) { try { return toString($os.readFile(fpath(app, r))).slice(0, 60000); } catch (_) { return ""; } }
// из note «✉ Имя <addr> · «Тема» · ⚠ …» → от кого и тема
function fromNote(note) {
  const n = String(note || "").replace(/^✉\s*/, "");
  const m = /^(.*?)(?: · «(.*)»)?(?: · ⚠.*)?$/.exec(n) || [];
  return { from: String(m[1] || "").trim(), subject: String(m[2] || "").trim() };
}
// 🔔: письма, которые ждут человека (14 дней): прочитано и ждёт подтверждения; «Чужая» — ждёт «Записать выдачу»;
// от чужого адреса (⚠) — в списке, без всплывающего окна
function alerts(app) {
  const d14 = new Date(Date.now() - 14 * 864e5).toISOString().replace("T", " ");
  const R = app.findRecordsByFilter("inbox_files", "by_name = '✉ Почта' && created >= {:d} && (status = 'ready' || status = 'new')", "-created", 100, 0, { d: d14 });
  return R.map((r) => {
    const fn = fromNote(r.getString("note")), known = !/⚠/.test(r.getString("name"));
    return { id: r.id, kind: r.getString("kind"), number: r.getString("number"), status: r.getString("status"), known, from: fn.from, subject: fn.subject,
      at: r.getString("read_at") || r.getString("created") };
  }).filter((x) => x.status === "ready" || x.kind === "fgn" || !x.known);
}
// «🤝 Чужие заявки» → «✉ Из почты»: письма «Чужая», ещё не записанные в выдачу
function fgnList(app) {
  const R = app.findRecordsByFilter("inbox_files", "kind = 'fgn' && (status = 'ready' || status = 'new')", "-created", 50, 0);
  return R.map((r) => { const fn = fromNote(r.getString("note"));
    return { id: r.id, number: r.getString("number"), status: r.getString("status"), known: !/⚠/.test(r.getString("name")), from: fn.from, subject: fn.subject, created: r.getString("created"), text: readText(app, r) }; });
}
module.exports = { WDEF, words, hit, kindBySubj, wordsLabel, updBrief, fgnNumbers, alerts, fgnList, readText, fromNote };
