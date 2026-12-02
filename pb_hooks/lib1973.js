/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.73 — помощник учится: справочник программы (app_help), примеры, уроки из 👍/👎 (исправления склада идут в подсказку модели)
const nk = (s) => String(s || "").toLowerCase().replace(/ё/g, "е");
// справочник: из базы (меняется в программе); первый раз — из ai_guide.md
// 1.9.75: справочник в базе, который никто не правил, — обновляется сам с новой версией программы (правленый — нет)
function guideFile() { try { return toString($os.readFile(`${__hooks}/ai_guide.md`)); } catch (_) { return ""; } }
function guideSync(app, r) {
  try { const auto = r.getString("note") === "auto" || r.getString("created") === r.getString("updated"); const f = guideFile();
    if (auto && f && f !== r.getString("text")) { r.set("text", f); r.set("note", "auto"); app.save(r); } } catch (_) {}
  return r;
}
function guideText(app) {
  try { const r = guideSync(app, app.findFirstRecordByFilter("ai_docs", "kind = 'guide'")); if (r.getString("text").trim()) return r.getString("text"); } catch (_) {}
  return guideFile();
}
function guideRec(app, a) {
  try { return guideSync(app, app.findFirstRecordByFilter("ai_docs", "kind = 'guide'")); } catch (_) {}
  const r = new Record(app.findCollectionByNameOrId("ai_docs"));
  r.set("title", "Справочник программы (основа — от разработчика, можно править)"); r.set("kind", "guide"); r.set("active", true);
  r.set("text", guideFile()); r.set("note", "auto"); r.set("by_name", a ? require(`${__hooks}/lib.js`).userName(a) : "");
  app.save(r); return r;
}
function sections(app) {
  const t = guideText(app); if (!t) return [];
  return t.split(/\n(?=## )/).filter((x) => x.startsWith("## ")).map((x) => { const head = x.split("\n")[0].slice(3).trim(); const km = x.match(/ключи:\s*(.+)/); return { head, keys: nk(head + " " + (km ? km[1] : "")), text: x.replace(/\nключи:.*\n/, "\n").trim() }; });
}
// раздел(ы) справочника по теме вопроса
// латиница (сербская) → кириллица: «ucet / učet» → «учет», «reestr» → «реестр»
const TR = { a: "а", b: "б", v: "в", g: "г", d: "д", đ: "д", e: "е", ž: "ж", z: "з", i: "и", j: "й", k: "к", l: "л", m: "м", n: "н", o: "о", p: "п", r: "р", s: "с", t: "т", ć: "ч", č: "ч", u: "у", f: "ф", h: "х", c: "ц", š: "ш", y: "ы", x: "кс", w: "в", q: "к" };
const cyr = (w) => w.split("").map((c) => TR[c] != null ? TR[c] : c).join("");
function qwords(topic) {
  const W0 = nk(topic).split(/[^a-zа-я0-9čćžšđ]+/).filter((w) => w.length >= 3);
  return [...new Set(W0.concat(W0.filter((w) => /[a-zčćžšđ]/.test(w)).map(cyr)).concat(W0.map((w) => w.replace(/[čć]/g, "c").replace(/š/g, "s").replace(/ž/g, "z").replace(/đ/g, "dj"))))];
}
// поиск по документам: куски ~1500 знаков, по совпадению слов (основа слова — без 2 последних букв)
function docsSearch(app, q) {
  const W = qwords(q); if (!W.length) return { found: 0, note: "Уточните, что искать." };
  let D = []; try { D = app.findRecordsByFilter("ai_docs", "kind = 'doc' && active = true", "-updated", 200, 0); } catch (_) { return { found: 0 }; }
  const hits = [];
  D.forEach((d) => {
    const T = d.getString("text"); const parts = [];
    T.split(/\n(?=#{1,4} )|\n\s*\n/).forEach((x) => { const last = parts[parts.length - 1]; if (last && last.length + x.length < 1500) parts[parts.length - 1] = last + "\n\n" + x; else parts.push(x); });
    parts.forEach((x, i) => { const lx = nk(x); let n = 0; W.forEach((w) => { if (lx.indexOf(w) >= 0) n += 2; else if (w.length > 5 && lx.indexOf(w.slice(0, w.length - 2)) >= 0) n += 1; });
      if (n) hits.push({ n: n + (nk(d.getString("title")).split(/\s+/).some((t) => W.indexOf(t) >= 0) ? 1 : 0), doc: d.getString("title") || d.getString("fname"), part: i + 1, text: x.trim().slice(0, 1800) }); });
  });
  hits.sort((a, b) => b.n - a.n);
  return hits.length ? { found: hits.length, fragments: hits.slice(0, 3).map((h) => ({ doc: h.doc, text: h.text })) } : { found: 0, docs: D.map((d) => d.getString("title")).slice(0, 30), note: "В документах не нашёл — вот какие документы есть." };
}
function help(app, topic) {
  const S = sections(app); const W0 = nk(topic).split(/[^a-zа-я0-9čćžšđ]+/).filter((w) => w.length >= 3);
  const W = qwords(topic);
  const sc = S.map((s) => ({ s, n: W.reduce((a, w) => a + (s.keys.indexOf(w) >= 0 ? 2 : s.keys.indexOf(w.slice(0, Math.max(4, w.length - 2))) >= 0 ? 1 : 0) + (nk(s.text).indexOf(w) >= 0 ? 0.5 : 0), 0) }))
    .filter((x) => x.n > 0).sort((a, b) => b.n - a.n).slice(0, 2);
  return sc.length ? { sections: sc.map((x) => x.s.text) } : { topics: S.map((s) => s.head), note: "Уточните тему — вот разделы справочника." };
}
// уроки: исправления (👎 + как надо) и удачные ответы (👍) — в подсказку модели
// 1.9.76: «📏» — правило, записанное вручную («＋ Записать правило»): идут первыми, длиннее (до 700 знаков)
const isRule = (r) => r.getString("q").indexOf("📏") === 0;
function lessonsText(app) {
  let R = []; try { R = app.findRecordsByFilter("ai_lessons", "active = true", "-created", 200, 0); } catch (_) { return ""; }
  const rules = R.filter((r) => isRule(r) && r.getString("fix")).slice(0, 30);
  const fix = R.filter((r) => !isRule(r) && !r.getBool("good") && r.getString("fix")).slice(0, 30), good = R.filter((r) => r.getBool("good") && r.getString("tools")).slice(0, 8);
  if (!rules.length && !fix.length && !good.length) return "";
  let t = "";
  if (rules.length) t += " ПРАВИЛА СКЛАДА — соблюдай всегда: " + rules.map((r) => { const q = r.getString("q").replace(/^📏\s*/, "").trim(); return (q && q !== "общее правило" ? "(пример вопроса: «" + q.slice(0, 120) + "») " : "") + r.getString("fix").slice(0, 700); }).join(" | ");
  if (fix.length) t += " УРОКИ ОТ СКЛАДА — так отвечать правильно (исправления прошлых ответов, соблюдай их): " + fix.map((r) => "«" + r.getString("q").slice(0, 160) + "» → " + r.getString("fix").slice(0, 300)).join(" | ");
  if (good.length) t += " УДАЧНЫЕ ПРИМЕРЫ: " + good.map((r) => "«" + r.getString("q").slice(0, 120) + "» → " + r.getString("tools").slice(0, 80)).join(" | ");
  return t.slice(0, 7000);
}
function feedback(app, a, b) {
  const L = require(`${__hooks}/lib.js`);
  const r = new Record(app.findCollectionByNameOrId("ai_lessons"));
  const good = !!b.good, fix = String(b.fix || "").trim().slice(0, 1000);
  if (!good && !fix) throw new BadRequestError("Напишите, как надо было ответить — по этому помощник научится.");
  if (b.rule) b.q = "📏 " + (String(b.q || "").trim() || "общее правило");
  r.set("q", String(b.q || "").slice(0, 1000)); r.set("a", String(b.a || "").slice(0, 3000)); r.set("good", good); r.set("fix", fix);
  r.set("tools", (Array.isArray(b.tools) ? b.tools : []).map(String).join(", ").slice(0, 300)); r.set("active", true);
  r.set("user", a.id); r.set("by_name", L.userName(a)); app.save(r);
  if (b.rule) { L.log(app, a, "ai_feedback", "ai_lessons", r.id, "📏 правило помощнику: " + fix.slice(0, 200), {}); return { ok: true, id: r.id }; }
  L.log(app, a, "ai_feedback", "ai_lessons", r.id, (good ? "👍 " : "👎 ") + "помощник: «" + String(b.q || "").slice(0, 120) + "»" + (fix ? " → " + fix.slice(0, 160) : ""), {});
  return { ok: true, id: r.id };
}
function list(app) {
  return app.findRecordsByFilter("ai_lessons", "id != ''", "-created", 300, 0).map((r) => ({ id: r.id, q: r.getString("q"), a: r.getString("a"), good: r.getBool("good"), fix: r.getString("fix"), tools: r.getString("tools"),
    active: r.getBool("active"), by_name: r.getString("by_name"), created: r.getString("created") }));
}
// документы: список, загрузка (→ текст), правка текста, вкл/выкл, удаление
function docView(r, full) { const t = r.getString("text"); return { id: r.id, title: r.getString("title"), kind: r.getString("kind"), fname: r.getString("fname"), active: r.getBool("active"), by_name: r.getString("by_name"),
  updated: r.getString("updated"), chars: t.length, note: r.getString("note"), text: full ? t : undefined, preview: full ? undefined : t.slice(0, 300) }; }
function docsList(app, a) { guideRec(app, a); return app.findRecordsByFilter("ai_docs", "id != ''", "kind,-updated", 300, 0).map((r) => docView(r, false)); }
function docUpload(app, e, a) {
  const L = require(`${__hooks}/lib.js`); let files = []; try { files = e.findUploadedFiles("f") || []; } catch (_) {}
  if (!files.length) throw new BadRequestError("Выберите файл: Word, Excel, PDF, PowerPoint или текст.");
  const b = e.requestInfo().body || {}; const out = [];
  files.slice(0, 10).forEach((f) => {
    const nm = String(f.originalName || f.name);
    let r; if (b.id) r = app.findRecordById("ai_docs", String(b.id)); else { r = new Record(app.findCollectionByNameOrId("ai_docs")); r.set("kind", "doc"); r.set("active", true); r.set("title", nm.replace(/\.[^.]+$/, "")); }
    r.set("file", f); r.set("fname", nm); r.set("by_name", L.userName(a)); app.save(r);
    let txt = "", note = "";
    try { txt = toString($os.cmd("timeout", "180", "nice", "-n", "10", "python3", `${__hooks}/to_md.py`, app.dataDir() + "/storage/" + r.baseFilesPath() + "/" + r.getString("file"), nm).output()); }
    catch (err) { note = "Не удалось прочитать: " + String(err && err.message || err).replace(/^GoError:\s*/, "").slice(0, 300); }
    txt = txt.replace(/\u0000/g, "").trim();
    if (!txt && !note) note = "В файле не нашёл текста (это скан? — нужен текстовый документ).";
    r.set("text", txt.slice(0, 2900000)); r.set("note", note); app.save(r);
    L.log(app, a, "ai_doc", "ai_docs", r.id, "Документ для помощника: «" + r.getString("title") + "» (" + nm + ", " + txt.length + " знаков)" + (note ? " — " + note : ""), {});
    out.push(docView(r, false));
  });
  return out;
}
function docSet(app, a, b) {
  const L = require(`${__hooks}/lib.js`);
  const r = b.id === "guide" ? guideRec(app, a) : app.findRecordById("ai_docs", String(b.id || ""));
  if (b.del) { if (r.getString("kind") === "guide") throw new BadRequestError("Справочник не удаляется — его можно править или вернуть исходный."); const t = r.getString("title"); app.delete(r);
    L.log(app, a, "ai_doc", "ai_docs", "", "Документ для помощника удалён: «" + t + "»", {}); return { ok: true }; }
  if (b.reset && r.getString("kind") === "guide") { r.set("text", guideFile()); r.set("note", "auto"); }
  if (b.title != null) r.set("title", String(b.title).slice(0, 300));
  if (b.text != null) { r.set("text", String(b.text).slice(0, 2900000)); if (r.getString("kind") === "guide") r.set("note", "правлен в программе"); }
  if (b.active != null) r.set("active", !!b.active);
  r.set("by_name", L.userName(a)); app.save(r);
  L.log(app, a, "ai_doc", "ai_docs", r.id, (r.getString("kind") === "guide" ? "Справочник помощника изменён" : "Документ для помощника изменён: «" + r.getString("title") + "»") + (b.reset ? " (возвращён исходный)" : ""), {});
  return docView(r, true);
}
// 1.9.73: спецификация «№3 от 04.05.2026» → { no, d } — для поиска УПД в оперативке
function specKey(s, loose) {
  const t = String(s || "").replace(/\s+/g, " ");
  const re = /спец\S*\s*№\s*(\S+?)\s*о[тг]\s*(\d{1,2})[./](\d{1,2})[./](\d{2,4})/i;
  const m = t.match(re) || (loose ? t.match(/№\s*(\S+?)\s*о[тг]\s*(\d{1,2})[./](\d{1,2})[./](\d{2,4})/i) : null);
  if (!m) return null; const y = m[4].length === 2 ? "20" + m[4] : m[4];
  return { no: m[1].toLowerCase().replace(/[.,;]+$/, ""), d: ("0" + m[2]).slice(-2) + "." + ("0" + m[3]).slice(-2) + "." + y };
}
function specHit(k, txt) {
  if (!k) return false; const parts = String(txt || "").split(/[;,\n]+(?=[^;,\n]*(?:№|спец))/i);
  return parts.some((p) => { const x = specKey(p, true); return !!x && x.no === k.no && x.d === k.d; });
}
function specText(k) { return k ? "№" + k.no.toUpperCase() + " от " + k.d : ""; }
function specOfUpd(u) {
  let sp = u.getString("spec"); if (sp && !/№/.test(sp)) sp = "№" + sp;
  if (!specKey(sp, true)) { try { const o = JSON.parse(u.getString("ocr") || "{}"); sp = ((o && o.header) || {}).spec || ""; } catch (_) { sp = ""; } }
  if (!specKey(sp, true)) sp = specKey(u.getString("basis")) ? u.getString("basis") : "";   // в «Основании» — только явная «Спецификация №…»
  return specKey(sp, true) ? sp : "";
}
module.exports = { specKey, specHit, specText, specOfUpd, help, sections, lessonsText, feedback, list, docsSearch, docsList, docUpload, docSet, docView, guideRec };
